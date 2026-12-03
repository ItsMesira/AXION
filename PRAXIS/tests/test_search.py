"""Tests for praxis.search: identity handling and basic invariants."""
from __future__ import annotations

from praxis.search import Problem, synthesize, verify_program
from praxis.types import INT, LIST_INT, STR


def _problem(input_type, output_type, examples, holdout=()):
    return Problem(
        name="test",
        input_type=input_type,
        output_type=output_type,
        examples=tuple(examples),
        holdout=tuple(holdout),
    )


def test_identity_string_is_solved_at_zero_cost():
    problem = _problem(STR, STR,
                       [("a", "a"), ("abc", "abc"), ("zzz", "zzz")],
                       [("bbb", "bbb")])
    result = synthesize(problem, max_cost=7, time_budget=1.0)
    assert result is not None
    assert result.method == "identity"
    assert result.cost == 0
    assert verify_program(result.program, problem.holdout)


def test_identity_int_list_is_solved():
    problem = _problem(LIST_INT, LIST_INT,
                       [([1, 2], [1, 2]), ([3], [3])],
                       [([4, 5], [4, 5])])
    result = synthesize(problem, max_cost=7, time_budget=1.0)
    assert result is not None
    assert result.cost == 0


def test_identity_is_not_returned_when_holdout_differs():
    # Visible examples look like identity, but the holdout proves otherwise.
    problem = _problem(STR, STR, [("a", "a"), ("b", "b")], [("A", "a")])
    result = synthesize(problem, max_cost=7, time_budget=1.0)
    if result is not None:
        assert verify_program(result.program, problem.holdout)


def test_non_identity_task_still_solves_normally():
    problem = _problem(INT, INT,
                       [(1, 2), (2, 4), (0, 0), (-1, -2)],
                       [(3, 6)])
    result = synthesize(problem, max_cost=5, time_budget=2.0)
    assert result is not None
    assert result.cost > 0
    assert verify_program(result.program, problem.examples)
    assert verify_program(result.program, problem.holdout)


def test_identity_respects_verify_holdout_false():
    problem = _problem(STR, STR, [("a", "a")], [("A", "a")])
    result = synthesize(problem, max_cost=7, time_budget=0.5,
                        verify_holdout=False)
    assert result is not None
    assert result.method == "identity"
