"""Tests for doc-grounded task generation and the one-call solver."""
from __future__ import annotations

import json

from proxie.docs.cards import Card, Example
from proxie.docs.solve import (
    build_candidates,
    card_prior,
    module_namespace,
    run_task,
)
from proxie.docs.tasks import card_io_pairs, load_tasks, save_tasks, tasks_from_card
from proxie.docs.values import decode, value_key, value_key_text


def _mean_card() -> Card:
    return Card(
        id="statistics.mean",
        package="stdlib",
        module="statistics",
        qualname="mean",
        kind="function",
        signature="(data)",
        summary="Arithmetic mean.",
        examples=[
            Example(source="x = [1, 2, 3, 4]\n", want="", line=1,
                    validated=True, counted=False),
            Example(source="mean(x)\n", want="2.5\n", line=2,
                    validated=True, counted=True),
        ],
    )


def _mean_task():
    tasks = tasks_from_card(_mean_card(), max_tasks=1)
    assert len(tasks) == 1
    return tasks[0]


def test_value_key_ignores_numpy_repr_spacing() -> None:
    assert value_key_text("array([1.2, 1.2])") == value_key_text(
        "array([ 1.2,  1.2])")
    assert value_key(2.5) == "2.5"
    assert value_key_text("'a b'") != value_key_text("'ab'")


def test_task_generation_from_documented_call() -> None:
    task = _mean_task()
    assert task.reference == "mean(x)"
    assert len(task.visible) == 3
    assert len(task.hidden) == 3
    assert all(pair.inp_kind == "list[int]" for pair in task.visible)
    assert len({pair.out for pair in task.visible + task.hidden}) >= 2
    decoded = [decode(pair.inp) for pair in task.visible]
    assert all(isinstance(value, list) for value in decoded)


def test_task_roundtrip(tmp_path) -> None:
    task = _mean_task()
    path = tmp_path / "tasks.jsonl"
    save_tasks([task], path)
    restored = load_tasks(path)
    assert restored[0].id == task.id
    assert restored[0].visible[0].inp == task.visible[0].inp


def test_card_io_pairs_records_kinds() -> None:
    pairs = card_io_pairs(_mean_card())
    assert ("list[int]", "float") in pairs


def test_solver_finds_documented_call() -> None:
    card = _mean_card()
    task = _mean_task()
    cards = [card]
    candidates = build_candidates(cards)
    expressions = {candidate.expression for candidate in candidates}
    assert "statistics.mean(x)" in expressions
    modules = module_namespace(cards)
    prior = card_prior(cards, {})
    result = run_task(task, candidates, "b2", prior, modules, cap=20)
    assert result.solved
    assert result.expression == "statistics.mean(x)"


def test_identity_arm_does_not_solve_mean_task() -> None:
    card = _mean_card()
    task = _mean_task()
    candidates = build_candidates([card])
    modules = module_namespace([card])
    prior = card_prior([card], {})
    result = run_task(task, candidates, "b0", prior, modules, cap=20)
    assert not result.solved
