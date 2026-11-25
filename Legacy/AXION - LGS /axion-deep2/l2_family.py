"""AXION-deep2 L2 family: new human-authored motifs and a flipped depth-3 grammar.

Depth-1 (self-solved training) tasks:  op1(motif_i, motif_j)                      (size 5)
Depth-3 (evaluation) tasks:           op3( op2(motif_k, op1(motif_i, motif_j)), motif_l )  (size 11)

The inner composition puts the motif on the LEFT (op2(m_k, L1)), so decomposition
requires SECOND-argument inversion, different from L1's first-argument chains.
Outer ops are drawn from the eight invertible operators; op1 ranges over all 12.
"""

from __future__ import annotations

import hashlib
import random

from l2_dsl import (
    INPUT_PAIRS,
    INVERTIBLE_OPS,
    LEAF_X,
    LEAF_Y,
    N_OPS,
    behavior_on_examples,
    evaluate,
    leaf,
    node,
    program_depth,
    program_repr,
    program_size,
)

EXAMPLE_COUNT = 24

# Eight human-authored size-2 motifs over the new DSL (verified in the L2 sanity
# checks to be function-distinct and not equivalent to any size-0/1 program).
MOTIFS = (
    node(2, node(4, leaf(LEAF_X), leaf(LEAF_X)), leaf(LEAF_Y)),
    node(2, node(4, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_Y)),
    node(3, node(5, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_X)),
    node(3, node(5, leaf(LEAF_Y), leaf(LEAF_Y)), leaf(LEAF_X)),
    node(4, node(6, leaf(LEAF_X), leaf(LEAF_X)), leaf(LEAF_Y)),
    node(4, node(6, leaf(LEAF_Y), leaf(LEAF_X)), leaf(LEAF_Y)),
    node(5, node(7, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_Y)),
    node(7, node(2, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_X)),
)
N_MOTIFS = len(MOTIFS)


def _rng(seed: int, index: int, salt: int) -> random.Random:
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ (salt * 65_537))


def _task_from_program(seed, index, split, program, extra) -> dict:
    rng_data = _rng(seed, index, 0xD1)
    pairs = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT)
    target = tuple(evaluate(program, x, y) for x, y in pairs)
    examples = tuple((x, y, out) for (x, y), out in zip(pairs, target))
    task = {
        "seed": seed,
        "index": index,
        "split": split,
        "program": program,
        "program_repr": program_repr(program),
        "program_size": program_size(program),
        "program_depth": program_depth(program),
        "examples": examples,
        "target_behavior": target,
    }
    task.update(extra)
    return task


def make_depth1_task(seed: int, index: int) -> dict:
    rng = _rng(seed, index, 0xA7)
    i = rng.randrange(N_MOTIFS)
    j = rng.randrange(N_MOTIFS)
    op = rng.randrange(N_OPS)
    program = node(op, MOTIFS[i], MOTIFS[j])
    return _task_from_program(seed, index, "train_depth1", program,
                              {"motif_indices": [i, j], "ops": [op]})


def make_depth3_task(seed: int, index: int) -> dict:
    rng = _rng(seed, index, 0xB3)
    i = rng.randrange(N_MOTIFS)
    j = rng.randrange(N_MOTIFS)
    k = rng.randrange(N_MOTIFS)
    l = rng.randrange(N_MOTIFS)
    op1 = rng.randrange(N_OPS)
    op2 = INVERTIBLE_OPS[rng.randrange(len(INVERTIBLE_OPS))]
    op3 = INVERTIBLE_OPS[rng.randrange(len(INVERTIBLE_OPS))]
    l1 = node(op1, MOTIFS[i], MOTIFS[j])
    l2 = node(op2, MOTIFS[k], l1)          # motif on the LEFT
    program = node(op3, l2, MOTIFS[l])
    return _task_from_program(seed, index, "eval_depth3", program,
                              {"motif_indices": [i, j, k, l], "ops": [op1, op2, op3]})


def task_canonical(task: dict) -> str:
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    return (f"seed={task['seed']};index={task['index']};split={task['split']};"
            f"program={task['program_repr']};examples={examples}")


def task_sha256(task: dict) -> str:
    return hashlib.sha256(task_canonical(task).encode("ascii")).hexdigest()
