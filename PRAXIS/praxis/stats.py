"""Small-sample statistics for PRAXIS evidence.

The experiments use a handful of seeds, so point estimates alone are not
evidence.  This module provides the two tools the reports use:

* percentile bootstrap confidence intervals for a mean (non-parametric, works
  with 3-5 seeds, does not assume normality);
* Wilson score intervals for proportions (used for solve rates);
* a paired bootstrap for the difference between two arms measured on the same
  seeds / same held-out tasks, with a two-sided bootstrap p-value.

Everything is deterministic for a given seed.  Pure Python, no dependencies.
"""
from __future__ import annotations

import math
import random
from typing import Sequence

__all__ = [
    "mean",
    "bootstrap_ci",
    "wilson_ci",
    "paired_bootstrap_diff",
    "format_ci",
]


def mean(values: Sequence[float]) -> float:
    """Arithmetic mean of values (0.0 for an empty sequence)."""
    vals = [float(v) for v in values]
    return sum(vals) / len(vals) if vals else 0.0


def _percentile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolation percentile of an already sorted list."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_values) - 1)
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def bootstrap_ci(values: Sequence[float], level: float = 0.95,
                 n_boot: int = 10_000, seed: int = 0
                 ) -> tuple[float, float, float]:
    """Bootstrap percentile CI for the mean.

    Returns (mean, low, high).  With one value the interval collapses onto it;
    with zero values everything is 0.0.
    """
    vals = [float(v) for v in values]
    if not vals:
        return (0.0, 0.0, 0.0)
    estimate = mean(vals)
    if len(vals) == 1:
        return (estimate, estimate, estimate)
    rng = random.Random(seed)
    n = len(vals)
    means: list[float] = []
    for _ in range(n_boot):
        means.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    alpha = (1.0 - level) / 2.0
    return (estimate, _percentile(means, alpha), _percentile(means, 1.0 - alpha))


def wilson_ci(successes: int, n: int, level: float = 0.95
              ) -> tuple[float, float, float]:
    """Wilson score interval for a binomial proportion.

    Returns (p, low, high).  n == 0 gives (0.0, 0.0, 0.0).  Uses the normal
    quantile for the requested level (95% -> 1.959964).
    """
    if n <= 0:
        return (0.0, 0.0, 0.0)
    successes = max(0, min(int(successes), int(n)))
    z = {0.90: 1.644854, 0.95: 1.959964, 0.99: 2.575829}.get(
        level, 1.959964)
    p = successes / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    lo = max(0.0, centre - half)
    hi = min(1.0, centre + half)
    if lo <= 1e-12:
        lo = 0.0
    if hi >= 1.0 - 1e-12:
        hi = 1.0
    return (p, lo, hi)


def paired_bootstrap_diff(a: Sequence[float], b: Sequence[float],
                          level: float = 0.95, n_boot: int = 10_000,
                          seed: int = 0) -> dict:
    """Paired bootstrap of mean(a) - mean(b).

    Returns a dict with mean_a, mean_b, diff, low, high and a two-sided
    bootstrap p-value for diff != 0.  The two sequences must be paired and the
    same length (e.g. two arms evaluated on the same seeds).
    """
    av = [float(v) for v in a]
    bv = [float(v) for v in b]
    if len(av) != len(bv):
        raise ValueError("paired sequences must have the same length")
    if not av:
        return {"mean_a": 0.0, "mean_b": 0.0, "diff": 0.0,
                "low": 0.0, "high": 0.0, "p": 1.0, "n": 0}
    diffs = [x - y for x, y in zip(av, bv)]
    estimate = mean(diffs)
    rng = random.Random(seed)
    n = len(diffs)
    boots: list[float] = []
    for _ in range(n_boot):
        boots.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    boots.sort()
    alpha = (1.0 - level) / 2.0
    low = _percentile(boots, alpha)
    high = _percentile(boots, 1.0 - alpha)
    below = sum(1 for d in boots if d < 0.0)
    above = sum(1 for d in boots if d > 0.0)
    if below == 0 and above == 0:
        p = 1.0
    else:
        p = 2.0 * min(below, above) / len(boots)
    return {
        "mean_a": mean(av),
        "mean_b": mean(bv),
        "diff": estimate,
        "low": low,
        "high": high,
        "p": min(1.0, max(0.0, p)),
        "n": n,
    }


def format_ci(triple: tuple[float, float, float], digits: int = 3) -> str:
    """Render (estimate, low, high) as 'estimate [low, high]'."""
    m, lo, hi = triple
    return f"{m:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]"
