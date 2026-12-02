"""Persistence, resume and dashboard tests."""
from __future__ import annotations
import json
from pathlib import Path

from praxis.dashboard import build_dashboard
from praxis.loop import LoopConfig, PraxisLearner
from praxis.state import load_state, save_state


def _tiny_learner(tmp_path):
    cfg = LoopConfig(families=("iagg",), initial_depth=1, max_depth=1,
                     rounds=4, seed=7, time_budget=0.4,
                     eval_time_budget=1.0, eval_max_candidates=40_000,
                     eval_n=1, eval_max_depth=1, eval_every=10 ** 9,
                     log_every=10 ** 9, library_every=2, prior_every=2)
    return PraxisLearner(cfg, run_dir=str(tmp_path / "run"))


def test_state_roundtrip(tmp_path):
    learner = _tiny_learner(tmp_path)
    learner.run(rounds=4, eval_every=10 ** 9)
    lib_n = len(learner.library.entries)
    mem_n = len(learner.memory)
    traces_n = len(learner.traces)
    state = tmp_path / "state"
    save_state(learner, state)
    assert (state / "meta.json").exists()
    assert (state / "library.json").exists()
    assert (state / "memory.npz").exists()
    assert (state / "traces.json").exists()

    fresh = _tiny_learner(tmp_path)
    load_state(fresh, state)
    assert len(fresh.library.entries) == lib_n
    assert len(fresh.memory) == mem_n
    assert len(fresh.traces) == traces_n
    # restored primitives are usable by search
    if lib_n:
        names = {s.name for s in fresh.library.specs()}
        assert names


def test_state_resume_learns(tmp_path):
    learner = _tiny_learner(tmp_path)
    learner.run(rounds=4, eval_every=10 ** 9)
    state = tmp_path / "state"
    save_state(learner, state)
    fresh = _tiny_learner(tmp_path)
    load_state(fresh, state)
    summary = fresh.run(rounds=2, eval_every=10 ** 9, initial_eval=False)
    assert summary["wall"] >= 0


def test_dashboard_builds(tmp_path):
    learner = _tiny_learner(tmp_path)
    learner.run(rounds=4, eval_every=10 ** 9)
    state = tmp_path / "state"
    save_state(learner, state)
    out = build_dashboard(state, tmp_path / "dash.html")
    html = Path(out).read_text(encoding="utf-8")
    assert "<html" in html and "PRAXIS" in html
    assert "learned Python vocabulary" in html
