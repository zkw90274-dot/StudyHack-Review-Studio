"""The installer must reject wheels that reintroduce DeepTutor core dependencies."""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "install-review.py"


def _load():
    spec = importlib.util.spec_from_file_location("install_review", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _wheel(tmp_path: Path, *requirements: str) -> Path:
    wheel = tmp_path / "deeptutor_review-9.9.9-py3-none-any.whl"
    metadata = (
        "Metadata-Version: 2.1\n"
        "Name: deeptutor-review\n"
        "Version: 9.9.9\n"
        + "".join(f"Requires-Dist: {requirement}\n" for requirement in requirements)
    )
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("deeptutor_review-9.9.9.dist-info/METADATA", metadata)
    return wheel


def test_detects_external_deeptutor_requirements(tmp_path: Path) -> None:
    module = _load()
    metadata = module._metadata(
        _wheel(tmp_path, "deeptutor==9.9.9", "deeptutor-mastery==9.9.9", "mcp>=1.30")
    )
    assert module._external_deeptutor_requirements(metadata) == [
        "deeptutor==9.9.9",
        "deeptutor-mastery==9.9.9",
    ]


def test_guard_refuses_core_dependency(tmp_path: Path, capsys) -> None:
    module = _load()
    wheel = _wheel(tmp_path, "deeptutor==9.9.9")
    assert module.main([str(wheel), "--dry-run"]) == 1
    assert "refusing to install" in capsys.readouterr().err


def test_guard_allows_standalone_wheel_without_core(tmp_path: Path, capsys) -> None:
    module = _load()
    wheel = _wheel(tmp_path, "mcp>=1.30", "fastapi")
    assert module.main([str(wheel), "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "DeepTutor core    : not required" in output
    assert "running:" in output
