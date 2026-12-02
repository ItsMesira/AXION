"""Packaging metadata: pyproject, console entry point, version consistency."""
from __future__ import annotations

import tomllib
from pathlib import Path

import praxis

ROOT = Path(__file__).resolve().parents[1]


def _project() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_pyproject_metadata():
    project = _project()["project"]
    assert project["name"] == "praxis-engine"
    assert project["requires-python"] == ">=3.10"
    assert project["version"] == praxis.__version__
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == praxis.__version__
    assert project["scripts"]["praxis"] == "praxis.cli:main"


def test_runtime_dependencies():
    project = _project()["project"]
    deps = project["dependencies"]
    assert any(dep.startswith("numpy") for dep in deps)
    optional = project["optional-dependencies"]
    assert "textual" in optional["tui"][0]
    assert "mlx" in optional["mlx"][0]


def test_packages_find():
    cfg = _project()["tool"]["setuptools"]["packages"]["find"]
    assert "praxis*" in cfg["include"]


def test_console_entrypoint_importable():
    from praxis.cli import main
    assert callable(main)


def test_docs_present():
    for name in ("CONTRIBUTING.md", "docs/RELEASE.md", "docs/NL.md",
                 "docs/REPO.md"):
        assert (ROOT / name).is_file(), name
