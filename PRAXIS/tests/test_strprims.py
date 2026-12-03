"""Tests for praxis.strprims: opt-in string vocabulary for repair."""
from __future__ import annotations

import string

from praxis.prims import BUILTIN_NAMES, PRIMS
from praxis.search import Problem, synthesize, verify_program
from praxis.strprims import (
    STR_PRIM_BY_NAME,
    STRING_PRIMS,
    register_string_prims,
    string_prims_enabled,
)
from praxis.types import INT, STR


def _fn(name):
    return STR_PRIM_BY_NAME[name].fn


def test_split_and_join_roundtrip():
    split, join = _fn("split_ws"), _fn("join_sp")
    assert split(None, " a  b\tc\n") == ["a", "b", "c"]
    assert split(None, "") == []
    assert split(None, "   ") == []
    assert join(None, []) == ""
    assert join(None, ["a", "b"]) == "a b"


def test_capwords_matches_stdlib():
    cap = _fn("capwords")
    samples = ["", "hello world", "HELLO  world", "  a b  ", "don't stop"]
    for s in samples:
        assert cap(None, s) == string.capwords(s)


def test_strip_prefix_suffix_replace():
    assert _fn("strip")(None, "  x  ") == "x"
    assert _fn("starts_with")(None, "abc", "ab") is True
    assert _fn("starts_with")(None, "abc", "bc") is False
    assert _fn("ends_with")(None, "abc", "bc") is True
    assert _fn("ends_with")(None, "abc", "ab") is False
    assert _fn("replace")(None, "banana", "a", "!") == "b!n!n!"


def test_solves_word_count_with_string_prims():
    problem = Problem(
        name="word_count",
        input_type=STR,
        output_type=INT,
        examples=(("a b", 2), ("", 0), ("one two three", 3), (" x ", 1)),
        holdout=(("a b c d", 4),),
    )
    with string_prims_enabled():
        result = synthesize(problem, max_cost=4, time_budget=5.0)
        assert result is not None
        assert verify_program(result.program, problem.holdout)


def test_solves_capwords_with_string_prims():
    problem = Problem(
        name="capwords",
        input_type=STR,
        output_type=STR,
        examples=(("hello world", "Hello World"),
                  ("a  b", "A B"),
                  ("x", "X")),
        holdout=(("foo bar", "Foo Bar"),),
    )
    with string_prims_enabled():
        result = synthesize(problem, max_cost=2, time_budget=5.0)
        assert result is not None
        assert verify_program(result.program, problem.holdout)


def test_solves_replace_constant_with_string_prims():
    problem = Problem(
        name="replace_a_bang",
        input_type=STR,
        output_type=STR,
        examples=(("banana", "b!n!n!"), ("aaa", "!!!"), ("", "")),
        holdout=(("cab", "c!b"),),
    )
    with string_prims_enabled():
        result = synthesize(problem, max_cost=2, time_budget=5.0)
        assert result is not None
        assert verify_program(result.program, problem.holdout)


def test_context_manager_restores_registry():
    before = set(PRIMS)
    with string_prims_enabled():
        assert all(spec.name in PRIMS for spec in STRING_PRIMS)
    assert set(PRIMS) == before


def test_register_is_idempotent_and_reversible():
    before = set(PRIMS)
    try:
        register_string_prims()
        assert all(spec.name in PRIMS for spec in STRING_PRIMS)
        assert register_string_prims() == ()  # idempotent
    finally:
        for spec in STRING_PRIMS:
            if spec.name not in before:
                PRIMS.pop(spec.name, None)
                if spec.name in BUILTIN_NAMES:
                    BUILTIN_NAMES.remove(spec.name)
    assert set(PRIMS) == before
