"""Filesystem locations for the standalone runtime."""

from __future__ import annotations

import os
from pathlib import Path


class PathService:
    def __init__(self, home: Path | None = None) -> None:
        configured = home or os.environ.get("STUDYHACK_HOME") or os.environ.get("DEEPTUTOR_REVIEW_HOME")
        self.home = Path(configured).expanduser().resolve() if configured else Path.home() / ".deeptutor-review"

    def get_workspace_dir(self) -> Path:
        return self.home / "workspace"

    def get_knowledge_bases_root(self) -> Path:
        configured = os.environ.get("STUDYHACK_KB_ROOT") or os.environ.get("DEEPTUTOR_KB_ROOT")
        return Path(configured).expanduser().resolve() if configured else self.home / "knowledge_bases"

    def reset_instance(self) -> None:
        return None


_service: PathService | None = None


def get_path_service() -> PathService:
    global _service
    if _service is None:
        _service = PathService()
    return _service


def reset_instance() -> None:
    global _service
    _service = None
