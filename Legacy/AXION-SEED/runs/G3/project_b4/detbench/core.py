"""detbench.core — Deterministic benchmark harness (produced_by: template)."""
from __future__ import annotations
import random, statistics

PRODUCED_BY = "template"

class StepBudgetMismatchError(ValueError):
    """Raised when attempting to compare benchmark runs with unequal step budgets."""

def _percentile(sorted_vals: list[float], q: float) -> float:
    idx = max(0, min(len(sorted_vals) - 1, int(round(q * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]

def run_benchmark(fn, trials: int, step_budget: int, seed: int = 998) -> dict:
    if trials < 2 or step_budget < 1:
        raise ValueError("trials >= 2 and step_budget >= 1 required")
    rnd = random.Random(seed)
    trial_seeds = [rnd.randrange(1_000_000) for _ in range(trials)]
    samples = [float(fn(ts, step_budget)) for ts in trial_seeds]
    med = float(statistics.median(samples))
    boot_rnd = random.Random(seed ^ 0xBEEF)
    boot_meds = sorted(
        float(statistics.median([samples[boot_rnd.randrange(trials)] for _ in range(trials)]))
        for _ in range(500)
    )
    return {
        "trials": trials,
        "step_budget": step_budget,
        "seed": seed,
        "samples": samples,
        "median": med,
        "ci95": [_percentile(boot_meds, 0.025), _percentile(boot_meds, 0.975)],
        "produced_by": PRODUCED_BY,
    }

def compare_runs(run_a: dict, run_b: dict, seed: int = 998) -> dict:
    if int(run_a["step_budget"]) != int(run_b["step_budget"]):
        raise StepBudgetMismatchError(
            f"Refusing to compare unequal step budgets: {run_a['step_budget']} vs {run_b['step_budget']}"
        )
    sa, sb = run_a["samples"], run_b["samples"]
    if len(sa) != len(sb):
        raise ValueError("Paired trial count mismatch")
    diffs = [float(b) - float(a) for a, b in zip(sa, sb)]
    rnd = random.Random(seed)
    n = len(diffs)
    boots = sorted(float(statistics.median([diffs[rnd.randrange(n)] for _ in range(n)])) for _ in range(500))
    return {
        "step_budget": int(run_a["step_budget"]),
        "diff_median": float(statistics.median(diffs)),
        "ci95_low": _percentile(boots, 0.025),
        "ci95_high": _percentile(boots, 0.975),
    }
