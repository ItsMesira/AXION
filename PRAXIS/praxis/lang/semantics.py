"""Term and sentence helpers for the English parser.

The implicit input is a sentinel constant (INPUT). Meanings are built with
it free; composition replaces the sentinel of one sentence with the body of
another; compile binds it to the single outer lambda at the end. This keeps
the parser free of De Bruijn bookkeeping while producing ordinary Terms.
"""
from __future__ import annotations

from typing import Any, Callable

from praxis.prims import PRIMS
from praxis.term import App, Const, Lam, PrimRef, Term, Var
from praxis.types import (
    BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, TFun, TList, Type,
    arrow, fn_ret, type_tag,
)

from .types import Sentence, Value


class _Input:
    """Singleton sentinel for the implicit input value."""

    def __repr__(self) -> str:
        return "INPUT"


INPUT = _Input()


def inp() -> Term:
    return Const(INPUT)


def has_input(term: Term) -> bool:
    if isinstance(term, Const):
        return term.value is INPUT
    if isinstance(term, App):
        return has_input(term.fn) or any(has_input(a) for a in term.args)
    if isinstance(term, Lam):
        return has_input(term.body)
    return False


def replace_input(term: Term, replacement: Term) -> Term:
    """Replace the input sentinel; do not descend into the replacement."""
    if isinstance(term, Const):
        return replacement if term.value is INPUT else term
    if isinstance(term, App):
        return App(replace_input(term.fn, replacement),
                   tuple(replace_input(a, replacement) for a in term.args))
    if isinstance(term, Lam):
        return Lam(term.params, replace_input(term.body, replacement))
    return term


def bind_input(term: Term, depth: int = 0) -> Term:
    """Bind the input sentinel to Var(depth); the caller wraps the lambda."""
    if isinstance(term, Const):
        return Var(depth) if term.value is INPUT else term
    if isinstance(term, App):
        return App(bind_input(term.fn, depth),
                   tuple(bind_input(a, depth) for a in term.args))
    if isinstance(term, Lam):
        return Lam(term.params, bind_input(term.body, depth + len(term.params)))
    return term


def prim(name: str) -> PrimRef:
    if name not in PRIMS:
        raise KeyError("unknown primitive " + name)
    return PrimRef(name)


def app(fn: Term, *args: Term) -> Term:
    return App(fn, tuple(args))


def const(value: Any) -> Const:
    return Const(value)


def var(index: int) -> Var:
    return Var(index)


def lam(*params: Type, body: Term) -> Lam:
    return Lam(tuple(params), body)


# ------------------------------------------------------------ predicates
def pred(name: str, elem_ty: Type) -> Term:
    """Build a Lam(elem -> Bool) for a named predicate."""
    x = Var(0)
    if name == "even":
        return lam(elem_ty, body=app(prim("eq_int"), app(prim("mod"), x, const(2)), const(0)))
    if name == "odd":
        even = app(prim("eq_int"), app(prim("mod"), x, const(2)), const(0))
        return lam(elem_ty, body=app(prim("not_"), even))
    if name == "positive":
        return lam(elem_ty, body=app(prim("gt"), x, const(0)))
    if name == "negative":
        return lam(elem_ty, body=app(prim("lt"), x, const(0)))
    if name == "zero":
        return lam(elem_ty, body=app(prim("eq_int"), x, const(0)))
    if name == "nonzero":
        return lam(elem_ty, body=app(prim("not_"), app(prim("eq_int"), x, const(0))))
    if name == "nonnegative":
        return lam(elem_ty, body=app(prim("ge"), x, const(0)))
    if name == "nonpositive":
        return lam(elem_ty, body=app(prim("le"), x, const(0)))
    if name == "true":
        return lam(elem_ty, body=const(True))
    if name == "false":
        return lam(elem_ty, body=const(False))
    if name == "palindrome":
        return lam(elem_ty, body=app(prim("eq_str"), x, app(prim("srev"), x)))
    if name == "empty":
        if elem_ty is STR:
            return lam(elem_ty, body=app(prim("eq_int"), app(prim("slen"), x), const(0)))
        return lam(elem_ty, body=app(prim("empty_" + type_tag(elem_ty)), x))
    raise KeyError("unknown predicate " + name)


