"""Tests for explicit evaluation pools and the chain-search ablation."""
from __future__ import annotations

from praxis import tasks as tasklib
from praxis.loop import LoopConfig, PraxisLearner


def _valid_seed(family: str, depth: int, start: int) -> int:
    for seed in range(start, start + 200):
        if tasklib.make_task(family, depth, seed) is not None:
            return seed
    raise AssertionError("no valid task seed found")


def test_eval_pool_builds_exact_buckets():
    iint_seed = _valid_seed("iint", 2, 800_000_000)
    iint_seed2 = _valid_seed("iint", 2, 800_100_000)
    str_seed = _valid_seed("str", 3, 800_200_000)
    cfg = LoopConfig(
        families=("ilist",),
        rounds=1,
        eval_pool=(("iint", 2, iint_seed), ("str", 3, str_seed),
                   ("iint", 2, iint_seed2)),
        eval_max_depth=1,
    )
    learner = PraxisLearner(cfg)
    buckets = learner.eval_sets
    assert [(b["family"], b["depth"]) for b in buckets] == [("iint", 2), ("str", 3)]
    iint_tasks = buckets[0]["tasks"]
    assert [t.seed for t in iint_tasks] == [iint_seed, iint_seed2]
    assert len(buckets[1]["tasks"]) == 1


def test_chain_search_flag_defaults_and_ablation():
    assert LoopConfig().use_chain_search is True
    frozen = PraxisLearner(LoopConfig(use_chain_search=False, families=("ilist",),
                                      rounds=1))
    assert frozen.cfg.use_chain_search is False


def test_chain_only_arm_disables_learning_but_keeps_chain():
    from experiments.common import ARMS
    assert ARMS["chain_only"]["use_chain_search"] is True
    assert ARMS["chain_only"]["use_library"] is False
    assert ARMS["frozen"]["use_chain_search"] is False


def test_eval_deterministic_uses_candidate_budget():
    seed = _valid_seed("iint", 1, 810_000_000)
    cfg = LoopConfig(
        families=("ilist",),
        rounds=1,
        eval_pool=(("iint", 1, seed),),
        eval_deterministic=True,
        eval_max_candidates=123_456,
    )
    learner = PraxisLearner(cfg)
    captured = {}

    def fake_solve(task, budget=None, max_candidates=None):
        captured["budget"] = budget
        captured["candidates"] = max_candidates
        return None, "fail", 0.0, 0, 0

    learner.solve = fake_solve
    learner.evaluate()
    assert captured["candidates"] == 123_456
    assert captured["budget"] == 60.0
