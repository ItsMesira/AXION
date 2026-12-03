"""Shared configuration for PRAXIS experiments."""
from __future__ import annotations
import json
from pathlib import Path

from praxis.loop import LoopConfig


ARMS = {
    "full": dict(use_library=True, use_memory=True, use_prior=True, use_curriculum=True,
                 dream_prob=0.25),
    "no_dream": dict(use_library=True, use_memory=True, use_prior=True, use_curriculum=True,
                     dream_prob=0.0),
    "frozen": dict(use_library=False, use_memory=False, use_prior=False, use_curriculum=False,
                   dream_prob=0.0, use_chain_search=False),
    # Learning disabled, but generic chain-composition search enabled: isolates
    # the effect of "having the learner's search procedure" from learned content.
    "chain_only": dict(use_library=False, use_memory=False, use_prior=False,
                       use_curriculum=False, dream_prob=0.0,
                       use_chain_search=True),
    "no_library": dict(use_library=False, use_memory=True, use_prior=True, use_curriculum=True,
                       dream_prob=0.0),
    "no_memory": dict(use_library=True, use_memory=False, use_prior=True, use_curriculum=True,
                      dream_prob=0.25),
    "no_prior": dict(use_library=True, use_memory=True, use_prior=False, use_curriculum=True,
                     dream_prob=0.25),
    "no_curriculum": dict(use_library=True, use_memory=True, use_prior=True, use_curriculum=False,
                          dream_prob=0.25),
}


def base_config(arm: str, seed: int = 0, rounds: int = 70,
                time_budget: float = 0.9, eval_n: int = 3,
                families=("ilist", "iagg", "ipred")) -> LoopConfig:
    """Training config.  max_depth=2 means the curriculum may only practise
    depth 1-2; deeper eval buckets test whether learning unlocks them."""
    return LoopConfig(
        families=tuple(families),
        initial_depth=1,
        max_depth=2,
        rounds=rounds,
        seed=seed,
        time_budget=time_budget,
        eval_time_budget=2.0,
        eval_max_candidates=250_000,
        eval_n=eval_n,
        eval_max_depth=4,
        eval_every=max(1, rounds // 2),
        log_every=max(1, rounds // 4),
        library_every=8,
        prior_every=25,
        **ARMS[arm],
    )


def run_dir(out: str, arm: str, seed: int) -> Path:
    d = Path(out) / f"{arm}_seed{seed}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def compact(summary: dict) -> dict:
    ev = summary["evals"]
    return {
        "config": summary["config"],
        "wall": summary["wall"],
        "n_traces": summary["n_traces"],
        "library_stats": summary.get("library_stats", {}),
        "memory_stats": summary.get("memory_stats", {}),
        "evals": [{
            "tag": e["tag"], "round": e["round"], "overall": e["overall"],
            "unlocked": e.get("unlocked", 0),
            "initial_failed_n": e.get("initial_failed_n", 0),
            "unlock_rate": e.get("unlock_rate", 0.0),
            "library_size": e["library_size"], "memory_size": e["memory_size"],
            "rows": e["rows"],
        } for e in ev],
        "rounds": summary["rounds"],
    }
