#!/usr/bin/env python3
"""AXION-LGS Phase-2D (E2d): reuse-pass ablation / guidance attribution test.

Pre-registered in PHASE2D-PRE-REGISTRATION.md. Question: does a learned
function-keyed macro library measurably improve generic bounded search on the
structured motif family **when the engine's exhaustive reuse pass is disabled** —
or is the entire E2 effect attributable to the composition table that the reuse
pass builds (which the 2026-11-10 audit showed to be structurally forced)?

Stage A) G0b gate, unchanged frozen thresholds (family admissibility):
   plain <= 0.50, oracle-motif ceiling >= 0.80. If either fails -> exit 3.

Stage B) Train per seed on 200 self-solved isolated-motif tasks with the frozen
engine (identical to E2), then evaluate on 200 fresh held-out motif-pair tasks:
  C0_plain_no_reuse        default order, no macros, reuse OFF
  C1_prior_no_reuse        learned order, no macros, reuse OFF
  C2_macros_no_reuse       default order, learned macros, reuse OFF  (primary)
  C3_prior_macros_no_reuse learned order + macros, reuse OFF
  C4_reference_table       default order, learned macros, reuse ON (E2 reference)

Primary decision (frozen): gain = C2 - C0.
  >= +0.15 -> guidance_positive (learned abstractions guide bounded search);
  <= +0.05 -> reuse_composition_only (E2 gain is the exhaustive composition step);
  else ambiguous/HOLD.
Setup sanity (pre-registered): all seeds recover 8/8 motif functions pooled and
>= 7/8 per seed; reference C4 >= 0.80; ablation search must be outcome-identical
to the frozen engine when reuse is ON on a 20-task probe. Failure => no attribution.

Exit codes: 0 guidance-positive attribution, 1 composition-only attribution,
3 ambiguous/inconclusive/setup/G0b, 2 harness or freeze-integrity error.
Standard library only, bounded, no capability claim.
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
import phase2d_config as C2D
import phase2d_engine
import structured
from dsl import evaluate, program_repr

PACKAGE_DIR = Path(__file__).resolve().parent
CODE_FILES = (
    "config.py",
    "dsl.py",
    "generator.py",
    "baselines.py",
    "engine.py",
    "structured.py",
    "phase2d_config.py",
    "phase2d_engine.py",
    "phase2d_experiment.py",
)
PRE_REGISTRATION_PATH = PACKAGE_DIR / "PHASE2D-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-phase2d.json"
CONDITIONS = (
    "C0_plain_no_reuse",
    "C1_prior_no_reuse",
    "C2_macros_no_reuse",
    "C3_prior_macros_no_reuse",
    "C4_reference_table",
)
PRIMARY_CONDITION = "C2_macros_no_reuse"
BASELINE_CONDITION = "C0_plain_no_reuse"
PROBE_TASK_COUNT = 20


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


def function_key(program) -> tuple:
    return tuple(evaluate(program, x, y) for x, y in BASE_CONFIG.INPUT_PAIRS)


def config_snapshot(seeds) -> dict:
    return {
        "package_version": C2D.PACKAGE_VERSION,
        "base_config_version": BASE_CONFIG.PACKAGE_VERSION,
        "ablation": "reuse_pass_disabled_for_test_conditions",
        "seeds": list(seeds),
        "train_task_source": "structured.make_easy_structured_task(seed, i)",
        "eval_task_source": "structured.make_structured_task(seed, 1000+o, 'g0b')",
        "train_task_count": C2D.TRAIN_TASK_COUNT,
        "eval_task_index_start": C2D.EVAL_TASK_INDEX_START,
        "eval_task_count": C2D.EVAL_TASK_COUNT,
        "expert_rounds": C2D.EXPERT_ROUNDS,
        "node_budget_per_task": C2D.NODE_BUDGET_PER_TASK,
        "seconds_per_task": C2D.SECONDS_PER_TASK,
        "macro_min_size": C2D.MACRO_MIN_SIZE,
        "macro_max_size": C2D.MACRO_MAX_SIZE,
        "macro_min_count": C2D.MACRO_MIN_COUNT,
        "macro_max_count": C2D.MACRO_MAX_COUNT,
        "g0b_max_plain_solve_rate": C2D.G0B_MAX_PLAIN_SOLVE_RATE,
        "g0b_min_oracle_macro_solve_rate": C2D.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
        "setup_required_per_seed_coverage": C2D.SETUP_REQUIRED_PER_SEED_COVERAGE,
        "setup_required_pooled_coverage": C2D.SETUP_REQUIRED_POOLED_COVERAGE,
        "setup_min_reference_reuse_rate": C2D.SETUP_MIN_REFERENCE_REUSE_RATE,
        "guidance_pass_margin": C2D.GUIDANCE_PASS_MARGIN,
        "guidance_fail_margin": C2D.GUIDANCE_FAIL_MARGIN,
        "primary_comparison": f"{PRIMARY_CONDITION} - {BASELINE_CONDITION}",
        "family": {
            "motifs": structured.N_MOTIFS,
            "motif_size": 2,
            "train_motif_pairs": len(structured.TRAIN_MOTIF_PAIRS),
            "eval_motif_pairs": len(structured.EVAL_MOTIF_PAIRS),
            "program_internal_nodes": 5,
            "composition_depth": 3,
            "example_count": structured.EXAMPLE_COUNT_STRUCTURED,
        },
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
        return {
            "manifest_present": True,
            "passed": False,
            "error": f"{type(exc).__name__}: {exc}",
        }
    expected = {}
    for entry in manifest.get("files", []):
        expected[Path(entry.get("path", "")).name] = entry.get("sha256")
    mismatches = []
    matched = 0
    for name in CODE_FILES:
        actual = sha256_file(PACKAGE_DIR / name)
        wanted = expected.get(name)
        if wanted is None or actual != wanted:
            mismatches.append({"file": name, "expected": wanted, "actual": actual})
        else:
            matched += 1
    prereg_expected = manifest.get("pre_registration_sha256")
    prereg_actual = sha256_file(PRE_REGISTRATION_PATH)
    prereg_match = prereg_expected is not None and prereg_actual == prereg_expected
    return {
        "manifest_present": True,
        "manifest_sha256": sha256_file(MANIFEST_PATH),
        "files_checked": len(CODE_FILES),
        "files_matched": matched,
        "mismatches": mismatches,
        "pre_registration_sha256": prereg_actual,
        "pre_registration_match": prereg_match,
        "passed": not mismatches and prereg_match,
    }


def build_train_tasks(seed: int, count: int) -> list[dict]:
    return [
        structured.make_easy_structured_task(seed, index) for index in range(count)
    ]


def build_eval_tasks(seed: int, count: int) -> list[dict]:
    return [
        structured.make_structured_task(
            seed, C2D.EVAL_TASK_INDEX_START + offset, "g0b"
        )
        for offset in range(count)
    ]


def macro_coverage(macros: tuple) -> dict:
    motif_index_by_key = {
        function_key(motif): index for index, motif in enumerate(structured.MOTIFS)
    }
    covered = []
    unmatched = []
    for macro in macros:
        index = motif_index_by_key.get(function_key(macro))
        if index is None:
            unmatched.append(program_repr(macro))
        else:
            covered.append(index)
    unique_covered = sorted(set(covered))
    return {
        "n_motifs": structured.N_MOTIFS,
        "covered_motif_indices": unique_covered,
        "covered_count": len(unique_covered),
        "unmatched_macro_reprs": unmatched,
    }


def sanity_checks(deadline: float, seeds) -> dict:
    motif_keys = [function_key(motif) for motif in structured.MOTIFS]
    motifs_ok = (
        all(structured.program_size(motif) == 2 for motif in structured.MOTIFS)
        and structured.N_MOTIFS == 8
        and len(set(motif_keys)) == structured.N_MOTIFS
    )
    pairs_disjoint = not (
        set(structured.TRAIN_MOTIF_PAIRS) & set(structured.EVAL_MOTIF_PAIRS)
    )
    tasks_ok = True
    if time.monotonic() < deadline:
        train_probe = structured.make_easy_structured_task(seeds[0], 0)
        eval_probe = structured.make_structured_task(
            seeds[0], C2D.EVAL_TASK_INDEX_START, "g0b"
        )
        tasks_ok = (
            train_probe["program_size"] == 2
            and eval_probe["program_size"] == 5
            and len(train_probe["examples"]) == structured.EXAMPLE_COUNT_STRUCTURED
            and len(eval_probe["examples"]) == structured.EXAMPLE_COUNT_STRUCTURED
        )
    return {
        "motifs_ok": motifs_ok,
        "motif_functions_distinct": len(set(motif_keys)) == structured.N_MOTIFS,
        "train_eval_pairs_disjoint": pairs_disjoint,
        "tasks_ok": tasks_ok,
        "passed": motifs_ok and pairs_disjoint and tasks_ok,
    }


def run_stage_a(deadline: float, dev: bool, seeds) -> dict:
    eval_count = 20 if dev else C2D.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2D.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2D.SECONDS_PER_TASK
    plain_solved = plain_tasks = oracle_solved = oracle_tasks = 0
    per_seed = {}
    for seed in seeds:
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during G0b")
        plain = engine.evaluate_condition(
            eval_tasks, engine.default_op_order(), (), nodes, seconds, deadline
        )
        oracle = engine.evaluate_condition(
            eval_tasks, engine.default_op_order(), structured.MOTIFS, nodes, seconds, deadline
        )
        plain_solved += plain["solved"]
        plain_tasks += plain["tasks"]
        oracle_solved += oracle["solved"]
        oracle_tasks += oracle["tasks"]
        per_seed[str(seed)] = {"plain": plain, "oracle_macros": oracle}
    plain_rate = plain_solved / plain_tasks if plain_tasks else 0.0
    oracle_rate = oracle_solved / oracle_tasks if oracle_tasks else 0.0
    hardness_ok = plain_rate <= C2D.G0B_MAX_PLAIN_SOLVE_RATE
    ceiling_ok = oracle_rate >= C2D.G0B_MIN_ORACLE_MACRO_SOLVE_RATE
    return {
        "plain_rate": plain_rate,
        "oracle_macro_rate": oracle_rate,
        "hardness_ok": hardness_ok,
        "ceiling_ok": ceiling_ok,
        "passed": hardness_ok and ceiling_ok,
        "per_seed": per_seed,
    }


def run_stage_b(deadline: float, dev: bool, seeds, oracle_rate: float) -> dict:
    eval_count = 20 if dev else C2D.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2D.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2D.SECONDS_PER_TASK
    rounds = 2 if dev else C2D.EXPERT_ROUNDS
    per_seed = {}
    pooled_covered = set()
    equivalence_checks = []
    for seed in seeds:
        train_tasks = build_train_tasks(seed, C2D.TRAIN_TASK_COUNT)
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during E2d")
        train_started = time.monotonic()
        state = engine.train_expert_iteration(
            train_tasks,
            rounds,
            nodes,
            seconds,
            C2D.MACRO_MIN_SIZE,
            C2D.MACRO_MAX_SIZE,
            C2D.MACRO_MIN_COUNT,
            C2D.MACRO_MAX_COUNT,
            C2D.OP_PRIOR_PSEUDOCOUNT,
            deadline,
        )
        train_seconds = round(time.monotonic() - train_started, 3)
        coverage = macro_coverage(state["macros"])
        pooled_covered.update(coverage["covered_motif_indices"])

        # Pre-registered equivalence probe: with reuse ON the ablation engine must
        # reproduce the frozen engine's solved count exactly on the same tasks.
        probe_tasks = eval_tasks[: min(PROBE_TASK_COUNT, len(eval_tasks))]
        frozen_probe = engine.evaluate_condition(
            probe_tasks,
            engine.default_op_order(),
            state["macros"],
            nodes,
            seconds,
            deadline,
        )
        variant_probe = phase2d_engine.evaluate_condition_variant(
            probe_tasks,
            engine.default_op_order(),
            state["macros"],
            nodes,
            seconds,
            deadline,
            reuse_pass=True,
        )
        equivalence_checks.append(
            {
                "seed": seed,
                "frozen_solved": frozen_probe["solved"],
                "variant_reuse_on_solved": variant_probe["solved"],
                "match": frozen_probe["solved"] == variant_probe["solved"],
            }
        )

        condition_inputs = {
            "C0_plain_no_reuse": (engine.default_op_order(), (), False),
            "C1_prior_no_reuse": (state["op_order"], (), False),
            "C2_macros_no_reuse": (engine.default_op_order(), state["macros"], False),
            "C3_prior_macros_no_reuse": (state["op_order"], state["macros"], False),
            "C4_reference_table": (engine.default_op_order(), state["macros"], True),
        }
        conditions = {}
        for name, (op_order, macros, reuse_pass) in condition_inputs.items():
            if time.monotonic() > deadline:
                raise TimeoutError("cap reached during E2d conditions")
            conditions[name] = phase2d_engine.evaluate_condition_variant(
                eval_tasks, op_order, macros, nodes, seconds, deadline, reuse_pass
            )
        per_seed[str(seed)] = {
            "train_seconds": train_seconds,
            "training": {
                "rounds": state["rounds"],
                "op_order": list(state["op_order"]),
                "macro_count": len(state["macros"]),
                "macro_reprs": list(state["macro_reprs"]),
                "solved_program_count": state["solved_program_count"],
                "coverage": coverage,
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
            "outcomes": {
                outcome: sum(
                    result["conditions"][name]["outcomes"].get(outcome, 0)
                    for result in per_seed.values()
                )
                for outcome in sorted(
                    {
                        key
                        for result in per_seed.values()
                        for key in result["conditions"][name]["outcomes"]
                    }
                )
            },
        }
        for name in CONDITIONS
    }
    setup = {
        "per_seed_coverage": {
            seed: result["training"]["coverage"]["covered_count"]
            for seed, result in per_seed.items()
        },
        "pooled_coverage": len(pooled_covered),
        "required_per_seed": C2D.SETUP_REQUIRED_PER_SEED_COVERAGE,
        "required_pooled": C2D.SETUP_REQUIRED_POOLED_COVERAGE,
        "reference_reuse_rate": summary["C4_reference_table"]["solve_rate"],
        "required_reference_reuse_rate": C2D.SETUP_MIN_REFERENCE_REUSE_RATE,
        "equivalence_checks": equivalence_checks,
        "equivalence_ok": all(check["match"] for check in equivalence_checks),
    }
    setup["coverage_ok"] = (
        all(
            count >= C2D.SETUP_REQUIRED_PER_SEED_COVERAGE
            for count in setup["per_seed_coverage"].values()
        )
        and setup["pooled_coverage"] >= C2D.SETUP_REQUIRED_POOLED_COVERAGE
    )
    setup["reference_ok"] = (
        setup["reference_reuse_rate"] >= C2D.SETUP_MIN_REFERENCE_REUSE_RATE
    )
    setup["ok"] = setup["coverage_ok"] and setup["reference_ok"]
    gain = summary[PRIMARY_CONDITION]["solve_rate"] - summary[BASELINE_CONDITION]["solve_rate"]
    reference_gap = (
        summary["C4_reference_table"]["solve_rate"]
        - summary[PRIMARY_CONDITION]["solve_rate"]
    )
    if not setup["equivalence_ok"]:
        decision, status, exit_code = "no_decision_equivalence_failed", "harness_error", 2
    elif not setup["ok"]:
        decision, status, exit_code = "setup_not_reproduced", "inconclusive", 3
    elif gain >= C2D.GUIDANCE_PASS_MARGIN:
        decision, status, exit_code = "guidance_positive", "resolved_positive", 0
    elif gain <= C2D.GUIDANCE_FAIL_MARGIN:
        decision, status, exit_code = "reuse_composition_only", "resolved_negative", 1
    else:
        decision, status, exit_code = "ambiguous_hold", "inconclusive", 3
    return {
        "per_seed": per_seed,
        "summary": summary,
        "guidance_gain": gain,
        "reuse_pass_contribution": reference_gap,
        "oracle_macro_rate": oracle_rate,
        "setup": setup,
        "decision": decision,
        "status": status,
        "exit_code": exit_code,
    }


def write_report(report: dict, output_dir: Path, started_utc: str, dev: bool) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime(
        "%Y%m%dT%H%M%SZ"
    )
    prefix = "phase2d-dev" if dev else "phase2d-g0b-e2d"
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AXION-LGS E2d reuse-pass ablation / guidance attribution test."
    )
    parser.add_argument("--output-dir", default=C2D.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C2D.DEFAULT_CAP_SECONDS)
    parser.add_argument(
        "--dev",
        action="store_true",
        help="tiny non-confirmatory development run on disjoint DEV_SEEDS",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    seeds = C2D.DEV_SEEDS if args.dev else C2D.SEEDS
    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "E2d_reuse_pass_ablation",
        "package_version": C2D.PACKAGE_VERSION,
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
                "Bounded pre-registered run; no capability claim; owner authorization "
                "recorded before execution in PHASE2D-PRE-REGISTRATION.md."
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
            "code_sha256": {name: sha256_file(PACKAGE_DIR / name) for name in CODE_FILES},
        },
        "freeze_integrity": None,
        "config": config_snapshot(seeds),
        "sanity": None,
        "g0b": None,
        "e2d": None,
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
            report["sanity"] = sanity_checks(deadline, seeds)
            if not report["sanity"]["passed"]:
                report["status"] = "harness_error"
                report["decision"] = "no_decision_sanity_failed"
                exit_code = 2
            else:
                report["g0b"] = run_stage_a(deadline, args.dev, seeds)
                if not report["g0b"]["passed"]:
                    report["status"] = "inconclusive"
                    report["decision"] = "g0b_inadmissible_or_not_learnable"
                    exit_code = 3
                else:
                    report["e2d"] = run_stage_b(
                        deadline, args.dev, seeds, report["g0b"]["oracle_macro_rate"]
                    )
                    report["status"] = report["e2d"]["status"]
                    report["decision"] = report["e2d"]["decision"]
                    exit_code = report["e2d"]["exit_code"]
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
        print(f"phase2d_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["g0b"] is not None:
        print(
            "G0b hardness={:.4f} (max {:.2f}) learnability_ceiling={:.4f} (min {:.2f}) passed={}".format(
                report["g0b"]["plain_rate"],
                C2D.G0B_MAX_PLAIN_SOLVE_RATE,
                report["g0b"]["oracle_macro_rate"],
                C2D.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
                report["g0b"]["passed"],
            )
        )
    if report["e2d"] is not None:
        rates = {
            name: round(entry["solve_rate"], 4)
            for name, entry in report["e2d"]["summary"].items()
        }
        print(
            f"E2d decision={report['decision']} rates={rates} "
            f"guidance_gain={report['e2d']['guidance_gain']:+.4f} "
            f"reuse_contribution={report['e2d']['reuse_pass_contribution']:+.4f} "
            f"setup_ok={report['e2d']['setup']['ok']} "
            f"equivalence_ok={report['e2d']['setup']['equivalence_ok']}"
        )
    print(f"elapsed={report['elapsed_seconds']:.1f}s | dev={report['dev_mode']} | seeds={list(seeds)}")
    print("Reminder: mechanism ablation only; no capability or frontier claim.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
