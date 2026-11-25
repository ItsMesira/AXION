"""AXION-LGS Phase-1 engine v0.2 — lightweight expert iteration + macro library.

No neural networks, no pretrained weights, no teacher. The "learning" is:
  1. self-solved training tasks (verifier = DSL interpreter) are collected;
  2. operator-order prior = Laplace-smoothed operator frequencies in solved programs;
  3. macro library = frequent subtrees (size 2-4) appearing in solved programs;
  4. guided bounded enumeration re-orders operators by the learned prior and may
     use library macros as atoms.

This is intentionally a *lightweight* sketch of the LGS hypothesis: if guidance
order + reusable macros do not beat plain bounded search at equal counted
budget, the heavier policy/neural versions are not justified.
"""

from __future__ import annotations

import time

import config as BASE_CONFIG
from dsl import LEAF_X, LEAF_Y, N_OPS, OPS, evaluate, leaf, node, program_repr, program_size

# Reuse the frozen Phase-0 behavior-equivalence helper; G0 files are not modified.
from baselines import behavior_on_examples


def default_op_order() -> tuple[int, ...]:
    return tuple(range(N_OPS))


def learn_operator_counts(solved_programs) -> list[int]:
    counts = [0] * N_OPS

    def walk(program) -> None:
        if program[0] == 1:
            counts[program[1]] += 1
            walk(program[2])
            walk(program[3])

    for program in solved_programs:
        walk(program)
    return counts


def operator_order_from_counts(counts, pseudocount: float) -> tuple[int, ...]:
    """Operators sorted by descending learned frequency; ties keep DSL order."""
    return tuple(
        sorted(range(N_OPS), key=lambda index: (-(counts[index] + pseudocount), index))
    )


def _function_key(program) -> tuple:
    """Full functional identity of a program over the whole input domain (256 pairs).

    Two subprograms are the same reusable sub-skill if they compute the same
    function, independent of syntax. This fixes the E1/E2 variant-counting
    problem where behaviorally identical spellings split the frequency counts.
    """
    return tuple(evaluate(program, x, y) for x, y in BASE_CONFIG.INPUT_PAIRS)


def collect_macros(
    solved_programs,
    min_size: int,
    max_size: int,
    min_count: int,
    max_count: int,
) -> tuple:
    """Most frequent reusable sub-skills of self-solved programs (function-keyed)."""
    counts: dict[tuple, int] = {}
    programs: dict[tuple, object] = {}
    reprs: dict[tuple, str] = {}

    def walk(program) -> None:
        if program[0] == 1:
            size = program_size(program)
            if min_size <= size <= max_size:
                key = _function_key(program)
                if key not in counts:
                    counts[key] = 0
                    programs[key] = program
                    reprs[key] = program_repr(program)
                counts[key] += 1
            walk(program[2])
            walk(program[3])

    for program in solved_programs:
        walk(program)

    ranked = sorted(counts, key=lambda key: (-counts[key], reprs[key]))
    macros = []
    for key in ranked:
        if counts[key] < min_count or len(macros) >= max_count:
            break
        macros.append(programs[key])
    return tuple(macros)


