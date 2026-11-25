"""Spec unit tests for detbench (produced_by: template)."""
import unittest
from detbench.core import StepBudgetMismatchError, compare_runs, run_benchmark

PRODUCED_BY = "template"

class SpecDetbenchTests(unittest.TestCase):
    def test_budget_guard(self) -> None:
        a = run_benchmark(lambda s, st: float(s % 5), trials=10, step_budget=20, seed=1)
        b = run_benchmark(lambda s, st: float(s % 5), trials=10, step_budget=21, seed=1)
        with self.assertRaises(StepBudgetMismatchError):
            compare_runs(a, b)

    def test_ci_determinism(self) -> None:
        a = run_benchmark(lambda s, st: float(s % 11 + st), trials=16, step_budget=30, seed=42)
        b = run_benchmark(lambda s, st: float(s % 11 + st), trials=16, step_budget=30, seed=42)
        self.assertEqual(a["samples"], b["samples"])
        self.assertEqual(a["ci95"], b["ci95"])

if __name__ == "__main__":
    unittest.main()
