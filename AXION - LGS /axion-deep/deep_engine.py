"""G0c measurement arms for the deep-composition family.

All arms receive the same counted budget per task: ``OP_BUDGET_PER_TASK``
elementary DSL operations, where one elementary operation = one DSL primitive
applied to one visible example (so 480,000 ops == the E2-style 20,000 created
nodes x 24 examples). Library atoms (the 8 human-authored motifs) are given to
every arm as pre-computed behaviors, just as macro atoms were seeded in E2; no
arm receives the target program.

Arms:
1. ``plain_solve``      - bounded bottom-up enumeration up to program size 11,
                          no macro library, no reuse pass (hardness arm).
2. ``brute_lookup_solve`` - iterative exhaustive composition: each round composes
                          every known behavior with every atom, up to 3 rounds
                          (depth-3 targets need 3 rounds; this is the E2d-style
                          brute-force lookup arm, the forcedness check).
3. ``inversion_planner_solve`` - hand-coded decomposition planner: guesses the
                          outer two (op, motif) pairs and inverts the invertible
                          outer ops to obtain required sub-behaviors, then looks
                          the deepest sub-skill up in a 768-entry composition
                          table (guidance-headroom arm).

Every function returns ``(program_or_None, ops_used, reason)``.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

_LGS_DIR = Path(__file__).resolve().parent.parent / "axion-lgs"
if str(_LGS_DIR) not in sys.path:
    sys.path.insert(0, str(_LGS_DIR))

from dsl import LEAF_X, LEAF_Y, OPS, leaf, node, program_size  # noqa: E402

from deep_family import (  # noqa: E402
    EXAMPLE_COUNT,
    INVERTIBLE_FIRST_ARG_OPS,
    MOTIFS,
    N_MOTIFS,
    example_behavior as behavior_on_examples,
)

ALL_OPS = tuple(range(12))
MAX_PROGRAM_SIZE = 11  # depth-3 chain: 1 + (1 + (1 + 2 + 2)) + 2


def _behavior(op_index: int, left: tuple, right: tuple) -> tuple:
    op = OPS[op_index][1]
    return tuple(op(a, b) for a, b in zip(left, right))


def plain_solve(task: dict, op_budget: int, max_seconds: float):
    """Bounded bottom-up enumeration (no macros, no reuse pass)."""
    examples = task["examples"]
    target = task["target_behavior"]
    x_behavior = tuple(x for x, _, _ in examples)
    y_behavior = tuple(y for _, y, _ in examples)
    max_nodes = max(1, op_budget // EXAMPLE_COUNT)

    levels = [dict() for _ in range(MAX_PROGRAM_SIZE + 1)]
    seen = set()
    created = 0
    started = time.monotonic()
    for behavior, program in ((x_behavior, leaf(LEAF_X)), (y_behavior, leaf(LEAF_Y))):
        if behavior not in seen:
            seen.add(behavior)
            levels[0][behavior] = program

    for size in range(1, MAX_PROGRAM_SIZE + 1):
        current = dict(levels[size])
        split_order = sorted(
            range(size),
            key=lambda left_size: len(levels[left_size]) * len(levels[size - 1 - left_size]),
        )
        for left_size in split_order:
            right_size = size - 1 - left_size
            for behavior_left, program_left in levels[left_size].items():
                for behavior_right, program_right in levels[right_size].items():
                    for op_index in ALL_OPS:
                        created += 1
                        ops = created * EXAMPLE_COUNT
                        if created % 8 == 0 and (time.monotonic() - started) > max_seconds:
                            return None, ops, "time_cap"
                        if ops > op_budget:
                            return None, ops, "op_cap"
                        behavior = _behavior(op_index, behavior_left, behavior_right)
                        if behavior in seen:
                            continue
                        seen.add(behavior)
                        program = node(op_index, program_left, program_right)
                        if behavior == target:
                            return program, ops, "solved"
                        current[behavior] = program
        levels[size] = current
    return None, created * EXAMPLE_COUNT, "exhausted"


def brute_lookup_solve(task: dict, op_budget: int, max_seconds: float, max_rounds: int = 3):
    """Iterative exhaustive composition: known x atom, up to ``max_rounds``."""
    examples = task["examples"]
    target = task["target_behavior"]
    atoms = []
    for motif in MOTIFS:
        atoms.append((behavior_on_examples(motif, examples), motif))
    atoms.append((tuple(x for x, _, _ in examples), leaf(LEAF_X)))
    atoms.append((tuple(y for _, y, _ in examples), leaf(LEAF_Y)))
    seen = {behavior for behavior, _ in atoms}
    known = list(atoms)
    created = 0
    started = time.monotonic()

    for _round in range(max_rounds):
        new = []
        for behavior_left, program_left in known:
            for behavior_right, program_right in atoms:
                for op_index in ALL_OPS:
                    created += 1
                    ops = created * EXAMPLE_COUNT
                    if created % 8 == 0 and (time.monotonic() - started) > max_seconds:
                        return None, ops, "time_cap"
                    if ops > op_budget:
                        return None, ops, "op_cap"
                    behavior = _behavior(op_index, behavior_left, behavior_right)
                    if behavior == target:
                        return node(op_index, program_left, program_right), ops, "solved"
                    if behavior in seen:
                        continue
                    seen.add(behavior)
                    new.append((behavior, node(op_index, program_left, program_right)))
        known = known + new
    return None, created * EXAMPLE_COUNT, "depth_cap"


def _invert_first_arg(op_index: int, target: tuple, right_behavior: tuple) -> tuple:
    """Return the left-argument behavior that makes op(left, right) == target."""
    op = OPS[op_index][1]
    if op_index == 0:      # add: t = a + w
        raw = [((t - w) % 16) for t, w in zip(target, right_behavior)]
        return tuple(raw)
    if op_index == 1:      # sub: t = a - w
        return tuple(((t + w) % 16) for t, w in zip(target, right_behavior))
    if op_index == 3:      # xor: t = a ^ w
        return tuple((t ^ w) for t, w in zip(target, right_behavior))
    if op_index == 8:      # add_plus_1: t = a + w + 1
        return tuple(((t - w - 1) % 16) for t, w in zip(target, right_behavior))
    if op_index == 9:      # sub_plus_3: t = a - w + 3
        return tuple(((t + w - 3) % 16) for t, w in zip(target, right_behavior))
    if op_index == 11:     # xor_shift_y: t = a ^ ((w + 1) % 16)
        return tuple((t ^ ((w + 1) % 16)) for t, w in zip(target, right_behavior))
    raise ValueError(f"op {op_index} is not first-argument invertible for this planner")


def inversion_planner_solve(task: dict, op_budget: int, max_seconds: float):
    """Hand-coded decomposition planner (guidance-headroom arm)."""
    examples = task["examples"]
    target = task["target_behavior"]
    motif_behaviors = [behavior_on_examples(motif, examples) for motif in MOTIFS]
    started = time.monotonic()
    ops = 0

    # Level-1 composition table (op1 over two motifs): 12 * 8 * 8 = 768 entries.
    l1_map = {}
    l1_programs = {}
    for op1 in ALL_OPS:
        for i in range(N_MOTIFS):
            for j in range(N_MOTIFS):
                if ops + EXAMPLE_COUNT > op_budget:
                    return None, ops, "op_cap"
                behavior = _behavior(op1, motif_behaviors[i], motif_behaviors[j])
                ops += EXAMPLE_COUNT
                key = behavior
                if key not in l1_map:
                    l1_map[key] = node(op1, MOTIFS[i], MOTIFS[j])

    for op3 in INVERTIBLE_FIRST_ARG_OPS:
        for l in range(N_MOTIFS):
            right_l = motif_behaviors[l]
            if ops + EXAMPLE_COUNT > op_budget:
                return None, ops, "op_cap"
            l2_need = _invert_first_arg(op3, target, right_l)
            ops += EXAMPLE_COUNT
            for op2 in INVERTIBLE_FIRST_ARG_OPS:
                for k in range(N_MOTIFS):
                    if ops + EXAMPLE_COUNT > op_budget:
                        return None, ops, "op_cap"
                    l1_need = _invert_first_arg(op2, l2_need, motif_behaviors[k])
                    ops += EXAMPLE_COUNT
                    l1_program = l1_map.get(l1_need)
                    if l1_program is None:
                        continue
                    candidate = node(op3, node(op2, l1_program, MOTIFS[k]), MOTIFS[l])
                    verify_ops = program_size(candidate) * EXAMPLE_COUNT
                    if ops + verify_ops > op_budget:
                        return None, ops, "op_cap"
                    ops += verify_ops
                    if behavior_on_examples(candidate, examples) == target:
                        return candidate, ops, "solved"
    return None, ops, "exhausted"


def evaluate_arm(eval_tasks, solve_fn, op_budget: int, max_seconds: float, deadline: float) -> dict:
    solved = 0
    ops_total = 0
    reasons: dict[str, int] = {}
    for task in eval_tasks:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("wall-clock cap reached during G0c arm evaluation")
        budget_seconds = max(0.01, min(max_seconds, remaining))
        program, ops, reason = solve_fn(task, op_budget, budget_seconds)
        reasons[reason] = reasons.get(reason, 0) + 1
        if program is not None:
            solved += 1
        ops_total += ops
    return {
        "tasks": len(eval_tasks),
        "solved": solved,
        "solve_rate": solved / len(eval_tasks) if eval_tasks else 0.0,
        "mean_ops": ops_total / len(eval_tasks) if eval_tasks else 0.0,
        "reasons": reasons,
    }
