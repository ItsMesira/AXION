#!/usr/bin/env python3
"""AXION-LGS Phase-0b — G0 admissibility gate (PREPARED, NOT RUN).

This script answers exactly one question before any engine work:

    Is the LGS task family hard enough for bounded search that a learning
    result could be meaningful?

It generates 3 seeds x 200 fresh depth-target tasks, runs three baselines
(trivial hand rule, uniform random search, bounded behavioral enumeration),
and applies the frozen G0 decision rule from PRE-REGISTRATION.md.

EXECUTION GATE: running this requires explicit owner authorization naming the
interpreter, a hard wall-clock cap, and an output directory. It performs no
learning, trains nothing, makes no capability claim, and must not be tuned
after results are seen.

Exit codes: 0 = admissible (proceed to Phase 1 candidate design), 1 = inadmissible
(redesign/stop), 3 = incomplete (time cap / interrupted; inconclusive),
2 = harness error (no decision).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import baselines
import config as C
import dsl
import generator

PACKAGE_DIR = Path(__file__).resolve().parent
CODE_FILES = ("config.py", "dsl.py", "generator.py", "baselines.py", "phase0_gate.py")
PRE_REGISTRATION_PATH = PACKAGE_DIR / "PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest.json"


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def config_snapshot() -> dict:
    return {
        "package_version": C.PACKAGE_VERSION,
        "modulus": C.MODULUS,
        "observation_count": C.OBSERVATION_COUNT,
        "probe_count": C.PROBE_COUNT,
        "example_count": C.EXAMPLE_COUNT,
        "program_internal_nodes": C.PROGRAM_INTERNAL_NODES,
        "min_composition_depth": C.MIN_COMPOSITION_DEPTH,
        "gate_seeds": list(C.GATE_SEEDS),
        "tasks_per_seed": C.TASKS_PER_SEED,
        "easy_sanity_tasks": C.EASY_SANITY_TASKS,
        "easy_sanity_min_trivial_rate": C.EASY_SANITY_MIN_TRIVIAL_RATE,
        "easy_sanity_min_enumeration_rate": C.EASY_SANITY_MIN_ENUMERATION_RATE,
        "enum_max_nodes_per_task": C.ENUM_MAX_NODES_PER_TASK,
        "enum_max_seconds_per_task": C.ENUM_MAX_SECONDS_PER_TASK,
        "random_max_samples_per_task": C.RANDOM_MAX_SAMPLES_PER_TASK,
        "g0_max_enumeration_solve_rate": C.G0_MAX_ENUMERATION_SOLVE_RATE,
        "g0_max_enumeration_seed_rate": C.G0_MAX_ENUMERATION_SEED_RATE,
        "g0_max_random_solve_rate": C.G0_MAX_RANDOM_SOLVE_RATE,
        "g0_max_trivial_solve_rate": C.G0_MAX_TRIVIAL_SOLVE_RATE,
        "dsl_ops": list(dsl.OP_NAMES),
    }


def run_easy_sanity(deadline: float) -> dict:
    """Harness sanity: trivial/select baselines must solve depth-0/1 tasks."""
    total = C.EASY_SANITY_TASKS
    trivial_solved = 0
    enumeration_solved = 0
    completed = 0
    for index in range(total):
        if time.monotonic() > deadline:
            break
        task = generator.make_easy_task(C.GATE_SEEDS[0], index)
        if baselines.trivial_solve(task) is not None:
            trivial_solved += 1
        budget = min(C.ENUM_MAX_SECONDS_PER_TASK, max(0.01, deadline - time.monotonic()))
        program, _nodes, _reason = baselines.enumeration_solve(task, C.ENUM_MAX_NODES_PER_TASK, budget)
        if program is not None:
            enumeration_solved += 1
        completed += 1
    trivial_rate = trivial_solved / completed if completed else 0.0
    enumeration_rate = enumeration_solved / completed if completed else 0.0
    passed = (
        completed == total
        and trivial_rate >= C.EASY_SANITY_MIN_TRIVIAL_RATE
        and enumeration_rate >= C.EASY_SANITY_MIN_ENUMERATION_RATE
    )
    return {
        "tasks": total,
        "completed": completed,
        "trivial_solved": trivial_solved,
        "enumeration_solved": enumeration_solved,
        "trivial_rate": trivial_rate,
        "enumeration_rate": enumeration_rate,
        "passed": passed,
    }


def _rates(rows: list[dict]) -> dict:
    total = len(rows)
    if total == 0:
        return {
            "tasks": 0,
            "enumeration_rate": 0.0,
            "random_rate": 0.0,
            "trivial_rate": 0.0,
            "mean_enumeration_nodes": 0.0,
        }
    enumeration_rate = sum(1 for row in rows if row["enumeration_solved"]) / total
    random_rate = sum(1 for row in rows if row["random_solved"]) / total
    trivial_rate = sum(1 for row in rows if row["trivial_solved"]) / total
    mean_nodes = sum(row["enumeration_nodes"] for row in rows) / total
    return {
        "tasks": total,
        "enumeration_rate": enumeration_rate,
        "random_rate": random_rate,
        "trivial_rate": trivial_rate,
        "mean_enumeration_nodes": mean_nodes,
    }


def run_gate(deadline: float) -> dict:
    per_seed: dict[int, list[dict]] = {}
    incomplete = False
    interrupted_reason = None
    for seed in C.GATE_SEEDS:
        rows: list[dict] = []
        for index in range(C.TASKS_PER_SEED):
            if time.monotonic() > deadline:
                incomplete = True
                interrupted_reason = f"wall-clock cap reached before seed {seed} task {index}"
                break
            task = generator.make_task(seed, index)
            # Harness self-check: the generating program must satisfy its own examples.
            if not baselines.is_solution(task["program"], task):
                raise RuntimeError(f"generator produced inconsistent task seed={seed} index={index}")
            trivial_solved = baselines.trivial_solve(task) is not None
            budget = min(C.ENUM_MAX_SECONDS_PER_TASK, max(0.0, deadline - time.monotonic()))
            enum_program, enum_nodes, enum_reason = baselines.enumeration_solve(
                task, C.ENUM_MAX_NODES_PER_TASK, budget
            )
            rng = random.Random((seed * 1_000_003) ^ (index * 9_176) ^ 0x5EED)
            random_solved = (
                baselines.random_search_solve(task, rng, C.RANDOM_MAX_SAMPLES_PER_TASK)
                is not None
            )
            rows.append(
                {
                    "seed": seed,
                    "index": index,
                    "task_sha256": generator.task_sha256(task),
                    "trivial_solved": trivial_solved,
                    "enumeration_solved": enum_program is not None,
                    "enumeration_nodes": enum_nodes,
                    "enumeration_stop": enum_reason,
                    "random_solved": random_solved,
                }
            )
            if time.monotonic() > deadline:
                incomplete = True
                interrupted_reason = f"wall-clock cap reached after seed {seed} task {index}"
                break
        per_seed[seed] = rows
        if incomplete:
            break

    all_rows = [row for rows in per_seed.values() for row in rows]
    pooled = _rates(all_rows)
    seed_rates = {str(seed): _rates(per_seed.get(seed, [])) for seed in C.GATE_SEEDS}
    max_seed_enumeration = max(
        (rate["enumeration_rate"] for rate in seed_rates.values()), default=0.0
    )
    expected_tasks = len(C.GATE_SEEDS) * C.TASKS_PER_SEED
    complete = not incomplete and len(all_rows) == expected_tasks
    return {
        "per_seed": seed_rates,
        "pooled": pooled,
        "max_seed_enumeration_rate": max_seed_enumeration,
        "expected_tasks": expected_tasks,
        "completed_tasks": len(all_rows),
        "complete": complete,
        "interrupted_reason": interrupted_reason,
    }


def decide(report: dict) -> str:
    """Apply the frozen G0 rule; returns a decision string."""
    sanity = report["sanity"]
    gate = report["gate"]
    if not gate["complete"]:
        return "inconclusive_incomplete"
    if not sanity["passed"]:
        return "inconclusive_harness_sanity_failed"
    pooled = gate["pooled"]
    admissible = (
        pooled["enumeration_rate"] < C.G0_MAX_ENUMERATION_SOLVE_RATE
        and gate["max_seed_enumeration_rate"] < C.G0_MAX_ENUMERATION_SEED_RATE
        and pooled["random_rate"] < C.G0_MAX_RANDOM_SOLVE_RATE
        and pooled["trivial_rate"] < C.G0_MAX_TRIVIAL_SOLVE_RATE
    )
    return "admissible_proceed_phase1" if admissible else "inadmissible_redesign_or_stop"


def write_report(report: dict, output_dir: Path, started_utc: str) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    path = output_dir / f"phase0-gate-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AXION-LGS G0 admissibility gate (requires owner authorization)."
    )
    parser.add_argument(
        "--output-dir",
        default=C.DEFAULT_OUTPUT_DIR,
        help=f"Isolated directory for the single JSON report (default: {C.DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--cap-seconds",
        type=float,
        default=C.DEFAULT_CAP_SECONDS,
        help=f"Hard wall-clock cap in seconds (default {C.DEFAULT_CAP_SECONDS:.0f}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "gate": "G0_admissibility",
        "package_version": C.PACKAGE_VERSION,
        "started_at_utc": started_utc,
        "status": "running",
        "decision": None,
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "cap_seconds": float(args.cap_seconds),
            "output_dir": str(output_dir),
            "note": "Run only under explicit owner authorization naming interpreter, cap, and output dir.",
        },
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "interpreter": sys.executable,
            "numpy_used": False,
        },
        "artifacts": {
            "pre_registration_sha256": sha256_file(PRE_REGISTRATION_PATH),
            "manifest_sha256": sha256_file(MANIFEST_PATH),
            "code_sha256": {name: sha256_file(PACKAGE_DIR / name) for name in CODE_FILES},
        },
        "config": config_snapshot(),
        "sanity": None,
        "gate": None,
        "elapsed_seconds": None,
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["sanity"] = run_easy_sanity(deadline)
        report["gate"] = run_gate(deadline)
        report["decision"] = decide(report)
        if report["decision"] == "admissible_proceed_phase1":
            report["status"] = "pass"
            exit_code = 0
        elif report["decision"] == "inadmissible_redesign_or_stop":
            report["status"] = "fail"
            exit_code = 1
        else:
            report["status"] = "incomplete"
            exit_code = 3
    except Exception as exc:  # harness error: record and make no decision
        report["status"] = "harness_error"
        report["decision"] = "no_decision"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        exit_code = 2

    report["elapsed_seconds"] = round(time.monotonic() - started, 3)
    report["finished_at_utc"] = iso_now()

    try:
        path = write_report(report, output_dir, started_utc)
        print(f"report: {path}")
    except OSError as exc:
        print(f"phase0_gate: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["status"] in ("pass", "fail", "incomplete"):
        pooled = report["gate"]["pooled"]
        print(
            "G0 status={status} decision={decision} tasks={done}/{expected} "
            "enumeration={enum:.3f} (worst seed {worst:.3f}) random={rand:.3f} "
            "trivial={triv:.3f} sanity={sanity}".format(
                status=report["status"],
                decision=report["decision"],
                done=report["gate"]["completed_tasks"],
                expected=report["gate"]["expected_tasks"],
                enum=pooled["enumeration_rate"],
                worst=report["gate"]["max_seed_enumeration_rate"],
                rand=pooled["random_rate"],
                triv=pooled["trivial_rate"],
                sanity="pass" if report["sanity"]["passed"] else "FAIL",
            )
        )
        print(f"elapsed: {report['elapsed_seconds']:.1f}s / cap {args.cap_seconds:.0f}s")
    print("Reminder: G0 only; no learning or capability claim is produced by this run.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
