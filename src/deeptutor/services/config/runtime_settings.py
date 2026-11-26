"""Minimal runtime settings consumed by the review HTTP router."""

from __future__ import annotations

import os


def load_system_settings() -> dict[str, object]:
    return {"frontend_port": os.environ.get("STUDYHACK_FRONTEND_PORT", "3782")}
