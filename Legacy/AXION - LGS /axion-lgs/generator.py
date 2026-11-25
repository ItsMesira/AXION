"""Deterministic, human-authored task generator for AXION-LGS Phase 0.

A task is a target program (binary expression over the 12-op DSL, exactly
PROGRAM_INTERNAL_NODES internal nodes with minimum composition depth) plus
EXAMPLE_COUNT labelled input/output examples drawn uniformly without
replacement from all MODULUS**2 input pairs. Every solver sees the same
examples; success means returning a program consistent with all of them.

Randomness is seeded deterministically from (seed, task index, salt); no
network, no external data, no learned components.
"""

from __future__ import annotations

import hashlib
import random

from config import (
    EXAMPLE_COUNT,
    INPUT_PAIRS,
    MIN_COMPOSITION_DEPTH,
    PROGRAM_INTERNAL_NODES,
)
from dsl import (
    LEAF_X,
    LEAF_Y,
    N_OPS,
    evaluate,
    leaf,
    node,
    program_depth,
    program_repr,
    program_size,
)


def _rng(seed: int, index: int, salt: int) -> random.Random:
    """Deterministic RNG for one (seed, task index, purpose) triple."""
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ salt)


def build_random_program(rng: random.Random, internal_nodes: int):
    """Uniform random full binary tree with the requested number of internal nodes."""
    if internal_nodes == 0:
        return leaf(LEAF_X if rng.random() < 0.5 else LEAF_Y)
    left_nodes = rng.randrange(internal_nodes)
    right_nodes = internal_nodes - 1 - left_nodes
    return node(
        rng.randrange(N_OPS),
        build_random_program(rng, left_nodes),
        build_random_program(rng, right_nodes),
    )


def build_target_program(rng: random.Random, internal_nodes: int, min_depth: int):
    """Sample a target program with the requested size and minimum depth."""
    for _ in range(512):
        program = build_random_program(rng, internal_nodes)
        if program_depth(program) >= min_depth:
            return program
    # Deterministic fallback: build a deep comb, then pad to the requested size.
    program = leaf(LEAF_X if rng.random() < 0.5 else LEAF_Y)
    for _ in range(min_depth):
        program = node(
            rng.randrange(N_OPS),
            program,
            leaf(LEAF_X if rng.random() < 0.5 else LEAF_Y),
        )
    while program_size(program) < internal_nodes:
        program = node(
            rng.randrange(N_OPS),
            program,
            leaf(LEAF_X if rng.random() < 0.5 else LEAF_Y),
        )
    if program_size(program) != internal_nodes or program_depth(program) < min_depth:
        raise RuntimeError("could not construct a target program with requested constraints")
    return program


def _materialize(seed: int, index: int, program, data_salt: int) -> dict:
    rng_data = _rng(seed, index, data_salt)
    pairs = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT)
    target_behavior = tuple(evaluate(program, x, y) for x, y in pairs)
    examples = tuple((x, y, output) for (x, y), output in zip(pairs, target_behavior))
    return {
        "seed": seed,
        "index": index,
        "program": program,
        "program_repr": program_repr(program),
        "examples": examples,
        "target_behavior": target_behavior,
    }


def make_task(seed: int, index: int) -> dict:
    """A full-difficulty (depth-target) gate task."""
    rng_program = _rng(seed, index, 0xA11CE)
    program = build_target_program(
        rng_program, PROGRAM_INTERNAL_NODES, MIN_COMPOSITION_DEPTH
    )
    return _materialize(seed, index, program, 0xDA7A)


def make_easy_task(seed: int, index: int) -> dict:
    """A depth-0/1 task used only for the harness sanity check."""
    rng_program = _rng(seed, index, 0xE451)
    size = 0 if index % 2 == 0 else 1
    program = build_random_program(rng_program, size)
    return _materialize(seed, index, program, 0xE4DA)


def task_canonical(task: dict) -> str:
    """Canonical task serialization used for hashing/logging."""
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    return f"seed={task['seed']};index={task['index']};program={task['program_repr']};examples={examples}"


def task_sha256(task: dict) -> str:
    return hashlib.sha256(task_canonical(task).encode("ascii")).hexdigest()
