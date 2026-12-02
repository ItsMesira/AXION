"""Tests for PRAXIS episodic memory (praxis.memory).

Checks exact-signature recall (score 1.0, right program), HD similarity (a
similar task ranks same-type episodes first), determinism, and save/load.
"""
from __future__ import annotations

import pytest

from praxis.memory import EpisodicMemory, Hit
from praxis.search import Problem
from praxis.term import App, Const, Lam, PrimRef, Var
from praxis.types import BOOL, INT, LIST_INT, STR

_SORT = Lam((LIST_INT,), App(PrimRef("sort_LInt"), (Var(0),)))
_MAP_SQ = Lam((LIST_INT,), App(
    PrimRef("map_Int_Int"),
    (Lam((INT,), App(PrimRef("mul"), (Var(0), Var(0)))), Var(0))))
_SUM = Lam((LIST_INT,), App(PrimRef("sum_int"), (Var(0),)))
_INC = Lam((INT,), App(PrimRef("add"), (Var(0), Const(1))))
_UPPER = Lam((STR,), App(PrimRef("upper"), (Var(0),)))
_EMPTY = Lam((LIST_INT,), App(PrimRef("empty_LInt"), (Var(0),)))

_PROBLEMS = [
    Problem("task-ilist-a", LIST_INT, LIST_INT,
            (([1, 2, 3], [1, 4, 9]), ([2, 0, -1], [0, 1, 4])),
            family="ilist", depth=2),
    Problem("task-ilist-b", LIST_INT, LIST_INT,
            (([5, 1], [1, 25]), ([3, 3, 2], [2, 3, 9])),
            family="ilist", depth=2),
    Problem("task-iagg", LIST_INT, INT, (([1, 2, 3], 6), ([4, 5], 9)),
            family="iagg", depth=2),
    Problem("task-iint", INT, INT, ((2, 3), (5, 6)), family="iint", depth=2),
    Problem("task-str", STR, STR, (("ab", "AB"), ("x", "X")),
            family="str", depth=2),
    Problem("task-ilist-bool", LIST_INT, BOOL, (([], True), ([1], False)),
            family="ipred", depth=2),
]
_PROGRAMS = [_SORT, _MAP_SQ, _SUM, _INC, _UPPER, _EMPTY]


def _memory() -> EpisodicMemory:
    mem = EpisodicMemory()
    for problem, program in zip(_PROBLEMS, _PROGRAMS):
        mem.add(problem, program)
    return mem


def _replace(problem: Problem, **changes) -> Problem:
    fields = dict(
        name=problem.name,
        input_type=problem.input_type,
        output_type=problem.output_type,
        examples=problem.examples,
        holdout=problem.holdout,
        family=problem.family,
        depth=problem.depth,
        meta=dict(problem.meta),
    )
    fields.update(changes)
    return Problem(**fields)


_SIMILAR = Problem(
    "task-ilist-c", LIST_INT, LIST_INT,
    (([1, 2, 4], [1, 4, 16]), ([3, 1], [1, 9])), family="ilist", depth=2)


# --------------------------------------------------------------- basic setup
def test_add_and_len():
    mem = _memory()
    assert len(mem) == 6
    assert len(mem.stats()["families"]) == 5
    assert mem.stats()["entries"] == 6
    assert mem.stats()["exact_signatures"] == 6
    # add() returns a non-empty id string
    mem2 = EpisodicMemory()
    memory_id = mem2.add(_PROBLEMS[0], _SORT)
    assert isinstance(memory_id, str) and memory_id


# ---------------------------------------------------------------- exact recall
def test_exact_recall_scores_one():
    mem = _memory()
    hits = mem.query(_replace(_PROBLEMS[0]), k=3)
    assert len(hits) == 3
    assert isinstance(hits[0], Hit)
    assert hits[0].score == 1.0
    assert hits[0].program == _PROGRAMS[0]
    assert hits[0].problem_name == _PROBLEMS[0].name
    assert hits[0].family == "ilist"
    assert hits[0].depth == 2
    # other hits are approximate (strictly below the exact match)
    assert all(hit.score < 1.0 for hit in hits[1:])

    # k larger than the store is capped by the number of entries
    assert len(mem.query(_replace(_PROBLEMS[0]), k=100)) == 6
    assert mem.query(_replace(_PROBLEMS[0]), k=0) == []


# -------------------------------------------------------------- similarity
def test_similar_task_ranks_same_type_first():
    mem = _memory()
    hits = mem.query(_SIMILAR, k=3)
    assert hits[0].problem_name in {_PROBLEMS[0].name, _PROBLEMS[1].name}
    assert hits[0].family == "ilist"
    assert hits[0].score > hits[-1].score

    # A string task recalls the string episode first.
    str_query = Problem("task-str-new", STR, STR, (("zzz", "ZZZ"),),
                        family="str", depth=2)
    str_hits = mem.query(str_query, k=2)
    assert str_hits[0].problem_name == "task-str"


def test_query_is_deterministic():
    mem = _memory()
    other = _memory()
    first = mem.query(_SIMILAR, k=6)
    second = other.query(_SIMILAR, k=6)
    assert [h.problem_name for h in first] == [h.problem_name for h in second]
    assert [h.score for h in first] == [h.score for h in second]


# --------------------------------------------------------------- persistence
def test_save_load_preserves_queries(tmp_path):
    mem = _memory()
    path = tmp_path / "memory.npz"
    mem.save(path)

    loaded = EpisodicMemory()
    loaded.load(path)
    assert len(loaded) == 6
    assert loaded.stats()["entries"] == 6

    exact = _replace(_PROBLEMS[0])
    before = mem.query(exact, k=4)
    after = loaded.query(exact, k=4)
    assert [h.problem_name for h in before] == [h.problem_name for h in after]
    assert after[0].score == 1.0
    assert after[0].program == _PROGRAMS[0]

    before_sim = [h.problem_name for h in mem.query(_SIMILAR, k=6)]
    after_sim = [h.problem_name for h in loaded.query(_SIMILAR, k=6)]
    assert before_sim == after_sim


# ------------------------------------------------------------------- options
def test_dim_seed_and_extra_meta():
    mem = EpisodicMemory(dim=256, seed=7)
    mem.add(_PROBLEMS[0], _SORT, extra={"tag": "first"})
    assert mem.stats()["dim"] == 256
    assert mem.stats()["seed"] == 7
    hits = mem.query(_replace(_PROBLEMS[0]), k=1)
    assert hits[0].score == 1.0
    assert hits[0].meta["tag"] == "first"
    assert hits[0].meta["input_type"] == "List[Int]"
    with pytest.raises(ValueError):
        EpisodicMemory(dim=0)
