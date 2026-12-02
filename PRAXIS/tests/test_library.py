"""Tests for PRAXIS abstraction mining (praxis.library).

Three synthetic solved tasks share the stage map(square, xs).  Mining must
discover that stage, register it as an abstraction primitive, and refactoring
must shrink the solved programs while preserving their behavior.
"""
from __future__ import annotations

import pytest

from praxis.dsl import PROBES
from praxis.interp import safe_eval
from praxis.library import Abstraction, Library, Trace, render_term
from praxis.prims import PRIMS
from praxis.search import Problem, verify_program
from praxis.term import App, Lam, PrimRef, Var, alpha_equal, node_count, subterms
from praxis.types import INT, LIST_INT

# --- the shared stage: map(square, xs) --------------------------------------
SQUARE = App(PrimRef("mul"), (Var(0), Var(0)))
SQUARE_FN = Lam((INT,), SQUARE)
MAP_SQUARE = App(PrimRef("map_Int_Int"), (SQUARE_FN, Var(0)))

SORTED_MAP = Lam((LIST_INT,), App(PrimRef("sort_LInt"), (MAP_SQUARE,)))
PLAIN_MAP = Lam((LIST_INT,), MAP_SQUARE)
REVERSED_MAP = Lam((LIST_INT,), App(PrimRef("rev_LInt"), (MAP_SQUARE,)))

_INPUTS = ([3, 1, 2], [2, 2, 4], [-1, 0, 5], [4])


def _problem(name: str, mode: str) -> Problem:
    pairs = []
    for xs in _INPUTS:
        ys = [x * x for x in xs]
        if mode == "sort":
            ys = sorted(ys)
        elif mode == "rev":
            ys = list(reversed(ys))
        pairs.append((xs, ys))
    return Problem(
        name=name,
        input_type=LIST_INT,
        output_type=LIST_INT,
        examples=tuple(pairs[:3]),
        holdout=tuple(pairs[3:]),
        family="ilist",
        depth=2,
        meta={"chain": ["map-square", mode]},
    )


def _traces() -> list[Trace]:
    return [
        Trace(_problem("sort-map-square", "sort"), SORTED_MAP, "ilist", 2),
        Trace(_problem("map-square", "plain"), PLAIN_MAP, "ilist", 2),
        Trace(_problem("rev-map-square", "rev"), REVERSED_MAP, "ilist", 2),
    ]


@pytest.fixture(autouse=True)
def _clean_prims():
    def clear():
        for name in [n for n, spec in list(PRIMS.items())
                     if spec.kind == "abstraction"]:
            del PRIMS[name]

    clear()  # tolerate abstractions leaked by earlier test files
    yield
    clear()


# ------------------------------------------------------------------- mining
def test_mine_finds_shared_stage():
    lib = Library()
    new = lib.mine(_traces())

    assert len(new) == 1
    spec = new[0]
    assert spec.kind == "abstraction"
    assert spec.arity == 1
    assert spec.name in PRIMS
    assert spec.name.startswith("abs_")
    assert "map" in spec.src and "{0}" in spec.src

    assert len(lib.entries) == 1
    entry = lib.entries[0]
    assert isinstance(entry, Abstraction)
    assert entry.name == spec.name
    assert entry.params == (LIST_INT,)
    assert entry.uses == 3
    assert entry.nodes == node_count(entry.body)
    # The shared stage contains the square stage, i.e. a mul application.
    assert any(isinstance(t, PrimRef) and t.name == "mul"
               for t in subterms(entry.body))
    assert [s.name for s in lib.specs()] == [spec.name]
    assert lib.stats()["entries"] == 1
    assert lib.stats()["uses"] == 3


def test_mine_requires_min_tasks():
    # A stage seen in only one task has utility <= 0 and must not be mined.
    lib = Library()
    one = [_traces()[0]]
    assert lib.mine(one) == []
    assert lib.entries == []
    # min_tasks=3 also rejects the two-task corpus even though both are solved.
    lib = Library(min_tasks=3)
    assert lib.mine(_traces()[:2]) == []
    assert lib.entries == []


