from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize the bundled Review Skill.")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parents[1]
    source = package / "docs/skill/SKILL.md"
    if not source.is_file():
        parser.error("Review Skill source is missing")
    bundled = package / "src/deeptutor/review/skill/SKILL.md"
    content = source.read_bytes()
    if args.check:
        if not bundled.is_file() or bundled.read_bytes() != content:
            print("Bundled Review Skill differs from the documentation")
            return 1
    else:
        bundled.parent.mkdir(parents=True, exist_ok=True)
        bundled.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
