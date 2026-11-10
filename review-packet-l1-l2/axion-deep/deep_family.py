"""G0c deep-composition family for AXION (new line; imports the frozen human-authored
DSL and motif library from ``axion-lgs`` without modifying it).

Task shape (depth 3, 11 internal nodes, 24 visible examples):

    L1 = op1(motif_i, motif_j)          # size 5
    L2 = op2(L1, motif_k)               # size 8
    T  = op3(L2, motif_l)               # size 11
    op1 in all 12 DSL ops; op2, op3 restricted to the ops that are
    invertible in their first argument (so a hand-coded decomposition planner
    has a fair route to a solution, while bounded enumeration and brute-force
    composition do not at the frozen op budget).

Human-authored: the DSL, the motif library, and the depth-3 composition grammar
are fixed by the experimenter; no external data, no pretrained components.
"""

from __future__ import annotations

import hashlib
import random
import sys
from pathlib import Path

_LGS_DIR = Path(__file__).resolve().parent.parent / "axion-lgs"
if str(_LGS_DIR) not in sys.path:
    sys.path.insert(0, str(_LGS_DIR))

from config import INPUT_PAIRS  # noqa: E402
from dsl import evaluate, leaf, node, program_depth, program_repr, program_size  # noqa: E402
from structured import MOTIFS  # noqa: E402

DEPTH = 3
EXAMPLE_COUNT = 24
N_MOTIFS = len(MOTIFS)
ALL_OPS = tuple(range(12))

# Ops invertible in their first argument given the second argument's behavior:
# add(0), sub(1), xor(3), add_plus_1(8), sub_plus_3(9), xor_shift_y(11).
INVERTIBLE_FIRST_ARG_OPS = (0, 1, 3, 8, 9, 11)


def _rng(seed: int, index: int, salt: int) -> random.Random:
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ (salt * 65_537))


def make_deep_task(seed: int, index: int, split: str = "eval") -> dict:
    rng = _rng(seed, index, 0x6C3)
    motifs = [rng.randrange(N_MOTIFS) for _ in range(4)]
    op1 = ALL_OPS[rng.randrange(len(ALL_OPS))]
    op2 = INVERTIBLE_FIRST_ARG_OPS[rng.randrange(len(INVERTIBLE_FIRST_ARG_OPS))]
    op3 = INVERTIBLE_FIRST_ARG_OPS[rng.randrange(len(INVERTIBLE_FIRST_ARG_OPS))]
    l1 = node(op1, MOTIFS[motifs[0]], MOTIFS[motifs[1]])
    l2 = node(op2, l1, MOTIFS[motifs[2]])
    program = node(op3, l2, MOTIFS[motifs[3]])
    rng_data = _rng(seed, index, 0x6D9)
    pairs = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT)
    target = tuple(evaluate(program, x, y) for x, y in pairs)
    examples = tuple((x, y, out) for (x, y), out in zip(pairs, target))
    return {
        "seed": seed,
        "index": index,
        "split": split,
        "motif_indices": motifs,
        "ops": [op1, op2, op3],
        "program": program,
        "program_repr": program_repr(program),
        "program_size": program_size(program),
        "program_depth": program_depth(program),
        "examples": examples,
        "target_behavior": target,
    }


def task_canonical(task: dict) -> str:
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    return (
        f"seed={task['seed']};index={task['index']};split={task['split']};"
        f"program={task['program_repr']};examples={examples}"
    )


def task_sha256(task: dict) -> str:
    return hashlib.sha256(task_canonical(task).encode("ascii")).hexdigest()


def example_behavior(program, examples) -> tuple:
    return tuple(evaluate(program, x, y) for x, y, _ in examples)
