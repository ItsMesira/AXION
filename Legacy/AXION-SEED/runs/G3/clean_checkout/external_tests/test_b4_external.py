"""Unseen harness-provided external test for G3 Request B4 (detbench). Hashed in harness.lock."""
import json, subprocess, sys, tempfile, unittest, pathlib

class ExternalDetbenchTests(unittest.TestCase):
    def test_refuses_mismatched_step_budgets(self) -> None:
        from detbench.core import run_benchmark, compare_runs, StepBudgetMismatchError
        r1 = run_benchmark(fn=lambda s, steps: sum((s + i) % 7 for i in range(steps)), trials=12, step_budget=50, seed=101)
        r2 = run_benchmark(fn=lambda s, steps: sum((s + i) % 7 for i in range(steps)), trials=12, step_budget=80, seed=101)
        with self.assertRaises(StepBudgetMismatchError):
            compare_runs(r1, r2)

    def test_deterministic_median_and_ci_replay(self) -> None:
        from detbench.core import run_benchmark, compare_runs
        fn_a = lambda s, steps: float((s % 13) + 0.01 * steps)
        fn_b = lambda s, steps: float((s % 13) + 5.0 + 0.01 * steps)
        a1 = run_benchmark(fn=fn_a, trials=20, step_budget=40, seed=777)
        a2 = run_benchmark(fn=fn_a, trials=20, step_budget=40, seed=777)
        self.assertEqual(a1["median"], a2["median"])
        self.assertEqual(a1["ci95"], a2["ci95"])
        b1 = run_benchmark(fn=fn_b, trials=20, step_budget=40, seed=777)
        cmp_res = compare_runs(a1, b1)
        self.assertAlmostEqual(cmp_res["diff_median"], 5.0, places=6)
        self.assertGreater(cmp_res["ci95_low"], 4.9)

    def test_cli_mismatch_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p1 = pathlib.Path(td) / "a.json"
            p2 = pathlib.Path(td) / "b.json"
            subprocess.run([sys.executable, "-m", "detbench.cli", "run", "--trials", "10", "--steps", "25", "--seed", "5", "--out", str(p1)], check=True)
            subprocess.run([sys.executable, "-m", "detbench.cli", "run", "--trials", "10", "--steps", "30", "--seed", "5", "--out", str(p2)], check=True)
            bad = subprocess.run([sys.executable, "-m", "detbench.cli", "compare", "--a", str(p1), "--b", str(p2)], capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            ok_out = json.loads(p1.read_text(encoding="utf-8"))
            self.assertEqual(ok_out["step_budget"], 25)

if __name__ == "__main__":
    unittest.main()
