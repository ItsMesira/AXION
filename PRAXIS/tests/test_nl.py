"""Tests for praxis.nl: hand-written English -> executable PRAXIS tasks.

The front end is a deterministic rule-based semantic parser (no model, no
external service).  These tests exercise the full contract:

* every advertised phrase parses and the PRAXIS synthesizer really solves it;
* the generated examples agree with the reference implementation and are
  deterministic across calls;
* unknown text is rejected instead of promising an unsolvable task;
* an NLTask wraps into a praxis.tasks.Task that PraxisLearner.solve can solve.
"""
from __future__ import annotations

import pytest

from praxis import nl, tasks
from praxis.interp import run_program
from praxis.loop import LoopConfig, PraxisLearner
from praxis.search import verify_program
from praxis.term import Lam
from praxis.types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR

PHRASES = nl.supported_phrases()

_VALID_TYPE_PAIRS = {
    (LIST_INT, LIST_INT), (LIST_INT, INT), (LIST_INT, BOOL),
    (LIST_STR, LIST_STR), (LIST_STR, INT),
    (LIST_BOOL, INT), (LIST_BOOL, BOOL),
    (STR, STR), (STR, INT), (STR, BOOL),
    (INT, INT), (INT, BOOL),
}


@pytest.fixture(scope="module")
def parsed() -> dict[str, nl.NLTask]:
    """Parse every advertised phrase once (synthesis included, ~1 s total)."""
    out: dict[str, nl.NLTask] = {}
    for phrase in PHRASES:
        task = nl.parse(phrase)
        assert task is not None, f"supported phrase failed to parse: {phrase!r}"
        out[phrase] = task
    return out


def _reference(task: nl.NLTask):
    namespace: dict = {}
    exec(compile(task.reference_src, f"<nl:{task.name}>", "exec"), namespace)
    functions = [value for key, value in namespace.items()
                 if callable(value) and not key.startswith("__")]
    assert len(functions) == 1, task.reference_src
    return functions[0]


# ---------------------------------------------------------------- vocabulary
def test_supported_phrases_shape():
    assert isinstance(PHRASES, list)
    assert len(PHRASES) >= 64, "the advertised vocabulary must stay broad"
    assert all(isinstance(phrase, str) and phrase.strip() for phrase in PHRASES)
    assert len(set(PHRASES)) == len(PHRASES), "supported phrases must be unique"


# ------------------------------------------------------- parse and actually solve
def test_supported_phrases_parse(parsed):
    assert set(parsed) == set(PHRASES)
    for phrase, task in parsed.items():
        assert isinstance(task, nl.NLTask)
        assert task.text == phrase
        assert task.name and task.pattern and task.description
        assert task.reference_src.startswith("def ")
        assert (task.input_type, task.output_type) in _VALID_TYPE_PAIRS
        assert len(task.examples) == 8
        assert len(task.holdout) == 4
        for value, _ in task.examples + task.holdout:
            assert isinstance(value, (int, str, list))


def test_supported_phrases_solve(parsed):
    for phrase, task in parsed.items():
        program, parsed_task, elapsed = nl.solve_text(phrase)
        assert isinstance(program, Lam), f"no program for {phrase!r}"
        assert parsed_task is not None
        assert parsed_task.pattern == task.pattern
        assert elapsed >= 0.0
        # The program must pass the hidden unit tests, not just the visible ones.
        assert verify_program(program, task.holdout), f"holdout failed: {phrase!r}"


def test_examples_satisfy_reference(parsed):
    for phrase, task in parsed.items():
        reference = _reference(task)
        for value, expected in task.examples + task.holdout:
            assert reference(value) == expected, (phrase, value)


def test_examples_are_non_degenerate(parsed):
    for phrase, task in parsed.items():
        inputs = [repr(value) for value, _ in task.examples + task.holdout]
        assert len(set(inputs)) == 12, phrase
        outputs = {repr(output) for _, output in task.examples}
        if task.output_type is BOOL:
            assert outputs == {"True", "False"}, phrase
        else:
            assert len(outputs) >= 3, phrase


def test_parse_is_deterministic():
    for phrase in PHRASES:
        first = nl.parse(phrase)
        second = nl.parse(phrase)
        assert first is not None and second is not None, phrase
        assert first.pattern == second.pattern
        assert first.name == second.name
        assert first.examples == second.examples
        assert first.holdout == second.holdout
        assert first.reference_src == second.reference_src


# ------------------------------------------------------------------ rejection
def test_unknown_text_returns_none():
    unknown = (
        "",
        "   ",
        "make me a sandwich",
        "translate this sentence to french",
        "write a web server",
        "order two pizzas",
        "solve the worlds problems",
    )
    for text in unknown:
        assert nl.parse(text) is None, text
        program, task, elapsed = nl.solve_text(text)
        assert program is None
        assert task is None
        assert elapsed >= 0.0



