#!/usr/bin/env python3
"""AXION G0c-v2: deep-composition family admissibility gate (degeneracy-filtered).

Pre-registered in G0C2-PRE-REGISTRATION.md. Same arms, budget, and thresholds as
G0c-v1; the ONLY change is a pre-registered generation-time filter that rejects
tasks solvable by the brute-force composition arm at 4x the gate budget (v1
failed its non-forcedness arm on true functional degeneracies; see the
pre-registration for the diagnosis).

Arms (equal counted budget 480,000 elementary ops/task; library-atom behaviors
pre-computed for every arm):
  A) plain bounded enumeration            -> hardness       (threshold <= 0.20)
  B) iterative exhaustive composition     -> non-forcedness (threshold <= 0.10)
  C) hand-coded inversion planner         -> headroom       (threshold >= 0.80)

A pass only establishes family admissibility for a future, separately
pre-registered guidance-learning test. It is not a capability result.
Exit codes: 0 passed, 1 failed, 3 incomplete, 2 harness error.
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

import g0c2_config as C  # noqa: E402
import deep_engine  # noqa: E402
import deep_family  # noqa: E402
import g0c_filter  # noqa: E402

PRE_REGISTRATION_PATH = PACKAGE_DIR / "G0C2-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-g0c2.json"
MANIFEST_PATHS = (
    "axion-deep/g0c2_config.py",
    "axion-deep/g0c_filter.py",
    "axion-deep/g0c2_gate.py",
    "axion-deep/deep_family.py",
    "axion-deep/deep_engine.py",
    "axion-lgs/config.py",
    "axion-lgs/dsl.py",
    "axion-lgs/structured.py",
    "axion-deep/G0C2-PRE-REGISTRATION.md",
)
ARMS = (
    ("plain_enumeration", deep_engine.plain_solve),
    ("brute_lookup", deep_engine.brute_lookup_solve),
    ("inversion_planner", deep_engine.inversion_planner_solve),
)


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
        "family_version": "G0c-v2 (degeneracy-filtered)",
        "seeds": list(seeds),
        "eval_task_count": C.EVAL_TASK_COUNT,
        "node_budget_per_task": C.NODE_BUDGET_PER_TASK,
        "op_budget_per_task": C.OP_BUDGET_PER_TASK,
        "seconds_per_task": C.SECONDS_PER_TASK,
        "degeneracy_filter_op_budget": C.DEGENERACY_FILTER_OP_BUDGET,
        "degeneracy_filter_seconds": C.DEGENERACY_FILTER_SECONDS,
        "max_generation_attempts": C.MAX_GENERATION_ATTEMPTS,
        "candidate_stride": C.CANDIDATE_STRIDE,
        "gate_max_plain_solve_rate": C.GATE_MAX_PLAIN_SOLVE_RATE,
        "gate_min_planner_solve_rate": C.GATE_MIN_PLANNER_SOLVE_RATE,
        "gate_max_brute_lookup_solve_rate": C.GATE_MAX_BRUTE_LOOKUP_SOLVE_RATE,
        "family": {
            "depth": deep_family.DEPTH,
            "program_size": 11,
            "program_depth": 5,
            "examples": deep_family.EXAMPLE_COUNT,
            "motifs": deep_family.N_MOTIFS,
            "op1": "any of 12",
            "op2_op3": list(deep_family.INVERTIBLE_FIRST_ARG_OPS),
        },
        "arms": [name for name, _ in ARMS],
        "atom_behaviors": "pre-computed for every arm (same convention as E2 macro atoms)",
    }


def freeze_integrity() -> dict:
    if not MANIFEST_PATH.is_file():
        return {
            "manifest_present": False,
            "passed": False,
            "note": "manifest absent; permitted only for --dev harness smoke runs",
        }
    try:
        with open(MANIFEST_PATH, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        return {"manifest_present": True, "passed": False, "error": f"{type(exc).__name__}: {exc}"}
    expected = {}
    for entry in manifest.get("files", []):
        expected[entry.get("path")] = entry.get("sha256")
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


def make_eval_tasks(seed: int, count: int) -> tuple[list[dict], dict]:
    tasks = []
    attempts_total = 0
    for index in range(count):
        task = g0c_filter.make_admissible_task(
            seed,
            index,
            C.DEGENERACY_FILTER_OP_BUDGET,
            C.DEGENERACY_FILTER_SECONDS,
            C.MAX_GENERATION_ATTEMPTS,
            C.CANDIDATE_STRIDE,
        )
        attempts_total += task["filter"]["attempts"]
        task["index"] = index  # logical index after filtering
        tasks.append(task)
    stats = {
        "tasks": len(tasks),
        "generation_attempts": attempts_total,
        "rejected_degenerate_candidates": attempts_total - len(tasks),
        "degenerate_candidate_rate": (attempts_total - len(tasks)) / attempts_total
        if attempts_total
        else 0.0,
    }
    return tasks, stats


def sanity_checks(seeds, dev: bool) -> dict:
    probe_count = 5 if dev else 20
    probes = [
        g0c_filter.make_admissible_task(
            seeds[0],
            index,
            C.DEGENERACY_FILTER_OP_BUDGET,
            C.DEGENERACY_FILTER_SECONDS,
            C.MAX_GENERATION_ATTEMPTS,
            C.CANDIDATE_STRIDE,
        )
        for index in range(probe_count)
    ]
    shape_ok = all(
        probe["program_size"] == 11
        and probe["program_depth"] == 5
        and len(probe["examples"]) == deep_family.EXAMPLE_COUNT
        and probe["ops"][1] in deep_family.INVERTIBLE_FIRST_ARG_OPS
        and probe["ops"][2] in deep_family.INVERTIBLE_FIRST_ARG_OPS
        for probe in probes
    )
    from dsl import evaluate, program_size  # noqa: E402

    motif_keys = {
        tuple(evaluate(motif, x, y) for x, y in __import__("config").INPUT_PAIRS)
        for motif in deep_family.MOTIFS
    }
    motifs_ok = len(motif_keys) == deep_family.N_MOTIFS and all(
        program_size(motif) == 2 for motif in deep_family.MOTIFS
    )
    tasks, _stats = make_eval_tasks(seeds[0], 20 if dev else 100)
    distinct = len({deep_family.task_sha256(task) for task in tasks})
    return {
        "shape_ok": shape_ok,
        "motifs_ok": motifs_ok,
        "distinct_task_hashes": distinct,
        "distinct_tasks_ok": distinct == len(tasks),
        "passed": shape_ok and motifs_ok,
    }


def run_gate(seeds, eval_count: int) -> dict:
    op_budget = C.OP_BUDGET_PER_TASK
    seconds = C.SECONDS_PER_TASK
    deadline = time.monotonic() + C.DEFAULT_CAP_SECONDS
    per_seed = {}
    totals = {name: {"tasks": 0, "solved": 0} for name, _ in ARMS}
    filter_stats = {}
    started = time.monotonic()
    for seed in seeds:
        tasks, stats = make_eval_tasks(seed, eval_count)
        filter_stats[str(seed)] = stats
        per_seed[str(seed)] = {}
        for name, solve_fn in ARMS:
            if time.monotonic() > deadline:
                raise TimeoutError("cap reached during G0c-v2 arm evaluation")
            result = deep_engine.evaluate_arm(tasks, solve_fn, op_budget, seconds, deadline)
            per_seed[str(seed)][name] = result
            totals[name]["tasks"] += result["tasks"]
            totals[name]["solved"] += result["solved"]
    summary = {
        name: {
            "tasks": totals[name]["tasks"],
            "solved": totals[name]["solved"],
            "solve_rate": totals[name]["solved"] / totals[name]["tasks"]
            if totals[name]["tasks"]
            else 0.0,
        }
        for name, _ in ARMS
    }
    checks = {
        "hardness_ok": summary["plain_enumeration"]["solve_rate"] <= C.GATE_MAX_PLAIN_SOLVE_RATE,
        "headroom_ok": summary["inversion_planner"]["solve_rate"] >= C.GATE_MIN_PLANNER_SOLVE_RATE,
        "non_forcedness_ok": summary["brute_lookup"]["solve_rate"] <= C.GATE_MAX_BRUTE_LOOKUP_SOLVE_RATE,
    }
    return {
        "per_seed": per_seed,
        "summary": summary,
        "checks": checks,
        "passed": all(checks.values()),
        "filter_stats": filter_stats,
        "elapsed_arm_seconds": round(time.monotonic() - started, 3),
    }


def write_report(report: dict, output_dir: Path, started_utc: str, dev: bool) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    prefix = "g0c2-gate-dev" if dev else "g0c2-gate"
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AXION G0c-v2 deep-composition admissibility gate.")
    parser.add_argument("--output-dir", default=C.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C.DEFAULT_CAP_SECONDS)
    parser.add_argument("--dev", action="store_true", help="non-confirmatory smoke on DEV_SEEDS")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    seeds = C.DEV_SEEDS if args.dev else C.SEEDS
    eval_count = 20 if args.dev else C.EVAL_TASK_COUNT
    started_utc = iso_now()
    started = time.monotonic()
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "G0c_v2_deep_composition_admissibility_gate",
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
            "note": (
                "Bounded pre-registered gate run; no capability claim; owner instruction 2026-11-10 "
                "('go'); G0c-v1 failure and the family correction are documented in G0C2-PRE-REGISTRATION.md."
            ),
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
        "gate": None,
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
                report["gate"] = run_gate(seeds, eval_count)
                if report["gate"]["passed"]:
                    report["status"] = "gate_passed"
                    report["decision"] = "family_admissible_for_guidance_test"
                    exit_code = 0
                else:
                    report["status"] = "gate_failed"
                    report["decision"] = "family_not_admissible"
                    exit_code = 1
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
        print(f"g0c2_gate: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["gate"] is not None:
        rates = {name: round(entry["solve_rate"], 4) for name, entry in report["gate"]["summary"].items()}
        print(
            f"G0c-v2 decision={report['decision']} rates={rates} checks={report['gate']['checks']} "
            f"elapsed={report['elapsed_seconds']:.1f}s dev={report['dev_mode']}"
        )
    else:
        print(f"G0c-v2 status={report['status']} decision={report['decision']} elapsed={report['elapsed_seconds']:.1f}s")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
