"""Tests for praxis.repair: AST example extraction and pytest-driven repair.

Every repair test writes a tiny buggy module plus a real pytest file to
tmp_path, lets repair_file/repair_source synthesize a replacement body, and
then checks that the actual failure count went to zero (including rerunning
pytest in the repaired directory for the file-based cases).

Runtime is kept well under a minute: the buggy modules are one-function
Int/Bool/Str/List examples that PRAXIS solves at cost 1-2.
"""
from __future__ import annotations

import dataclasses
import inspect
import subprocess
import sys
from pathlib import Path

from praxis.repair import (
    RepairResult,
    extract_examples,
    repair_file,
    repair_source,
)

DOUBLE_CASES = [(0, 0), (1, 2), (-3, -6), (4, 8), (5, 10), (7, 14), (10, 20), (-2, -4)]

LIST_CASES = [
    ([], []),
    ([1], [2]),
    ([1, 2, 3], [2, 4, 6]),
    ([0, 0], [0, 0]),
    ([-1, 5], [-2, 10]),
    ([4, 4], [8, 8]),
    ([10], [20]),
    ([2, 7], [4, 14]),
]


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _pytest_in(directory: Path, tests_filename: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         tests_filename],
        cwd=directory, capture_output=True, text=True)


# ------------------------------------------------------------ API surface
def test_repair_api_surface_is_stable():
    assert [field.name for field in dataclasses.fields(RepairResult)] == [
        "repaired", "path", "function", "failures_before", "failures_after",
        "examples", "program", "elapsed", "log",
    ]
    file_signature = inspect.signature(repair_file)
    assert list(file_signature.parameters) == [
        "path", "tests_path", "max_cost", "budget", "out_path"]
    assert file_signature.parameters["max_cost"].default == 7
    assert file_signature.parameters["budget"].default == 5.0
    assert file_signature.parameters["out_path"].default is None
    source_signature = inspect.signature(repair_source)
    assert list(source_signature.parameters) == [
        "source", "tests_source", "max_cost", "budget"]
    assert list(inspect.signature(extract_examples).parameters) == [
        "tests_source", "func_name"]


# ------------------------------------------------------ repair_file (Int)
def test_repair_file_rewrites_buggy_int_function(tmp_path):
    module = _write(tmp_path / "buggy_math.py", (
        '"""Buggy module used by the repair tests."""\n'
        "\n"
        'GREETING = "hello"\n'
        "\n"
        "\n"
        "def double(x: int) -> int:\n"
        '    """Return 2 * x."""\n'
        "    return x + 1\n"
        "\n"
        "\n"
        "def unrelated(x):\n"
        "    return x + 100\n"
    ))
    test_lines = ["from buggy_math import double", "", "",
                  "def test_double():"]
    test_lines += [f"    assert double({x}) == {y}" for x, y in DOUBLE_CASES]
    tests = _write(tmp_path / "test_buggy_math.py",
                   "\n".join(test_lines) + "\n")

    result = repair_file(module, tests)

    assert isinstance(result, RepairResult)
    assert result.repaired is True
    assert result.function == "double"
    assert result.failures_before >= 1
    assert result.failures_after == 0
    assert result.examples == len(DOUBLE_CASES)
    assert result.program
    assert result.elapsed > 0
    assert result.path == str(module)
    assert "[search]" in result.log
    assert "repaired=True" in result.log

    repaired = module.read_text(encoding="utf-8")
    compile(repaired, str(module), "exec")
    # Everything outside the repaired function is preserved.
    assert '"""Buggy module used by the repair tests."""' in repaired
    assert 'GREETING = "hello"' in repaired
    assert "def double(x: int) -> int:" in repaired
    assert "def unrelated(x):\n    return x + 100" in repaired
    assert "    return x + 1\n" not in repaired
    # The real suite passes in the repaired directory.
    check = _pytest_in(tmp_path, tests.name)
    assert check.returncode == 0, check.stdout + check.stderr


