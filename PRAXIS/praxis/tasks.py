"""PRAXIS task distribution: compositional, executable coding tasks.

Every task is a unary function from examples.  The ground truth is *hidden*
from the synthesizer: it sees only the input/output examples.  A task carries
train examples (visible) and holdout examples (used only for grading, i.e. the
hidden unit tests).

Families are compositions of small typed Concept stages.  A latent
distribution over a handful of core concepts (square, increment, even, ...)
makes the same sub-programs recur across tasks -- which is exactly the signal
that abstraction mining and memory are supposed to exploit.
"""
from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Any, Callable

from .search import Problem
from .types import (
    BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type,
)

Value = Any


@dataclass(frozen=True)
class Concept:
    name: str
    fn: Callable[[Value], Value]
    in_type: Type
    out_type: Type


def _mk(name, fn, i, o):
    return Concept(name, fn, i, o)

# Int -> Int
I2I = {
    "inc": _mk("inc", lambda x: x + 1, INT, INT),
    "dec": _mk("dec", lambda x: x - 1, INT, INT),
    "sq": _mk("sq", lambda x: x * x, INT, INT),
    "dbl": _mk("dbl", lambda x: 2 * x, INT, INT),
    "neg": _mk("neg", lambda x: -x, INT, INT),
    "tri": _mk("tri", lambda x: 3 * x, INT, INT),
    "collatz": _mk("collatz", lambda x: x // 2 if x % 2 == 0 else 3 * x + 1, INT, INT),
    "plus3": _mk("plus3", lambda x: x + 3, INT, INT),
}
# Int -> Bool
I2B = {
    "even": _mk("even", lambda x: x % 2 == 0, INT, BOOL),
    "odd": _mk("odd", lambda x: x % 2 != 0, INT, BOOL),
    "pos": _mk("pos", lambda x: x > 0, INT, BOOL),
    "negp": _mk("negp", lambda x: x < 0, INT, BOOL),
    "gt3": _mk("gt3", lambda x: x > 3, INT, BOOL),
    "zero": _mk("zero", lambda x: x == 0, INT, BOOL),
}
# Str -> Str / Int / Bool
S2S = {
    "upper": _mk("upper", lambda s: s.upper(), STR, STR),
    "lower": _mk("lower", lambda s: s.lower(), STR, STR),
    "srev": _mk("srev", lambda s: s[::-1], STR, STR),
}
S2I = {"slen": _mk("slen", lambda s: len(s), STR, INT)}
S2B = {"empty": _mk("empty", lambda s: len(s) == 0, STR, BOOL)}


def _map_concept(op: Concept) -> Concept:
    return Concept(f"map_{op.name}", lambda xs: [op.fn(x) for x in xs], LIST_INT, LIST_INT)


def _filter_concept(pred: Concept) -> Concept:
    return Concept(f"filter_{pred.name}", lambda xs: [x for x in xs if pred.fn(x)], LIST_INT, LIST_INT)


CORE_I2I = ("sq", "inc")
CORE_I2B = ("even", "pos")


def sample_i2i(rng: random.Random) -> Concept:
    if rng.random() < 0.7:
        return I2I[rng.choice(CORE_I2I)]
    return I2I[rng.choice(sorted(I2I))]


def sample_i2b(rng: random.Random) -> Concept:
    if rng.random() < 0.7:
        return I2B[rng.choice(CORE_I2B)]
    return I2B[rng.choice(sorted(I2B))]


# ---------------------------------------------------------- stage generators
def _sampled_int_list(rng: random.Random, n: int) -> list[int]:
    return [rng.randint(-4, 8) for _ in range(n)]


def _sampled_str(rng: random.Random) -> str:
    n = rng.randint(0, 5)
    return "".join(rng.choice("abc") for _ in range(n))


def _sampled_str_list(rng: random.Random) -> list[str]:
    return [_sampled_str(rng) for _ in range(rng.randint(1, 4))]


def _sample_ilist_stage(rng: random.Random) -> Concept:
    r = rng.random()
    if r < 0.40:
        return _map_concept(sample_i2i(rng))
    if r < 0.70:
        return _filter_concept(sample_i2b(rng))
    if r < 0.82:
        return Concept("sort", sorted, LIST_INT, LIST_INT)
    if r < 0.92:
        return Concept("rev", lambda xs: list(reversed(xs)), LIST_INT, LIST_INT)
    k = rng.choice((1, 2, 3))
    if r < 0.97:
        return Concept(f"take{k}", lambda xs, k=k: list(xs)[:k], LIST_INT, LIST_INT)
    return Concept(f"drop{k}", lambda xs, k=k: list(xs)[k:], LIST_INT, LIST_INT)


def _sample_str_stage(rng: random.Random) -> Concept:
    return S2S[rng.choice(sorted(S2S))]


def _sample_slist_stage(rng: random.Random) -> Concept:
    r = rng.random()
    if r < 0.5:
        op = S2S[rng.choice(sorted(S2S))]
        return Concept(f"map_{op.name}", lambda xs, op=op: [op.fn(x) for x in xs], LIST_STR, LIST_STR)
    if r < 0.75:
        k = rng.choice((1, 2, 3))
        return Concept(f"filter_len_gt{k}", lambda xs, k=k: [x for x in xs if len(x) > k], LIST_STR, LIST_STR)
    if r < 0.9:
        return Concept("sort_str", sorted, LIST_STR, LIST_STR)
    return Concept("rev_str", lambda xs: list(reversed(xs)), LIST_STR, LIST_STR)


AGG_INT = ("sum", "len", "max", "min")


def _sample_agg(rng: random.Random) -> Concept:
    name = rng.choice(AGG_INT)
    fn = {"sum": sum, "len": len, "max": max, "min": min}[name]
    return Concept(name, fn, LIST_INT, INT)


def _sample_agg_str(rng: random.Random) -> Concept:
    r = rng.random()
    if r < 0.5:
        return Concept("len", len, LIST_STR, INT)
    if r < 0.75:
        return Concept("sum_len", lambda xs: sum(len(x) for x in xs), LIST_STR, INT)
    return Concept("max_len", lambda xs: max(len(x) for x in xs), LIST_STR, INT)


def _sample_ipred(rng: random.Random) -> Concept:
    pred = sample_i2b(rng)
    mode = rng.random()
    if mode < 0.4:
        return Concept(f"all_{pred.name}", lambda xs, p=pred: all(p.fn(x) for x in xs), LIST_INT, BOOL)
    if mode < 0.7:
        return Concept(f"any_{pred.name}", lambda xs, p=pred: any(p.fn(x) for x in xs), LIST_INT, BOOL)
    return Concept(f"none_{pred.name}", lambda xs, p=pred: not any(p.fn(x) for x in xs), LIST_INT, BOOL)


# ------------------------------------------------------------- family build
@dataclass(frozen=True)
class ChainSpec:
    family: str
    input_type: Type
    output_type: Type
    stages: tuple[Concept, ...]
    depth: int


def sample_chain(family: str, depth: int, rng: random.Random) -> ChainSpec:
    if family == "ilist":
        stages = tuple(_sample_ilist_stage(rng) for _ in range(max(1, depth)))
        return ChainSpec(family, LIST_INT, LIST_INT, stages, depth)
    if family == "iagg":
        n_prefix = max(0, depth - 1)
        prefix = tuple(_sample_ilist_stage(rng) for _ in range(n_prefix))
        stages = prefix + (_sample_agg(rng),)
        return ChainSpec(family, LIST_INT, INT, stages, depth)
    if family == "ipred":
        n_prefix = max(0, depth - 1)
        prefix = tuple(_sample_ilist_stage(rng) for _ in range(n_prefix))
        stages = prefix + (_sample_ipred(rng),)
        return ChainSpec(family, LIST_INT, BOOL, stages, depth)
    if family == "str":
        stages = tuple(_sample_str_stage(rng) for _ in range(max(1, depth)))
        if rng.random() < 0.35:
            stages = stages + (S2I["slen"],)
        return ChainSpec(family, STR, INT if stages[-1].out_type is INT else STR, stages, depth)
    if family == "slist":
        if rng.random() < 0.5:
            stages = (_sample_agg_str(rng),)
            return ChainSpec(family, LIST_STR, INT, stages, 1)
        n = max(1, depth)
        stages = tuple(_sample_slist_stage(rng) for _ in range(n))
        return ChainSpec(family, LIST_STR, LIST_STR, stages, depth)
    if family == "iint":
        stages = tuple(I2I[rng.choice(sorted(I2I))] for _ in range(max(1, depth - 1)))
        if rng.random() < 0.3:
            stages = stages + (I2B[rng.choice(sorted(I2B))],)
        return ChainSpec(family, INT, BOOL if stages[-1].out_type == BOOL else INT, stages, depth)
    raise ValueError(f"unknown family {family}")


def _run_chain(chain: ChainSpec, x: Value) -> Value:
    v = x
    for st in chain.stages:
        v = st.fn(v)
    return v


def _sample_input(chain: ChainSpec, rng: random.Random) -> Value:
    t = chain.input_type
    if t == LIST_INT:
        return _sampled_int_list(rng, rng.randint(2, 6))
    if t == LIST_STR:
        return _sampled_str_list(rng)
    if t == STR:
        return _sampled_str(rng)
    if t == INT:
        return rng.randint(-5, 9)
    raise ValueError(t)


@dataclass(frozen=True)
class Task:
    tid: str
    family: str
    depth: int
    input_type: Type
    output_type: Type
    examples: tuple[tuple[Value, Value], ...]
    holdout: tuple[tuple[Value, Value], ...]
    chain: tuple[str, ...] = ()
    seed: int = 0

    def problem(self) -> Problem:
        return Problem(
            name=self.tid,
            input_type=self.input_type,
            output_type=self.output_type,
            examples=self.examples,
            holdout=self.holdout,
            family=self.family,
            depth=self.depth,
            meta={"chain": list(self.chain)},
        )


def _safe_outputs(chain: ChainSpec, xs: list[Value]):
    outs = []
    try:
        for x in xs:
            outs.append(_run_chain(chain, x))
    except Exception:
        return None
    return outs


def make_task(family: str, depth: int, seed: int, n_train: int = 8,
              n_holdout: int = 4):
    """Generate one task deterministically from (family, depth, seed)."""
    rng = random.Random((seed * 1000003) ^ (depth * 9176) ^ (sum(map(ord, family)) * 131))
    for _attempt in range(40):
        chain = sample_chain(family, depth, rng)
        in_type = chain.input_type
        n = n_train + n_holdout
        xs = []
        seen = set()
        for _ in range(n * 12):
            x = _sample_input(chain, rng)
            key = repr(x)
            if key in seen:
                continue
            seen.add(key)
            xs.append(x)
            if len(xs) == n:
                break
        if len(xs) < n:
            continue
        outs = _safe_outputs(chain, xs)
        if outs is None:
            continue
        min_distinct = 2 if chain.output_type == BOOL else 3
        if len(set(repr(o) for o in outs)) < min_distinct:
            continue
        bad = False
        for o in outs:
            if isinstance(o, bool):
                continue
            if isinstance(o, int) and abs(o) > 100000:
                bad = True
            if isinstance(o, list) and len(o) > 50:
                bad = True
        if bad:
            continue
        train = tuple(zip(xs[:n_train], outs[:n_train]))
        holdout = tuple(zip(xs[n_train:], outs[n_train:]))
        tid = f"{family}-d{depth}-s{seed}"
        return Task(tid, family, depth, in_type, chain.output_type, train, holdout,
                    tuple(s.name for s in chain.stages), seed)
    return None


FAMILIES = ("ilist", "iagg", "ipred", "str", "slist", "iint")
MAX_DEPTH = {"ilist": 4, "iagg": 4, "ipred": 3, "str": 4, "slist": 3, "iint": 3}


def generate_tasks(family: str, depth: int, seeds, **kw):
    out = []
    for s in seeds:
        t = make_task(family, depth, s, **kw)
        if t is not None:
            out.append(t)
    return out
