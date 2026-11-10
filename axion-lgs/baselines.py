"""Baselines for the AXION-LGS G0 admissibility gate.

All baselines are pure search/rule-based program synthesizers over the same
human-authored DSL. They have no learned components and no access to the
generator's target program; they see only the visible examples.

Budgets are counted and frozen in config.py and PRE-REGISTRATION.md.
"""

from __future__ import annotations

import time

from config import (
    ENUM_MAX_NODES_PER_TASK,
    ENUM_MAX_SECONDS_PER_TASK,
    PROGRAM_INTERNAL_NODES,
    RANDOM_MAX_SAMPLES_PER_TASK,
)
from dsl import (
    LEAF_X,
    LEAF_Y,
    N_OPS,
    OPS,
    evaluate,
    leaf,
    node,
)
import generator


def behavior_on_examples(program, examples) -> tuple:
    return tuple(evaluate(program, x, y) for x, y, _ in examples)


def is_solution(program, task: dict) -> bool:
    """Consistency with all visible examples (the task's only success criterion)."""
    return behavior_on_examples(program, task["examples"]) == task["target_behavior"]


def _trivial_candidates():
    """All leaf targets plus all 12 single-operator programs over all 4 leaf pairings.

    v1.1 fix: the v1.0 hand rule covered only (X,Y), which made its own
    depth-1 sanity requirement unsatisfiable. Covering all leaf orders makes the
    baseline a correct hand rule (and slightly *stronger* as a control).
    """
    candidates = [leaf(LEAF_X), leaf(LEAF_Y)]
    for left_name, right_name in (
        (LEAF_X, LEAF_X),
        (LEAF_X, LEAF_Y),
        (LEAF_Y, LEAF_X),
        (LEAF_Y, LEAF_Y),
    ):
        for op_index in range(N_OPS):
            candidates.append(node(op_index, leaf(left_name), leaf(right_name)))
    return tuple(candidates)


TRIVIAL_CANDIDATES = _trivial_candidates()


def trivial_solve(task: dict):
    """Hand-rule baseline: leaves and the 12 single-operator programs."""
    for program in TRIVIAL_CANDIDATES:
        if is_solution(program, task):
            return program
    return None


def random_search_solve(task: dict, rng, max_samples: int = RANDOM_MAX_SAMPLES_PER_TASK):
    """Uniform random program search over sizes 0..PROGRAM_INTERNAL_NODES."""
    for _ in range(max_samples):
        size = rng.randrange(PROGRAM_INTERNAL_NODES + 1)
        program = generator.build_random_program(rng, size)
        if is_solution(program, task):
            return program
    return None


def enumeration_solve(
    task: dict,
    max_nodes: int = ENUM_MAX_NODES_PER_TASK,
    max_seconds: float = ENUM_MAX_SECONDS_PER_TASK,
):
    """Bounded bottom-up enumeration with behavioral deduplication.

    Expressions are keyed by their behavior on the visible example inputs, so
    semantically identical subexpressions are explored once. Returns
    (program or None, nodes_created, stop_reason).
    """
    examples = task["examples"]
    target = task["target_behavior"]
    x_behavior = tuple(x for x, _, _ in examples)
    y_behavior = tuple(y for _, y, _ in examples)

    levels = [dict() for _ in range(PROGRAM_INTERNAL_NODES + 1)]
    seen = set()
    for behavior, program in ((x_behavior, leaf(LEAF_X)), (y_behavior, leaf(LEAF_Y))):
        # v1.1 fix: leaf targets (size-0 tasks) must be checked; v1.0 only
        # compared against newly created nodes and could never solve them.
        if behavior == target:
            return program, 0, "solved"
        if behavior not in seen:
            seen.add(behavior)
            levels[0][behavior] = program

    created = 0
    started = time.monotonic()
    for size in range(1, PROGRAM_INTERNAL_NODES + 1):
        current = {}
        for left_size in range(size):
            right_size = size - 1 - left_size
            for behavior_left, program_left in levels[left_size].items():
                for behavior_right, program_right in levels[right_size].items():
                    for op_index, (_, op) in enumerate(OPS):
                        created += 1
                        if created % 128 == 0:
                            if time.monotonic() - started > max_seconds:
                                return None, created, "time_cap"
                        if created > max_nodes:
                            return None, created, "node_cap"
                        behavior = tuple(
                            op(a, b)
                            for a, b in zip(behavior_left, behavior_right)
                        )
                        if behavior in seen:
                            continue
                        seen.add(behavior)
                        program = node(op_index, program_left, program_right)
                        if behavior == target:
                            return program, created, "solved"
                        current[behavior] = program
        levels[size] = current
    return None, created, "exhausted"