# --------------------------------------------------------------- refactoring
def test_refactor_compresses_and_preserves_behavior():
    lib = Library()
    lib.mine(_traces())
    assert lib.entries
    name = lib.entries[0].name

    for problem, program in zip(
            (_problem("sort-map-square", "sort"), _problem("map-square", "plain"),
             _problem("rev-map-square", "rev")),
            (SORTED_MAP, PLAIN_MAP, REVERSED_MAP)):
        before = node_count(program)
        refactored = lib.refactor(program)
        after = lib.nodes(refactored)
        assert after < before
        # behavior is identical on all examples/holdout...
        assert verify_program(refactored, problem.examples)
        assert verify_program(refactored, problem.holdout)
        # ...and on the canonical probe inputs.
        for xs in PROBES[LIST_INT]:
            assert safe_eval(program.body, (xs,)) == safe_eval(refactored.body, (xs,))
        calls = [t for t in subterms(refactored)
                 if isinstance(t, App) and isinstance(t.fn, PrimRef)
                 and t.fn.name == name]
        assert len(calls) == 1  # maximal replacement: one call, no nesting


def test_refactor_ignores_unrelated_programs():
    lib = Library()
    lib.mine(_traces())
    identity = Lam((LIST_INT,), Var(0))
    assert alpha_equal(lib.refactor(identity), identity)
    unrelated = Lam((LIST_INT,), App(PrimRef("sum_int"), (Var(0),)))
    assert alpha_equal(lib.refactor(unrelated), unrelated)


def test_mine_is_idempotent():
    lib = Library()
    first = lib.mine(_traces())
    assert len(first) == 1
    registered = sum(1 for spec in PRIMS.values() if spec.kind == "abstraction")
    second = lib.mine(_traces())
    assert second == []
    assert len(lib.entries) == 1
    assert sum(1 for spec in PRIMS.values() if spec.kind == "abstraction") == registered
    # refactoring a refactored program is a fixed point.
    refactored = lib.refactor(PLAIN_MAP)
    assert alpha_equal(lib.refactor(refactored), refactored)


# ------------------------------------------------------------- persistence
def test_save_load_roundtrip(tmp_path):
    lib = Library()
    lib.mine(_traces())
    path = tmp_path / "library.json"
    lib.save(path)

    loaded = Library()
    loaded.load(path)
    assert [a.name for a in loaded.entries] == [a.name for a in lib.entries]
    assert loaded.entries[0].params == lib.entries[0].params
    assert loaded.entries[0].uses == 3
    assert alpha_equal(loaded.entries[0].body, lib.entries[0].body)
    assert len(loaded.specs()) == 1
    assert loaded.specs()[0].kind == "abstraction"

    problem = _problem("map-square", "plain")
    refactored = loaded.refactor(PLAIN_MAP)
    assert node_count(refactored) < node_count(PLAIN_MAP)
    assert verify_program(refactored, problem.examples)
    assert loaded.stats()["entries"] == 1


# ------------------------------------------------------------------ rendering
def test_render_term_uses_prim_src_templates():
    text = render_term(SORTED_MAP)
    assert text.startswith("lambda xs:")
    assert "sorted(" in text and "xs" in text and "*" in text
    open_text = render_term(MAP_SQUARE, names=("v",))
    assert "map(" in open_text and "v" in open_text and "*" in open_text


def test_reset_removes_abstractions():
    lib = Library()
    assert lib.mine(_traces())
    assert lib.specs()
    lib.reset()
    assert lib.entries == []
    assert lib.specs() == []
    assert not any(spec.kind == "abstraction" for spec in PRIMS.values())
    assert alpha_equal(lib.refactor(SORTED_MAP), SORTED_MAP)
