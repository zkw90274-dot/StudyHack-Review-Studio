"""Standalone module readiness checks."""


def module_enabled(name: str) -> bool:
    return name == "review"
