"""Persistent learner state.

Save/restore everything the learner accumulates: the abstraction library, the
episodic memory, the neural prior and the solved-trace corpus.  This is what
turns PRAXIS from a one-shot script into a system that keeps learning across
sessions.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Optional

from . import prims
from .library import (
    Library, Trace, _term_from_json, _term_to_json, _type_from_json,
    _type_to_json,
)
from .memory import EpisodicMemory
from .neural_prior import NeuralPrior
from .search import Problem
from .term import Lam

STATE_VERSION = 1


def problem_to_json(problem: Problem) -> dict:
    return {
        "name": problem.name,
        "input_type": _type_to_json(problem.input_type),
        "output_type": _type_to_json(problem.output_type),
        "examples": [[x, y] for x, y in problem.examples],
        "holdout": [[x, y] for x, y in problem.holdout],
        "family": problem.family,
        "depth": problem.depth,
        "meta": problem.meta,
    }


def problem_from_json(row: dict) -> Problem:
    return Problem(
        name=str(row.get("name", "")),
        input_type=_type_from_json(row["input_type"]),
        output_type=_type_from_json(row["output_type"]),
        examples=tuple((x, y) for x, y in row.get("examples", ())),
        holdout=tuple((x, y) for x, y in row.get("holdout", ())),
        family=str(row.get("family", "")),
        depth=int(row.get("depth", 0)),
        meta=dict(row.get("meta") or {}),
    )


def save_state(learner, state_dir: str | Path, meta: Optional[dict] = None) -> Path:
    """Persist a learner.  The directory is self-contained and resumable."""
    d = Path(state_dir)
    d.mkdir(parents=True, exist_ok=True)
    info = {
        "version": STATE_VERSION,
        "rounds": len(learner.rounds),
        "wall": round(getattr(learner, "t0", 0.0) and __import__("time").perf_counter() - learner.t0, 3)
        if getattr(learner, "t0", None) else None,
        "n_traces": len(learner.traces),
        "library_entries": len(learner.library.entries) if learner.library else 0,
        "memory_entries": len(learner.memory) if learner.memory else 0,
        "dreams": getattr(learner, "_dream_count", 0),
    }
    if meta:
        info.update(meta)
    (d / "meta.json").write_text(json.dumps(info, indent=1, sort_keys=True), encoding="utf-8")

    if learner.library is not None:
        learner.library.save(d / "library.json")
    if learner.memory is not None:
        learner.memory.save(d / "memory.npz")
    if getattr(learner, "_neural_prior", None) is not None and getattr(learner, "_prior_fit", False):
        learner._neural_prior.save(d / "prior.npz")
    traces = [{
        "problem": problem_to_json(t.problem),
        "program": _term_to_json(t.program),
        "family": t.family,
        "depth": t.depth,
    } for t in learner.traces]
    (d / "traces.json").write_text(json.dumps(traces), encoding="utf-8")
    (d / "summary.json").write_text(json.dumps(learner.summary(), indent=1), encoding="utf-8")
    return d


def load_state(learner, state_dir: str | Path):
    """Restore a learner in place from a directory written by save_state."""
    d = Path(state_dir)
    meta_path = d / "meta.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"no PRAXIS state at {d}")
    if learner.library is not None and (d / "library.json").exists():
        learner.library.load(d / "library.json")
    if learner.memory is not None and (d / "memory.npz").exists():
        learner.memory = EpisodicMemory()
        learner.memory.load(d / "memory.npz")
    if (d / "prior.npz").exists() and learner._neural_prior is not None:
        try:
            learner._neural_prior.load(d / "prior.npz")
        except (ValueError, KeyError):
            # The checkpoint was written with a different builtin vocabulary
            # (e.g. after primitives were added).  Keep the library, memory and
            # traces, and continue with the neutral prior instead of failing.
            learner._neural_prior = None
        else:
            learner.prior = learner._neural_prior
            learner._prior_fit = True
    if (d / "traces.json").exists():
        rows = json.loads((d / "traces.json").read_text(encoding="utf-8"))
        learner.traces = [
            Trace(problem=problem_from_json(r["problem"]),
                  program=_term_from_json(r["program"]) if not isinstance(r["program"], Lam) else r["program"],
                  family=str(r.get("family", "")),
                  depth=int(r.get("depth", 0)))
            for r in rows
        ]
    return learner


def load_learner(cfg, state_dir: str | Path, run_dir: Optional[str] = None):
    from .loop import PraxisLearner
    learner = PraxisLearner(cfg, run_dir=run_dir)
    return load_state(learner, state_dir)
