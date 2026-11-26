"""Locate assets in the standalone checkout."""

from __future__ import annotations

import re
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def skill_dir() -> Path:
    return repo_root() / "docs" / "skill"


def protocol_field(model, name: str):
    if hasattr(model, name):
        return getattr(model, name)
    snake_name = re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()
    return getattr(model, snake_name)
