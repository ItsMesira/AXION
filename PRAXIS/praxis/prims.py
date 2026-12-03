"""PRAXIS primitive library.

Single source of truth for the language the synthesizer programs in.  The
paper-language polymorphic operations (len, map, filter, fold, if, equality)
are expanded into a finite monomorphic family over the data types
{Int, Bool, Str, List[Int], List[Bool], List[Str]}.

Every primitive is a PrimSpec with
  * name   -- unique, stable identifier (also the library key)
  * ty     -- monomorphic type
  * arity  -- number of arguments
  * fn     -- callable(call, *args); call invokes a function-valued argument
  * src    -- Python source template for human-readable rendering

Learned abstractions are registered in PRIMS at runtime with the same shape,
so the synthesizer treats them exactly like built-in primitives.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable

from .types import (
    BASE_TYPES, BOOL, DATA_TYPES, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type,
    arrow, fn_args, fn_ret, is_data, type_tag,
)


@dataclass(frozen=True)
class PrimSpec:
    name: str
    ty: Type
    arity: int
    fn: Callable[..., Any]
    src: str
    kind: str = "builtin"  # builtin | abstraction

    @property
    def args(self) -> tuple[Type, ...]:
        return fn_args(self.ty)

    @property
    def ret(self) -> Type:
        return fn_ret(self.ty)

    @property
    def higher_order(self) -> bool:
        return any(not is_data(a) for a in self.args)


PRIMS: dict[str, PrimSpec] = {}
BUILTIN_NAMES: list[str] = []


def register(spec: PrimSpec) -> PrimSpec:
    if spec.name in PRIMS:
        raise ValueError(f"duplicate primitive {spec.name}")
    PRIMS[spec.name] = spec
    if spec.kind == "builtin":
        BUILTIN_NAMES.append(spec.name)
    return spec


def _p(name: str, ty: Type, arity: int, fn: Callable[..., Any], src: str) -> PrimSpec:
    return register(PrimSpec(name, ty, arity, fn, src))


def prune_registry(keep_kind: str = "builtin") -> None:
    """Remove runtime-registered primitives (learned abstractions)."""
    for name in [n for n, s in PRIMS.items() if s.kind != keep_kind]:
        del PRIMS[name]


# ------------------------------------------------------------------ constants
INT_CONSTANTS = (-1, 0, 1, 2, 3)
BOOL_CONSTANTS = (True, False)
STR_CONSTANTS = ("", "a", "!", "z")


# ---------------------------------------------------------------- arithmetic
_p("add", arrow(INT, INT, INT), 2, lambda c, a, b: a + b, "({0} + {1})")
_p("sub", arrow(INT, INT, INT), 2, lambda c, a, b: a - b, "({0} - {1})")
_p("mul", arrow(INT, INT, INT), 2, lambda c, a, b: a * b, "({0} * {1})")
_p("floordiv", arrow(INT, INT, INT), 2, lambda c, a, b: a // b, "({0} // {1})")
_p("mod", arrow(INT, INT, INT), 2, lambda c, a, b: a % b, "({0} % {1})")
_p("neg", arrow(INT, INT), 1, lambda c, a: -a, "(-{0})")
_p("abs_", arrow(INT, INT), 1, lambda c, a: abs(a), "abs({0})")

# ---------------------------------------------------------------- comparisons
_p("eq_int", arrow(INT, INT, BOOL), 2, lambda c, a, b: a == b, "({0} == {1})")
_p("eq_bool", arrow(BOOL, BOOL, BOOL), 2, lambda c, a, b: a == b, "({0} == {1})")
_p("eq_str", arrow(STR, STR, BOOL), 2, lambda c, a, b: a == b, "({0} == {1})")
_p("lt", arrow(INT, INT, BOOL), 2, lambda c, a, b: a < b, "({0} < {1})")
_p("le", arrow(INT, INT, BOOL), 2, lambda c, a, b: a <= b, "({0} <= {1})")
_p("gt", arrow(INT, INT, BOOL), 2, lambda c, a, b: a > b, "({0} > {1})")
_p("ge", arrow(INT, INT, BOOL), 2, lambda c, a, b: a >= b, "({0} >= {1})")
_p("and_", arrow(BOOL, BOOL, BOOL), 2, lambda c, a, b: bool(a) and bool(b), "({0} and {1})")
_p("or_", arrow(BOOL, BOOL, BOOL), 2, lambda c, a, b: bool(a) or bool(b), "({0} or {1})")
_p("not_", arrow(BOOL, BOOL), 1, lambda c, a: not a, "not {0}")
_p("str_lt", arrow(STR, STR, BOOL), 2, lambda c, a, b: a < b, "({0} < {1})")

# ---------------------------------------------------------------- list ops
def _len(c, a): return len(a)
def _rev(c, a): return list(reversed(a))
def _sort(c, a): return sorted(a)
def _head(c, a):
    if not a:
        raise ValueError("head of empty list")
    return a[0]
def _tail(c, a):
    if not a:
        raise ValueError("tail of empty list")
    return list(a[1:])
def _cons(c, x, xs): return [x] + list(xs)
def _append(c, a, b): return list(a) + list(b)
def _take(c, k, xs):
    if k < 0:
        raise ValueError("negative take")
    return list(xs)[:k]
def _drop(c, k, xs):
    if k < 0:
        raise ValueError("negative drop")
    return list(xs)[k:]
def _is_empty(c, a): return len(a) == 0
def _sum(c, a): return sum(a)
def _maxl(c, a):
    if not a:
        raise ValueError("max of empty list")
    return max(a)
def _minl(c, a):
    if not a:
        raise ValueError("min of empty list")
    return min(a)

for _lt in (LIST_INT, LIST_BOOL, LIST_STR):
    _tag = type_tag(_lt)
    _p(f"len_{_tag}", arrow(_lt, INT), 1, _len, "len({0})")
    _p(f"rev_{_tag}", arrow(_lt, _lt), 1, _rev, "list(reversed({0}))")
    _p(f"sort_{_tag}", arrow(_lt, _lt), 1, _sort, "sorted({0})")
    _p(f"hd_{_tag}", arrow(_lt, _lt.elem), 1, _head, "{0}[0]")
    _p(f"tl_{_tag}", arrow(_lt, _lt), 1, _tail, "list({0}[1:])")
    _p(f"cons_{_tag}", arrow(_lt.elem, _lt, _lt), 2, _cons, "([{0}] + list({1}))")
    _p(f"app_{_tag}", arrow(_lt, _lt, _lt), 2, _append, "(list({0}) + list({1}))")
    _p(f"take_{_tag}", arrow(INT, _lt, _lt), 2, _take, "list({1})[:{0}]")
    _p(f"drop_{_tag}", arrow(INT, _lt, _lt), 2, _drop, "list({1})[{0}:]")
    _p(f"empty_{_tag}", arrow(_lt, BOOL), 1, _is_empty, "(len({0}) == 0)")

_p("sum_int", arrow(LIST_INT, INT), 1, _sum, "sum({0})")
_p("max_int", arrow(LIST_INT, INT), 1, _maxl, "max({0})")
_p("min_int", arrow(LIST_INT, INT), 1, _minl, "min({0})")

# Partial applications of take/drop as unary stages.  The chain composer only
# accepts unary primitives and "take 2" / "drop 1" are common pipeline stages;
# full synthesis can already build them from take/drop + a constant at the same
# cost, so this adds no new programs, only chain vocabulary.
for _k in (1, 2, 3):
    _p(f"take{_k}_LInt", arrow(LIST_INT, LIST_INT), 1,
       (lambda k: lambda c, xs: list(xs)[:k])(_k), f"list({{0}})[:{_k}]")
    _p(f"drop{_k}_LInt", arrow(LIST_INT, LIST_INT), 1,
       (lambda k: lambda c, xs: list(xs)[k:])(_k), f"list({{0}})[{_k}:]")

# ---------------------------------------------------------------- string ops
def _upper(c, s): return s.upper()
def _lower(c, s): return s.lower()
def _srev(c, s): return s[::-1]
def _concat(c, a, b): return a + b
_p("upper", arrow(STR, STR), 1, _upper, "{0}.upper()")
_p("lower", arrow(STR, STR), 1, _lower, "{0}.lower()")
_p("srev", arrow(STR, STR), 1, _srev, "{0}[::-1]")
_p("concat", arrow(STR, STR, STR), 2, _concat, "({0} + {1})")
_p("slen", arrow(STR, INT), 1, lambda c, s: len(s), "len({0})")

# ---------------------------------------------------------------- conditionals
for _t in DATA_TYPES:
    _tag = type_tag(_t)
    _p(f"if_{_tag}", arrow(BOOL, _t, _t, _t), 3,
       lambda c, b, x, y: x if b else y,
       "({1} if {0} else {2})")

# ---------------------------------------------------------------- higher order
def _map(c, f, xs):
    return [c(f, (x,)) for x in xs]

def _filter(c, f, xs):
    return [x for x in xs if c(f, (x,))]

def _list_of(t: Type) -> Type:
    return {INT: LIST_INT, BOOL: LIST_BOOL, STR: LIST_STR}[t]

for _a in BASE_TYPES:
    for _b in BASE_TYPES:
        _p(f"map_{type_tag(_a)}_{type_tag(_b)}",
           arrow(arrow(_a, _b), _list_of(_a), _list_of(_b)),
           2, _map, "list(map({0}, {1}))")
    _p(f"filter_{type_tag(_a)}",
       arrow(arrow(_a, BOOL), _list_of(_a), _list_of(_a)),
       2, _filter, "list(filter({0}, {1}))")

def _all_of(c, f, xs):
    return all(c(f, (x,)) for x in xs)

def _any_of(c, f, xs):
    return any(c(f, (x,)) for x in xs)

def _none_of(c, f, xs):
    return not any(c(f, (x,)) for x in xs)

for _a in BASE_TYPES:
    _lt = _list_of(_a)
    _tag = type_tag(_a)
    _p(f"all_{_tag}", arrow(arrow(_a, BOOL), _lt, BOOL), 2, _all_of,
       "all(map({0}, {1}))")
    _p(f"any_{_tag}", arrow(arrow(_a, BOOL), _lt, BOOL), 2, _any_of,
       "any(map({0}, {1}))")
    _p(f"none_{_tag}", arrow(arrow(_a, BOOL), _lt, BOOL), 2, _none_of,
       "not any(map({0}, {1}))")

