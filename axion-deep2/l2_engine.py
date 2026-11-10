"""AXION-deep2 L2 measurement arms (equal counted budget: elementary DSL ops).

1. plain_solve          - bounded bottom-up enumeration to size 11 (hardness)
2. brute_lookup_solve   - iterative exhaustive composition known x atom (non-forcedness)
3. inversion_planner_solve - hand-coded decomposition using BOTH first- and
                          second-argument inverses of the eight affine ops
                          (headroom ceiling; never used in training)
4. learned_table_solve  - same decomposition architecture, but first-argument
                          and second-argument inverse relations come from tables
                          learned from the system's own solved depth-1 tasks
5. evaluate_arm         - shared budgeted evaluation wrapper
"""

from __future__ import annotations

import time

from l2_dsl import (
    LEAF_X,
    LEAF_Y,
    MODULUS,
    OPS,
    INVERTIBLE_OPS,
    N_OPS,
    behavior_on_examples,
    evaluate,
    leaf,
    node,
    program_size,
)
from l2_family import EXAMPLE_COUNT, MOTIFS, N_MOTIFS

MAX_PROGRAM_SIZE = 11
ALL_OPS = tuple(range(N_OPS))
_INV = {k: pow(k % MODULUS, -1, MODULUS) for k in range(1, MODULUS)}


def _behavior(op_index: int, left: tuple, right: tuple) -> tuple:
    op = OPS[op_index][1]
    return tuple(op(a, b) for a, b in zip(left, right))


def plain_solve(task: dict, op_budget: int, max_seconds: float):
    examples = task["examples"]
    target = task["target_behavior"]
    x_behavior = tuple(x for x, _, _ in examples)
    y_behavior = tuple(y for _, y, _ in examples)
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


def _invert_first(op_index: int, target: tuple, right: tuple) -> tuple:
    """Return left behavior a with op_index(a, right) == target (mod 13)."""
    t = target
    w = right
    if op_index == 0:                       # sum: a + b
        return tuple((ti - wi) % MODULUS for ti, wi in zip(t, w))
    if op_index == 1:                       # diff: a - b
        return tuple((ti + wi) % MODULUS for ti, wi in zip(t, w))
    if op_index == 2:                       # a + 3b + 5
        return tuple((ti - 3 * wi - 5) % MODULUS for ti, wi in zip(t, w))
    if op_index == 3:                       # 2a + b + 7
        return tuple((_INV[2] * (ti - wi - 7)) % MODULUS for ti, wi in zip(t, w))
    if op_index == 4:                       # 5a + 2b + 1
        return tuple((_INV[5] * (ti - 2 * wi - 1)) % MODULUS for ti, wi in zip(t, w))
    if op_index == 5:                       # 7a + 3b + 9
        return tuple((_INV[7] * (ti - 3 * wi - 9)) % MODULUS for ti, wi in zip(t, w))
    if op_index == 6:                       # a - 4b + 6
        return tuple((ti + 4 * wi - 6) % MODULUS for ti, wi in zip(t, w))
    if op_index == 7:                       # 3a + 5b + 11
        return tuple((_INV[3] * (ti - 5 * wi - 11)) % MODULUS for ti, wi in zip(t, w))
    raise ValueError(f"op {op_index} not first-argument invertible")


def _invert_second(op_index: int, target: tuple, left: tuple) -> tuple:
    """Return right behavior b with op_index(left, b) == target (mod 13)."""
    t = target
    a = left
    if op_index == 0:                       # a + b
        return tuple((ti - ai) % MODULUS for ti, ai in zip(t, a))
    if op_index == 1:                       # a - b
        return tuple((ai - ti) % MODULUS for ti, ai in zip(t, a))
    if op_index == 2:                       # a + 3b + 5
        return tuple((_INV[3] * (ti - ai - 5)) % MODULUS for ti, ai in zip(t, a))
    if op_index == 3:                       # 2a + b + 7
        return tuple((ti - 2 * ai - 7) % MODULUS for ti, ai in zip(t, a))
    if op_index == 4:                       # 5a + 2b + 1
        return tuple((_INV[2] * (ti - 5 * ai - 1)) % MODULUS for ti, ai in zip(t, a))
    if op_index == 5:                       # 7a + 3b + 9
        return tuple((_INV[3] * (ti - 7 * ai - 9)) % MODULUS for ti, ai in zip(t, a))
    if op_index == 6:                       # a - 4b + 6
        return tuple((_INV[(MODULUS - 4) % MODULUS] * (ti - ai - 6)) % MODULUS for ti, ai in zip(t, a))
    if op_index == 7:                       # 3a + 5b + 11
        return tuple((_INV[5] * (ti - 3 * ai - 11)) % MODULUS for ti, ai in zip(t, a))
    raise ValueError(f"op {op_index} not second-argument invertible")


