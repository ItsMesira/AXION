#!/usr/bin/env python3
"""AXION-deep L1: learned decomposition from self-solved shallow tasks.

Pre-registered in L1-PRE-REGISTRATION.md. On the G0c-v2 admissible depth-3
family (plain search weak; brute-force composition useless at budget), all arms
receive the same 480,000 elementary DSL ops/task:

  C0_plain          bounded bottom-up enumeration
  C1_brute_lookup   iterative exhaustive composition (non-forcedness control)
  C2_handcoded      hand-coded inversion decomposition (headroom ceiling)
  C3_learned        same decomposition architecture, inverse ORACLE LEARNED as
                    per-operator (target, right) -> left tables from the
                    system's own solved depth-1 tasks (no formulas, no teacher)
  C4_random_tables  C3 with randomized learned-table predictions (learning control)

Primary decision (frozen): gain = C3 - C0.
  PASS iff gain >= 0.30 AND C3 >= 0.50;
  FAIL iff gain <= 0.10; else HOLD.
Setup sanity (no attribution if violated): family admissibility on fresh seeds
(plain <= 0.20, brute <= 0.10, handcoded >= 0.80) and learned-table coverage for
the family's outer ops >= 0.98 with all outer ops learned-usable.

Exit codes: 0 PASS, 1 FAIL, 3 HOLD/inconclusive/setup, 2 harness/freeze error.
Standard library only, bounded, single machine, no capability claim.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = PACKAGE_DIR.parent
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))

import l1_config as C  # noqa: E402
import deep_engine  # noqa: E402
import deep_family  # noqa: E402
import g0c_filter  # noqa: E402
import learned_decomp  # noqa: E402

PRE_REGISTRATION_PATH = PACKAGE_DIR / "L1-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-l1.json"
MANIFEST_PATHS = (
    "axion-deep/l1_config.py",
    "axion-deep/learned_decomp.py",
    "axion-deep/l1_experiment.py",
    "axion-deep/deep_family.py",
    "axion-deep/deep_engine.py",
    "axion-deep/g0c_filter.py",
    "axion-lgs/config.py",
    "axion-lgs/dsl.py",
    "axion-lgs/structured.py",
    "axion-deep/L1-PRE-REGISTRATION.md",
)
ARMS = (
    "C0_plain",
    "C1_brute_lookup",
    "C2_handcoded",
    "C3_learned",
    "C4_random_tables",
)
OUTER_OPS = tuple(deep_family.INVERTIBLE_FIRST_ARG_OPS)


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path):
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def config_snapshot(seeds) -> dict:
    return {
        "package_version": C.PACKAGE_VERSION,
        "seeds": list(seeds),
        "eval_task_count": C.EVAL_TASK_COUNT,
        "eval_op_budget": C.EVAL_OP_BUDGET,
        "eval_seconds_per_task": C.EVAL_SECONDS_PER_TASK,
        "degeneracy_filter_op_budget": C.DEGENERACY_FILTER_OP_BUDGET,
        "train_task_count": C.TRAIN_TASK_COUNT,
        "train_op_budget": C.TRAIN_OP_BUDGET,
        "train_index_start": C.TRAIN_INDEX_START,
        "required_op_coverage": C.REQUIRED_OP_COVERAGE,
        "pass_margin_over_plain": C.PASS_MARGIN_OVER_PLAIN,
        "pass_min_learned_rate": C.PASS_MIN_LEARNED_RATE,
        "fail_margin_over_plain": C.FAIL_MARGIN_OVER_PLAIN,
        "family": {
            "depth": 3,
            "program_size": 11,
            "examples": deep_family.EXAMPLE_COUNT,
            "outer_ops": list(OUTER_OPS),
        },
        "arms": list(ARMS),
    }


def freeze_integrity() -> dict:
    if not MANIFEST_PATH.is_file():
        return {"manifest_present": False, "passed": False,
                "note": "manifest absent; permitted only for --dev harness smoke runs"}
    try:
        with open(MANIFEST_PATH, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        return {"manifest_present": True, "passed": False, "error": f"{type(exc).__name__}: {exc}"}
    expected = {entry.get("path"): entry.get("sha256") for entry in manifest.get("files", [])}
    mismatches = []
    matched = 0
    for rel in MANIFEST_PATHS:
        actual = sha256_file(WORKSPACE_DIR / rel)
        wanted = expected.get(rel)
        if wanted is None or actual != wanted:
            mismatches.append({"file": rel, "expected": wanted, "actual": actual})
        else:
            matched += 1
    prereg_expected = manifest.get("pre_registration_sha256")
    prereg_actual = sha256_file(PRE_REGISTRATION_PATH)
    prereg_match = prereg_expected is not None and prereg_actual == prereg_expected
    return {
        "manifest_present": True,
        "manifest_sha256": sha256_file(MANIFEST_PATH),
        "files_checked": len(MANIFEST_PATHS),
        "files_matched": matched,
        "mismatches": mismatches,
        "pre_registration_sha256": prereg_actual,
        "pre_registration_match": prereg_match,
        "passed": not mismatches and prereg_match,
    }


def make_eval_tasks(seed: int, count: int) -> list[dict]:
    tasks = []
    for index in range(count):
        task = g0c_filter.make_admissible_task(
            seed,
            index,
            C.DEGENERACY_FILTER_OP_BUDGET,
            C.DEGENERACY_FILTER_SECONDS,
            C.MAX_GENERATION_ATTEMPTS,
            C.CANDIDATE_STRIDE,
        )
        task["index"] = index
        tasks.append(task)
    return tasks


def train_learned_model(seed: int) -> dict:
    solved = []
    attempts = 0
    started = time.monotonic()
    for offset in range(C.TRAIN_TASK_COUNT):
        index = C.TRAIN_INDEX_START + offset
        task = learned_decomp.make_depth1_task(seed, index)
        program, _ops, _reason = learned_decomp.solve_depth1_task(
            task, C.TRAIN_OP_BUDGET, C.TRAIN_SECONDS_PER_TASK
        )
        attempts += 1
        if program is not None:
            solved.append((task, program))
    model = learned_decomp.learn_inverse_tables(solved)
    model["train_seconds"] = round(time.monotonic() - started, 3)
    model["train_attempts"] = attempts
    model["train_solved"] = len(solved)
    return model


def sanity_checks(seeds, dev: bool) -> dict:
    from dsl import evaluate, program_size  # noqa: E402
    import config as base_config  # noqa: E402

    depth1_probes = [learned_decomp.make_depth1_task(seeds[0], index) for index in range(5)]
    depth1_ok = all(
        program_size(probe["program"]) == 5
        and len(probe["examples"]) == deep_family.EXAMPLE_COUNT
        for probe in depth1_probes
    )
    motif_keys = {
        tuple(evaluate(motif, x, y) for x, y in base_config.INPUT_PAIRS)
        for motif in deep_family.MOTIFS
    }
    motifs_ok = len(motif_keys) == deep_family.N_MOTIFS
    tasks = make_eval_tasks(seeds[0], 20 if dev else 50)
    distinct = len({deep_family.task_sha256(task) for task in tasks})
    return {
        "depth1_generator_ok": depth1_ok,
        "motifs_ok": motifs_ok,
        "distinct_eval_task_hashes": distinct,
        "distinct_tasks_ok": distinct == len(tasks),
        "passed": depth1_ok and motifs_ok,
    }


def evaluate_arms(seed: int, eval_tasks: list[dict], model: dict, random_model: dict, deadline: float) -> dict:
    op_budget = C.EVAL_OP_BUDGET
    seconds = C.EVAL_SECONDS_PER_TASK
    results = {}
    arm_fns = {
        "C0_plain": deep_engine.plain_solve,
        "C1_brute_lookup": deep_engine.brute_lookup_solve,
        "C2_handcoded": deep_engine.inversion_planner_solve,
        "C3_learned": lambda task, op_budget, max_seconds: learned_decomp.solve_learned(
            task, model, op_budget, max_seconds
        ),
        "C4_random_tables": lambda task, op_budget, max_seconds: learned_decomp.solve_random_tables(
            task, random_model, op_budget, max_seconds
        ),
    }
    for name in ARMS:
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during L1 arm evaluation")
        results[name] = deep_engine.evaluate_arm(eval_tasks, arm_fns[name], op_budget, seconds, deadline)
    return results


def train_model_snapshot(model: dict) -> dict:
    return {
        "train_attempts": model["train_attempts"],
        "train_solved": model["train_solved"],
        "train_seconds": model["train_seconds"],
        "usable_ops": list(model["usable_ops"]),
        "conflict_ops": list(model["conflict_ops"]),
        "coverage": {str(op): round(value, 4) for op, value in model["coverage"].items()},
        "observed_pairs": {str(op): count for op, count in model["observed_pairs"].items()},
    }


def run_l1(seeds, eval_count: int, dev: bool) -> dict:
    deadline = time.monotonic() + C.DEFAULT_CAP_SECONDS
    per_seed = {}
    totals = {name: {"tasks": 0, "solved": 0} for name in ARMS}
    setup = {"per_seed": {}, "outer_ops_ok": True, "coverage_ok": True}
    for seed in seeds:
        eval_tasks = make_eval_tasks(seed, eval_count)
        model = train_learned_model(seed)
        random_model = learned_decomp.shuffle_tables(model, seed)
        coverage = model["coverage"]
        seed_coverage = {op: coverage.get(op, 0.0) for op in OUTER_OPS}
        seed_outer_ops_usable = all(op in model["usable_ops"] for op in OUTER_OPS)
        seed_coverage_ok = all(value >= C.REQUIRED_OP_COVERAGE for value in seed_coverage.values())
        setup["per_seed"][str(seed)] = {
            "model": train_model_snapshot(model),
            "outer_op_coverage": {str(op): round(value, 4) for op, value in seed_coverage.items()},
            "outer_ops_usable": seed_outer_ops_usable,
            "coverage_ok": seed_coverage_ok,
        }
        setup["outer_ops_ok"] = setup["outer_ops_ok"] and seed_outer_ops_usable
        setup["coverage_ok"] = setup["coverage_ok"] and seed_coverage_ok
        results = evaluate_arms(seed, eval_tasks, model, random_model, deadline)
        per_seed[str(seed)] = results
        for name in ARMS:
            totals[name]["tasks"] += results[name]["tasks"]
            totals[name]["solved"] += results[name]["solved"]
    summary = {
        name: {
            "tasks": totals[name]["tasks"],
            "solved": totals[name]["solved"],
            "solve_rate": totals[name]["solved"] / totals[name]["tasks"] if totals[name]["tasks"] else 0.0,
        }
        for name in ARMS
    }
    checks = {
        "plain_hard": summary["C0_plain"]["solve_rate"] <= 0.20,
        "brute_not_forced": summary["C1_brute_lookup"]["solve_rate"] <= 0.10,
        "headroom_exists": summary["C2_handcoded"]["solve_rate"] >= 0.80,
        "table_setup_ok": setup["outer_ops_ok"] and setup["coverage_ok"],
    }
    setup["checks"] = checks
    setup["ok"] = all(checks.values())
    gain = summary["C3_learned"]["solve_rate"] - summary["C0_plain"]["solve_rate"]
    if not setup["ok"]:
        decision, status, exit_code = "setup_not_reproduced", "inconclusive", 3
    elif gain >= C.PASS_MARGIN_OVER_PLAIN and summary["C3_learned"]["solve_rate"] >= C.PASS_MIN_LEARNED_RATE:
        decision, status, exit_code = "learned_guidance_pass", "pass", 0
    elif gain <= C.FAIL_MARGIN_OVER_PLAIN:
        decision, status, exit_code = "learned_guidance_fail", "fail", 1
    else:
        decision, status, exit_code = "ambiguous_hold", "inconclusive", 3
    return {
        "per_seed": per_seed,
        "summary": summary,
        "checks": checks,
        "setup": setup,
        "learned_gain": gain,
        "learned_minus_handcoded": summary["C3_learned"]["solve_rate"] - summary["C2_handcoded"]["solve_rate"],
        "learned_minus_random": summary["C3_learned"]["solve_rate"] - summary["C4_random_tables"]["solve_rate"],
        "decision": decision,
        "status": status,
        "exit_code": exit_code,
    }


def write_report(report: dict, output_dir: Path, started_utc: str, dev: bool) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    prefix = "l1-dev" if dev else "l1"
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AXION-deep L1 learned-decomposition experiment.")
    parser.add_argument("--output-dir", default=C.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C.DEFAULT_CAP_SECONDS)
    parser.add_argument("--dev", action="store_true", help="non-confirmatory smoke on DEV_SEEDS")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    seeds = C.DEV_SEEDS if args.dev else C.EVAL_SEEDS
    eval_count = 20 if args.dev else C.EVAL_TASK_COUNT
    started_utc = iso_now()
    started = time.monotonic()
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "L1_learned_decomposition_from_self_solved_shallow_tasks",
        "package_version": C.PACKAGE_VERSION,
        "started_at_utc": started_utc,
        "status": "running",
        "decision": None,
        "dev_mode": bool(args.dev),
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "cap_seconds": float(args.cap_seconds),
            "output_dir": str(output_dir),
            "note": "Bounded pre-registered run; no capability claim; owner instruction 2026-11-10 ('just do it').",
        },
        "evidence_status": {
            "executed_by_invoker": True,
            "independently_reviewed": False,
            "runtime_monitored": False,
        },
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "numpy_used": False,
        },
        "artifacts": {
            "pre_registration_sha256": sha256_file(PRE_REGISTRATION_PATH),
            "manifest_sha256": sha256_file(MANIFEST_PATH),
            "code_sha256": {name: sha256_file(WORKSPACE_DIR / name) for name in MANIFEST_PATHS},
        },
        "freeze_integrity": None,
        "config": config_snapshot(seeds),
        "sanity": None,
        "l1": None,
        "elapsed_seconds": None,
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["freeze_integrity"] = freeze_integrity()
        if not args.dev and not report["freeze_integrity"]["passed"]:
            report["status"] = "harness_error"
            report["decision"] = "no_decision_freeze_mismatch"
            exit_code = 2
        else:
            report["sanity"] = sanity_checks(seeds, args.dev)
            if not report["sanity"]["passed"]:
                report["status"] = "harness_error"
                report["decision"] = "no_decision_sanity_failed"
                exit_code = 2
            else:
                report["l1"] = run_l1(seeds, eval_count, args.dev)
                report["status"] = report["l1"]["status"]
                report["decision"] = report["l1"]["decision"]
                exit_code = report["l1"]["exit_code"]
    except TimeoutError as exc:
        report["status"] = "incomplete"
        report["decision"] = "inconclusive_incomplete"
        report["error"] = str(exc)
        exit_code = 3
    except Exception as exc:
        report["status"] = "harness_error"
        report["decision"] = "no_decision"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        exit_code = 2

    report["elapsed_seconds"] = round(time.monotonic() - started, 3)
    report["finished_at_utc"] = iso_now()
    try:
        path = write_report(report, output_dir, started_utc, bool(args.dev))
        print(f"report: {path}")
    except OSError as exc:
        print(f"l1_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["l1"] is not None:
        rates = {name: round(entry["solve_rate"], 4) for name, entry in report["l1"]["summary"].items()}
        print(
            f"L1 decision={report['decision']} rates={rates} "
            f"learned_gain={report['l1']['learned_gain']:+.4f} "
            f"learned_minus_handcoded={report['l1']['learned_minus_handcoded']:+.4f} "
            f"setup_ok={report['l1']['setup']['ok']} elapsed={report['elapsed_seconds']:.1f}s dev={report['dev_mode']}"
        )
    else:
        print(f"L1 status={report['status']} decision={report['decision']} elapsed={report['elapsed_seconds']:.1f}s")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
