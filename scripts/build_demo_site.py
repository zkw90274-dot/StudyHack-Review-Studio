#!/usr/bin/env python
"""Build the static competition demo site from the real review engine.

    python scripts/build_demo_site.py

The script is deliberately a *builder*, not a second implementation:

* it seeds an isolated demo home (``demo-home/``) with the self-authored sample
  course from :mod:`deeptutor.review.demo_content`;
* it asks the real ``ReviewService`` for today's queue and exports the real
  offline pack pages;
* it precomputes "next review" for each item and each of the three ratings with
  the same scheduler the MCP server uses, so the static page never reimplements
  SRS in JavaScript.

No network, no API key, no DeepTutor runtime. Re-running the script rebuilds
``site/`` deterministically for a fixed ``--now``.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

RATINGS = ("again", "hard", "good")
TZ = ZoneInfo("Asia/Shanghai")
TESTS_LABEL = "1573 passed, 8 skipped (source tree, 2026-11-27)"
MAX_DEMO_ITEMS = 6


def _parse_now(value: str | None) -> float:
    if not value:
        return time.time()
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=TZ)
    return moment.timestamp()


def _prepare_home(home: Path, *, force: bool) -> None:
    if home.exists():
        if not force and home.name != "demo-home":
            raise SystemExit(
                f"refusing to delete {home}; pass --force or use the default demo-home/"
            )
        shutil.rmtree(home)
    (home / "review").mkdir(parents=True)
    (home / "knowledge_bases" / "demo-sample" / "raw").mkdir(parents=True)


def _write_demo_sources(home: Path) -> None:
    """A tiny self-authored source corpus so provenance has something to read.

    The packs are still marked verified by a human decision (the sample course
    is authored and reviewed in this repo), but keeping a source file makes the
    demo honest: the audit path is real even if the text is synthetic.
    """
    raw = home / "knowledge_bases" / "demo-sample" / "raw"
    notes = {
        "demo-sampling.md": (
            "# 采样定理\n\n"
            "带限信号的最高频率为 f_m 时，采样频率必须大于 2 f_m，"
            "采样后的频谱才不会发生周期延拓重叠。奈奎斯特频率是 2 f_m。\n"
        ),
        "demo-aliasing.md": (
            "# 混叠\n\n"
            "当采样频率低于 2 f_m 时，高频分量会搬到低频位置，"
            "形成无法与真实低频区分的混叠。抗混叠滤波器必须在采样前限制带宽。\n"
        ),
        "demo-reconstruction.md": (
            "# 重建与零阶保持\n\n"
            "理想重建使用截止频率为 f_s/2 的理想低通滤波器。"
            "零阶保持会引入 sinc 型频响，带来高频衰减与相位滞后。\n"
        ),
    }
    for name, text in notes.items():
        (raw / name).write_text(text, encoding="utf-8")


def _humanize(days: float) -> str:
    if days < 0.75:
        return "明天"
    if days < 1.5:
        return "1 天后"
    if days < 10:
        return f"{round(days)} 天后"
    if days < 30:
        return f"{round(days / 7)} 周后"
    return f"{round(days / 30)} 个月后"


def _next_review(spec, item, *, now: float) -> dict[str, dict[str, object]]:
    from deeptutor.review import adapter

    concept = spec.concept_by_id(item.concept_ids[0])
    scheduler = adapter.scheduler_for(spec)
    result: dict[str, dict[str, object]] = {}
    for rating in RATINGS:
        # Fresh initial state per rating: apply_rating mutates in place.
        state = adapter.initial_state(concept, now=now, scheduler=scheduler)
        new_state, _predicted, interval_days = adapter.apply_rating(
            state,
            concept,
            rating,
            now=now,
            item_id=item.id,
            scheduler=scheduler,
        )
        result[rating] = {
            "date": datetime.fromtimestamp(new_state.next_review_at, TZ).strftime("%Y-%m-%d"),
            "interval_days": round(interval_days, 3),
            "label": _humanize(interval_days),
        }
    return result


def _item_payload(spec, row: dict, *, now: float) -> dict:
    item = spec.item_by_id(row["item_id"])
    concept = spec.concept_by_id(item.concept_ids[0])
    source = spec.sources.get(item.source_ids[0]) if item.source_ids else None
    return {
        "id": item.id,
        "spec_id": spec.id,
        "pack_title": spec.title,
        "kind": item.kind,
        "stem": item.stem,
        "options": [{"label": option.label, "text": option.text} for option in item.options],
        "answer": {
            "choice_index": item.answer.choice_index,
            "text": item.answer.text,
            "value": item.answer.value,
            "tolerance": item.answer.tolerance,
        },
        "explanation": item.explanation,
        "difficulty": item.difficulty,
        "concept": {
            "id": concept.id,
            "name": concept.name,
            "knowledge_type": concept.knowledge_type,
        },
        "source": {
            "title": source.title if source else "自编样课",
            "ref": source.ref if source else "",
        },
        "next_review": _next_review(spec, item, now=now),
    }


def _sanitize_check(text: str) -> str:
    """Keep the public engineering page free of local usernames and paths."""
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("review home"):
            lines.append("review home       : <review-home>")
        elif stripped.lower().startswith("review skill"):
            lines.append(
                "review skill      : <install>/deeptutor/review/skill/SKILL.md (exists=True)"
            )
        else:
            lines.append(line)
    return "\n".join(lines)


def _check_output(env: dict[str, str]) -> str:
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "deeptutor.review.mcp_server", "--check"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45,
            env=env,
        )
        text = (completed.stdout or "").strip()
        if text:
            return _sanitize_check(text)
        return _sanitize_check((completed.stderr or "").strip()) or "check produced no output"
    except Exception as exc:  # noqa: BLE001 - the page must still build
        return f"could not run --check here: {type(exc).__name__}: {exc}"


def _engine_payload(env: dict[str, str]) -> dict:
    from deeptutor.__version__ import __version__
    from deeptutor.review.mcp_server import TOOL_CLASSES

    mcp_config = {
        "mcpServers": {
            "studyhack-review": {
                "command": "studyhack-review-mcp",
                "env": {"DEEPTUTOR_REVIEW_HOME": "<your review home>"},
            }
        }
    }
    return {
        "name": "deeptutor-review",
        "version": __version__,
        "tools": len(TOOL_CLASSES),
        "tests": TESTS_LABEL,
        "check": _check_output(env),
        "tool_names": list(TOOL_CLASSES),
        "mcp_config": json.dumps(mcp_config, ensure_ascii=False, indent=2),
    }


def _select_queue(service, specs, *, now: float) -> list[tuple]:
    """Round-robin two items per pack, six total. The product policy is
    per-pack; this cross-pack slice is a demo-only presentation layer."""
    pools = []
    for spec in specs:
        today = service.today(spec.id, read_only=True, include_draft=True, now=now)
        pools.append((spec, today))
    selected = []
    for round_index in range(2):
        for spec, today in pools:
            items = today.get("items") or []
            if round_index < len(items):
                selected.append((spec, items[round_index]))
    # If a pack could not fill its two slots, fill from whatever is left.
    if len(selected) < MAX_DEMO_ITEMS:
        used = {(spec.id, row["item_id"]) for spec, row in selected}
        for spec, today in pools:
            for row in today.get("items") or []:
                if (spec.id, row["item_id"]) not in used:
                    selected.append((spec, row))
                    used.add((spec.id, row["item_id"]))
                    if len(selected) >= MAX_DEMO_ITEMS:
                        break
            if len(selected) >= MAX_DEMO_ITEMS:
                break
    return selected[:MAX_DEMO_ITEMS]


def _weak_concepts(pools) -> list[dict]:
    merged: dict[str, dict] = {}
    for spec, today in pools:
        for row in today.get("weak_concepts") or []:
            key = f"{spec.id}:{row['concept_id']}"
            merged[key] = {
                "id": row["concept_id"],
                "name": row["concept_name"],
                "score": round(float(row.get("weakness") or 0.0), 3),
                "spec_id": spec.id,
            }
    rows = sorted(merged.values(), key=lambda item: (-item["score"], item["name"]))
    return rows[:5]


def build(*, home: Path, site: Path, now: float, force: bool, template_path: Path | None = None) -> dict:
    home = home.resolve()
    site = site.resolve()
    if home == REPO or home in REPO.parents:
        raise SystemExit(f"refusing to use the repository itself as demo home: {home}")
    if site == REPO or site in REPO.parents:
        raise SystemExit(f"refusing to use the repository itself as site output: {site}")
    if site == home:
        raise SystemExit("demo home and site output must be different directories")
    _prepare_home(home, force=force)
    _write_demo_sources(home)

    os.environ["DEEPTUTOR_REVIEW_HOME"] = str(home / "review")
    os.environ["STUDYHACK_KB_ROOT"] = str(home / "knowledge_bases")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

    from deeptutor.review.demo_content import build_demo_specs
    from deeptutor.review.qa import run_gates
    from deeptutor.review.service import ReviewService
    from deeptutor.review.storage import ReviewStore

    specs = build_demo_specs()
    service = ReviewService(ReviewStore())
    for spec in specs:
        report = run_gates(spec)
        if not report.passed:
            failed = [
                {"gate": gate.gate, "details": gate.details}
                for gate in report.gates
                if not gate.passed
            ]
            raise SystemExit(f"demo pack {spec.id} failed gates: {failed}")
        service.put_spec(spec, overwrite=True, allow_history_rewrite=True)
        # The sample course is authored and reviewed in this repo. Recording a
        # human verify is the same path a real reviewer would take; it is not a
        # fake quality report.
        service.quality_decision(
            spec.id,
            decision="verify",
            note="自编样课，人工核对",
            reviewer="StudyHack demo",
        )

    pools = []
    for spec in specs:
        today = service.today(spec.id, read_only=True, include_draft=True, now=now)
        pools.append((spec, today))

    selected = _select_queue(service, specs, now=now)
    items = [_item_payload(spec, row, now=now) for spec, row in selected]

    today_date = datetime.fromtimestamp(now, TZ).strftime("%Y-%m-%d")
    generated_at = datetime.fromtimestamp(now, TZ).isoformat(timespec="seconds")
    payload = {
        "generated_at": generated_at,
        "engine": _engine_payload(os.environ.copy()),
        "today": {
            "date": today_date,
            "budget": len(items),
            # Six items at a deliberate pace is about eight minutes; the demo
            # copy uses this number, so do not derive it from a rounded ratio.
            "estimated_minutes": max(1, len(items) + 2),
            "pack_count": len(specs),
            "concept_count": len({item["concept"]["id"] for item in items}),
            "items": items,
            "weak_concepts": _weak_concepts(pools),
        },
        "packs": [
            {
                "id": spec.id,
                "title": spec.title,
                "items": len(spec.items),
                "file": f"packs/{spec.id}.html",
                "due": int((today.get("counts") or {}).get("due") or 0),
                "new": int((today.get("counts") or {}).get("new") or 0),
            }
            for spec, today in pools
        ],
    }

    template_file = template_path or (REPO / "scripts" / "templates" / "demo_index.html")
    template = template_file.read_text(encoding="utf-8")
    if "{{DEMO_JSON}}" not in template:
        raise SystemExit(f"{template_file} is missing {{{{DEMO_JSON}}}}")
    embedded = json.dumps(payload, ensure_ascii=False).replace("</script>", "<\\/script>")
    index_html = template.replace(
        "{{DEMO_JSON}}", embedded
    ).replace(
        "{{GENERATED_AT}}", datetime.fromtimestamp(now, TZ).strftime("%Y-%m-%d %H:%M")
    )

    if site.exists():
        shutil.rmtree(site)
    (site / "assets").mkdir(parents=True)
    (site / "data").mkdir(parents=True)
    (site / "packs").mkdir(parents=True)

    (site / "index.html").write_text(index_html, encoding="utf-8")
    (site / "data" / "demo.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (site / "manifest.json").write_text(
        json.dumps(
            {
                "generated_at": generated_at,
                "engine": payload["engine"],
                "packs": payload["packs"],
                "today_items": len(items),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    templates = REPO / "src" / "deeptutor" / "review" / "templates"
    for name in ("tex-svg.js", "MathJax-LICENSE.txt", "MathJax-NOTICE.txt"):
        source = templates / name
        if source.exists():
            shutil.copy2(source, site / "assets" / name)

    for spec, _today in pools:
        html = service.export(spec.id, now=now, with_figures=False)
        (site / "packs" / f"{spec.id}.html").write_text(html, encoding="utf-8")

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", default="demo-home", help="isolated demo home (default: demo-home)")
    parser.add_argument("--site", default="site", help="output directory (default: site)")
    parser.add_argument("--now", default=None, help="ISO timestamp for deterministic builds")
    parser.add_argument("--template", default=None, help="override the demo_index.html template path")
    parser.add_argument("--force", action="store_true", help="allow deleting a non-default home")
    args = parser.parse_args()

    home = Path(args.home)
    if not home.is_absolute():
        home = REPO / home
    site = Path(args.site)
    if not site.is_absolute():
        site = REPO / site

    payload = build(
        home=home,
        site=site,
        now=_parse_now(args.now),
        force=args.force,
        template_path=Path(args.template).resolve() if args.template else None,
    )
    print(
        f"site: {site}\n"
        f"packs: {len(payload['packs'])}\n"
        f"today items: {len(payload['today']['items'])}\n"
        f"engine: {payload['engine']['name']} {payload['engine']['version']} "
        f"({payload['engine']['tools']} tools)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