def _build_l1_table(examples):
    motif_behaviors = [behavior_on_examples(motif, examples) for motif in MOTIFS]
    l1_map = {}
    for op1 in ALL_OPS:
        for i in range(N_MOTIFS):
            for j in range(N_MOTIFS):
                behavior = _behavior(op1, motif_behaviors[i], motif_behaviors[j])
                if behavior not in l1_map:
                    l1_map[behavior] = node(op1, MOTIFS[i], MOTIFS[j])
    return motif_behaviors, l1_map


def inversion_planner_solve(task: dict, op_budget: int, max_seconds: float):
    examples = task["examples"]
    target = task["target_behavior"]
    started = time.monotonic()
    ops = 0
    if ops + N_OPS * N_MOTIFS * N_MOTIFS * EXAMPLE_COUNT > op_budget:
        return None, ops, "op_cap"
    motif_behaviors, l1_map = _build_l1_table(examples)
    ops += N_OPS * N_MOTIFS * N_MOTIFS * EXAMPLE_COUNT
    for op3 in INVERTIBLE_OPS:
        for l in range(N_MOTIFS):
            if ops + EXAMPLE_COUNT > op_budget:
                return None, ops, "op_cap"
            l2_need = _invert_first(op3, target, motif_behaviors[l])
            ops += EXAMPLE_COUNT
            for op2 in INVERTIBLE_OPS:
                for k in range(N_MOTIFS):
                    if ops + EXAMPLE_COUNT > op_budget:
                        return None, ops, "op_cap"
                    l1_need = _invert_second(op2, l2_need, motif_behaviors[k])
                    ops += EXAMPLE_COUNT
                    l1_program = l1_map.get(l1_need)
                    if l1_program is None:
                        continue
                    candidate = node(op3, node(op2, MOTIFS[k], l1_program), MOTIFS[l])
                    verify_ops = program_size(candidate) * EXAMPLE_COUNT
                    if ops + verify_ops > op_budget:
                        return None, ops, "op_cap"
                    ops += verify_ops
                    if behavior_on_examples(candidate, examples) == target:
                        return candidate, ops, "solved"
    return None, ops, "exhausted"


def _predict(table: dict, first: tuple, second: tuple):
    predicted = []
    for a, b in zip(first, second):
        value = table.get((a, b))
        if value is None:
            return None
        predicted.append(value)
    return tuple(predicted)


def learned_table_solve(task: dict, model: dict, op_budget: int, max_seconds: float):
    examples = task["examples"]
    target = task["target_behavior"]
    started = time.monotonic()
    ops = 0
    if ops + N_OPS * N_MOTIFS * N_MOTIFS * EXAMPLE_COUNT > op_budget:
        return None, ops, "op_cap"
    motif_behaviors, l1_map = _build_l1_table(examples)
    ops += N_OPS * N_MOTIFS * N_MOTIFS * EXAMPLE_COUNT
    arg1 = model["arg1"]
    arg2 = model["arg2"]
    for op3 in model["usable_arg1"]:
        table3 = arg1[op3]
        for l in range(N_MOTIFS):
            if ops + EXAMPLE_COUNT > op_budget:
                return None, ops, "op_cap"
            l2_need = _predict(table3, target, motif_behaviors[l])
            ops += EXAMPLE_COUNT
            if l2_need is None:
                continue
            for op2 in model["usable_arg2"]:
                table2 = arg2[op2]
                for k in range(N_MOTIFS):
                    if ops + EXAMPLE_COUNT > op_budget:
                        return None, ops, "op_cap"
                    l1_need = _predict(table2, l2_need, motif_behaviors[k])
                    ops += EXAMPLE_COUNT
                    if l1_need is None:
                        continue
                    l1_program = l1_map.get(l1_need)
                    if l1_program is None:
                        continue
                    candidate = node(op3, node(op2, MOTIFS[k], l1_program), MOTIFS[l])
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
    reasons = {}
    for task in eval_tasks:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("wall-clock cap reached during L2 arm evaluation")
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
