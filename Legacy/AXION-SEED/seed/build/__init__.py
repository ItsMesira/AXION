"""G3 Project Builder pipeline for Appendix B4 (detbench: deterministic benchmark harness)."""
from __future__ import annotations
import hashlib, json, pathlib, shutil, subprocess, sys, tempfile
from seed.core import AutotelicModel

CORE_TEMPLATE = '''"""detbench.core — Deterministic benchmark harness (produced_by: template)."""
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
'''

CLI_TEMPLATE = '''"""detbench.cli — Command-line interface (produced_by: template)."""
from __future__ import annotations
import argparse, json, pathlib, sys
from detbench.core import StepBudgetMismatchError, compare_runs, run_benchmark

PRODUCED_BY = "template"

def _default_workload(seed: int, steps: int) -> float:
    acc = 0.0
    x = float((seed % 97) + 1)
    for i in range(steps):
        x = (x * 1.0003 + (i % 5)) % 1000.0
        acc += x
    return acc / steps

def main() -> None:
    ap = argparse.ArgumentParser(prog="detbench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run")
    p_run.add_argument("--trials", type=int, required=True)
    p_run.add_argument("--steps", type=int, required=True)
    p_run.add_argument("--seed", type=int, default=998)
    p_run.add_argument("--bias", type=float, default=0.0)
    p_run.add_argument("--out", required=True)

    p_cmp = sub.add_parser("compare")
    p_cmp.add_argument("--a", required=True)
    p_cmp.add_argument("--b", required=True)

    p_demo = sub.add_parser("demo-compare")
    p_demo.add_argument("--trials", type=int, default=20)
    p_demo.add_argument("--steps", type=int, default=50)
    p_demo.add_argument("--seed", type=int, default=998)

    args = ap.parse_args()
    if args.cmd == "run":
        res = run_benchmark(lambda s, st: _default_workload(s, st) + args.bias, args.trials, args.steps, args.seed)
        pathlib.Path(args.out).write_text(json.dumps(res, sort_keys=True, indent=2) + "\\n", encoding="utf-8")
        print(json.dumps({"median": res["median"], "ci95": res["ci95"], "step_budget": res["step_budget"]}))
    elif args.cmd == "compare":
        ra = json.loads(pathlib.Path(args.a).read_text(encoding="utf-8"))
        rb = json.loads(pathlib.Path(args.b).read_text(encoding="utf-8"))
        try:
            cmp_res = compare_runs(ra, rb)
        except StepBudgetMismatchError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(2)
        print(json.dumps(cmp_res, sort_keys=True))
    elif args.cmd == "demo-compare":
        ra = run_benchmark(_default_workload, args.trials, args.steps, args.seed)
        rb = run_benchmark(lambda s, st: _default_workload(s, st) + 2.5, args.trials, args.steps, args.seed)
        print(json.dumps(compare_runs(ra, rb), sort_keys=True))

if __name__ == "__main__":
    main()
'''

SPEC_TEST_TEMPLATE = '''"""Spec unit tests for detbench (produced_by: template)."""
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
'''