def guided_enumeration_solve(
    task: dict,
    op_order: tuple[int, ...],
    macros: tuple,
    max_nodes: int,
    max_seconds: float,
):
    """Bounded bottom-up enumeration with learned op order and macro atoms.

    Semantics are unchanged from the frozen G0 enumerator: subexpressions are
    deduplicated by their behavior on the task's visible examples; success is
    exact behavior match on those examples. Returns (program|None, nodes_created, reason).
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
            return program, 0, "solved"
    for macro in macros:
        behavior = behavior_on_examples(macro, examples)
        if seed_atom(behavior, macro):
            return macro, 0, "solved"

    created = 0
    started = time.monotonic()

    # Reuse pass (v0.2.2): before generic tree enumeration, try composing
    # already-known abstractions pairwise. This is the explicit reuse step of
    # the LGS mechanism: with an oracle/learned macro library, a task whose
    # target is one operator over two known skills is solved immediately.
    for behavior_left, program_left in atoms:
        for behavior_right, program_right in atoms:
            for op_index in op_order:
                created += 1
                if created % 128 == 0 and (time.monotonic() - started) > max_seconds:
                    return None, created, "time_cap"
                if created > max_nodes:
                    return None, created, "node_cap"
                op = OPS[op_index][1]
                behavior = tuple(op(a, b) for a, b in zip(behavior_left, behavior_right))
                if behavior == target:
                    return node(op_index, program_left, program_right), created, "solved" 
    for size in range(1, BASE_CONFIG.PROGRAM_INTERNAL_NODES + 1):
        current = dict(levels[size])  # macro atoms pre-seeded at this size
        # Search-order fix (v0.2.1): try cheap behavior-pair splits before
        # expensive ones, so a budgeted search is not exhausted on a huge
        # subexpression level before reaching the informative split.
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
                            return program, created, "solved"
                        current[behavior] = program
        levels[size] = current
    return None, created, "exhausted"


def _budget_seconds(base_seconds: float, deadline: float | None) -> float:
    if deadline is None:
        return base_seconds
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("wall-clock cap reached inside engine loop")
    return max(0.01, min(base_seconds, remaining))


def train_expert_iteration(
    train_tasks: list[dict],
    rounds: int,
    max_nodes: int,
    max_seconds: float,
    macro_min_size: int,
    macro_max_size: int,
    macro_min_count: int,
    macro_max_count: int,
    pseudocount: float,
    deadline: float | None = None,
) -> dict:
    """Self-supervised training: solve own tasks, update prior + macro library."""
    solved: list = []
    operator_counts = [0] * N_OPS
    history = []
    for round_index in range(rounds):
        if round_index == 0:
            op_order = default_op_order()
            macros: tuple = ()
        else:
            op_order = operator_order_from_counts(operator_counts, pseudocount)
            macros = collect_macros(
                solved, macro_min_size, macro_max_size, macro_min_count, macro_max_count
            )
        round_solved = 0
        for task in train_tasks:
            program, _nodes, _reason = guided_enumeration_solve(
                task, op_order, macros, max_nodes, _budget_seconds(max_seconds, deadline)
            )
            if program is not None:
                solved.append(program)
                round_solved += 1
        operator_counts = learn_operator_counts(solved)
        history.append(
            {
                "round": round_index,
                "op_order": list(op_order),
                "macro_count": len(macros),
                "round_solved": round_solved,
                "total_solved": len(solved),
            }
        )
    final_order = operator_order_from_counts(operator_counts, pseudocount)
    final_macros = collect_macros(
        solved, macro_min_size, macro_max_size, macro_min_count, macro_max_count
    )
    return {
        "rounds": history,
        "operator_counts": operator_counts,
        "op_order": final_order,
        "macros": final_macros,
        "macro_reprs": [program_repr(macro) for macro in final_macros],
        "solved_program_count": len(solved),
    }


def evaluate_condition(
    eval_tasks: list[dict],
    op_order: tuple[int, ...],
    macros: tuple,
    max_nodes: int,
    max_seconds: float,
    deadline: float | None = None,
) -> dict:
    solved = 0
    nodes_total = 0
    for task in eval_tasks:
        program, nodes, _reason = guided_enumeration_solve(
            task, op_order, macros, max_nodes, _budget_seconds(max_seconds, deadline)
        )
        if program is not None:
            solved += 1
        nodes_total += nodes
    return {
        "tasks": len(eval_tasks),
        "solved": solved,
        "solve_rate": solved / len(eval_tasks) if eval_tasks else 0.0,
        "mean_nodes": nodes_total / len(eval_tasks) if eval_tasks else 0.0,
    }
