"""Reproduce a small end-to-end PRAXIS demo and write a manifest.

Every step really executes code and checks the result; nothing is mocked:

1. natural language  -> "sum of squares" -> synthesized Python -> pytest
2. code repair       -> buggy function + failing pytest -> repaired file
3. repo repair       -> mini_ledger fixture (10 injected bugs) -> green suite
4. self-learning     -> short wake/sleep run, held-out eval before/after

The manifest plus a small markdown summary are written to runs/demo_artifact/
and can be regenerated on any machine with the same command.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python scripts/demo_artifact.py --out runs/demo_artifact --rounds 30
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import praxis
from praxis import codegen, nl, repair
from praxis.loop import LoopConfig, PraxisLearner
from praxis.repo import fix_repo


def _natural_language(out: Path) -> dict:
    started = time.perf_counter()
    # Generous budget: the demo must be reliable on a busy machine, and the
    # point is the verifiable artifact rather than a search-time record.
    program, task, _elapsed = nl.solve_text("sum of squares", budget=10.0)
    if program is None:
        program, task, _elapsed = nl.solve_text("sum of squares", budget=20.0)
    if program is None or task is None:
        return {"ok": False, "step": "natural_language",
                "error": "phrase did not parse and solve"}
    # run_python_tests imports the rendered function as "solve"; keep that
    # name so the pytest oracle checks exactly the generated source.
    source = codegen.program_to_source(
        program, func_name="solve",
        docstring="PRAXIS: ['sum of squares'].")
    (out / "programs").mkdir(parents=True, exist_ok=True)
    path = out / "programs" / "sum_of_squares.py"
    path.write_text(source, encoding="utf-8")
    verdict = codegen.run_python_tests(source, task.examples, task.holdout)
    return {
        "ok": bool(verdict["passed"]), "step": "natural_language",
        "phrase": "sum of squares", "pattern": task.pattern,
        "source": source, "pytest": verdict["passed"],
        "tests": verdict["n_tests"],
        "program": str(program),
        "elapsed": round(time.perf_counter() - started, 3),
        "artifact": str(path),
    }


def _code_repair(out: Path) -> dict:
    started = time.perf_counter()
    work = Path(tempfile.mkdtemp(prefix="praxis_demo_repair_"))
    buggy = work / "calculator.py"
    tests = work / "test_calculator.py"
    buggy.write_text(
        '"""Tiny calculator."""\n\n\n'
        "def double(value: int) -> int:\n"
        '    """Return the value doubled."""\n'
        "    return value + 1\n",
        encoding="utf-8")
    tests.write_text(
        "from calculator import double\n\n\n"
        "def test_double():\n"
        "    assert double(1) == 2\n"
        "    assert double(2) == 4\n"
        "    assert double(0) == 0\n"
        "    assert double(-1) == -2\n",
        encoding="utf-8")
    res = repair.repair_file(buggy, tests)
    fixed = buggy.read_text(encoding="utf-8")
    return {
        "ok": bool(res.repaired and "value + 1" not in fixed),
        "step": "code_repair",
        "repaired": res.repaired, "function": res.function,
        "failures": [res.failures_before, res.failures_after],
        "program": res.program,
        "fixed_source": fixed,
        "elapsed": round(time.perf_counter() - started, 3),
        "artifact": str(buggy),
    }


def _repo_repair() -> dict:
    started = time.perf_counter()
    fixture = ROOT / "experiments" / "fixtures" / "mini_ledger"
    if not fixture.is_dir():
        return {"ok": False, "step": "repo_repair",
                "error": "fixture missing"}
    res = fix_repo(fixture, max_rounds=20)
    return {
        "ok": bool(res.ok and res.failed_after == 0),
        "step": "repo_repair",
        "tests": [res.tests_before, res.tests_after],
        "failures": [res.failed_before, res.failed_after],
        "fixes": len(res.fixes),
        "modules": res.changed,
        "elapsed": res.elapsed,
        "wall": round(time.perf_counter() - started, 3),
    }


def _learning_run(rounds: int) -> dict:
    started = time.perf_counter()
    cfg = LoopConfig(
        families=("ilist", "iagg", "ipred"),
        max_depth=2,
        rounds=rounds,
        seed=0,
        time_budget=0.5,
        eval_time_budget=1.0,
        eval_max_candidates=120_000,
        eval_n=2,
        eval_max_depth=3,
        eval_every=max(1, rounds // 2),
        log_every=max(1, rounds // 2),
        library_every=max(2, rounds // 3),
        prior_every=max(3, rounds // 2),
        dream_prob=0.25,
    )
    learner = PraxisLearner(cfg)
    summary = learner.run()
    evals = summary["evals"]
    initial = evals[0]["overall"]
    final = evals[-1]["overall"]
    return {
        "ok": bool(final >= initial),
        "step": "self_learning",
        "rounds": rounds,
        "initial": initial,
        "final": final,
        "unlocked": evals[-1].get("unlocked", 0),
        "initial_failed": evals[-1].get("initial_failed_n", 0),
        "library": summary.get("library_stats", {}),
        "wall": round(time.perf_counter() - started, 2),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/demo_artifact")
    ap.add_argument("--rounds", type=int, default=30)
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    steps = [
        _natural_language(out),
        _code_repair(out),
        _repo_repair(),
        _learning_run(args.rounds),
    ]
    ok = all(step.get("ok", False) for step in steps)
    manifest = {
        "praxis_version": praxis.__version__,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "command": "python scripts/demo_artifact.py "
                   f"--out {args.out} --rounds {args.rounds}",
        "ok": ok,
        "wall": round(time.perf_counter() - started, 2),
        "steps": steps,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1),
                                       encoding="utf-8")

    fence = "```"
    lines = ["# PRAXIS demo artifact", "",
             f"PRAXIS v{praxis.__version__} — generated "
             f"{manifest['generated_at']} on {manifest['platform']}", "",
             f"Overall: **{'PASS' if ok else 'FAIL'}** "
             f"({manifest['wall']:.1f}s wall)", ""]
    for step in steps:
        mark = "PASS" if step.get("ok") else "FAIL"
        lines.append(f"## {step['step']} — {mark}")
        if step["step"] == "natural_language":
            lines += ["", fence + "python", step["source"].rstrip(), fence,
                      f"pytest: {step['tests']} assertions passed" if
                      step.get("pytest") else "pytest: FAILED", ""]
        elif step["step"] == "code_repair":
            lines += ["", f"repaired={step['repaired']}; failing tests "
                          f"{step['failures'][0]} -> {step['failures'][1]}",
                      "", fence + "python", step["fixed_source"].rstrip(),
                      fence, ""]
        elif step["step"] == "repo_repair":
            lines += ["", f"tests {step['tests'][0]} -> {step['tests'][1]} "
                          f"(passing), failures {step['failures'][0]} -> "
                          f"{step['failures'][1]}, fixed {step['fixes']} "
                          f"functions in {len(step['modules'])} modules "
                          f"({step['elapsed']:.1f}s)", ""]
        elif step["step"] == "self_learning":
            lines += ["", f"held-out solve rate {step['initial']:.3f} -> "
                          f"{step['final']:.3f} over {step['rounds']} rounds "
                          f"({step['wall']:.1f}s); library "
                          f"{step['library'].get('entries', 0)} entries", ""]
    (out / "DEMO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"demo artifact: {'PASS' if ok else 'FAIL'} -> {out}")
    for step in steps:
        print(f"  {step['step']}: {'ok' if step.get('ok') else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
