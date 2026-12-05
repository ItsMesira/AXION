"""Tests for the E1 English parser (praxis.lang) and the nl2 adapter."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from praxis.interp import run_program
from praxis.lang import morph, parser
from praxis.lang import semantics as sem
from praxis.nl2 import LangTask, solve_text

from praxis.types import INT, LIST_INT, LIST_STR, STR

GOLDEN = Path(__file__).resolve().parent / "lang" / "golden_v0.json"


def _run(text: str, value):
    reading = parser.parse_best(text)
    assert reading is not None, "did not parse: " + text
    return run_program(reading.meaning.term, value)


def test_tokenize_lowercases_and_lemmatises():
    assert morph.tokenize("Sorting THE Numbers, please!") == ["sort", "the", "numbers"]
    assert morph.tokenize("Doubling each value") == ["double", "each", "value"]


def test_number_words_and_digits():
    tokens = ["two", "three", "twenty", "one", "five", "0"]
    assert morph.number_value(tokens, 0) == (2, 1)
    assert morph.number_value(tokens, 1) == (3, 2)
    assert morph.number_value(tokens, 2) == (21, 4)
    assert morph.number_value(tokens, 5) == (0, 6)
    assert morph.number_value(["x"], 0) is None


def test_compile_binds_the_input_sentinel():
    sent = sem.Sentence(body=sem.app(sem.prim("mul"), sem.inp(), sem.const(2)),
                        in_ty=INT, out_ty=INT)
    program = sem.compile_sentence(sent)
    assert run_program(program, 7) == 14


def test_predicates_combine_by_merging_bodies():
    even = sem.pred("even", INT)
    positive = sem.pred("positive", INT)
    both = sem.combine_and(even, positive)
    program = sem.lam(LIST_INT, body=sem.app(sem.prim("filter_Int"), both, sem.var(0)))
    assert run_program(program, [4, -4, 2, 3]) == [4, 2]
    negated = sem.negate_pred(even)
    program = sem.lam(LIST_INT, body=sem.app(sem.prim("filter_Int"), negated,
                                            sem.var(0)))
    assert run_program(program, [1, 2, 3, 4]) == [1, 3]
    with pytest.raises(TypeError):
        sem.combine_and(even, sem.pred("palindrome", STR))


def test_parse_simple_instruction():
    assert _run("double the numbers", [1, 2, 3]) == [2, 4, 6]
    assert _run("keep the numbers that are odd", [1, 2, 3]) == [1, 3]
    assert _run("sort the words", ["b", "a"]) == ["a", "b"]
    assert _run("put the text in uppercase", "ab") == "AB"


def test_parse_composition_and_conditionals():
    assert _run("add up the squares of the even numbers", [1, 2, 3, 4]) == 20
    assert _run("reverse the list after sorting it", [3, 1, 2]) == [3, 2, 1]
    assert _run("if a number is odd, square it; otherwise halve it",
                [1, 2, 3, 4]) == [1, 1, 9, 2]


def test_parse_questions_and_quantifiers():
    assert _run("how many of the numbers are negative", [1, -2, -3]) == 2
    assert _run("are exactly two of the numbers positive", [1, 2, -3]) is True
    assert _run("is none of the numbers zero", [1, 2]) is True


def test_types_are_concrete():
    reading = parser.parse_best("double the numbers")
    assert reading.meaning.in_ty == LIST_INT
    assert reading.meaning.out_ty == LIST_INT
    reading = parser.parse_best("sort the words")
    assert reading.meaning.in_ty == LIST_STR
    reading = parser.parse_best("uppercase the text")
    assert reading.meaning.in_ty == STR


def test_ill_typed_requests_do_not_parse():
    assert parser.parse_best("double the words") is None
    assert parser.parse_best("sort the text") is None
    assert parser.parse_best("how many of the text are even") is None


def test_parse_is_deterministic():
    one = parser.parse_best("add up the squares of the positive numbers")
    two = parser.parse_best("add up the squares of the positive numbers")
    assert one is not None and two is not None
    assert one.meaning.term == two.meaning.term
    assert one.meaning.in_ty == two.meaning.in_ty


def test_nl2_returns_a_task_like_object():
    program, task, elapsed = solve_text("double the numbers")
    assert program is not None and elapsed >= 0
    assert isinstance(task, LangTask)
    assert task.input_type == LIST_INT and task.output_type == LIST_INT
    assert "double" in task.pattern
    assert run_program(program, [1, 2, 3]) == [2, 4, 6]


def test_nl2_returns_none_for_unknown_language():
    program, task, _ = solve_text("write me a poem about the sea")
    assert program is None and task is None


def test_golden_parse_set():
    data = json.loads(GOLDEN.read_text(encoding="utf-8"))
    failures = []
    for case in data["cases"]:
        text = case["text"]
        reading = parser.parse_best(text)
        if reading is None:
            failures.append((text, "unparsed"))
            continue
        try:
            for value, expected in case["probes"]:
                got = run_program(reading.meaning.term, value)
                if got != expected:
                    failures.append((text, "expected " + repr(expected) + " got " + repr(got)))
                    break
        except Exception as exc:
            failures.append((text, type(exc).__name__ + ": " + str(exc)))
    assert not failures, failures
    assert len(data["cases"]) >= 30
