"""Tests for composition task generation and the depth-2 solver."""
from __future__ import annotations

from proxie.docs.cards import Card, Example
from proxie.docs.compose import (
    build_compose_tasks,
    load_compose_tasks,
    save_compose_tasks,
)
from proxie.docs.compose_solve import build_compose_pool, run_compose_task
from proxie.docs.solve import card_prior, module_namespace


def _numpy_card(qualname: str) -> Card:
    return Card(
        id="numpy." + qualname, package="numpy", module="numpy",
        qualname=qualname, kind="function", signature="(x)",
        summary="Fixture card.",
        examples=[
            Example(source="import numpy as np\n", want="", line=1,
                    validated=True, counted=False),
            Example(source="x = np.array([-1.2, 1.2, 2.7])\n", want="",
                    line=2, validated=True, counted=False),
            Example(source="np." + qualname + "(x)\n", want="", line=3,
                    validated=True, counted=True),
        ],
    )


def test_compose_generation_and_roundtrip(tmp_path) -> None:
    tasks, stats = build_compose_tasks(
        [_numpy_card("absolute"), _numpy_card("rint")],
        max_tasks=4, outer_tries=10)
    assert stats["templates"] >= 2
    assert tasks
    assert all(len(task.visible) == 3 and len(task.hidden) == 3
               for task in tasks)
    assert any(task.reference.count("numpy.") >= 2 for task in tasks)
    path = tmp_path / "compose.jsonl"
    save_compose_tasks(tasks, path)
    restored = load_compose_tasks(path)
    assert restored[0].reference == tasks[0].reference


def test_compose_solver_finds_chain() -> None:
    cards = [_numpy_card("absolute"), _numpy_card("rint")]
    tasks, _ = build_compose_tasks(cards, max_tasks=2, outer_tries=10)
    assert tasks
    prior = card_prior(cards, {})
    pool = build_compose_pool(cards, prior)
    modules = module_namespace(cards)
    solved = [run_compose_task(task, pool, "c2", modules, cap=200)
              for task in tasks]
    assert any(result.solved for result in solved)
