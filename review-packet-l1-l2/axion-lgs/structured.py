"""Redesigned structured-skill task family (Phase-2 E2), human-authored.

Design (motivated by the E1 negative result):
- A small library of 8 **human-authored motifs**, each a size-2 binary program.
- A task program = one DSL operator applied to two motifs:
      task = op_root(motif_i(x, y), motif_j(x, y))
  i.e. exactly 5 internal nodes and composition depth 3.
- The motif library is latent: solvers never see the motif definitions, only
  input/output examples. Learning reusable macro subtrees from self-solved
  training tasks should transfer to *held-out motif pair combinations*.
- Train/eval split is over motif-pair combinations (modulo-3 rule), so eval
  requires recombining learned sub-skills; raw bounded search must still
  discover the hidden structure within a fixed budget.

The motifs and the DSL are human-authored; no external data, no pretrained
components, no teacher.
"""

from __future__ import annotations

import hashlib
import random

from config import INPUT_PAIRS
from dsl import (
    LEAF_X,
    LEAF_Y,
    evaluate,
    leaf,
    node,
    program_depth,
    program_repr,
    program_size,
)

# Motif library: 8 human-authored size-2 programs over the frozen 12-op DSL.
MOTIFS = (
    node(0, node(8, leaf(LEAF_X), leaf(LEAF_X)), leaf(LEAF_X)),   # add(add1(X,X), X)
    node(0, node(8, leaf(LEAF_X), leaf(LEAF_X)), leaf(LEAF_Y)),   # add(add1(X,X), Y)
    node(0, node(8, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_Y)),   # add(add1(X,Y), Y)
    node(0, node(8, leaf(LEAF_Y), leaf(LEAF_Y)), leaf(LEAF_Y)),   # add(add1(Y,Y), Y)
    node(0, node(4, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_X)),   # add(and(X,Y), X)
    node(0, node(4, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_Y)),   # add(and(X,Y), Y)
    node(0, node(6, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_X)),   # add(max(X,Y), X)
    node(0, node(6, leaf(LEAF_X), leaf(LEAF_Y)), leaf(LEAF_Y)),   # add(max(X,Y), Y)
)

N_MOTIFS = len(MOTIFS)

# Motif-pair split (modulo-3 sum rule on motif indices).
ALL_MOTIF_PAIRS = tuple((i, j) for i in range(N_MOTIFS) for j in range(N_MOTIFS))
TRAIN_MOTIF_PAIRS = tuple(pair for pair in ALL_MOTIF_PAIRS if (pair[0] + pair[1]) % 3 != 0)
EVAL_MOTIF_PAIRS = tuple(pair for pair in ALL_MOTIF_PAIRS if (pair[0] + pair[1]) % 3 == 0)

ROOT_OP_COUNT = 12

# Structured-family example count: larger than the frozen random-program family so
# that small sub-skills are behaviorally identifiable from examples (E1 diagnosis).
EXAMPLE_COUNT_STRUCTURED = 24


def _rng(seed: int, index: int, salt: int) -> random.Random:
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ salt)


def make_structured_task(seed: int, index: int, split: str) -> dict:
    if split == "train":
        pairs = TRAIN_MOTIF_PAIRS
    elif split in ("eval", "g0b"):
        pairs = EVAL_MOTIF_PAIRS
    else:
        raise ValueError(f"unknown split {split!r}")
    rng = _rng(seed, index, 0x57A2)
    left_motif, right_motif = pairs[rng.randrange(len(pairs))]
    root_op = rng.randrange(ROOT_OP_COUNT)
    program = node(root_op, MOTIFS[left_motif], MOTIFS[right_motif])
    rng_data = _rng(seed, index, 0x57DA)
    pairs_data = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT_STRUCTURED)
    target_behavior = tuple(evaluate(program, x, y) for x, y in pairs_data)
    examples = tuple((x, y, out) for (x, y), out in zip(pairs_data, target_behavior))
    return {
        "seed": seed,
        "index": index,
        "split": split,
        "motif_pair": [left_motif, right_motif],
        "root_op": root_op,
        "program": program,
        "program_repr": program_repr(program),
        "program_size": program_size(program),
        "program_depth": program_depth(program),
        "examples": examples,
        "target_behavior": target_behavior,
    }


def make_easy_structured_task(seed: int, index: int) -> dict:
    """Curriculum task: solve one isolated motif (the reusable sub-skill itself).

    Training is deliberately easy: the target *is* one of the 8 motifs, so a
    solver that succeeds produces a size-2 program whose function is (almost
    surely, with 24 examples) the motif. The learned macro library can then be
    reused to solve held-out motif-pair compositions in eval. The motif is never
    revealed to the solver; only input/output examples are given.
    """
    rng = _rng(seed, index, 0x57E2)
    motif_index = rng.randrange(N_MOTIFS)
    program = MOTIFS[motif_index]
    rng_data = _rng(seed, index, 0x57DD)
    data_pairs = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT_STRUCTURED)
    target_behavior = tuple(evaluate(program, x, y) for x, y in data_pairs)
    examples = tuple((x, y, out) for (x, y), out in zip(data_pairs, target_behavior))
    return {
        "seed": seed,
        "index": index,
        "split": "train_motif",
        "motif_index": motif_index,
        "program": program,
        "program_repr": program_repr(program),
        "program_size": program_size(program),
        "program_depth": program_depth(program),
        "examples": examples,
        "target_behavior": target_behavior,
    }


def task_canonical(task: dict) -> str:
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    return (
        f"seed={task['seed']};index={task['index']};split={task['split']};"
        f"program={task['program_repr']};examples={examples}"
    )


def task_sha256(task: dict) -> str:
    return hashlib.sha256(task_canonical(task).encode("ascii")).hexdigest()
