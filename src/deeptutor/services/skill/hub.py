"""Read YAML frontmatter from an installed skill package."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def read_skill_metadata(skill_dir: Path) -> dict[str, Any]:
    text = (Path(skill_dir) / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    _, _, body = text.partition("\n---")
    frontmatter = text[4 : text.index("\n---")] if "\n---" in text else ""
    parsed = yaml.safe_load(frontmatter)
    return parsed if isinstance(parsed, dict) else {}
