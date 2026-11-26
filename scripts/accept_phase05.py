"""Standalone HTTP acceptance against the working tree.

Run with the project virtualenv:

    .venv/Scripts/python.exe scripts/accept_phase05.py

The script starts uvicorn on an ephemeral port, uses an isolated review home,
and exercises the bundled FastAPI app without DeepTutor Core or a real LLM.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
ARTIFACTS = ROOT / "dist" / "accept_phase05"
SPEC_ID = "fixture-hf-resonance"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request(
    method: str,
    url: str,
    payload: dict | None = None,
    *,
    timeout: float = 30.0,
) -> tuple[int, dict | bytes, dict[str, str]]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    if payload is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = response.read()
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                return response.status, json.loads(body.decode("utf-8")), dict(response.headers)
            return response.status, body, dict(response.headers)
    except urllib.error.HTTPError as exc:
        body = exc.read()
        try:
            parsed = json.loads(body.decode("utf-8"))
        except Exception:
            parsed = body
        return exc.code, parsed, dict(exc.headers)


class Server:
    def __init__(self, review_home: Path) -> None:
        self.review_home = review_home
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.log_path = review_home.parent / "server.log"
        self.proc: subprocess.Popen | None = None

    def start(self) -> None:
        env = os.environ.copy()
        env.update(
            {
                "DEEPTUTOR_REVIEW_HOME": str(self.review_home),
                "STUDYHACK_HOME": str(self.review_home.parent),
                "AUTH_ENABLED": "false",
                "PYTHONUNBUFFERED": "1",
            }
        )
        log = self.log_path.open("ab")
        try:
            self.proc = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    "import sys; import deeptutor; "
                    f"deeptutor.__path__.insert(0, {str(SRC / 'deeptutor')!r}); "
                    "import deeptutor.review.api as review_api; "
                    "print('review api:', review_api.__file__, flush=True); "
                    "import uvicorn; uvicorn.main()",
                    "deeptutor.api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(self.port),
                    "--log-level",
                    "warning",
                ],
                cwd=str(ROOT),
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        finally:
            log.close()
        deadline = time.time() + 45
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("server exited during startup; see " + str(self.log_path))
            try:
                status, _, _ = request("GET", self.base + "/api/review/ui", timeout=2)
                if status == 200:
                    for line in self.log_path.read_text(encoding="utf-8", errors="replace").splitlines():
                        if line.startswith("review api:"):
                            print(line, flush=True)
                    return
            except (urllib.error.URLError, TimeoutError, OSError):
                pass
            time.sleep(0.35)
        raise RuntimeError("server did not become healthy; see " + str(self.log_path))

    def stop(self) -> None:
        if self.proc is None:
            return
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        self.proc = None

    def restart(self) -> None:
        self.stop()
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.start()


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def count_events(review_home: Path) -> int:
    conn = sqlite3.connect(review_home / "review.sqlite3")
    try:
        row = conn.execute("SELECT COUNT(*) FROM review_events").fetchone()
        return int(row[0])
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="keep the temporary review home")
    args = parser.parse_args()

    home = Path(tempfile.mkdtemp(prefix="studyhack-http-accept-"))
    review_home = home / "review"
    os.environ["DEEPTUTOR_REVIEW_HOME"] = str(review_home)
    os.environ["STUDYHACK_HOME"] = str(home)

    import deeptutor

    checkout = str(SRC / "deeptutor")
    if checkout not in deeptutor.__path__:
        deeptutor.__path__.insert(0, checkout)

    from deeptutor.review.fixture import build_fixture_spec

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    report: dict = {"home": str(home), "steps": []}
    server = Server(review_home)
    payload = build_fixture_spec().model_dump(mode="json")
    session_id = ""
    now = time.time()

    def step(name: str, fn):
        started = time.time()
        try:
            detail = fn()
            report["steps"].append(
                {"name": name, "passed": True, "seconds": round(time.time() - started, 2), "detail": detail}
            )
            print(f"[PASS] {name}")
            return detail
        except Exception as exc:
            report["steps"].append(
                {"name": name, "passed": False, "seconds": round(time.time() - started, 2), "error": repr(exc)}
            )
            print(f"[FAIL] {name}: {exc}")
            raise

    try:
        server.start()

        def step1():
            nonlocal session_id
            status, body, _ = request("PUT", f"{server.base}/api/review/specs/{SPEC_ID}", payload)
            assert_true(status in (200, 201), f"PUT status {status}: {body}")
            status, today, _ = request("GET", f"{server.base}/api/review/{SPEC_ID}/today?include_draft=true")
            assert_true(status == 200, f"today status {status}: {today}")
            items = today["items"]
            assert_true(len(items) == 3, f"expected 3 items, got {len(items)}")
            for item in items:
                assert_true(bool(item.get("due_at")), "missing due_at")
                assert_true(item.get("state_source") == "review", f"unexpected state source: {item}")
            session_id = today["session_id"]
            status, unavailable, _ = request(
                "POST", f"{server.base}/api/review/imports/book", {"book_id": "missing-core"}
            )
            assert_true(status == 503, f"missing Book storage status {status}: {unavailable}")
            assert_true(
                unavailable.get("detail", {}).get("code") == "book_storage_unavailable",
                f"unexpected unavailable response: {unavailable}",
            )
            return {"items": len(items), "session_id": session_id, "book_storage": "503"}

        step("1. standalone spec -> today; optional Book reports unavailable", step1)

        def step2():
            status, body, _ = request(
                "POST",
                f"{server.base}/api/review/{SPEC_ID}/attempt",
                {
                    "item_id": "item-resonance-choice",
                    "rating": "good",
                    "session_id": session_id,
                    "submission_id": "accept-good",
                    "answer": 1,
                },
            )
            assert_true(status == 200, f"attempt good status {status}: {body}")
            assert_true(body["result"] == "correct", "good must map to correct")
            assert_true(body["next_due_ts"] > now, "good must move due date forward")
            assert_true(body.get("state_source") == "review", "standalone state source changed")
            assert_true(
                (body.get("mastery_projection") or {}).get("status") == "skipped",
                f"unlinked projection status: {body.get('mastery_projection')}",
            )
            status, hard, _ = request(
                "POST",
                f"{server.base}/api/review/{SPEC_ID}/attempt",
                {
                    "item_id": "item-resonance-numeric",
                    "rating": "hard",
                    "session_id": session_id,
                    "submission_id": "accept-hard",
                    "answer": 1.5,
                },
            )
            assert_true(status == 200, f"attempt hard status {status}: {hard}")
            assert_true(hard["result"] == "correct", "hard must map to correct with reduced quality")
            return {"interval_days": body["scheduled_interval_days"], "hard_result": hard["result"]}

        step("2. local good/hard scheduling works without Mastery", step2)

        def step3():
            status, body, _ = request(
                "POST",
                f"{server.base}/api/review/{SPEC_ID}/attempt",
                {
                    "item_id": "item-quality-flashcard",
                    "rating": "again",
                    "session_id": session_id,
                    "submission_id": "accept-again",
                    "answer": "不会",
                },
            )
            assert_true(status == 200, f"attempt again status {status}: {body}")
            assert_true(body["result"] == "incorrect", "again must map to incorrect")
            assert_true(body["lapse_count"] >= 1, "again must increment lapse_count")
            assert_true(body["scheduled_interval_days"] < 1.0, "failure interval should be short")
            return {"interval_days": body["scheduled_interval_days"], "lapse_count": body["lapse_count"]}

        step("3. local lapse scheduling remains intact", step3)

        def step4():
            before = count_events(review_home)
            server.restart()
            status, body, _ = request(
                "POST",
                f"{server.base}/api/review/{SPEC_ID}/attempt",
                {
                    "item_id": "item-resonance-choice",
                    "rating": "good",
                    "session_id": session_id,
                    "submission_id": "accept-good",
                    "answer": 1,
                },
            )
            assert_true(status == 200, f"duplicate after restart status {status}: {body}")
            assert_true(body["created"] is False, "duplicate submission must not create an event")
            after = count_events(review_home)
            assert_true(before == after == 3, f"event count changed: {before} -> {after}")
            return {"events_before": before, "events_after": after, "duplicate_created": False}

        step("4. restart preserves events and duplicate idempotency", step4)

        def step5():
            status, html, _ = request("POST", f"{server.base}/api/review/{SPEC_ID}/export")
            assert_true(status == 200, f"export status {status}")
            text = html.decode("utf-8") if isinstance(html, bytes) else str(html)
            assert_true(len(text.encode("utf-8")) <= 8_000_000, "export exceeds 8 MB")
            assert_true("MathJax" in text and "mjx-container" in text, "MathJax missing")
            assert_true('src="http' not in text and "url(http" not in text, "export loads an external resource")
            for needle in ("串联谐振发生时", "还是不会", "有点模糊", "会了", "第2章 2.1 串联谐振"):
                assert_true(needle in text, f"export missing {needle!r}")
            out = ARTIFACTS / "review.html"
            out.write_text(text, encoding="utf-8", newline="\n")
            (ARTIFACTS / "spec.json").write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            return {"bytes": len(text.encode("utf-8")), "artifact": str(out)}

        step("5. export is offline and includes answers, sources and ratings", step5)

        def step6():
            status, body, _ = request("GET", f"{server.base}/api/review/{SPEC_ID}/metrics?days=7")
            assert_true(status == 200, f"metrics status {status}: {body}")
            assert_true(body["spec_id"] == SPEC_ID, "metrics spec mismatch")
            assert_true(len(body["retention"]) == 10, "expected 10 retention buckets")
            assert_true(body["completion"]["attempts"] >= 3, "expected the graded attempts")
            for bucket in body["retention"]:
                if bucket["samples"] < 5:
                    assert_true(
                        bucket["rate"] is None and bucket["status"] == "insufficient",
                        "thin bucket reported a rate",
                    )
            return {"attempts": body["completion"]["attempts"], "sessions": body["completion"]["sessions"]}

        step("6. metrics retain thin-sample safeguards", step6)

        report["passed"] = True
        print("\nACCEPTANCE PASSED")
        print(f"artifact: {ARTIFACTS / 'review.html'}")
        print(f"review home: {home}")
        return 0
    except Exception:
        report["passed"] = False
        print("\nACCEPTANCE FAILED")
        print(f"review home: {home}")
        if server.log_path.exists():
            print(server.log_path.read_text(encoding="utf-8", errors="replace")[-4000:])
        return 1
    finally:
        server.stop()
        if not args.keep:
            for _ in range(20):
                try:
                    shutil.rmtree(home)
                    break
                except OSError:
                    time.sleep(0.25)
            report["home"] = "<removed>" if not home.exists() else str(home)
            if home.exists():
                print(f"warning: temporary home was not removed: {home}")
        (ARTIFACTS / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    raise SystemExit(main())
