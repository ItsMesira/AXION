"""Tests for praxis.repo: repository-level localization and repair."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from praxis.repo import fix_repo, scan_repo

FIXTURE = (Path(__file__).resolve().parents[1]
           / "experiments" / "fixtures" / "mini_ledger")


def _write(root, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _single_bug_repo(tmp_path, *, buggy: bool = True):
    root = tmp_path / "repo"
    _write(root, "pkg/__init__.py", '"""Tiny package."""\n')
    body = "    return value + 1\n" if buggy else "    return value * 2\n"
    _write(root, "pkg/mathx.py",
           '"""Arithmetic helpers."""\n\n\n'
           "def twice(value: int) -> int:\n"
           '    """Double the value."""\n'
           + body +
           "\n\n"
           "def identity(value: int) -> int:\n"
           '    """Return the value unchanged."""\n'
           "    return value\n")
    _write(root, "tests/test_mathx.py",
           "from pkg.mathx import identity, twice\n\n\n"
           "def test_identity():\n"
           "    assert identity(3) == 3\n\n\n"
           "def test_twice():\n"
           "    assert twice(1) == 2\n"
           "    assert twice(2) == 4\n"
           "    assert twice(0) == 0\n"
           "    assert twice(-1) == -2\n")
    return root


def _two_module_repo(tmp_path):
    root = tmp_path / "repo"
    _write(root, "pkg/__init__.py", "")
    _write(root, "pkg/numbers.py",
           "def triple(value: int) -> int:\n"
           "    return value * 2\n")
    _write(root, "pkg/text.py",
           "def greet(name: str) -> str:\n"
           "    return name\n")
    _write(root, "tests/test_numbers.py",
           "from pkg.numbers import triple\n\n\n"
           "def test_triple():\n"
           "    assert triple(1) == 3\n"
           "    assert triple(2) == 6\n"
           "    assert triple(0) == 0\n"
           "    assert triple(-2) == -6\n")
    _write(root, "tests/test_text.py",
           "from pkg.text import greet\n\n\n"
           "def test_greet():\n"
           "    assert greet('a') == 'a!'\n"
           "    assert greet('z') == 'z!'\n"
           "    assert greet('ab') == 'ab!'\n"
           "    assert greet('a!') == 'a!!'\n")
    return root


# ------------------------------------------------------------------ scanning
def test_scan_reports_failing_tests(tmp_path):
    root = _single_bug_repo(tmp_path)
    scan = scan_repo(root)
    assert scan.tests == 2
    assert scan.passed == 1
    assert scan.failed == 1
    assert scan.failed_ids == ["tests/test_mathx.py::test_twice"]
    assert not scan.ok
    assert "1 failed" in scan.log


def test_scan_green_repository(tmp_path):
    root = _single_bug_repo(tmp_path, buggy=False)
    scan = scan_repo(root)
    assert scan.ok
    assert scan.failed == 0
    assert scan.tests == 2


def test_scan_rejects_non_directory(tmp_path):
    with pytest.raises(NotADirectoryError):
        scan_repo(tmp_path / "missing")


# ------------------------------------------------------------------- repair
def test_fix_repo_reports_repairs_without_touching_source(tmp_path):
    root = _single_bug_repo(tmp_path)
    original = (root / "pkg" / "mathx.py").read_text(encoding="utf-8")
    res = fix_repo(root)
    assert res.ok
    assert res.repaired
    assert res.applied is False
    assert res.tests_before == 2
    assert res.tests_after == 2
    assert res.failed_before == 1
    assert res.failed_after == 0
    assert len(res.fixes) == 1
    fix = res.fixes[0]
    assert fix.module_file == "pkg/mathx.py"
    assert fix.function == "twice"
    assert fix.examples == 4
    assert fix.failures_before == 1
    assert fix.failures_after == 0
    # caller's tree is untouched without apply=True
    assert (root / "pkg" / "mathx.py").read_text(encoding="utf-8") == original
    # the repaired copy is green
    copy = res.repo_copy
    assert scan_repo(copy).ok
    data = res.to_dict()
    assert json.loads(json.dumps(data))["failed_after"] == 0


def test_fix_repo_apply_writes_repaired_module(tmp_path):
    root = _single_bug_repo(tmp_path)
    res = fix_repo(root, apply=True)
    assert res.ok and res.applied
    source = (root / "pkg" / "mathx.py").read_text(encoding="utf-8")
    assert "return value + 1" not in source
    assert scan_repo(root).ok


def test_fix_repo_multiple_modules(tmp_path):
    root = _two_module_repo(tmp_path)
    res = fix_repo(root)
    assert res.ok
    assert res.failed_before == 2
    assert res.failed_after == 0
    assert len(res.fixes) == 2
    assert set(res.changed) == {"pkg/numbers.py", "pkg/text.py"}
    assert {f.function for f in res.fixes} == {"triple", "greet"}


def test_fix_repo_green_repository_is_noop(tmp_path):
    root = _single_bug_repo(tmp_path, buggy=False)
    res = fix_repo(root)
    assert res.ok
    assert res.repaired is False
    assert res.fixes == []
    assert res.changed == []
    assert res.applied is False


def test_fix_repo_without_tests(tmp_path):
    root = tmp_path / "repo"
    _write(root, "pkg/__init__.py", "")
    _write(root, "pkg/only.py", "def f(value: int) -> int:\n    return value\n")
    res = fix_repo(root)
    assert res.ok is False
    assert res.tests_before == 0
    assert res.fixes == []
    assert "no tests collected" in res.log


def test_fix_repo_out_dir(tmp_path):
    root = _single_bug_repo(tmp_path)
    out = tmp_path / "out"
    res = fix_repo(root, out_dir=out)
    assert res.ok
    assert (out / "pkg" / "mathx.py").is_file()
    assert "return value + 1" not in (out / "pkg" / "mathx.py").read_text(
        encoding="utf-8")


# ------------------------------------------------------------ real fixture
def test_fixture_repository_is_repaired():
    """The multi-module mini_ledger fixture: 10 injected bugs -> green."""
    if not FIXTURE.is_dir():
        pytest.skip("mini_ledger fixture is not present")
    res = fix_repo(FIXTURE, max_rounds=20)
    assert res.ok
    assert res.tests_before == 14
    assert res.failed_before == 10
    assert res.failed_after == 0
    assert len(res.fixes) == 10
    assert set(res.changed) == {
        "mini_ledger/core.py",
        "mini_ledger/format.py",
        "mini_ledger/rules.py",
    }
