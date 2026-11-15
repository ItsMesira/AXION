#!/usr/bin/env python3
"""AXION-LGS Phase-2C (E2c): composition-only curriculum transfer test.

Pre-registered in PHASE2C-PRE-REGISTRATION.md. Question: can the same bounded,
self-supervised expert-iteration mechanism bootstrap its function-keyed macro
library from **composed train-split tasks only** (no isolated-motif curriculum),
and still transfer to held-out motif-pair compositions at an equal budget?

Stage A) G0b gate on the same structured family, unchanged frozen thresholds:
   - hardness: plain bounded search on held-out motif-pair tasks must solve <= 0.50;
   - learnability ceiling: with the ORACLE motif library solve rate must be >= 0.80.
   If either fails -> G0b inadmissible, no E2c decision (exit 3).

Stage B) E2c: train only on 200 composed TRAIN-split tasks per seed (the grammar
   is op_root(motif_i, motif_j) over the 43 training pairs; never an isolated
   motif), learn operator-order prior + macro library, then evaluate on 200
   fresh held-out-pair tasks per seed:
     C0 plain | C1 prior-only | C2 macros-only | C3 prior+macros.
   PASS iff C3-C0 >= 0.15 and C3 >= oracle_rate - 0.15;
   FAIL iff C3-C0 <= 0.05; else HOLD.
   Pre-registered diagnostics (not decision-relevant): how many of the 8 latent
   motif functions the learned library actually recovers, per seed.

Exit codes: 0 E2c PASS, 1 E2c FAIL, 3 G0b inadmissible / HOLD / incomplete,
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
import phase2c_config as C2C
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
    "phase2c_config.py",
    "phase2c_experiment.py",
)
PRE_REGISTRATION_PATH = PACKAGE_DIR / "PHASE2C-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-phase2c.json"
CONDITIONS = ("C0_plain", "C1_prior_only", "C2_macros_only", "C3_prior_macros")
TRAIN_PAIRS = set(structured.TRAIN_MOTIF_PAIRS)
EVAL_PAIRS = set(structured.EVAL_MOTIF_PAIRS)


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
    """Full 256-input functional identity (used only for reporting/coverage)."""
    return tuple(evaluate(program, x, y) for x, y in BASE_CONFIG.INPUT_PAIRS)


def config_snapshot() -> dict:
    return {
        "package_version": C2C.PACKAGE_VERSION,
        "base_config_version": BASE_CONFIG.PACKAGE_VERSION,
        "curriculum": C2C.CURRICULUM,
        "train_task_source": "structured.make_structured_task(seed, i, 'train')",
        "eval_task_source": "structured.make_structured_task(seed, 1000+o, 'g0b')",
        "seeds": list(C2C.SEEDS),
        "train_task_count": C2C.TRAIN_TASK_COUNT,
        "eval_task_index_start": C2C.EVAL_TASK_INDEX_START,
        "eval_task_count": C2C.EVAL_TASK_COUNT,
        "expert_rounds": C2C.EXPERT_ROUNDS,
        "node_budget_per_task": C2C.NODE_BUDGET_PER_TASK,
        "seconds_per_task": C2C.SECONDS_PER_TASK,
        "macro_min_size": C2C.MACRO_MIN_SIZE,
        "macro_max_size": C2C.MACRO_MAX_SIZE,
        "macro_min_count": C2C.MACRO_MIN_COUNT,
        "macro_max_count": C2C.MACRO_MAX_COUNT,
        "g0b_max_plain_solve_rate": C2C.G0B_MAX_PLAIN_SOLVE_RATE,
        "g0b_min_oracle_macro_solve_rate": C2C.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
        "e2c_pass_margin_over_plain": C2C.E2C_PASS_MARGIN_OVER_PLAIN,
        "e2c_pass_max_gap_to_oracle": C2C.E2C_PASS_MAX_GAP_TO_ORACLE,
        "e2c_fail_margin_over_plain": C2C.E2C_FAIL_MARGIN_OVER_PLAIN,
        "family": {
            "motifs": structured.N_MOTIFS,
            "motif_size": 2,
            "train_motif_pairs": len(structured.TRAIN_MOTIF_PAIRS),
            "eval_motif_pairs": len(structured.EVAL_MOTIF_PAIRS),
            "program_internal_nodes": 5,
            "composition_depth": 3,
            # Metadata fix vs E2/E2b (which recorded BASE_CONFIG.EXAMPLE_COUNT=10
            # while the structured tasks actually use 24). Reporting only; the
            # frozen E2/E2b computation always used 24 examples.
            "example_count": structured.EXAMPLE_COUNT_STRUCTURED,
        },
    }


def freeze_integrity() -> dict:
    """Compare runtime files against the frozen manifest (written before the run)."""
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
    """E2c curriculum: composed TRAIN-pair tasks only (never isolated motifs)."""
    return [
        structured.make_structured_task(seed, index, "train") for index in range(count)
    ]


def build_eval_tasks(seed: int, count: int) -> list[dict]:
    return [
        structured.make_structured_task(
            seed, C2C.EVAL_TASK_INDEX_START + offset, "g0b"
        )
        for offset in range(count)
    ]


def sanity_checks(deadline: float) -> dict:
    motif_keys = [function_key(motif) for motif in structured.MOTIFS]
    motifs_ok = (
        all(structured.program_size(motif) == 2 for motif in structured.MOTIFS)
        and structured.N_MOTIFS == 8
        and len(set(motif_keys)) == structured.N_MOTIFS
    )
    pairs_disjoint = not (TRAIN_PAIRS & EVAL_PAIRS)
    tasks_ok = True
    if time.monotonic() < deadline:
        train_probes = [
            structured.make_structured_task(C2C.SEEDS[0], index, "train")
            for index in range(5)
        ]
        eval_probe = structured.make_structured_task(
            C2C.SEEDS[0], C2C.EVAL_TASK_INDEX_START, "g0b"
        )
        train_ok = all(
            probe["program_size"] == 5
            and probe["split"] == "train"
            and tuple(probe["motif_pair"]) in TRAIN_PAIRS
            and len(probe["examples"]) == structured.EXAMPLE_COUNT_STRUCTURED
            for probe in train_probes
        )
        eval_ok = (
            eval_probe["program_size"] == 5
            and eval_probe["split"] == "g0b"
            and tuple(eval_probe["motif_pair"]) in EVAL_PAIRS
            and len(eval_probe["examples"]) == structured.EXAMPLE_COUNT_STRUCTURED
        )
        curriculum_ok = train_ok  # composed targets only; no isolated motif tasks
        tasks_ok = train_ok and eval_ok and curriculum_ok
    return {
        "motifs_ok": motifs_ok,
        "motif_functions_distinct": len(set(motif_keys)) == structured.N_MOTIFS,
        "train_eval_pairs_disjoint": pairs_disjoint,
        "curriculum_composition_only": tasks_ok and pairs_disjoint,
        "tasks_ok": tasks_ok,
        "passed": motifs_ok and pairs_disjoint and tasks_ok,
    }


def run_stage_a(deadline: float, dev: bool) -> dict:
    eval_count = 20 if dev else C2C.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2C.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2C.SECONDS_PER_TASK
    plain_tasks = 0
    plain_solved = 0
    oracle_tasks = 0
    oracle_solved = 0
    per_seed = {}
    for seed in C2C.SEEDS:
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during G0b")
        plain = engine.evaluate_condition(
            eval_tasks, engine.default_op_order(), (), nodes, seconds, deadline
        )
        oracle = engine.evaluate_condition(
            eval_tasks,
            engine.default_op_order(),
            structured.MOTIFS,
            nodes,
            seconds,
            deadline,
        )
        plain_solved += plain["solved"]
        plain_tasks += plain["tasks"]
        oracle_solved += oracle["solved"]
        oracle_tasks += oracle["tasks"]
        per_seed[str(seed)] = {"plain": plain, "oracle_macros": oracle}
    plain_rate = plain_solved / plain_tasks if plain_tasks else 0.0
    oracle_rate = oracle_solved / oracle_tasks if oracle_tasks else 0.0
    hardness_ok = plain_rate <= C2C.G0B_MAX_PLAIN_SOLVE_RATE
    ceiling_ok = oracle_rate >= C2C.G0B_MIN_ORACLE_MACRO_SOLVE_RATE
    return {
        "plain_rate": plain_rate,
        "oracle_macro_rate": oracle_rate,
        "hardness_ok": hardness_ok,
        "ceiling_ok": ceiling_ok,
        "passed": hardness_ok and ceiling_ok,
        "per_seed": per_seed,
    }


def macro_coverage(macros: tuple) -> dict:
    """Pre-registered diagnostic: which latent motif functions the library recovered.

    Reporting only: the solver never sees these motif definitions and coverage is
    computed after training, never fed back into guidance.
    """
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


def run_stage_b(deadline: float, dev: bool, oracle_rate: float) -> dict:
    train_count = C2C.TRAIN_TASK_COUNT
    eval_count = 20 if dev else C2C.EVAL_TASK_COUNT
    nodes = 8_000 if dev else C2C.NODE_BUDGET_PER_TASK
    seconds = 1.0 if dev else C2C.SECONDS_PER_TASK
    rounds = 2 if dev else C2C.EXPERT_ROUNDS
    per_seed = {}
    pooled_covered = set()
    for seed in C2C.SEEDS:
        train_tasks = build_train_tasks(seed, train_count)
        eval_tasks = build_eval_tasks(seed, eval_count)
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during E2c")
        train_started = time.monotonic()
        state = engine.train_expert_iteration(
            train_tasks,
            rounds,
            nodes,
            seconds,
            C2C.MACRO_MIN_SIZE,
            C2C.MACRO_MAX_SIZE,
            C2C.MACRO_MIN_COUNT,
            C2C.MACRO_MAX_COUNT,
            C2C.OP_PRIOR_PSEUDOCOUNT,
            deadline,
        )
        train_seconds = round(time.monotonic() - train_started, 3)
        coverage = macro_coverage(state["macros"])
        pooled_covered.update(coverage["covered_motif_indices"])
        condition_inputs = {
            "C0_plain": (engine.default_op_order(), ()),
            "C1_prior_only": (state["op_order"], ()),
            "C2_macros_only": (engine.default_op_order(), state["macros"]),
            "C3_prior_macros": (state["op_order"], state["macros"]),
        }
        conditions = {}
        for name, (op_order, macros) in condition_inputs.items():
            if time.monotonic() > deadline:
                raise TimeoutError("cap reached during E2c conditions")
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
        }
        for name in CONDITIONS
    }
    c0 = summary["C0_plain"]["solve_rate"]
    c3 = summary["C3_prior_macros"]["solve_rate"]
    gain = c3 - c0
    if (
        gain >= C2C.E2C_PASS_MARGIN_OVER_PLAIN
        and c3 >= oracle_rate - C2C.E2C_PASS_MAX_GAP_TO_ORACLE
    ):
        decision, status, exit_code = "pass", "pass", 0
    elif gain <= C2C.E2C_FAIL_MARGIN_OVER_PLAIN:
        decision, status, exit_code = "fail", "fail", 1
    else:
        decision, status, exit_code = "hold_inconclusive", "inconclusive", 3
    return {
        "per_seed": per_seed,
        "summary": summary,
        "gain_c3_minus_c0": gain,
        "oracle_macro_rate": oracle_rate,
        "pooled_covered_motif_indices": sorted(pooled_covered),
        "pooled_covered_count": len(pooled_covered),
        "decision": decision,
        "status": status,
        "exit_code": exit_code,
    }


def write_report(report: dict, output_dir: Path, started_utc: str) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime(
        "%Y%m%dT%H%M%SZ"
    )
    path = output_dir / f"phase2c-g0b-e2c-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AXION-LGS G0b + E2c composition-only curriculum transfer test."
    )
    parser.add_argument("--output-dir", default=C2C.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C2C.DEFAULT_CAP_SECONDS)
    parser.add_argument(
        "--dev", action="store_true", help="tiny non-confirmatory development run"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "E2c_composition_only_curriculum_transfer",
        "package_version": C2C.PACKAGE_VERSION,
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
                "recorded before execution in PHASE2C-PRE-REGISTRATION.md."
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
        "config": config_snapshot(),
        "sanity": None,
        "g0b": None,
        "e2c": None,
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
                    report["e2c"] = run_stage_b(
                        deadline, args.dev, report["g0b"]["oracle_macro_rate"]
                    )
                    report["status"] = report["e2c"]["status"]
                    report["decision"] = report["e2c"]["decision"]
                    exit_code = report["e2c"]["exit_code"]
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
        print(f"phase2c_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["g0b"] is not None:
        print(
            "G0b hardness={:.4f} (max {:.2f}) learnability_ceiling={:.4f} (min {:.2f}) passed={}".format(
                report["g0b"]["plain_rate"],
                C2C.G0B_MAX_PLAIN_SOLVE_RATE,
                report["g0b"]["oracle_macro_rate"],
                C2C.G0B_MIN_ORACLE_MACRO_SOLVE_RATE,
                report["g0b"]["passed"],
            )
        )
    if report["e2c"] is not None:
        rates = {
            name: round(entry["solve_rate"], 4)
            for name, entry in report["e2c"]["summary"].items()
        }
        print(
            f"E2c status={report['status']} decision={report['decision']} rates={rates} "
            f"gain={report['e2c']['gain_c3_minus_c0']:+.4f} "
            f"pooled_motif_coverage={report['e2c']['pooled_covered_count']}/{structured.N_MOTIFS}"
        )
    print(f"elapsed={report['elapsed_seconds']:.1f}s | dev={report['dev_mode']}")
    print("Reminder: composition-only-curriculum screen only; no capability or frontier claim.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
