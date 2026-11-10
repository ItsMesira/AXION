#!/usr/bin/env python3
"""AXION-LGS Phase-1 screen E1 — expert iteration + macro library vs bounded search.

Pre-registered in PHASE1-SCREEN-PRE-REGISTRATION.md. The run is bounded,
network-free, CPU-only, standard library only, and makes no capability claim.
It asks one question: at an equal counted node budget on fresh depth-target
tasks, does guided enumeration with a learned operator-order prior + macro
library (C3) beat plain bounded enumeration (C0), the prior-only ablation (C1),
and the macro-only ablation (C2)?

Exit codes: 0 = E1 PASS, 1 = E1 FAIL, 3 = incomplete/inconclusive,
2 = harness error. Requires explicit owner authorization per project rules.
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

import baselines
import config as BASE
import engine
import generator
import phase1_config as E1C

PACKAGE_DIR = Path(__file__).resolve().parent
CODE_FILES = (
    "config.py",
    "dsl.py",
    "generator.py",
    "baselines.py",
    "phase0_gate.py",
    "engine.py",
    "phase1_config.py",
    "phase1_experiment.py",
)
PRE_REGISTRATION_PATH = PACKAGE_DIR / "PHASE1-SCREEN-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-phase1.json"
CONDITIONS = ("C0_plain", "C1_prior_only", "C2_macros_only", "C3_prior_macros")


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


def build_tasks(seed: int, start_index: int, count: int) -> list[dict]:
    return [generator.make_task(seed, start_index + offset) for offset in range(count)]


def config_snapshot() -> dict:
    return {
        "package_version": E1C.PACKAGE_VERSION,
        "base_config_version": BASE.PACKAGE_VERSION,
        "seeds": list(E1C.SEEDS),
        "train_task_count": E1C.TRAIN_TASK_COUNT,
        "eval_task_index_start": E1C.EVAL_TASK_INDEX_START,
        "eval_task_count": E1C.EVAL_TASK_COUNT,
        "expert_rounds": E1C.EXPERT_ROUNDS,
        "node_budget_per_task": E1C.NODE_BUDGET_PER_TASK,
        "seconds_per_task": E1C.SECONDS_PER_TASK,
        "macro_min_size": E1C.MACRO_MIN_SIZE,
        "macro_max_size": E1C.MACRO_MAX_SIZE,
        "macro_min_count": E1C.MACRO_MIN_COUNT,
        "macro_max_count": E1C.MACRO_MAX_COUNT,
        "op_prior_pseudocount": E1C.OP_PRIOR_PSEUDOCOUNT,
        "e1_pass_margin_over_baseline": E1C.E1_PASS_MARGIN_OVER_BASELINE,
        "e1_pass_margin_over_ablations": E1C.E1_PASS_MARGIN_OVER_ABLATIONS,
        "e1_fail_margin_over_baseline": E1C.E1_FAIL_MARGIN_OVER_BASELINE,
        "task_format": {
            "modulus": BASE.MODULUS,
            "example_count": BASE.EXAMPLE_COUNT,
            "program_internal_nodes": BASE.PROGRAM_INTERNAL_NODES,
            "min_composition_depth": BASE.MIN_COMPOSITION_DEPTH,
        },
    }


def harness_check(deadline: float) -> dict:
    """The guided plain search must solve the trivial depth-0/1 sanity tasks."""
    solved = 0
    total = 10
    for index in range(total):
        if time.monotonic() > deadline:
            return {"passed": False, "reason": "cap reached", "solved": solved, "tasks": total}
        task = generator.make_easy_task(E1C.SEEDS[0], index)
        program, _nodes, _reason = engine.guided_enumeration_solve(
            task,
            engine.default_op_order(),
            (),
            E1C.NODE_BUDGET_PER_TASK,
            E1C.SECONDS_PER_TASK,
        )
        if program is not None:
            solved += 1
    return {"passed": solved == total, "solved": solved, "tasks": total}


def run_seed(seed: int, deadline: float, dev: bool) -> dict:
    rounds = 1 if dev else E1C.EXPERT_ROUNDS
    train_count = 10 if dev else E1C.TRAIN_TASK_COUNT
    eval_count = 10 if dev else E1C.EVAL_TASK_COUNT
    nodes = 2_000 if dev else E1C.NODE_BUDGET_PER_TASK
    seconds = 0.5 if dev else E1C.SECONDS_PER_TASK

    train_tasks = build_tasks(seed, 0, train_count)
    eval_tasks = build_tasks(seed, E1C.EVAL_TASK_INDEX_START, eval_count)

    train_started = time.monotonic()
    train_state = engine.train_expert_iteration(
        train_tasks,
        rounds,
        nodes,
        seconds,
        E1C.MACRO_MIN_SIZE,
        E1C.MACRO_MAX_SIZE,
        E1C.MACRO_MIN_COUNT,
        E1C.MACRO_MAX_COUNT,
        E1C.OP_PRIOR_PSEUDOCOUNT,
        deadline,
    )
    train_seconds = round(time.monotonic() - train_started, 3)

    condition_inputs = {
        "C0_plain": (engine.default_op_order(), ()),
        "C1_prior_only": (train_state["op_order"], ()),
        "C2_macros_only": (engine.default_op_order(), train_state["macros"]),
        "C3_prior_macros": (train_state["op_order"], train_state["macros"]),
    }
    conditions = {}
    for name, (op_order, macros) in condition_inputs.items():
        if time.monotonic() > deadline:
            raise TimeoutError("wall-clock cap reached during conditions")
        conditions[name] = engine.evaluate_condition(
            eval_tasks, op_order, macros, nodes, seconds, deadline
        )
    return {
        "seed": seed,
        "train_seconds": train_seconds,
        "training": {
            "rounds": train_state["rounds"],
            "op_order": list(train_state["op_order"]),
            "operator_counts": list(train_state["operator_counts"]),
            "macro_count": len(train_state["macros"]),
            "macro_reprs": list(train_state["macro_reprs"]),
            "solved_program_count": train_state["solved_program_count"],
        },
        "conditions": conditions,
    }


def aggregate(per_seed: dict) -> dict:
    totals = {name: {"tasks": 0, "solved": 0, "nodes": 0.0} for name in CONDITIONS}
    for result in per_seed.values():
        for name in CONDITIONS:
            entry = result["conditions"][name]
            totals[name]["tasks"] += entry["tasks"]
            totals[name]["solved"] += entry["solved"]
            totals[name]["nodes"] += entry["mean_nodes"] * entry["tasks"]
    summary = {}
    for name in CONDITIONS:
        entry = totals[name]
        summary[name] = {
            "tasks": entry["tasks"],
            "solved": entry["solved"],
            "solve_rate": entry["solved"] / entry["tasks"] if entry["tasks"] else 0.0,
            "mean_nodes": entry["nodes"] / entry["tasks"] if entry["tasks"] else 0.0,
        }
    return summary


def decide(summary: dict, complete: bool, sanity: dict) -> str:
    if not complete or not sanity["passed"]:
        return "inconclusive_incomplete_or_harness_failure"
    c0 = summary["C0_plain"]["solve_rate"]
    c1 = summary["C1_prior_only"]["solve_rate"]
    c2 = summary["C2_macros_only"]["solve_rate"]
    c3 = summary["C3_prior_macros"]["solve_rate"]
    gain = c3 - c0
    ablation_gap = c3 - max(c1, c2)
    if gain >= E1C.E1_PASS_MARGIN_OVER_BASELINE and ablation_gap >= E1C.E1_PASS_MARGIN_OVER_ABLATIONS:
        return "pass"
    if gain <= E1C.E1_FAIL_MARGIN_OVER_BASELINE:
        return "fail"
    return "hold_inconclusive_marginal"


def write_report(report: dict, output_dir: Path, started_utc: str) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    path = output_dir / f"phase1-e1-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AXION-LGS Phase-1 screen E1 (expert iteration + macro library vs search)."
    )
    parser.add_argument("--output-dir", default=E1C.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=E1C.DEFAULT_CAP_SECONDS)
    parser.add_argument("--dev", action="store_true", help="tiny development run; labelled non-confirmatory")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "E1_expert_iteration_vs_search",
        "package_version": E1C.PACKAGE_VERSION,
        "started_at_utc": started_utc,
        "status": "running",
        "decision": None,
        "dev_mode": bool(args.dev),
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "cap_seconds": float(args.cap_seconds),
            "output_dir": str(output_dir),
            "note": "Bounded pre-registered run; no capability claim; owner authorization recorded before execution.",
        },
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "numpy_used": False,
        },
        "artifacts": {
            "pre_registration_sha256": sha256_file(PRE_REGISTRATION_PATH),
            "manifest_sha256": sha256_file(MANIFEST_PATH),
            "code_sha256": {name: sha256_file(PACKAGE_DIR / name) for name in CODE_FILES},
        },
        "config": config_snapshot(),
        "sanity": None,
        "per_seed": {},
        "summary": None,
        "elapsed_seconds": None,
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["sanity"] = harness_check(deadline)
        complete = True
        for seed in E1C.SEEDS:
            if time.monotonic() > deadline:
                complete = False
                break
            report["per_seed"][str(seed)] = run_seed(seed, deadline, args.dev)
        report["summary"] = aggregate(report["per_seed"])
        report["decision"] = decide(report["summary"], complete, report["sanity"])
        if report["decision"] == "pass":
            report["status"] = "pass"
            exit_code = 0
        elif report["decision"] == "fail":
            report["status"] = "fail"
            exit_code = 1
        else:
            report["status"] = "inconclusive"
            exit_code = 3
    except TimeoutError as exc:
        report["status"] = "incomplete"
        report["decision"] = "inconclusive_incomplete"
        report["error"] = str(exc)
        exit_code = 3
    except Exception as exc:  # harness error: record, make no decision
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
        print(f"phase1_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["summary"] is not None:
        rates = {name: round(entry["solve_rate"], 4) for name, entry in report["summary"].items()}
        print(f"E1 status={report['status']} decision={report['decision']} dev={report['dev_mode']}")
        print(f"rates: {rates}")
        c3 = report["summary"]["C3_prior_macros"]["solve_rate"]
        c0 = report["summary"]["C0_plain"]["solve_rate"]
        print(f"gain(C3-C0)={c3 - c0:+.4f} | sanity={report['sanity']['passed']} | elapsed={report['elapsed_seconds']:.1f}s")
    print("Reminder: E1 is a bounded screen of a lightweight mechanism; no capability claim.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
