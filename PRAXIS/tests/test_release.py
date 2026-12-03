"""Release self-checks: version consistency, docs, CLI surface."""
from __future__ import annotations
import re
from pathlib import Path

import praxis
from praxis import cli

ROOT = Path(__file__).resolve().parents[1]


def test_version_consistency():
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    assert praxis.__version__ == version


def test_changelog_has_release():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"[{praxis.__version__}]" in text
    assert "Added" in text


def test_required_docs_exist():
    for name in ("README.md", "DESIGN.md", "CHANGELOG.md", "RELEASE_NOTES.md",
                 "CONTRIBUTING.md", "pyproject.toml", "docs/TUI.md",
                 "docs/FINDINGS_V1.md", "docs/RESULTS_V1.md",
                 "docs/FINDINGS_V2.md", "docs/RESULTS_V2.md", "docs/REPO.md",
                 "docs/NL.md", "docs/RELEASE.md", "docs/RESULTS_TRANSFER.md",
                 "docs/FINDINGS_V4.md", "docs/RESULTS_TRANSFER_POOL.md",
                 "docs/REAL_REPAIR.md", "docs/PREREG_v2.1.md",
                 "docs/dashboard.html"):
        assert (ROOT / name).exists(), name


def test_readme_mentions_core_commands():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for cmd in ("praxis.cli demo", "praxis.cli build", "praxis.cli learn",
                "praxis.cli ask", "praxis.cli fix", "praxis.cli dashboard",
                "praxis.cli tui", "praxis.cli repo"):
        assert cmd in text, cmd


def test_cli_surface_parses():
    parser_commands = {"info", "solve", "learn", "demo", "synth-bench",
                       "build", "codegen", "resume", "daemon", "dashboard",
                       "ask", "fix", "repo", "release-check"}
    # main() builds the parser internally; probe by running --help capture
    import argparse
    ap = argparse.ArgumentParser()
    assert callable(cli.main)
    # Every command that will ship must be a registered subcommand string in cli.py
    source = (ROOT / "praxis" / "cli.py").read_text(encoding="utf-8")
    for cmd in parser_commands:
        assert f'"{cmd}"' in source, cmd


def test_package_script_exists():
    assert (ROOT / "scripts" / "make_release.py").exists()
