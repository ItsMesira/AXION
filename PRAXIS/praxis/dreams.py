"""Self-proposed practice ("dreams").

The environment gives PRAXIS a task *space*; the learner decides what to
practise.  Once a library of abstractions exists, the learner can go further:
it composes its own macros into *new* tasks, computes the target outputs by
executing the composition, and practises them.  The tasks are self-generated
and self-verified -- no human labels, no environment templates.

Why this compounds: a solved dream is a program that is a chain of macros.
After refactoring, that chain becomes a single open subterm, so the next
abstraction-mining round can learn a macro *over* macros.  Dreams are the
fuel for the library's second order.
"""
from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Optional

from .interp import call_closure
from .prims import PrimSpec
from .tasks import Task
from .types import (
    BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type,
)


def _sample_value(ty: Type, rng: random.Random):
    if ty == INT:
        return rng.randint(-5, 9)
    if ty == BOOL:
        return rng.choice((True, False))
    if ty == STR:
        n = rng.randint(0, 5)
        return "".join(rng.choice("abc") for _ in range(n))
    if ty == LIST_INT:
        return [rng.randint(-4, 8) for _ in range(rng.randint(2, 6))]
    if ty == LIST_BOOL:
        return [rng.choice((True, False)) for _ in range(rng.randint(2, 5))]
    if ty == LIST_STR:
        return ["".join(rng.choice("abc") for _ in range(rng.randint(0, 4)))
                for _ in range(rng.randint(1, 4))]
    raise ValueError(f"cannot sample {ty}")


def _valid_value(v) -> bool:
    if isinstance(v, bool):
        return True
    if isinstance(v, int):
        return abs(v) <= 1_000_000
    if isinstance(v, (list, tuple)):
        return len(v) <= 64
    return False


def build_dream(specs, rng: random.Random, seen: set,
                min_len: int = 2, max_len: int = 4,
                n_examples: int = 12, attempts: int = 24) -> Optional[Task]:
    """Compose library macros into a verified self-generated task."""
    unary = [s for s in specs if s.arity == 1]
    if len(unary) < 2:
        return None
    for _ in range(attempts):
        chain: list[PrimSpec] = [rng.choice(unary)]
        while len(chain) < max_len:
            cur = chain[-1].ret
            nxt = [s for s in unary if s.args[0] == cur]
            if not nxt:
                break
            # stop early sometimes, so dream lengths vary
            if len(chain) >= min_len and rng.random() < 0.25:
                break
            chain.append(rng.choice(nxt))
        if len(chain) < min_len:
            continue
        key = tuple(s.name for s in chain)
        if key in seen:
            continue
        in_type = chain[0].args[0]
        if not _valid_type_input(in_type):
            continue
        xs = [_sample_value(in_type, rng) for _ in range(n_examples)]
        if len({repr(x) for x in xs}) < n_examples:
            continue
        outs = []
        ok = True
        try:
            for x in xs:
                v = x
                for spec in chain:
                    v = spec.fn(call_closure, v)
                if not _valid_value(v):
                    ok = False
                    break
                outs.append(v)
        except Exception:
            ok = False
        if not ok:
            continue
        distinct = len({repr(o) for o in outs})
        min_distinct = 2 if chain[-1].ret == BOOL else 3
        if distinct < min_distinct:
            continue
        seen.add(key)
        tid = "dream-" + "-".join(s.name.replace("abs_", "") for s in chain)
        return Task(
            tid=tid,
            family="dream",
            depth=len(chain),
            input_type=in_type,
            output_type=chain[-1].ret,
            examples=tuple(zip(xs[:8], outs[:8])),
            holdout=tuple(zip(xs[8:], outs[8:])),
            chain=tuple(s.name for s in chain),
            seed=rng.randint(0, 10**9),
        )
    return None


def _valid_type_input(ty: Type) -> bool:
    return ty in (INT, BOOL, STR, LIST_INT, LIST_BOOL, LIST_STR)