# -------------------------------------------------------------- phrase variants
_VARIANTS = {
    "double every number": "map_double",
    "add one to every element": "map_increment",
    "increment every number": "map_increment",
    "negate every number": "map_negate",
    "keep only the even numbers": "filter_even",
    "only positive numbers": "filter_positive",
    "reverse sorted": "sort_and_reverse",
    "take the first 3": "take_3",
    "remove the first 2": "drop_2",
    "sum of the squares": "sum_of_map_square",
    "are all the numbers even": "all_even",
    "is there a negative number": "any_negative",
    "how many are positive": "count_positive",
    "uppercase each word": "map_uppercase",
    "reverse every word": "map_reverse",
    "length of the reversed string": "length_of_reverse",
    "is it a palindrome": "palindrome_str",
    "shortest word length": "minimum_of_map_length",
    "length of the longest word": "maximum_of_map_length",
    "max of the numbers": "maximum_ilist",
    "clamp to zero": "clamp0",
    "twice the number plus one": "double_and_inc",
    "is the number even": "is_even",
}


def test_phrase_variants_parse():
    for text, expected_pattern in _VARIANTS.items():
        task = nl.parse(text)
        assert task is not None, f"variant failed to parse: {text!r}"
        assert task.pattern == expected_pattern, (text, task.pattern)


def test_pattern_coverage(parsed):
    patterns = {task.pattern for task in parsed.values()}
    input_types = {task.input_type for task in parsed.values()}
    output_types = {task.output_type for task in parsed.values()}
    assert len(patterns) >= 16, sorted(patterns)
    assert {LIST_INT, LIST_STR, LIST_BOOL, STR, INT} <= input_types
    assert {LIST_INT, LIST_STR, INT, BOOL, STR} <= output_types


# ---------------------------------------------------------------- Task wrapper
def test_to_task_roundtrip(parsed):
    phrase = "sum of squares"
    task = nl.to_task(parsed[phrase])
    assert isinstance(task, tasks.Task)
    assert task.tid == "nl-sum_of_map_square"
    assert task.family == "nl"
    assert task.depth == 0
    assert task.input_type is LIST_INT
    assert task.output_type is INT
    assert tuple(task.examples) == parsed[phrase].examples
    assert tuple(task.holdout) == parsed[phrase].holdout
    assert task.chain == ("sum_of_map_square",)

    problem = task.problem()
    assert problem.name == task.tid
    assert problem.input_type is LIST_INT
    assert problem.output_type is INT
    assert problem.examples == task.examples
    assert problem.holdout == task.holdout


def test_to_task_rejects_non_nltask():
    with pytest.raises(TypeError):
        nl.to_task("not a task")  # type: ignore[arg-type]


def test_to_task_works_with_learner_solve(parsed):
    task = nl.to_task(parsed["sum of squares"])
    learner = PraxisLearner(LoopConfig(
        families=("ilist",),
        initial_depth=1,
        max_depth=1,
        eval_n=1,
        eval_max_depth=1,
        eval_time_budget=1.0,
        time_budget=3.0,
        use_library=False,
        use_memory=False,
        use_prior=False,
        use_curriculum=False,
    ))
    program, method, elapsed, candidates, cost = learner.solve(task, budget=3.0)
    assert program is not None
    assert method in ("search", "chain", "memory")
    assert elapsed >= 0.0
    assert cost >= 1
    assert verify_program(program, task.holdout)


def test_singular_number_phrases_are_int_domain():
    # The normaliser folds "numbers" into "number"; without an explicit
    # singular reading these phrases were typed as lists and raised on ints.
    cases = {
        "double the number": (5, 10),
        "increment the number": (5, 6),
        "negate the number": (5, -5),
        "square the number": (5, 25),
        "absolute value of the number": (-5, 5),
        "triple the number": (5, 15),
        "decrement the number": (5, 4),
    }
    for phrase, (value, expected) in cases.items():
        program, task, _ = nl.solve_text(phrase)
        assert task is not None, phrase
        assert task.input_type is INT, phrase
        assert run_program(program, value) == expected, phrase


def test_plural_number_phrases_stay_list_domain():
    expected = {
        "double the numbers": [2, 4],
        "increment the numbers": [2, 3],
        "square the numbers": [1, 4],
    }
    for phrase, want in expected.items():
        program, task, _ = nl.solve_text(phrase)
        assert task is not None, phrase
        assert task.input_type is LIST_INT, phrase
        assert run_program(program, [1, 2]) == want, phrase


def test_solve_text_accepts_a_candidate_cap():
    program, task, _ = nl.solve_text("double every element",
                                     max_candidates=500_000)
    assert program is not None
    assert task is not None
    assert run_program(program, [1, 2]) == [2, 4]


def test_take_last_keeps_input_order():
    # The old reference reversed and took the first N, returning the last N
    # backwards; the four advertised take-last phrases share this plan.
    cases = {
        "last 3 numbers": ([1, 2, 3], [1, 2, 3]),
        "last 2 elements": ([1, 2, 3], [2, 3]),
        "take the last 1": ([1, 2, 3], [3]),
        "keep the last 2": ([1, 2, 3], [2, 3]),
    }
    for phrase, (value, expected) in cases.items():
        program, task, _ = nl.solve_text(phrase)
        assert task is not None, phrase
        assert run_program(program, value) == expected, phrase
