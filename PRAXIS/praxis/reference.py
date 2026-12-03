"""Reconstruct the reference program of a generated task from its chain.

Tasks in praxis.tasks are built by composing Concept stages; Task.chain holds
the stage names (e.g. ("map_sq", "filter_even", "sum")).  This module rebuilds
that pipeline as a PRAXIS term, so the task's *reference cost* can be computed
without running search.

That matters for evaluation design: a held-out task whose reference cost is
above the evaluation cost limit cannot be solved by the learning-free baseline
at any budget, so it creates no room for a learned macro to show an effect
unless an abstraction compresses it.  Calibrating eval pools by reference cost
is cheap and deterministic.

Only generated tasks are supported; unknown chain stages return None.
"""
from __future__ import annotations

from typing import Optional

from .term import App, Const, Lam, PrimRef, Term, Var, term_cost
from .types import INT, STR

__all__ = ["reference_program", "reference_cost"]

_V = Var(0)


def _app(name: str, *args: Term) -> App:
    return App(PrimRef(name), tuple(args))


def _lam(ty, body: Term) -> Lam:
    return Lam((ty,), body)


# ----------------------------------------------------------------- elements
def _i2i(name: str, v: Term) -> Optional[Term]:
    if name == "sq":
        return _app("mul", v, v)
    if name == "inc":
        return _app("add", v, Const(1))
    if name == "dec":
        return _app("sub", v, Const(1))
    if name == "dbl":
        return _app("mul", Const(2), v)
    if name == "tri":
        return _app("mul", Const(3), v)
    if name == "neg":
        return _app("neg", v)
    if name == "plus3":
        return _app("add", v, Const(3))
    if name == "collatz":
        even = _app("eq_int", _app("mod", v, Const(2)), Const(0))
        return _app("if_Int", even,
                    _app("floordiv", v, Const(2)),
                    _app("add", _app("mul", Const(3), v), Const(1)))
    return None


def _i2b(name: str, v: Term) -> Optional[Term]:
    if name == "even":
        return _app("eq_int", _app("mod", v, Const(2)), Const(0))
    if name == "odd":
        return _app("eq_int", _app("mod", v, Const(2)), Const(1))
    if name == "pos":
        return _app("gt", v, Const(0))
    if name == "negp":
        return _app("lt", v, Const(0))
    if name == "gt3":
        return _app("gt", v, Const(3))
    if name == "zero":
        return _app("eq_int", v, Const(0))
    return None


def _s2s(name: str, v: Term) -> Optional[Term]:
    if name in ("upper", "lower", "srev"):
        return _app(name, v)
    return None


# ----------------------------------------------------------------- stages
def _ilist_stage(name: str, cur: Term) -> Optional[Term]:
    if name.startswith("map_"):
        elem = _i2i(name[4:], _V)
        if elem is None:
            return None
        return _app("map_Int_Int", _lam(INT, elem), cur)
    if name.startswith("filter_"):
        pred = _i2b(name[7:], _V)
        if pred is None:
            return None
        return _app("filter_Int", _lam(INT, pred), cur)
    if name == "sort":
        return _app("sort_LInt", cur)
    if name == "rev":
        return _app("rev_LInt", cur)
    if name.startswith("take"):
        return _app("take_LInt", Const(int(name[4:])), cur)
    if name.startswith("drop"):
        return _app("drop_LInt", Const(int(name[4:])), cur)
    return None


def _iagg_stage(name: str, cur: Term) -> Optional[Term]:
    mapping = {"sum": "sum_int", "len": "len_LInt",
               "max": "max_int", "min": "min_int"}
    prim = mapping.get(name)
    return _app(prim, cur) if prim else None


def _ipred_stage(name: str, cur: Term) -> Optional[Term]:
    for prefix, prim in (("all_", "all_Int"), ("any_", "any_Int"),
                         ("none_", "none_Int")):
        if name.startswith(prefix):
            pred = _i2b(name[len(prefix):], _V)
            if pred is None:
                return None
            return _app(prim, _lam(INT, pred), cur)
    return None


def _str_stage(name: str, cur: Term) -> Optional[Term]:
    if name == "slen":
        return _app("slen", cur)
    return _s2s(name, cur)


def _slist_stage(name: str, cur: Term) -> Optional[Term]:
    if name.startswith("map_"):
        elem = _s2s(name[4:], _V)
        if elem is None:
            return None
        return _app("map_Str_Str", _lam(STR, elem), cur)
    if name.startswith("filter_len_gt"):
        k = int(name[len("filter_len_gt"):])
        pred = _app("gt", _app("slen", _V), Const(k))
        return _app("filter_Str", _lam(STR, pred), cur)
    if name == "sort_str":
        return _app("sort_LStr", cur)
    if name == "rev_str":
        return _app("rev_LStr", cur)
    if name == "len":
        return _app("len_LStr", cur)
    if name in ("sum_len", "max_len"):
        lengths = _app("map_Str_Int", _lam(STR, _app("slen", _V)), cur)
        agg = "sum_int" if name == "sum_len" else "max_int"
        return _app(agg, lengths)
    return None


def _iint_stage(name: str, cur: Term) -> Optional[Term]:
    expr = _i2i(name, cur)
    if expr is not None:
        return expr
    return _i2b(name, cur)


# ----------------------------------------------------------------- public
def reference_program(task) -> Optional[Lam]:
    """Rebuild the reference program for a generated task, or None."""
    family = getattr(task, "family", "")
    chain = list(getattr(task, "chain", ()))
    if not chain or not hasattr(task, "input_type"):
        return None
    cur: Term = _V
    if family in ("ilist", "iagg", "ipred"):
        for index, stage in enumerate(chain):
            last = index == len(chain) - 1
            if family == "iagg" and last:
                cur = _iagg_stage(stage, cur)
            elif family == "ipred" and last:
                cur = _ipred_stage(stage, cur)
            else:
                cur = _ilist_stage(stage, cur)
            if cur is None:
                return None
    elif family == "str":
        for stage in chain:
            cur = _str_stage(stage, cur)
            if cur is None:
                return None
    elif family == "slist":
        for stage in chain:
            cur = _slist_stage(stage, cur)
            if cur is None:
                return None
    elif family == "iint":
        for stage in chain:
            cur = _iint_stage(stage, cur)
            if cur is None:
                return None
    else:
        return None
    return Lam((task.input_type,), cur)


def reference_cost(task) -> Optional[int]:
    """Cost of the task's reference program, or None if unknown."""
    program = reference_program(task)
    return None if program is None else int(term_cost(program))