# ------------------------------------------- repair_file (List, out_path)
def test_repair_file_out_path_and_list_examples(tmp_path):
    original = "def double_all(xs):\n    return list(xs)\n"
    module = _write(tmp_path / "buggy_list.py", original)
    test_lines = ["from buggy_list import double_all", "", "",
                  "def test_double_all():"]
    test_lines += [
        f"    assert double_all({values!r}) == {expected!r}"
        for values, expected in LIST_CASES
    ]
    tests = _write(tmp_path / "test_buggy_list.py",
                   "\n".join(test_lines) + "\n")
    fixed_dir = tmp_path / "fixed"
    fixed_dir.mkdir()
    out_path = fixed_dir / "buggy_list.py"

    result = repair_file(module, tests, out_path=out_path)

    assert result.repaired is True
    assert result.function == "double_all"
    assert result.path == str(out_path)
    assert out_path.is_file()
    assert module.read_text(encoding="utf-8") == original
    compile(out_path.read_text(encoding="utf-8"), str(out_path), "exec")
    # The repaired copy alone makes the original tests pass.
    _write(fixed_dir / tests.name, tests.read_text(encoding="utf-8"))
    check = _pytest_in(fixed_dir, tests.name)
    assert check.returncode == 0, check.stdout + check.stderr


def test_repair_file_one_line_function(tmp_path):
    module = _write(tmp_path / "oneline.py", "def double(x): return x + 1\n")
    test_lines = ["from oneline import double", "", "",
                  "def test_double():"]
    test_lines += [f"    assert double({x}) == {y}" for x, y in DOUBLE_CASES]
    tests = _write(tmp_path / "test_oneline.py", "\n".join(test_lines) + "\n")

    result = repair_file(module, tests)

    assert result.repaired is True
    repaired = module.read_text(encoding="utf-8")
    compile(repaired, str(module), "exec")
    assert repaired.startswith("def double(x):\n")
    check = _pytest_in(tmp_path, tests.name)
    assert check.returncode == 0, check.stdout + check.stderr


# ------------------------------------ repair_source (direct, module style)
def test_repair_source_handles_tests_without_import():
    source = "def double(x):\n    return x + 1\n"
    test_lines = ["def test_double():"]
    test_lines += [f"    assert double({x}) == {y}" for x, y in DOUBLE_CASES]
    tests_source = "\n".join(test_lines) + "\n"

    result = repair_source(source, tests_source)

    assert result.repaired is True
    assert isinstance(result, RepairResult)
    assert result.function == "double"
    assert result.failures_before >= 1
    assert result.failures_after == 0
    assert result.examples == len(DOUBLE_CASES)
    assert "injected" in result.log
    repaired_path = Path(result.path)
    assert repaired_path.is_file()
    namespace: dict = {}
    exec(compile(repaired_path.read_text(encoding="utf-8"),
                 str(repaired_path), "exec"), namespace)
    for x, y in DOUBLE_CASES:
        assert namespace["double"](x) == y


def test_repair_source_module_qualified_calls():
    source = "def shout(s):\n    return s\n"
    words = ["ab", "x", "abc", "zz", "q", "hello", "mix", "ok"]
    test_lines = ["import cand as c", "", "", "def test_shout():"]
    test_lines += [
        f"    assert c.shout({word!r}) == {word.upper()!r}" for word in words
    ]
    tests_source = "\n".join(test_lines) + "\n"

    result = repair_source(source, tests_source)

    assert result.repaired is True
    assert result.function == "shout"
    repaired_path = Path(result.path)
    assert repaired_path.name == "cand.py"
    namespace: dict = {}
    exec(compile(repaired_path.read_text(encoding="utf-8"),
                 str(repaired_path), "exec"), namespace)
    assert namespace["shout"]("abc") == "ABC"


