"""Tests for the Proxie fix engine (single-site and joint repair)."""
from __future__ import annotations

from proxie.fix import fix_call_order, fix_multi


def _repo(tmp_path, body: str):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "mod.py").write_text(
        "import numpy as np\n\n\ndef shift2(x):\n    " + body + "\n")
    (repo / "test_mod.py").write_text(
        "import numpy as np\nfrom mod import shift2\n\n\n"
        "def test_shift2():\n"
        "    assert np.array_equal(shift2(np.array([1, 2, 3])),"
        " np.array([2, 3, 1]))\n")
    return repo


def test_fix_argument_order(tmp_path) -> None:
    repo = _repo(tmp_path, "return np.roll(2, x)")
    result = fix_call_order(repo, "mod.py", "test_mod.py::test_shift2",
                            cards=None, budget=40, timeout=30)
    assert result["repaired"]
    assert result["repaired_call"] == "np.roll(x, 2)"
    assert not result["applied"]
    assert "np.roll(2, x)" in (repo / "mod.py").read_text()


def test_fix_literal(tmp_path) -> None:
    repo = _repo(tmp_path, "return np.roll(x, 1)")
    result = fix_call_order(repo, "mod.py", "test_mod.py::test_shift2",
                            cards=None, budget=80, timeout=30)
    assert result["repaired"]
    assert result["repaired_call"] == "np.roll(x, 2)"


def test_fix_multi_two_sites(tmp_path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "mod.py").write_text(
        "import numpy as np\n\n\ndef transform(x):\n"
        "    a = np.roll(2, x)\n"
        "    b = np.roll(a, 1)\n"
        "    return b\n")
    (repo / "test_mod.py").write_text(
        "import numpy as np\nfrom mod import transform\n\n\n"
        "def test_transform():\n"
        "    expected = np.roll(np.roll(np.array([1, 2, 3, 4]), 2), 2)\n"
        "    assert np.array_equal(transform(np.array([1, 2, 3, 4])),"
        " expected)\n")
    result = fix_multi(repo, "mod.py", "test_mod.py::test_transform",
                       cards=None, budget=80, timeout=60)
    assert result["repaired"]
    assert len(result["edits"]) == 2
    assert result["edits"][0]["now"] == "np.roll(x, 2)"
    assert result["edits"][1]["now"] == "np.roll(a, 2)"
