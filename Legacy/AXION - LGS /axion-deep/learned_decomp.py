"""Learned-decomposition arms for AXION-deep L1.

Self-supervised learning: the system solves its own depth-1 tasks with the
frozen bounded composition search, then harvests (op, target_i, right_i, left_i)
triples from the solved programs' structure. From these it builds a per-operator
table mapping (target value, right value) -> left value (majority vote), and
marks an operator "learned-usable" only if every observed pair is consistent
(which is exactly the invertibility property, discovered rather than hand-coded).

The learned planner uses that table as an inverse oracle in the same
decomposition architecture as the hand-coded G0c planner: level-1 composition
table + outer (op, atom) guesses + predicted sub-behaviors + verification.
Counted budget is elementary DSL operations, identical to every other arm.
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parent
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import deep_engine  # noqa: E402
import deep_family  # noqa: E402
from config import INPUT_PAIRS  # noqa: E402
from dsl import LEAF_X, LEAF_Y, OPS, evaluate, leaf, node, program_size  # noqa: E402

ALL_OPS = tuple(range(12))
EXAMPLE_COUNT = deep_family.EXAMPLE_COUNT
MOTIFS = deep_family.MOTIFS
N_MOTIFS = deep_family.N_MOTIFS


def _rng(seed: int, index: int, salt: int) -> random.Random:
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ (salt * 65_537))


def make_depth1_task(seed: int, index: int) -> dict:
    rng = _rng(seed, index, 0x11A)
    i = rng.randrange(N_MOTIFS)
    j = rng.randrange(N_MOTIFS)
    op = rng.randrange(12)
    program = node(op, MOTIFS[i], MOTIFS[j])
    rng_data = _rng(seed, index, 0x11B)
    pairs = rng_data.sample(INPUT_PAIRS, EXAMPLE_COUNT)
    target = tuple(evaluate(program, x, y) for x, y in pairs)
    examples = tuple((x, y, out) for (x, y), out in zip(pairs, target))
    return {
        "seed": seed,
        "index": index,
        "split": "train_depth1",
        "op": op,
        "program": program,
        "examples": examples,
        "target_behavior": target,
    }


def behavior_on_examples(program, examples) -> tuple:
    return tuple(evaluate(program, x, y) for x, y, _ in examples)


def solve_depth1_task(task: dict, op_budget: int, max_seconds: float):
    """Self-solve a depth-1 task with the frozen bounded composition search."""
    return deep_engine.brute_lookup_solve(task, op_budget, max_seconds, max_rounds=1)


def learn_inverse_tables(solved: list[tuple[dict, object]]) -> dict:
    """Harvest (op, target_i, right_i) -> left_i votes from self-solved programs."""
    votes: dict[int, dict[tuple[int, int], dict[int, int]]] = {op: {} for op in ALL_OPS}
    for task, program in solved:
        if program is None or program[0] != 1:
            continue
        _, op, left_prog, right_prog = program
        examples = task["examples"]
        left_behavior = behavior_on_examples(left_prog, examples)
        right_behavior = behavior_on_examples(right_prog, examples)
        target = task["target_behavior"]
        for t, w, a in zip(target, right_behavior, left_behavior):
            cell = votes[op].setdefault((t, w), {})
            cell[a] = cell.get(a, 0) + 1
    tables: dict[int, dict[tuple[int, int], int]] = {}
    usable = []
    coverage = {}
    conflict_ops = []
    for op in ALL_OPS:
        op_table = {}
        consistent = True
        for key, counts in votes[op].items():
            if len(counts) > 1:
                consistent = False
            best = max(counts, key=lambda value: (counts[value], -value))
            op_table[key] = best
        tables[op] = op_table
        coverage[op] = len(op_table) / 256.0
        if consistent and len(op_table) > 0:
            usable.append(op)
        elif not consistent:
            conflict_ops.append(op)
    return {
        "tables": tables,
        "usable_ops": usable,
        "coverage": coverage,
        "conflict_ops": conflict_ops,
        "observed_pairs": {op: len(tables[op]) for op in ALL_OPS},
    }


def shuffle_tables(model: dict, seed: int) -> dict:
    """Control: keep learned table keys/coverage but randomize the predicted left values."""
    rng = random.Random(seed)
    tables = {}
    for op, table in model["tables"].items():
        tables[op] = {key: rng.randrange(16) for key in table}
    return {
        "tables": tables,
        "usable_ops": list(model["usable_ops"]),
        "coverage": dict(model["coverage"]),
        "conflict_ops": list(model["conflict_ops"]),
        "observed_pairs": dict(model["observed_pairs"]),
    }


def _predict(table: dict, target: tuple, right: tuple):
    predicted = []
    for t, w in zip(target, right):
        value = table.get((t, w))
        if value is None:
            return None
        predicted.append(value)
    return tuple(predicted)


def table_planner_solve(task: dict, model: dict, op_budget: int, max_seconds: float):
    """Decomposition planner using learned (not hand-coded) inverse tables."""
    examples = task["examples"]
    target = task["target_behavior"]
    motif_behaviors = [behavior_on_examples(motif, examples) for motif in MOTIFS]
    tables = model["tables"]
    usable_ops = model["usable_ops"]
    started = time.monotonic()
    ops = 0

    # Level-1 composition table (search primitive, same as the hand-coded planner).
    l1_map = {}
    for op1 in ALL_OPS:
        for i in range(N_MOTIFS):
            for j in range(N_MOTIFS):
                if ops + EXAMPLE_COUNT > op_budget:
                    return None, ops, "op_cap"
                behavior = tuple(OPS[op1][1](a, b) for a, b in zip(motif_behaviors[i], motif_behaviors[j]))
                ops += EXAMPLE_COUNT
                if behavior not in l1_map:
                    l1_map[behavior] = node(op1, MOTIFS[i], MOTIFS[j])

    for op3 in usable_ops:
        table3 = tables[op3]
        for l in range(N_MOTIFS):
            right_l = motif_behaviors[l]
            if ops + EXAMPLE_COUNT > op_budget:
                return None, ops, "op_cap"
            l2_need = _predict(table3, target, right_l)
            ops += EXAMPLE_COUNT
            if l2_need is None:
                continue
            for op2 in usable_ops:
                table2 = tables[op2]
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
                    candidate = node(op3, node(op2, l1_program, MOTIFS[k]), MOTIFS[l])
                    verify_ops = program_size(candidate) * EXAMPLE_COUNT
                    if ops + verify_ops > op_budget:
                        return None, ops, "op_cap"
                    ops += verify_ops
                    if behavior_on_examples(candidate, examples) == target:
                        return candidate, ops, "solved"
    return None, ops, "exhausted"


def solve_learned(task: dict, model: dict, op_budget: int, max_seconds: float):
    return table_planner_solve(task, model, op_budget, max_seconds)


def solve_random_tables(task: dict, model: dict, op_budget: int, max_seconds: float):
    return table_planner_solve(task, model, op_budget, max_seconds)