# --------------------------------------------------------- failure paths
def test_repair_unsolvable_bug_returns_clean_failure(tmp_path):
    original = "def broken(x):\n    return x\n"
    module = _write(tmp_path / "broken.py", original)
    cases = [(1, 2), (1, 3), (2, 4), (2, 5), (3, 6), (3, 7), (4, 8), (4, 9)]
    test_lines = ["from broken import broken", "", "",
                  "def test_broken():"]
    test_lines += [f"    assert broken({x}) == {y}" for x, y in cases]
    tests = _write(tmp_path / "test_broken.py", "\n".join(test_lines) + "\n")

    result = repair_file(module, tests, max_cost=4, budget=1.0)

    assert result.repaired is False
    assert result.function == "broken"
    assert result.examples == len(cases)
    assert result.program == ""
    assert result.failures_before >= 1
    assert result.failures_after == result.failures_before
    assert "no program found" in result.log
    # A failed repair must leave the file untouched.
    assert module.read_text(encoding="utf-8") == original


def test_repair_syntax_error_file_does_not_crash(tmp_path):
    original = "def double(x)\n    return x + 1\n"
    module = _write(tmp_path / "bad.py", original)
    tests = _write(tmp_path / "test_bad.py", (
        "from bad import double\n"
        "\n"
        "\n"
        "def test_double():\n"
        "    assert double(1) == 2\n"
    ))

    result = repair_file(module, tests)

    assert isinstance(result, RepairResult)
    assert result.repaired is False
    assert result.path == str(module)
    assert result.failures_before >= 1
    assert "not valid Python" in result.log
    assert module.read_text(encoding="utf-8") == original


def test_repair_file_missing_inputs_returns_clean_failure(tmp_path):
    result = repair_file(tmp_path / "nope.py", tmp_path / "test_nope.py")
    assert isinstance(result, RepairResult)
    assert result.repaired is False
    assert "cannot read" in result.log
    assert result.failures_before == 0
    assert result.program == ""


# ------------------------------------------------------ extract_examples
def test_extract_examples_finds_module_qualified_and_direct_calls():
    tests_source = """
import bugs as b
from bugs import double


def test_module_qualified():
    assert b.double(2) == 4


def test_direct():
    assert double(3) == 6


def test_reversed_operands():
    assert 8 == b.double(4)


def test_and_expression():
    assert b.double(5) == 10 and b.double(6) == 12


def test_non_literal_argument():
    x = 2
    assert double(x) == 4
"""
    pairs = extract_examples(tests_source, "double")
    assert (2, 4) in pairs
    assert (3, 6) in pairs
    assert (4, 8) in pairs
    assert (5, 10) in pairs
    assert (6, 12) in pairs
    assert len(pairs) == 5  # the variable argument is skipped


def test_extract_examples_skips_non_literals_and_duplicates():
    tests_source = (
        "def test_mixed():\n"
        "    x = 2\n"
        "    assert double(x) == 4\n"
        "    assert double(2) == 4\n"
        "    assert other(2) == 4\n"
        "    assert double(2) == 4\n"
        "    assert double(2) == 5\n"
    )
    assert extract_examples(tests_source, "double") == [(2, 4), (2, 5)]
    assert extract_examples(tests_source, "other") == [(2, 4)]
    assert extract_examples(tests_source, "missing") == []


def test_extract_examples_handles_unparseable_tests():
    assert extract_examples("def broken(:\n    pass\n", "double") == []


# --------------------------------- optional trailing parameter
def test_repair_file_allows_optional_trailing_parameter(tmp_path):
    module = _write(tmp_path / "shouty.py", (
        "def shout(s, level=1):\n"
        "    return s\n"
    ))
    cases = [("ab", "AB"), ("x", "X"), ("hello", "HELLO"),
             ("a b", "A B"), ("", ""), ("z", "Z")]
    test_lines = ["from shouty import shout", "", "",
                  "def test_shout():"]
    test_lines += [f"    assert shout({x!r}) == {y!r}" for x, y in cases]
    tests = _write(tmp_path / "test_shouty.py", "\n".join(test_lines) + "\n")

    result = repair_file(module, tests)

    assert result.repaired is True
    assert result.function == "shout"
    assert result.failures_after == 0
    repaired = module.read_text(encoding="utf-8")
    assert "def shout(s, level=1):" in repaired
    check = _pytest_in(tmp_path, tests.name)
    assert check.returncode == 0, check.stdout + check.stderr