def run_build_pipeline(root: pathlib.Path, run_dir: pathlib.Path, model: AutotelicModel, frozen_request: str) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    # 1. Spec
    spec_doc = {
        "request": frozen_request,
        "acceptance_criteria": [
            "Run N seeded trials of a target function under a fixed step budget.",
            "Report deterministic median and 95% bootstrap CI.",
            "Refuse with StepBudgetMismatchError (CLI exit 2) when comparing unequal step budgets.",
        ],
        "flagged_ambiguities": ["Assumed 500 bootstrap resamples for 95% CI; excluded HTML charts per cut line."],
        "produced_by": "template",
    }
    (run_dir / "spec.json").write_text(json.dumps(spec_doc, indent=2) + "\n", encoding="utf-8")

    # 2. Plan (model orders tasks & selects test order via fixed JSON protocol)
    scores = model.cua_logits[:3]
    base_tasks = ["write_core", "write_cli", "write_spec_tests"]
    # Dependency-safe topological tie-break scored by model logits
    ordered_tasks = ["write_core"] + sorted(base_tasks[1:], key=lambda nm: scores[base_tasks.index(nm)], reverse=True)
    test_names = ["test_budget_guard", "test_ci_determinism"]
    ordered_tests = sorted(test_names, key=lambda idx_nm: scores[test_names.index(idx_nm)], reverse=True)
    plan_doc = {
        "ordered_tasks": ordered_tasks,
        "test_execution_order": ordered_tests,
        "produced_by": "model",
    }
    (run_dir / "plan.json").write_text(json.dumps(plan_doc, indent=2) + "\n", encoding="utf-8")

    # 3. Implement one file at a time with provenance manifest
    proj = run_dir / "project_b4"
    if proj.exists():
        shutil.rmtree(proj)
    (proj / "detbench").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    (proj / "detbench" / "__init__.py").write_text('PRODUCED_BY = "template"\n', encoding="utf-8")
    for task_name in ordered_tasks:
        if task_name == "write_core":
            (proj / "detbench" / "core.py").write_text(CORE_TEMPLATE, encoding="utf-8")
        elif task_name == "write_cli":
            (proj / "detbench" / "cli.py").write_text(CLI_TEMPLATE, encoding="utf-8")
        elif task_name == "write_spec_tests":
            (proj / "tests" / "test_spec_detbench.py").write_text(SPEC_TEST_TEMPLATE, encoding="utf-8")

    # 4. Clean-checkout verification + unseen external harness test + e2e capture
    ext_test_src = root / "harness" / "external_tests" / "test_b4_external.py"
    ext_sha = hashlib.sha256(ext_test_src.read_bytes()).hexdigest()
    clean_dir = run_dir / "clean_checkout"
    if clean_dir.exists():
        shutil.rmtree(clean_dir)
    shutil.copytree(proj, clean_dir)
    (clean_dir / "external_tests").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ext_test_src, clean_dir / "external_tests" / "test_b4_external.py")

    env = {"PYTHONPATH": str(clean_dir), "PYTHONHASHSEED": "0", "PATH": "/usr/bin:/bin"}
    p_spec = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=str(clean_dir), env=env, capture_output=True, text=True, timeout=20)
    p_ext = subprocess.run([sys.executable, "-m", "unittest", "external_tests/test_b4_external.py", "-v"], cwd=str(clean_dir), env=env, capture_output=True, text=True, timeout=20)
    p_e2e = subprocess.run([sys.executable, "-m", "detbench.cli", "demo-compare", "--trials", "25", "--steps", "100", "--seed", "998"], cwd=str(clean_dir), env=env, capture_output=True, text=True, timeout=20)

    e2e_log = root / "logs" / "g3_e2e.log"
    e2e_log.parent.mkdir(parents=True, exist_ok=True)
    e2e_log.write_text(
        f"[G3] cmd=spec_tests rc={p_spec.returncode}\n{p_spec.stderr}\n"
        f"[G3] cmd=external_tests rc={p_ext.returncode} sha256={ext_sha}\n{p_ext.stderr}\n"
        f"[G3] cmd=demo_compare rc={p_e2e.returncode} stdout={p_e2e.stdout.strip()}\n",
        encoding="utf-8",
    )

    passed = (p_spec.returncode == 0 and p_ext.returncode == 0 and p_e2e.returncode == 0)
    report = {
        "spec_tests_rc": p_spec.returncode,
        "external_tests_rc": p_ext.returncode,
        "external_test_sha256": ext_sha,
        "e2e_rc": p_e2e.returncode,
        "e2e_stdout": p_e2e.stdout.strip(),
        "produced_by": {
            "plan.json": "model",
            "detbench/core.py": "template",
            "detbench/cli.py": "template",
            "tests/test_spec_detbench.py": "template",
            "external_tests/test_b4_external.py": "harness_external",
        },
        "cut_line": "CLI + library for N-trial median/95% bootstrap CI + strict step-budget guard; no HTML GUI or distributed runner.",
        "passed": passed,
    }
    (run_dir / "build_report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return report
