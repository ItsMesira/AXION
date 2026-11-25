"""E2d ablation search variant for AXION-LGS.

A faithful re-implementation of the frozen `engine.py` (v0.2.2)
`guided_enumeration_solve` with two added, declared features:

1. **`reuse_pass` flag:** when False the exhaustive atom-pair composition pass is
   skipped (the ablation). When True the pass runs exactly as in the frozen
   engine.
2. **Phase attribution:** every outcome is labelled `solved_atom`, `solved_reuse`,
   `solved_enum`, `node_cap`, `time_cap`, or `exhausted` for post-hoc reporting
   only (never used for guidance).

When `reuse_pass=True` the search order, node accounting, deduplication, budgets,
and success criterion are identical to the frozen engine; the confirmatory run
verifies equivalence against `engine.evaluate_condition` on a frozen probe set.
The frozen `engine.py` is not modified.
"""

from __future__ import annotations

import time

import config as BASE_CONFIG
from baselines import behavior_on_examples
from dsl import LEAF_X, LEAF_Y, OPS, leaf, node, program_size


def guided_enumeration_solve_variant(
    task: dict,
    op_order: tuple[int, ...],
    macros: tuple,
    max_nodes: int,
    max_seconds: float,
    reuse_pass: bool = True,
):
    """Bounded bottom-up enumeration, optionally without the reuse pass.

    Returns (program|None, nodes_created, outcome) where outcome is one of
    'solved_atom' | 'solved_reuse' | 'solved_enum' | 'time_cap' | 'node_cap' |
    'exhausted'.
    """
    examples = task["examples"]
    target = task["target_behavior"]
    x_behavior = tuple(x for x, _, _ in examples)
    y_behavior = tuple(y for _, y, _ in examples)

    levels = [dict() for _ in range(BASE_CONFIG.PROGRAM_INTERNAL_NODES + 1)]
    seen = set()
    atoms = []

    def seed_atom(behavior, program) -> bool:
        if behavior in seen:
            return False
        seen.add(behavior)
        size = program_size(program)
        if size > BASE_CONFIG.PROGRAM_INTERNAL_NODES:
            return False
        levels[size][behavior] = program
        atoms.append((behavior, program))
        return behavior == target

    for behavior, program in ((x_behavior, leaf(LEAF_X)), (y_behavior, leaf(LEAF_Y))):
        if seed_atom(behavior, program):
            return program, 0, "solved_atom"
    for macro in macros:
        behavior = behavior_on_examples(macro, examples)
        if seed_atom(behavior, macro):
            return macro, 0, "solved_atom"

    created = 0
    started = time.monotonic()

    if reuse_pass:
        for behavior_left, program_left in atoms:
            for behavior_right, program_right in atoms:
                for op_index in op_order:
                    created += 1
                    if created % 128 == 0 and (time.monotonic() - started) > max_seconds:
                        return None, created, "time_cap"
                    if created > max_nodes:
                        return None, created, "node_cap"
                    op = OPS[op_index][1]
                    behavior = tuple(
                        op(a, b) for a, b in zip(behavior_left, behavior_right)
                    )
                    if behavior == target:
                        return node(op_index, program_left, program_right), created, "solved_reuse"

    for size in range(1, BASE_CONFIG.PROGRAM_INTERNAL_NODES + 1):
        current = dict(levels[size])
        split_order = sorted(
            range(size),
            key=lambda left_size: len(levels[left_size])
            * len(levels[size - 1 - left_size]),
        )
        for left_size in split_order:
            right_size = size - 1 - left_size
            for behavior_left, program_left in levels[left_size].items():
                for behavior_right, program_right in levels[right_size].items():
                    for op_index in op_order:
                        created += 1
                        if created % 128 == 0 and (time.monotonic() - started) > max_seconds:
                            return None, created, "time_cap"
                        if created > max_nodes:
                            return None, created, "node_cap"
                        op = OPS[op_index][1]
                        behavior = tuple(
                            op(a, b) for a, b in zip(behavior_left, behavior_right)
                        )
                        if behavior in seen:
                            continue
                        seen.add(behavior)
                        program = node(op_index, program_left, program_right)
                        if behavior == target:
                            return program, created, "solved_enum"
                        current[behavior] = program
        levels[size] = current
    return None, created, "exhausted"


def evaluate_condition_variant(
    eval_tasks: list[dict],
    op_order: tuple[int, ...],
    macros: tuple,
    max_nodes: int,
    max_seconds: float,
    deadline: float | None = None,
    reuse_pass: bool = True,
) -> dict:
    """Same contract as engine.evaluate_condition, plus outcome attribution."""
    solved = 0
    nodes_total = 0
    outcome_counts: dict[str, int] = {}
    for task in eval_tasks:
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("wall-clock cap reached inside ablation engine loop")
            budget_seconds = max(0.01, min(max_seconds, remaining))
        else:
            budget_seconds = max_seconds
        program, nodes, outcome = guided_enumeration_solve_variant(
            task, op_order, macros, max_nodes, budget_seconds, reuse_pass
        )
        outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1
        if program is not None:
            solved += 1
        nodes_total += nodes
    return {
        "tasks": len(eval_tasks),
        "solved": solved,
        "solve_rate": solved / len(eval_tasks) if eval_tasks else 0.0,
        "mean_nodes": nodes_total / len(eval_tasks) if eval_tasks else 0.0,
        "outcomes": outcome_counts,
    }
