"""PRAXIS bottom-up synthesizer.

Given input/output examples, enumerate well-typed terms in increasing cost
order and return the first term that is consistent with the examples AND
passes the held-out examples.  The search uses

  * type-directed enumeration (only well-typed applications are built),
  * observational-equivalence dedup, so behaviorally identical subterms are
    stored once at their cheapest cost,
  * reachability pruning of useless types/primitives,
  * an optional learned prior that reorders candidate applications,
  * optional learned abstractions registered as extra primitives.

The result is deterministic given the same inputs, prior and primitive
ordering, which matters for reproducible experiments.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from .dsl import (
    Entry, allowed_types, applicable_prims, freeze, needed_fn_types, pool_for,
    sig_of,
)
from .interp import LamVal, call_closure, safe_eval
from . import prims as prims_mod
from .prims import PRIMS, PrimSpec  # noqa: F401  (PRIMS used for lookups)
from .term import App, Const, Lam, PrimRef, Term, Var, node_count, term_cost
from .types import BOOL, DATA_TYPES, INT, STR, Type, is_data


@dataclass
class Problem:
    """A synthesis problem: unary function from examples."""
    name: str
    input_type: Type
    output_type: Type
    examples: tuple[tuple[Any, Any], ...]
    holdout: tuple[tuple[Any, Any], ...] = ()
    family: str = ""
    depth: int = 0
    meta: dict = field(default_factory=dict)


@dataclass
class SolveResult:
    program: Lam
    cost: int
    nodes: int
    elapsed: float
    candidates: int
    method: str = "search"
    solved: bool = True

    def to_row(self) -> dict:
        return {
            "program": str(self.program),
            "cost": self.cost,
            "nodes": self.nodes,
            "elapsed": self.elapsed,
            "candidates": self.candidates,
            "method": self.method,
        }


def verify_program(program: Term, examples: Sequence[tuple[Any, Any]]) -> bool:
    """True iff program evaluates to the expected output on every example."""
    for x, y in examples:
        try:
            got = call_closure(LamVal(program.params, program.body, ()), (x,))
        except Exception:
            return False
        if freeze(got) != freeze(y):
            return False
    return True


class Prior:
    """Base class for learned candidate orderings."""
    def score(self, problem: Problem, spec: PrimSpec) -> float:
        return 0.0

    def score_fn(self, problem: Problem, ft: Type, fn: Any) -> float:
        return 0.0


class NullPrior(Prior):
    pass


@dataclass
class SearchStats:
    candidates: int = 0
    tiers: int = 0
    deadline_hit: bool = False
    entries: int = 0


def synthesize(
    problem: Problem,
    max_cost: int = 6,
    time_budget: float = 10.0,
    prior: Optional[Prior] = None,
    extra_prims: Sequence[PrimSpec] = (),
    cap_per_type: int = 20_000,
    cap_per_tier: int = 1_500_000,
    max_candidates: Optional[int] = None,
    verify_holdout: bool = True,
    stats: Optional[SearchStats] = None,
    should_stop=None,
    trace: Optional[list] = None,
) -> Optional[SolveResult]:
    """Search for a program consistent with all training examples.

    Returns a SolveResult whose program also passes the holdout examples (if
    any) when verify_holdout is true.
    """
    t0 = time.perf_counter()
    prior = prior or NullPrior()
    extra_prims = tuple(extra_prims)

    # Identity is a valid cost-0 program whenever the function is typed
    # X -> X, but cost-driven enumeration never produces a bare variable.
    # Degenerate tasks (e.g. a reference chain that collapses to identity on
    # the sampled inputs) were therefore unsolvable for *every* learner.  Handle
    # that case explicitly and verify it against the examples / holdout.
    if problem.input_type == problem.output_type and problem.examples:
        identity = Lam((problem.input_type,), Var(0))
        visible_ok = verify_program(identity, problem.examples)
        holdout_ok = (not problem.holdout
                      or verify_program(identity, problem.holdout))
        if visible_ok and (holdout_ok or not verify_holdout):
            st = stats or SearchStats()
            st.candidates += 1
            return SolveResult(
                program=identity, cost=0, nodes=1,
                elapsed=time.perf_counter() - t0,
                candidates=st.candidates, method="identity")

    useful = allowed_types(problem.input_type, problem.output_type)
    spec_map = {s.name: s for s in applicable_prims(useful)}
    # Learned abstractions are registered in PRIMS and may already be present;
    # explicit extra_prims override so callers can pass a scoped library.
    for s in extra_prims:
        if is_data(s.ret) and s.ret in useful and all(
                (a in useful) if is_data(a) else
                (is_data(a.arg) and is_data(a.ret) and a.arg in useful and a.ret in useful)
                for a in s.args):
            spec_map[s.name] = s
    specs = list(spec_map.values())

    n_ex = len(problem.examples)
    expected = tuple(freeze(y) for _, y in problem.examples)

    tables: dict[Type, dict[tuple, Entry]] = {}
    by_cost: dict[Type, dict[int, list[Entry]]] = {}

    MAX_VALUE_LEN = 64
    MAX_VALUE_INT = 1_000_000

    def _too_big(v) -> bool:
        if isinstance(v, bool):
            return False
        if isinstance(v, int):
            return abs(v) > MAX_VALUE_INT
        if isinstance(v, (list, tuple)):
            return len(v) > MAX_VALUE_LEN
        return False

    def add(ty: Type, term: Term, cost: int, vals: tuple,
            sig: Optional[tuple] = None) -> Optional[Entry]:
        if sig is None:
            for v in vals:
                if _too_big(v):
                    return None
        sig = sig if sig is not None else sig_of(vals)
        d = tables.setdefault(ty, {})
        if sig in d and d[sig].cost <= cost:
            return None
        if len(d) >= cap_per_type:
            return None
        e = Entry(term, ty, cost, vals, sig)
        d[sig] = e
        by_cost.setdefault(ty, {}).setdefault(cost, []).append(e)
        return e

    # ---- leaves: input variable
    vals_in = tuple(x for x, _ in problem.examples)
    add(problem.input_type, Var(0), 0, vals_in)

    # ---- leaves: constants
    for ty, consts in ((INT, prims_mod.INT_CONSTANTS),
                       (BOOL, prims_mod.BOOL_CONSTANTS),
                       (STR, prims_mod.STR_CONSTANTS)):
        if ty not in useful:
            continue
        for c in consts:
            add(ty, Const(c), 0, tuple(c for _ in range(n_ex)))

    # ---- leaves: function pools for higher-order arguments
    fn_types = needed_fn_types(specs)
    for ft in fn_types:
        pool = pool_for(ft)
        n = 0
        for fe in pool:
            if add(ft, fe.term, fe.cost, (fe.lamval,) * n_ex, sig=fe.sig) is not None:
                n += 1
            if n > 800:
                break

    # ---- spec ordering by prior
    order = {s.name: prior.score(problem, s) for s in specs}
    # Learned abstractions are the compressed vocabulary: try them first.
    specs.sort(key=lambda s: (0 if s.kind == "abstraction" else 1,
                              -order[s.name], s.name))

    st = stats or SearchStats()
    deadline = t0 + time_budget
    total_candidates = 0
    attempts = 0
    tier_candidates = 0

    for cost in range(1, max_cost + 1):
        st.tiers = cost
        tier_candidates = 0
        t_tier = time.perf_counter()
        for spec in specs:
            for combo in _combos(by_cost, spec.args, cost - 1, cap_per_tier - tier_candidates):
                if tier_candidates >= cap_per_tier:
                    break
                attempts += 1
                if (attempts & 0x1FF) == 0:
                    if should_stop is not None and should_stop():
                        st.deadline_hit = True
                        return None
                    if time.perf_counter() > deadline:
                        st.deadline_hit = True
                        st.candidates = total_candidates
                        return None
                try:
                    vals = tuple(spec.fn(call_closure, *[e.vals[i] for e in combo])
                                 for i in range(n_ex))
                except Exception:
                    continue
                if any(_too_big(v) for v in vals):
                    continue
                tier_candidates += 1
                total_candidates += 1
                term = App(PrimRef(spec.name), tuple(e.term for e in combo))
                e = add(spec.ret, term, cost, vals)
                if e is None:
                    continue
                if spec.ret == problem.output_type and e.sig == expected:
                    program = Lam((problem.input_type,), term)
                    if not verify_holdout or verify_program(program, problem.holdout):
                        return SolveResult(
                            program=program,
                            cost=term_cost(program),
                            nodes=node_count(program),
                            elapsed=time.perf_counter() - t0,
                            candidates=total_candidates,
                        )
                    # Holdout rejected this representative.  Release its
                    # visible-behaviour slot so a later term with the same
                    # visible behaviour can be tried; otherwise a learned macro
                    # that fits the visible examples but not the holdout
                    # shadows the correct program for the whole search.
                    tables.get(spec.ret, {}).pop(e.sig, None)
                if max_candidates is not None and total_candidates >= max_candidates:
                    st.deadline_hit = True
                    st.candidates = total_candidates
                    return None
                if (total_candidates & 0x3FF) == 0:
                    if should_stop is not None and should_stop():
                        st.deadline_hit = True
                        return None
                    if time.perf_counter() > deadline:
                        st.deadline_hit = True
                        st.candidates = total_candidates
                        return None
            if tier_candidates >= cap_per_tier:
                break
        st.entries = sum(len(d) for d in tables.values())
        st.candidates = total_candidates
        if trace is not None:
            trace.append({
                "cost": cost, "candidates": tier_candidates,
                "entries": st.entries,
                "secs": round(time.perf_counter() - t_tier, 4),
            })
        if time.perf_counter() > deadline:
            st.deadline_hit = True
            st.candidates = total_candidates
            return None
    st.candidates = total_candidates
    return None


def _combos(by_cost, arg_types, budget: int, cap: int):
    """Like dsl._iter_combos but reads the live search tables."""
    n = len(arg_types)
    acc: list[Entry] = []
    produced = 0

    def rec(i: int, remaining: int):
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
        for c in range(remaining + 1):
            lst = table.get(c)
            if not lst:
                continue
            for e in lst:
                acc.append(e)
                yield from rec(i + 1, remaining - c)
                acc.pop()
                if produced >= cap:
                    return

    yield from rec(0, budget)


# ---------------------------------------------------------------- macro search
def synthesize_chain(
    problem: Problem,
    stage_prims: Sequence[PrimSpec],
    max_stages: int = 6,
    time_budget: float = 1.0,
    max_states_per_layer: int = 30_000,
    verify_holdout: bool = True,
    stage_builders: Optional[dict] = None,
) -> Optional[SolveResult]:
    """Compose *learned* primitives into a pipeline.

    This is the payoff of abstraction learning: once the library contains
    reusable stages, a deep task becomes a short chain of macros.  We run a
    breadth-first search in *behaviour space* -- states are the vector of
    outputs on all visible examples, so two different stage sequences that
    produce identical behaviour collapse to one state.

    Only unary, data-to-data primitives are used as stages (that is what a
    pipeline of learned skills is).  The full expression synthesizer remains
    the fallback when the library cannot express the task.
    """
    t0 = time.perf_counter()
    deadline = t0 + time_budget
    n_ex = len(problem.examples)
    expected = tuple(freeze(y) for _, y in problem.examples)
    inputs = tuple(x for x, _ in problem.examples)

    stages = [s for s in stage_prims
              if s.arity == 1 and is_data(s.ret) and is_data(s.args[0])]
    if not stages:
        return None

    # state: (type, sig) -> (term, values)
    start_sig = sig_of(inputs)
    layer: dict[tuple, tuple] = {(problem.input_type, start_sig): (Var(0), inputs)}
    seen = set(layer.keys())
    candidates = 0

    for depth in range(1, max_stages + 1):
        if time.perf_counter() > deadline:
            return None
        nxt: dict[tuple, tuple] = {}
        for (src_ty, _sig), (term, values) in layer.items():
            for spec in stages:
                if spec.args[0] != src_ty:
                    continue
                try:
                    new_values = tuple(spec.fn(call_closure, v) for v in values)
                except Exception:
                    continue
                candidates += 1
                bad = False
                for v in new_values:
                    if isinstance(v, (list, tuple)):
                        if len(v) > 64:
                            bad = True
                            break
                    elif isinstance(v, int) and not isinstance(v, bool) and abs(v) > 1_000_000:
                        bad = True
                        break
                if bad:
                    continue
                sig = sig_of(new_values)
                key = (spec.ret, sig)
                if key in seen:
                    continue
                builder = stage_builders.get(spec.name) if stage_builders else None
                new_term = builder(term) if builder else App(PrimRef(spec.name), (term,))
                if spec.ret == problem.output_type and sig == expected:
                    program = Lam((problem.input_type,), new_term)
                    if not verify_holdout or verify_program(program, problem.holdout):
                        return SolveResult(
                            program=program,
                            cost=term_cost(program),
                            nodes=node_count(program),
                            elapsed=time.perf_counter() - t0,
                            candidates=candidates,
                            method="chain",
                        )
                    # Rejected on the holdout: do not mark this behaviour as
                    # seen, so another stage sequence with the same visible
                    # behaviour can still be tried.
                    continue
                seen.add(key)
                nxt[key] = (new_term, new_values)
                if len(nxt) >= max_states_per_layer:
                    break
            if len(nxt) >= max_states_per_layer:
                break
        if not nxt:
            return None
        layer = nxt
    return None

