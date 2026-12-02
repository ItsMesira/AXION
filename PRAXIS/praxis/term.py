"""PRAXIS term AST.

Terms are immutable and hashable so they can be used as library keys,
deduplicated, and compared structurally.

Conventions
-----------
* De Bruijn style: Var(0) is the innermost lambda parameter.
* Application is n-ary: App(fn, args) applies fn to all args at once. The only
  callable heads are PrimRef(...) (a builtin or a learned abstraction).
* term_cost is the currency of search: one unit per application and per lambda.
  Variables, constants and primitive references are free. Intuition: "how many
  operations does the program perform".
* node_count is the MDL-style description length used by abstraction mining.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator

from .types import Type


@dataclass(frozen=True)
class Term:
    """Base class for PRAXIS terms."""


@dataclass(frozen=True)
class Var(Term):
    idx: int

    def __str__(self) -> str:
        return f"v{self.idx}"


@dataclass(frozen=True)
class Const(Term):
    value: object

    def __str__(self) -> str:
        return repr(self.value)


@dataclass(frozen=True)
class PrimRef(Term):
    name: str

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class App(Term):
    fn: Term
    args: tuple[Term, ...]

    def __str__(self) -> str:
        inner = ", ".join(str(a) for a in self.args)
        return f"({self.fn} {inner})"


@dataclass(frozen=True)
class Lam(Term):
    params: tuple[Type, ...]
    body: Term

    def __str__(self) -> str:
        ps = ", ".join(f"v{i}:{p}" for i, p in enumerate(self.params))
        return f"(lambda [{ps}]. {self.body})"


def term_cost(t: Term) -> int:
    """Search cost: one unit per application.

    Lambdas are binding constructs and are free; their body's cost already
    reflects the real work.  This makes map(f) cost 1 + cost(body of f), so a
    stage is ~one operation plus the complexity of its inner function.
    """
    if isinstance(t, App):
        return 1 + sum(term_cost(a) for a in t.args)
    if isinstance(t, Lam):
        return term_cost(t.body)
    return 0


def node_count(t: Term) -> int:
    """Structural description length (MDL) used for abstraction utility."""
    if isinstance(t, App):
        return 1 + node_count(t.fn) + sum(node_count(a) for a in t.args)
    if isinstance(t, Lam):
        return 1 + node_count(t.body)
    return 1


def depth(t: Term) -> int:
    if isinstance(t, App):
        return 1 + (max(depth(a) for a in t.args) if t.args else 0)
    if isinstance(t, Lam):
        return 1 + depth(t.body)
    return 0


def subterms(t: Term, min_cost: int = 0) -> Iterator[Term]:
    """Yield every subterm (including t) whose cost is >= min_cost."""
    if term_cost(t) >= min_cost:
        yield t
    if isinstance(t, App):
        yield from subterms(t.fn, min_cost)
        for a in t.args:
            yield from subterms(a, min_cost)
    elif isinstance(t, Lam):
        yield from subterms(t.body, min_cost)


def free_var_count(t: Term, bound: int = 0) -> int:
    if isinstance(t, Var):
        return 1 if t.idx >= bound else 0
    if isinstance(t, App):
        return free_var_count(t.fn, bound) + sum(free_var_count(a, bound) for a in t.args)
    if isinstance(t, Lam):
        return free_var_count(t.body, bound + len(t.params))
    return 0


def strip_lam(t: Term) -> tuple[tuple[Type, ...], Term]:
    if isinstance(t, Lam):
        return t.params, t.body
    return (), t


def alpha_equal(a: Term, b: Term) -> bool:
    """Structural equality of terms (binder params compared by type)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, Var):
        return a.idx == b.idx
    if isinstance(a, Const):
        return type(a.value) is type(b.value) and a.value == b.value
    if isinstance(a, PrimRef):
        return a.name == b.name
    if isinstance(a, App):
        return (len(a.args) == len(b.args) and alpha_equal(a.fn, b.fn)
                and all(alpha_equal(x, y) for x, y in zip(a.args, b.args)))
    if isinstance(a, Lam):
        return a.params == b.params and alpha_equal(a.body, b.body)
    return False
