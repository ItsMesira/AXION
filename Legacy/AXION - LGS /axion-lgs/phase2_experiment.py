#!/usr/bin/env python3
"""AXION-LGS Phase-2: G0b (hardness + learnability) then E2 structured-skill screen.

Pre-registered in PHASE2-PRE-REGISTRATION.md. Two stages in one bounded run:

A) G0b gate on the redesigned structured family (motif pairs withheld):
   - hardness: plain bounded search on held-out motif-pair tasks must solve <= 0.50;
   - learnability ceiling: with the ORACLE motif library, solve rate must be >= 0.80
     (proves the hidden structure is real; this is a ceiling check, not learning).
   If either fails, stop with "G0b inadmissible" (no E2 decision).

B) E2: train only from self-solved training tasks (different motif-pair combinations),
   learn operator-order prior + macro library, then evaluate on fresh held-out
   motif-pair tasks at an equal counted budget:
     C0 plain | C1 prior-only | C2 macros-only | C3 prior+macros.
   PASS iff C3-C0 >= 0.15 and C3 >= oracle_rate - 0.15;
   FAIL iff C3-C0 <= 0.05; else HOLD.

Exit codes: 0 E2 PASS, 1 E2 FAIL, 3 G0b inadmissible / HOLD / incomplete,
2 harness error. Standard library only, bounded, no capability claim.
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

import config as BASE_CONFIG
import engine
import phase2_config as C2
import structured

PACKAGE_DIR = Path(__file__).resolve().parent
CODE_FILES = (
    "config.py",
    "dsl.py",
    "generator.py",
    "baselines.py",
    "engine.py",
    "structured.py",
    "phase2_config.py",
    "phase2_experiment.py",
)
PRE_REGISTRATION_PATH = PACKAGE_DIR / "PHASE2-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-phase2.json"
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


def config_snapshot() -> dict:
    return {
        "package_version": C2.PACKAGE_VERSION,
        "base_config_version": BASE_CONFIG.PACKAGE_VERSION,
        "seeds": list(C2.SEEDS),
        "train_task_count": C2.TRAIN_TASK_COUNT,
        "eval_task_index_start": C2.EVAL_TASK_INDEX_START,
        "eval_task_count": C2.EVAL_TASK_COUNT,
        "expert_rounds": C2.EXPERT_ROUNDS,
        "node_budget_per_task": C2.NODE_BUDGET_PER_TASK,
        "seconds_per_task": C2.SECONDS_PER_TASK,
        "macro_min_size": C2.MACRO_MIN_SIZE,
        "macro_max_size": C2.MACRO_MAX_SIZE,
        "macro_min_count": C2.MACRO_MIN_COUNT,
        "macro_max_count": C2.MACRO_MAX_COUNT,
        "g0b_max_plain_solve_rate": C2.G0B_MAX_PLAIN_SOLVE_RATE,
        "g0b_min_oracle_macro_solve_rate": C2.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
        "e2_pass_margin_over_plain": C2.E2_PASS_MARGIN_OVER_PLAIN,
        "e2_pass_max_gap_to_oracle": C2.E2_PASS_MAX_GAP_TO_ORACLE,
        "e2_fail_margin_over_plain": C2.E2_FAIL_MARGIN_OVER_PLAIN,
        "family": {
            "motifs": structured.N_MOTIFS,
            "motif_size": 2,
            "train_motif_pairs": len(structured.TRAIN_MOTIF_PAIRS),
            "eval_motif_pairs": len(structured.EVAL_MOTIF_PAIRS),
            "program_internal_nodes": 5,
            "composition_depth": 3,
            "example_count": BASE_CONFIG.EXAMPLE_COUNT,
        },
    }


def build_train_tasks(seed: int, count: int) -> list[dict]:
    return [structured.make_easy_structured_task(seed, index) for index in range(count)]


def build_eval_tasks(seed: int, count: int) -> list[dict]:
    return [
        structured.make_structured_task(
            seed, C2.EVAL_TASK_INDEX_START + offset, "g0b"
        )
        for offset in range(count)
    ]


def sanity_checks(deadline: float) -> dict:
    motifs_ok = all(
        structured.program_size(motif) == 2 for motif in structured.MOTIFS
    ) and structured.N_MOTIFS == 8
    tasks_ok = True
    if time.monotonic() < deadline:
        probe = structured.make_structured_task(C2.SEEDS[0], 0, "train")
        tasks_ok = (
            probe["program_size"] == 5
            and len(probe["examples"]) == structured.EXAMPLE_COUNT_STRUCTURED
            and 1 <= probe["program_depth"] <= 6
        )
    return {"motifs_ok": motifs_ok, "tasks_ok": tasks_ok, "passed": motifs_ok and tasks_ok}


def run_stage_a(deadline: float, dev: bool) -> dict:
    eval_count = 20 if dev else C2.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2.SECONDS_PER_TASK
    plain_tasks = 0
    plain_solved = 0
    oracle_tasks = 0
    oracle_solved = 0
    per_seed = {}
    for seed in C2.SEEDS:
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during G0b")
        plain = engine.evaluate_condition(
            eval_tasks, engine.default_op_order(), (), nodes, seconds, deadline
        )
        oracle = engine.evaluate_condition(
            eval_tasks, engine.default_op_order(), structured.MOTIFS, nodes, seconds, deadline
        )
        plain_solved += plain["solved"]; plain_tasks += plain["tasks"]
        oracle_solved += oracle["solved"]; oracle_tasks += oracle["tasks"]
        per_seed[str(seed)] = {"plain": plain, "oracle_macros": oracle}
    plain_rate = plain_solved / plain_tasks if plain_tasks else 0.0
    oracle_rate = oracle_solved / oracle_tasks if oracle_tasks else 0.0
    hardness_ok = plain_rate <= C2.G0B_MAX_PLAIN_SOLVE_RATE
    ceiling_ok = oracle_rate >= C2.G0B_MIN_ORACLE_MACRO_SOLVE_RATE
    return {
        "plain_rate": plain_rate,
        "oracle_macro_rate": oracle_rate,
        "hardness_ok": hardness_ok,
        "ceiling_ok": ceiling_ok,
        "passed": hardness_ok and ceiling_ok,
        "per_seed": per_seed,
    }


def run_e2(deadline: float, dev: bool, oracle_rate: float) -> dict:
    train_count = 200 if dev else C2.TRAIN_TASK_COUNT
    eval_count = 20 if dev else C2.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2.SECONDS_PER_TASK
    rounds = 2 if dev else C2.EXPERT_ROUNDS
    per_seed = {}
    for seed in C2.SEEDS:
        train_tasks = build_train_tasks(seed, train_count)
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during E2")
        train_started = time.monotonic()
        state = engine.train_expert_iteration(
            train_tasks,
            rounds,
            nodes,
            seconds,
            C2.MACRO_MIN_SIZE,
            C2.MACRO_MAX_SIZE,
            C2.MACRO_MIN_COUNT,
            C2.MACRO_MAX_COUNT,
            C2.OP_PRIOR_PSEUDOCOUNT,
            deadline,
        )
        train_seconds = round(time.monotonic() - train_started, 3)
        condition_inputs = {
            "C0_plain": (engine.default_op_order(), ()),
            "C1_prior_only": (state["op_order"], ()),
            "C2_macros_only": (engine.default_op_order(), state["macros"]),
            "C3_prior_macros": (state["op_order"], state["macros"]),
        }
        conditions = {}
        for name, (op_order, macros) in condition_inputs.items():
            if time.monotonic() > deadline:
                raise TimeoutError("cap reached during E2 conditions")
            conditions[name] = engine.evaluate_condition(
                eval_tasks, op_order, macros, nodes, seconds, deadline
            )
        per_seed[str(seed)] = {
            "train_seconds": train_seconds,
            "training": {
                "rounds": state["rounds"],
                "op_order": list(state["op_order"]),
                "macro_count": len(state["macros"]),
                "macro_reprs": list(state["macro_reprs"]),
                "solved_program_count": state["solved_program_count"],
            },
            "conditions": conditions,
        }
    totals = {name: {"tasks": 0, "solved": 0} for name in CONDITIONS}
    for result in per_seed.values():
        for name in CONDITIONS:
            totals[name]["tasks"] += result["conditions"][name]["tasks"]
            totals[name]["solved"] += result["conditions"][name]["solved"]
    summary = {
        name: {
            "tasks": totals[name]["tasks"],
            "solved": totals[name]["solved"],
            "solve_rate": totals[name]["solved"] / totals[name]["tasks"]
            if totals[name]["tasks"]
            else 0.0,
        }
        for name in CONDITIONS
    }
    c0 = summary["C0_plain"]["solve_rate"]
    c3 = summary["C3_prior_macros"]["solve_rate"]
    gain = c3 - c0
    if gain >= C2.E2_PASS_MARGIN_OVER_PLAIN and c3 >= oracle_rate - C2.E2_PASS_MAX_GAP_TO_ORACLE:
        decision, status, exit_code = "pass", "pass", 0
    elif gain <= C2.E2_FAIL_MARGIN_OVER_PLAIN:
        decision, status, exit_code = "fail", "fail", 1
    else:
        decision, status, exit_code = "hold_inconclusive", "inconclusive", 3
    return {
        "per_seed": per_seed,
        "summary": summary,
        "gain_c3_minus_c0": gain,
        "oracle_macro_rate": oracle_rate,
        "decision": decision,
        "status": status,
        "exit_code": exit_code,
    }


def write_report(report: dict, output_dir: Path, started_utc: str) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    path = output_dir / f"phase2-g0b-e2-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AXION-LGS G0b + E2 structured-skill screen.")
    parser.add_argument("--output-dir", default=C2.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C2.DEFAULT_CAP_SECONDS)
    parser.add_argument("--dev", action="store_true", help="tiny non-confirmatory development run")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "G0b_and_E2_structured_skill_family",
        "package_version": C2.PACKAGE_VERSION,
        "started_at_utc": started_utc,
        "status": "running",
        "decision": None,
        "dev_mode": bool(args.dev),
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "cap_seconds": float(args.cap_seconds),
            "output_dir": str(output_dir),
            "note": "Bounded pre-registered run; no capability claim; owner standing go recorded before execution.",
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
        "g0b": None,
        "e2": None,
        "elapsed_seconds": None,
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["sanity"] = sanity_checks(deadline)
        if not report["sanity"]["passed"]:
            report["status"] = "harness_error"
            report["decision"] = "no_decision_sanity_failed"
            exit_code = 2
        else:
            report["g0b"] = run_stage_a(deadline, args.dev)
            if not report["g0b"]["passed"]:
                report["status"] = "inconclusive"
                report["decision"] = "g0b_inadmissible_or_not_learnable"
                exit_code = 3
            else:
                report["e2"] = run_e2(deadline, args.dev, report["g0b"]["oracle_macro_rate"])
                report["status"] = report["e2"]["status"]
                report["decision"] = report["e2"]["decision"]
                exit_code = report["e2"]["exit_code"]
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
        path = write_report(report, output_dir, started_utc)
        print(f"report: {path}")
    except OSError as exc:
        print(f"phase2_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["g0b"] is not None:
        print(
            "G0b hardness={:.4f} (max {:.2f}) learnability_ceiling={:.4f} (min {:.2f}) passed={}".format(
                report["g0b"]["plain_rate"],
                C2.G0B_MAX_PLAIN_SOLVE_RATE,
                report["g0b"]["oracle_macro_rate"],
                C2.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
                report["g0b"]["passed"],
            )
        )
    if report["e2"] is not None:
        rates = {name: round(entry["solve_rate"], 4) for name, entry in report["e2"]["summary"].items()}
        print(
            f"E2 status={report['status']} decision={report['decision']} rates={rates} "
            f"gain={report['e2']['gain_c3_minus_c0']:+.4f}"
        )
    print(f"elapsed={report['elapsed_seconds']:.1f}s | dev={report['dev_mode']}")
    print("Reminder: structured-skill screen only; no capability or frontier claim.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