def combine_and(left: Term, right: Term) -> Term:
    """Intersect two predicates by merging their bodies.

    The interpreter only applies primitive heads, so a predicate is never
    applied by building App(pred, x). Both predicates are Lam(elem, body)
    with Var(0) as the element, so the intersection is one Lam over and_
    of the two bodies. This is a beta step done structurally.
    """
    if not isinstance(left, Lam) or not isinstance(right, Lam):
        raise TypeError("combine_and needs two predicate lambdas")
    if left.params[0] != right.params[0]:
        raise TypeError("predicate element types differ")
    elem = left.params[0]
    return lam(elem, body=app(prim("and_"), left.body, right.body))


def negate_pred(term: Term) -> Term:
    if not isinstance(term, Lam):
        raise TypeError("negate_pred needs a predicate lambda")
    return lam(term.params[0], body=app(prim("not_"), term.body))


def predicate_body(term: Term) -> Term:
    """The body of a predicate Lam(elem, body), ready under one element binder."""
    if not isinstance(term, Lam):
        raise TypeError("expected a predicate lambda")
    return term.body


# ------------------------------------------------------------ list builders
def filter_list(pred_term: Term, source: Term, elem_ty: Type) -> Term:
    return app(prim("filter_" + type_tag(elem_ty)), pred_term, source)


def map_list(fn_term: Term, source: Term, in_ty: Type, out_ty: Type) -> Term:
    return app(prim("map_" + type_tag(in_ty) + "_" + type_tag(out_ty)),
               fn_term, source)


def aggregate(name: str, source: Term) -> Term:
    table = {"sum": "sum_int", "largest": "max_int", "smallest": "min_int",
             "count": "len_LInt"}
    return app(prim(table[name]), source)


def kth_largest(k: int, source: Term) -> Term:
    term = app(prim("sort_LInt"), source)
    term = app(prim("rev_LInt"), term)
    for _ in range(k - 1):
        term = app(prim("tl_LInt"), term)
    return app(prim("hd_LInt"), term)


def kth_smallest(k: int, source: Term) -> Term:
    term = app(prim("sort_LInt"), source)
    for _ in range(k - 1):
        term = app(prim("tl_LInt"), term)
    return app(prim("hd_LInt"), term)


def take(n: int, source: Term) -> Term:
    if n == 1:
        return app(prim("take1_LInt"), source)
    if n == 2:
        return app(prim("take2_LInt"), source)
    if n == 3:
        return app(prim("take3_LInt"), source)
    return app(prim("take_LInt"), const(n), source)


def drop(n: int, source: Term) -> Term:
    if n in (1, 2, 3) and False:
        return source
    return app(prim("drop_LInt"), const(n), source)


def take_last(n: int, source: Term) -> Term:
    return app(prim("rev_LInt"), take(n, app(prim("rev_LInt"), source)))


def drop_last(n: int, source: Term) -> Term:
    return app(prim("rev_LInt"), drop(n, app(prim("rev_LInt"), source)))


# ------------------------------------------------------------ sentences
def compose_sentences(first: Sentence, second: Sentence) -> Sentence:
    """second applied to the result of first (second after first)."""
    if second.in_ty != first.out_ty:
        raise TypeError("cannot compose " + str(first.out_ty)
                        + " into " + str(second.in_ty))
    body = replace_input(second.body, first.body)
    return Sentence(body=body, in_ty=first.in_ty, out_ty=second.out_ty,
                    pattern=first.pattern + " |> " + second.pattern)


def identity_sentence(in_ty: Type, out_ty: Type | None = None) -> Sentence:
    return Sentence(body=inp(), in_ty=in_ty, out_ty=out_ty or in_ty,
                    pattern="identity")


def apply_pp(pp, sent: Sentence) -> Sentence:
    return pp.apply(sent)


def compile_sentence(sent: Sentence) -> Term:
    """Bind the input sentinel to one outer lambda."""
    body = bind_input(sent.body, 0)
    return lam(sent.in_ty, body=body)