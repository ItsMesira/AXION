"""Search-space construction for PRAXIS.

This module turns the primitive library into an enumerable, *pruned* search
space:

* Probe signatures give every intermediate term an observational meaning on
  canonical probe inputs.  Two terms with the same signature are equivalent
  up to everything the probes can distinguish, so only the cheaper one is
  kept (observational-equivalence pruning).
* Function-valued terms (the arguments to map/filter/fold) are pre-synthesized
  from a first-order context into pools, because higher-order arguments are
  the main combinatorial blow-up in enumerative synthesis.
* Reachability analysis removes types and primitives that cannot reach the
  task's output type.

The enumerator here is used for both pool construction and the main search;
it is deliberately the same code path, so the synthesizer is exercising the
same interpreter it will be graded on.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable, Iterator, Sequence

from .interp import ERROR, LamVal, call_closure, safe_eval
from .prims import PRIMS, PrimSpec
from .term import App, Const, Lam, PrimRef, Term, Var
from .types import (
    BOOL, DATA_TYPES, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, TCon, TFun,
    TList, Type, arrow, fn_args, fn_ret, is_data, type_tag,
)

# Canonical probe values.  Tuples are used for sequences so probes are
# hashable; primitives accept any sequence.
PROBES: dict[Type, tuple] = {
    INT: (0, 1, 2, -1, 3),
    BOOL: (True, False),
    STR: ("", "a", "ab", "abc"),
    LIST_INT: ((), (0,), (1, 2, 3), (2, 2, 4), (3, 1, 2), (5,)),
    LIST_BOOL: ((), (True, False), (True, True), (False,)),
    LIST_STR: ((), ("a", "b"), ("abc",), ("z", "a")),
}


def canon(v):
    """Hashable representation of an evaluated value.

    Values are statically typed, so a list can be represented by a tuple with
    no type tag: within one type's table there is never a Bool/Int ambiguity.
    This is on the hot path of every candidate, so it is kept C-speed-cheap.
    """
    if isinstance(v, list):
        return tuple(v)
    if isinstance(v, tuple):
        return v
    return v


def freeze(v):
    """Backwards-compatible canonicalisation used for probe signatures."""
    return canon(v)


def sig_of(vals: Sequence) -> tuple:
    out = []
    for v in vals:
        if isinstance(v, list):
            out.append(tuple(v))
        elif v is ERROR or isinstance(v, (int, str, bool, tuple)):
            out.append(v)
        else:
            raise TypeError(f"unhashable sig value: {type(v).__name__} {v!r}")
    return tuple(out)


@dataclass
class Entry:
    term: Term
    ty: Type
    cost: int
    vals: tuple      # value for each environment/example
    sig: tuple


@dataclass
class FnEntry:
    term: Lam
    lamval: LamVal
    cost: int
    sig: tuple


# --------------------------------------------------------------- reachability
def useful_types(input_types: Sequence[Type], output_type: Type) -> frozenset:
    """Data types that can appear on some path from inputs to the output."""
    useful = {output_type}
    changed = True
    while changed:
        changed = False
        for spec in PRIMS.values():
            if not is_data(spec.ret) or spec.ret not in useful:
                continue
            for a in spec.args:
                if is_data(a):
                    if a not in useful:
                        useful.add(a)
                        changed = True
                else:
                    for inner in (a.arg, a.ret):
                        if is_data(inner) and inner not in useful:
                            useful.add(inner)
                            changed = True
    return frozenset(useful)


def allowed_types(input_type: Type, output_type: Type) -> frozenset:
    """Closed, same-family type universe for one problem.

    Enumerative synthesis over the full cross product of Int/Bool/Str lists is
    dominated by semantically irrelevant type crossings (e.g. turning a list of
    ints into a list of constant strings).  PRAXIS uses a per-problem universe:
    the input/output types, their element types, Bool (for predicates) and
    List-of-those.  This is a documented inductive bias and is what makes
    laptop-scale exhaustive search feasible.
    """
    s = {input_type, output_type, BOOL}
    for t in (input_type, output_type):
        if isinstance(t, TList):
            s.add(t.elem)
        else:
            s.add(t)
    for t in list(s):
        if isinstance(t, TCon):
            s.add(TList(t))
    return frozenset(t for t in s if is_data(t))


def applicable_prims(useful: frozenset) -> list[PrimSpec]:
    """Primitives whose result is useful and whose data args are useful.

    Function-typed arguments are allowed; the pool builder decides which
    function types are actually needed.
    """
    out = []
    for spec in PRIMS.values():
        if not is_data(spec.ret) or spec.ret not in useful:
            continue
        ok = True
        for a in spec.args:
            if is_data(a):
                if a not in useful:
                    ok = False
                    break
            else:
                if not is_data(a.arg) or not is_data(a.ret):
                    ok = False
                    break
                if a.arg not in useful or a.ret not in useful:
                    ok = False
                    break
        if ok:
            out.append(spec)
    return out


# ------------------------------------------------------------- probe contexts
def _probe_envs(ctx_types: Sequence[Type]) -> list[tuple]:
    if len(ctx_types) == 1:
        return [(p,) for p in PROBES[ctx_types[0]]]
    if len(ctx_types) == 2:
        out = []
        for p0 in PROBES[ctx_types[0]]:
            for p1 in PROBES[ctx_types[1]]:
                out.append((p0, p1))
        return out
    raise ValueError(f"unsupported context arity {len(ctx_types)}")


def _iter_combos(by_cost: dict, arg_types: Sequence[Type], budget: int,
                 cap: int = 400_000) -> Iterator[tuple]:
    """Yield tuples of entries (one per argument) with total cost == budget."""
    n = len(arg_types)
    acc: list[Entry] = []
    produced = 0

    def rec(i: int, remaining: int) -> Iterator[tuple]:
        nonlocal produced
        if produced >= cap:
            return
        if i == n:
            if remaining == 0:
                produced += 1
                yield tuple(acc)
            return
        table = by_cost.get(arg_types[i])
        if not table:
            return
        for cost in range(remaining + 1):
            lst = table.get(cost)
            if not lst:
                continue
            for e in lst:
                acc.append(e)
                yield from rec(i + 1, remaining - cost)
                acc.pop()
                if produced >= cap:
                    return

    yield from rec(0, budget)


# ---------------------------------------------------------- context synthesis
_CAP_PER_TYPE = 30_000


@lru_cache(maxsize=256)
def context_entries(ctx_types: tuple[Type, ...], max_cost: int) -> dict[Type, tuple[Entry, ...]]:
    """All terms up to max_cost over a first-order context, deduped by behavior."""
    envs = _probe_envs(ctx_types)
    n_env = len(envs)
    specs = [s for s in PRIMS.values() if not s.higher_order]

    tables: dict[Type, dict[tuple, Entry]] = {t: {} for t in DATA_TYPES}
    by_cost: dict[Type, dict[int, list[Entry]]] = {t: {} for t in DATA_TYPES}

    def add(ty: Type, term: Term, cost: int, vals: tuple) -> None:
        d = tables[ty]
        sig = sig_of(vals)
        if sig in d:
            return
        if len(d) >= _CAP_PER_TYPE:
            return
        e = Entry(term, ty, cost, vals, sig)
        d[sig] = e
        by_cost[ty].setdefault(cost, []).append(e)

    # leaves: bound variables
    n = len(ctx_types)
    for pos, ty in enumerate(ctx_types):
        idx = n - 1 - pos
        term = Var(idx)
        vals = tuple(env[pos] for env in envs)
        add(ty, term, 0, vals)

    # leaves: constants
    for ty, consts in ((INT, (-1, 0, 1, 2, 3)),
                       (BOOL, (True, False)),
                       (STR, ("", "a", "!", "z"))):
        for c in consts:
            add(ty, Const(c), 0, tuple(c for _ in range(n_env)))

    for cost in range(1, max_cost + 1):
        for spec in specs:
            for combo in _iter_combos(by_cost, spec.args, cost - 1):
                vals = []
                for k in range(n_env):
                    args = tuple(e.vals[k] for e in combo)
                    try:
                        vals.append(spec.fn(call_closure, *args))
                    except Exception:
                        vals.append(ERROR)
                if all(v is ERROR for v in vals):
                    continue
                term = App(PrimRef(spec.name), tuple(e.term for e in combo))
                add(spec.ret, term, cost, tuple(vals))
    return {t: tuple(d.values()) for t, d in tables.items()}


def _apply_lam(lam: Lam, args: tuple):
    try:
        return call_closure(LamVal(lam.params, lam.body, ()), args)
    except Exception:
        return ERROR


@lru_cache(maxsize=None)
def unary_pool(a: Type, b: Type, max_cost: int = 2) -> tuple[FnEntry, ...]:
    """Closed unary functions a -> b, up to body cost max_cost, deduped on probes."""
    entries = context_entries((a,), max_cost)
    body_entries = entries.get(b, ())
    probes = PROBES[a]
    out: list[FnEntry] = []
    seen: dict[tuple, int] = {}
    for e in sorted(body_entries, key=lambda x: (x.cost, str(x.term))):
        lam = Lam((a,), e.term)
        sig = tuple(canon(_apply_lam(lam, (p,))) for p in probes)
        if all(s is ERROR for s in sig):
            continue
        cost = e.cost  # lambdas are free in the cost model
        if sig in seen and seen[sig] <= cost:
            continue
        seen[sig] = cost
        out.append(FnEntry(lam, LamVal(lam.params, lam.body, ()), cost, sig))
    out.sort(key=lambda f: (f.cost, len(f.sig)))
    return tuple(out[:250])


@lru_cache(maxsize=None)
def binary_pool(a: Type, b: Type, r: Type, max_cost: int = 2) -> tuple[FnEntry, ...]:
    """Closed binary functions (a, b) -> r, deduped on the probe grid."""
    entries = context_entries((a, b), max_cost)
    body_entries = entries.get(r, ())
    grid = [(p, q) for p in PROBES[a] for q in PROBES[b]]
    out: list[FnEntry] = []
    seen: dict[tuple, int] = {}
    for e in sorted(body_entries, key=lambda x: (x.cost, str(x.term))):
        lam = Lam((a, b), e.term)
        sig = tuple(canon(_apply_lam(lam, pq)) for pq in grid)
        if all(s is ERROR for s in sig):
            continue
        cost = e.cost  # lambdas are free in the cost model
        if sig in seen and seen[sig] <= cost:
            continue
        seen[sig] = cost
        out.append(FnEntry(lam, LamVal(lam.params, lam.body, ()), cost, sig))
    out.sort(key=lambda f: (f.cost, len(f.sig)))
    return tuple(out[:400])


def pool_for(ft: Type) -> tuple[FnEntry, ...]:
    if not isinstance(ft, TFun):
        raise TypeError(ft)
    args = fn_args(ft)
    if len(args) == 1:
        return unary_pool(args[0], ft.ret)
    if len(args) == 2:
        return binary_pool(args[0], args[1], ft.ret)
    raise ValueError(f"unsupported function arity {len(args)}")


def needed_fn_types(prims: Iterable[PrimSpec]) -> list[Type]:
    seen = []
    for s in prims:
        for a in s.args:
            if isinstance(a, TFun) and a not in seen:
                seen.append(a)
    return seen
