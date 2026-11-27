#!/usr/bin/env python
"""Verify the generated static demo site.

Default checks need no browser:

    python scripts/verify_demo_site.py

Optional five-step UI smoke (requires ``playwright`` and a Chromium build):

    python scripts/verify_demo_site.py --playwright

The Playwright part is skipped with a clear message when the dependency is not
installed; the static checks still run.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RATINGS = {"again", "hard", "good"}
EXTERNAL_RESOURCE = re.compile(
    r"<(?:script|link|img|iframe)\b[^>]*(?:src|href)\s*=\s*[\"']https?://",
    re.IGNORECASE,
)
CSS_EXTERNAL = re.compile(r"url\(\s*[\"']?https?://", re.IGNORECASE)


class CheckError(AssertionError):
    pass


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckError(message)


def _load_payload(site: Path) -> dict:
    data_file = site / "data" / "demo.json"
    _require(data_file.is_file(), f"missing {data_file}")
    payload = json.loads(data_file.read_text(encoding="utf-8"))
    _require(isinstance(payload, dict), "demo.json must be an object")
    return payload


def static_checks(site: Path) -> dict:
    index = site / "index.html"
    _require(index.is_file(), f"missing {index}")
    html = index.read_text(encoding="utf-8")
    _require("{{DEMO_JSON}}" not in html, "unresolved {{DEMO_JSON}}")
    _require("{{GENERATED_AT}}" not in html, "unresolved {{GENERATED_AT}}")

    payload = _load_payload(site)
    today = payload.get("today") or {}
    items = today.get("items") or []
    packs = payload.get("packs") or []
    _require(len(items) == 6, f"expected 6 today items, got {len(items)}")
    _require(len(packs) == 3, f"expected 3 packs, got {len(packs)}")
    _require(today.get("budget") == len(items), "today.budget must equal item count")
    _require(bool(today.get("weak_concepts")), "today.weak_concepts is empty")

    kinds: dict[str, int] = {}
    for item in items:
        _require(item.get("id") and item.get("spec_id"), "item missing id/spec_id")
        kinds[item.get("kind")] = kinds.get(item.get("kind"), 0) + 1
        _require(set((item.get("next_review") or {}).keys()) == RATINGS,
                 f"item {item.get('id')} next_review must have again/hard/good")
        for rating in RATINGS:
            row = item["next_review"][rating]
            _require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(row.get("date", ""))) is not None,
                     f"item {item.get('id')} {rating} date is not YYYY-MM-DD")
            _require(row.get("label"), f"item {item.get('id')} {rating} label missing")
        if item.get("kind") == "single_choice":
            _require(item.get("options"), f"single_choice {item.get('id')} has no options")
            _require(isinstance(item.get("answer", {}).get("choice_index"), int),
                     f"single_choice {item.get('id')} has no choice_index")
        elif item.get("kind") == "numeric":
            _require(item.get("answer", {}).get("value") is not None,
                     f"numeric {item.get('id')} has no value")
        else:
            _require(item.get("answer", {}).get("text"), f"{item.get('kind')} {item.get('id')} has no answer text")
        _require(item.get("explanation"), f"item {item.get('id')} has no explanation")
        _require(item.get("source", {}).get("title"), f"item {item.get('id')} has no source title")

    _require(kinds.get("single_choice", 0) >= 1, "demo must include single_choice items")

    for pack in packs:
        pack_file = site / str(pack.get("file", ""))
        _require(pack_file.is_file(), f"missing pack page {pack_file}")
        page = pack_file.read_text(encoding="utf-8", errors="replace").lower()
        _require("<!doctype html>" in page, f"{pack_file} is not an HTML document")

    # The demo must not depend on external resources. Anchor links to the repo
    # are allowed; script/link/img/iframe and CSS url() are not.
    _require(not EXTERNAL_RESOURCE.search(html), "index.html loads an external resource")
    _require(not CSS_EXTERNAL.search(html), "index.html CSS references an external URL")
    for name in ("tex-svg.js",):
        _require((site / "assets" / name).is_file(), f"missing assets/{name}")

    # The embedded JSON must match data/demo.json (same builder output).
    match = re.search(
        r'<script id="demo-data" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    _require(match is not None, "index.html has no #demo-data JSON block")
    embedded = json.loads(match.group(1).replace("<\\/script>", "</script>"))
    _require(embedded.get("today", {}).get("items") == items,
             "embedded JSON does not match data/demo.json")
    return payload


def _serve(site: Path):
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}"


def playwright_checks(site: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001
        print(f"SKIP playwright: {type(exc).__name__}: {exc}")
        return

    server, base = _serve(site)
    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.goto(base + "/index.html", wait_until="domcontentloaded")
            _require("StudyHack" in page.content(), "landing page does not render the brand")
            page.goto(base + "/index.html#/today", wait_until="domcontentloaded")
            page.get_by_text("显示答案").first.click()
            page.get_by_text("会了").first.click()
            page.wait_for_timeout(900)
            _require("下次复习" in page.content(), "next review was not shown after rating")
            stored = page.evaluate(
                "Object.keys(localStorage).filter(k => k.startsWith('studyhack-demo:v1:'))"
            )
            _require(bool(stored), "rating was not persisted to localStorage")
            page.reload(wait_until="domcontentloaded")
            _require(bool(page.evaluate(
                "Object.keys(localStorage).filter(k => k.startsWith('studyhack-demo:v1:'))"
            )), "rating did not survive reload")
            page.set_viewport_size({"width": 390, "height": 844})
            overflow = page.evaluate(
                "document.documentElement.scrollWidth - window.innerWidth"
            )
            _require(overflow <= 1, f"horizontal overflow on mobile: {overflow}px")
            _require(not errors, f"console errors: {errors[:3]}")
            browser.close()
        print("playwright: five-step smoke OK (landing, reveal, rating, persistence, mobile)")
    finally:
        server.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default="site", help="generated site directory")
    parser.add_argument("--playwright", action="store_true", help="run the optional UI smoke")
    args = parser.parse_args()
    site = Path(args.site)
    if not site.is_absolute():
        site = REPO / site
    try:
        payload = static_checks(site)
        print(
            f"static: OK ({len(payload['packs'])} packs, "
            f"{len(payload['today']['items'])} today items)"
        )
        if args.playwright:
            playwright_checks(site)
    except CheckError as exc:
        print(f"FAIL: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
