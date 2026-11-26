#!/usr/bin/env python3
"""Install a standalone Review Studio wheel after checking its dependencies."""

from __future__ import annotations

import argparse
import email.parser
import re
import subprocess
import sys
import zipfile
from pathlib import Path


def _metadata(wheel: Path) -> email.message.Message:
    with zipfile.ZipFile(wheel) as archive:
        metadata_name = next(
            (name for name in archive.namelist() if name.endswith(".dist-info/METADATA")),
            None,
        )
        if metadata_name is None:
            raise SystemExit(f"{wheel} has no .dist-info/METADATA; is it a wheel?")
        metadata = email.parser.Parser().parsestr(
            archive.read(metadata_name).decode("utf-8")
        )
    if (metadata.get("Name") or "").lower() != "deeptutor-review":
        raise SystemExit(f"{wheel} is not a deeptutor-review wheel")
    return metadata


def _external_deeptutor_requirements(metadata: email.message.Message) -> list[str]:
    requirements = []
    for requirement in metadata.get_all("Requires-Dist") or []:
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", requirement)
        if match is None:
            continue
        name = match.group(1).lower().replace("_", "-")
        if name.startswith("deeptutor") and name != "deeptutor-review":
            requirements.append(requirement)
    return requirements


def _default_wheel() -> Path:
    package_root = Path(__file__).resolve().parents[1]
    wheels = sorted((package_root / "dist").glob("deeptutor_review-*.whl"))
    if not wheels:
        raise SystemExit("no dist/deeptutor_review-*.whl found; build the wheel first")
    return wheels[-1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="install-review.py",
        description="Install a standalone deeptutor-review wheel without DeepTutor core.",
    )
    parser.add_argument("wheel", nargs="?", type=Path, help="Wheel to install; defaults to the newest in dist/.")
    parser.add_argument("--dry-run", action="store_true", help="Check the wheel and print the command; install nothing.")
    parser.add_argument("--python", default=sys.executable, help="Python used for pip (default: this interpreter).")
    args = parser.parse_args(argv)

    wheel = args.wheel or _default_wheel()
    if not wheel.is_file():
        raise SystemExit(f"wheel not found: {wheel}")

    metadata = _metadata(wheel)
    external = _external_deeptutor_requirements(metadata)
    if external:
        print(
            "refusing to install: wheel requires external DeepTutor packages: "
            + ", ".join(external),
            file=sys.stderr,
        )
        return 1

    command = [args.python, "-m", "pip", "install", str(wheel)]
    print(f"wheel             : {metadata.get('Name')}=={metadata.get('Version')}")
    print("DeepTutor core    : not required")
    print("running:", " ".join(command))
    if args.dry_run:
        return 0
    return subprocess.call(command)


if __name__ == "__main__":
    raise SystemExit(main())
