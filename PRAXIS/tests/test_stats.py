"""Tests for praxis.stats (bootstrap CIs and paired comparisons)."""
from __future__ import annotations

import pytest

from praxis.stats import (
    bootstrap_ci, format_ci, mean, paired_bootstrap_diff, wilson_ci,
)


def test_mean():
    assert mean([]) == 0.0
    assert mean([1, 2, 3]) == 2.0
    assert mean([0.5]) == 0.5


def test_bootstrap_ci_contains_mean_and_is_ordered():
    est, lo, hi = bootstrap_ci([0.5, 0.6, 0.7, 0.8, 0.9])
    assert est == pytest.approx(0.7)
    assert lo <= est <= hi
    assert hi > lo


def test_bootstrap_ci_constant_values_collapse():
    assert bootstrap_ci([0.5] * 5) == (0.5, 0.5, 0.5)


def test_bootstrap_ci_single_value():
    assert bootstrap_ci([0.42]) == (0.42, 0.42, 0.42)


def test_bootstrap_ci_is_deterministic():
    first = bootstrap_ci([0.2, 0.4, 0.6], seed=7)
    second = bootstrap_ci([0.2, 0.4, 0.6], seed=7)
    assert first == second


def test_bootstrap_ci_empty():
    assert bootstrap_ci([]) == (0.0, 0.0, 0.0)


def test_wilson_known_interval():
    p, lo, hi = wilson_ci(5, 10)
    assert p == pytest.approx(0.5)
    assert lo == pytest.approx(0.2366, abs=2e-3)
    assert hi == pytest.approx(0.7634, abs=2e-3)


def test_wilson_boundaries():
    assert wilson_ci(0, 10)[1] == 0.0
    assert wilson_ci(10, 10)[2] == 1.0
    assert wilson_ci(0, 0) == (0.0, 0.0, 0.0)


def test_paired_bootstrap_no_difference():
    res = paired_bootstrap_diff([0.1, 0.2, 0.3], [0.1, 0.2, 0.3])
    assert res["diff"] == 0.0
    assert res["low"] == 0.0 and res["high"] == 0.0
    assert res["p"] == 1.0
    assert res["n"] == 3


def test_paired_bootstrap_clear_difference():
    res = paired_bootstrap_diff([1.0, 1.0, 1.0], [0.0, 0.0, 0.0])
    assert res["diff"] == 1.0
    assert res["low"] == 1.0 and res["high"] == 1.0
    assert res["p"] == 0.0


def test_paired_bootstrap_requires_equal_length():
    with pytest.raises(ValueError):
        paired_bootstrap_diff([1.0, 2.0], [1.0])


def test_format_ci():
    assert format_ci((0.5, 0.4, 0.6)) == "0.500 [0.400, 0.600]"
