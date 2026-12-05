"""Tests for E2: ambiguity policy, clarification, refusal, understand()."""
from __future__ import annotations

import pytest

from praxis import lang
from praxis.interp import run_program
from praxis.lang import ambiguity


def test_understand_solves_unambiguous_requests():
    for text in ("double the numbers", "keep the numbers that are odd",
                 "add up the squares of the even numbers",
                 "sort the numbers in descending order",
                 "what do the numbers add up to",
                 "how many of the numbers are odd"):
        assert lang.understand(text).outcome == "solved", text


@pytest.mark.parametrize("text", [
    "sort the numbers",
    "sort the words",
    "reverse the words",
    "reverse the names",
    "make the numbers negative",
    "make the numbers even",
    "make the numbers odd",
    "take the last one",
    "take the first one",
    "take the middle one",
    "keep every other number",
    "keep every other word",
])
def test_understand_clarifies_ambiguous_requests(text):
    understanding = lang.understand(text)
    assert understanding.outcome == "clarified", text
    assert understanding.clarify is not None
    assert len(understanding.clarify.options) >= 2
    assert understanding.clarify.question.endswith("?")


def test_disambiguated_sort_is_not_clarified():
    assert lang.understand("sort the numbers in ascending order").outcome == "solved"
    assert lang.understand("sort the numbers then reverse the list").outcome == "solved"


@pytest.mark.parametrize("text,fragment", [
    ("translate this paragraph into French", "translation"),
    ("write a poem about the sea", "prose"),
    ("what is the tallest mountain in the world?", "world knowledge"),
    ("should I take the job?", "advice"),
    ("explain how a combustion engine works", "world knowledge"),
])
def test_understand_refuses_out_of_fragment(text, fragment):
    understanding = lang.understand(text)
    assert understanding.outcome == "refused", text
    assert fragment in understanding.reason


def test_refusal_does_not_shadow_fragment_questions():
    assert lang.understand("how many of the numbers are negative").outcome == "solved"
    assert lang.understand("what do the numbers add up to").outcome == "solved"


@pytest.mark.parametrize("text,reply,value,expected", [
    ("sort the numbers", "in descending order", [3, 1, 2], [3, 2, 1]),
    ("sort the numbers", "ascending", [3, 1, 2], [1, 2, 3]),
    ("reverse the words", "the order of the words", ["ab", "cd"], ["cd", "ab"]),
    ("reverse the words", "the letters in each word", ["ab", "cd"], ["ba", "dc"]),
    ("make the numbers negative", "negate every number", [3, -2], [-3, 2]),
    ("make the numbers negative", "make every magnitude negative", [3, -2], [-3, -2]),
    ("make the numbers even", "round odd numbers down", [3, 2], [2, 2]),
    ("make the numbers even", "round odd numbers up", [3, 2], [4, 2]),
    ("make the numbers odd", "round even numbers down", [2, 3], [1, 3]),
    ("make the numbers odd", "round even numbers up", [2, 3], [3, 3]),
])
def test_clarification_follow_up_resolves(text, reply, value, expected):
    understanding = lang.understand(text)
    assert understanding.outcome == "clarified"
    meaning, label = ambiguity.resolve(understanding.clarify, reply, text)
    assert meaning is not None and label
    assert run_program(meaning.term, value) == expected


def test_unmatched_follow_up_does_not_guess():
    understanding = lang.understand("sort the numbers")
    meaning, label = ambiguity.resolve(understanding.clarify, "purple", "sort the numbers")
    assert meaning is None and label == ""


def test_ambiguity_choices_have_distinct_behaviour():
    understanding = lang.understand("make the numbers negative")
    options = understanding.clarify.options
    a = run_program(options[0].meaning.term, [3, -2])
    b = run_program(options[1].meaning.term, [3, -2])
    assert a != b
