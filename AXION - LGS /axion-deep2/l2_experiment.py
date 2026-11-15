#!/usr/bin/env python3
"""AXION-deep2 L2: domain-transfer test.

Question: is the L1 learned-decomposition result a property of the learning
mechanism, or of the particular designed DSL? L2 keeps the mechanism, budget,
controls, and frozen thresholds but moves to Z_13 arithmetic with an entirely
different operator set, a new human-authored motif library, and a flipped
composition orientation (second-argument inversion).

Arms (equal 480,000 elementary DSL ops/task):
  C0_plain             bounded bottom-up enumeration
  C1_brute_lookup      iterative exhaustive composition (non-forcedness control)
  C2_handcoded         hand-coded decomposition using both argument inverses
                       (headroom ceiling; NEVER used in training)
  C3_learned           same decomposition architecture; first- and second-argument
                       inverse tables learned ONLY from the system's own solved
                       depth-1 tasks in the new domain (no teacher/answers/formulas)
  C4_random_tables     C3 with randomized table predictions (learning control)

Frozen decision rule (copied unchanged from L1): PASS iff C3-C0 >= 0.30 and
C3 >= 0.50; FAIL iff C3-C0 <= 0.10; else HOLD. Setup sanity: C0 <= 0.20,
C1 <= 0.10, C2 >= 0.80, both learned tables cover >= 0.98 of the 169 pairs for
all eight invertible operators and are usable in both directions.

Exit codes: 0 PASS, 1 FAIL, 3 HOLD/inconclusive/setup, 2 harness/freeze error.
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

PACKAGE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = PACKAGE_DIR.parent
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))

import l2_config as C  # noqa: E402
import l2_dsl as D  # noqa: E402
import l2_engine  # noqa: E402
import l2_family  # noqa: E402
import l2_filter  # noqa: E402

PRE_REGISTRATION_PATH = PACKAGE_DIR / "L2-PRE-REGISTRATION.md"
MANIFEST_PATH = PACKAGE_DIR / "manifest-l2.json"
MANIFEST_PATHS = (
    "axion-deep2/l2_config.py",
    "axion-deep2/l2_dsl.py",
    "axion-deep2/l2_family.py",
    "axion-deep2/l2_engine.py",
    "axion-deep2/l2_filter.py",
    "axion-deep2/l2_experiment.py",
    "axion-deep2/L2-PRE-REGISTRATION.md",
)
ARMS = ("C0_plain", "C1_brute_lookup", "C2_handcoded", "C3_learned", "C4_random_tables")
PAIR_SPACE = D.MODULUS * D.MODULUS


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
        "domain": f"Z_{D.MODULUS} arithmetic (prime); entirely different operator set from L1",
        "operator_names": list(D.OP_NAMES),
        "invertible_ops": list(D.INVERTIBLE_OPS),
        "motifs": [D.program_repr(motif) for motif in l2_family.MOTIFS],
        "task_shape": {
            "depth1": "op1(motif_i, motif_j) (size 5)",
            "depth3": "op3(op2(motif_k, op1(motif_i, motif_j)), motif_l) (size 11, second-argument inner inversion)",
        },
        "seeds": list(seeds),
        "eval_task_count": C.EVAL_TASK_COUNT,
        "eval_op_budget": C.EVAL_OP_BUDGET,
        "degeneracy_filter_op_budget": C.DEGENERACY_FILTER_OP_BUDGET,
        "train_task_count": C.TRAIN_TASK_COUNT,
        "train_op_budget": C.TRAIN_OP_BUDGET,
        "train_index_start": C.TRAIN_INDEX_START,
        "required_op_coverage": C.REQUIRED_OP_COVERAGE,
        "pass_margin_over_plain": C.PASS_MARGIN_OVER_PLAIN,
        "pass_min_learned_rate": C.PASS_MIN_LEARNED_RATE,
        "fail_margin_over_plain": C.FAIL_MARGIN_OVER_PLAIN,
        "thresholds_copied_unchanged_from_L1": True,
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
        task = l2_filter.make_admissible_task(
            seed, index,
            C.DEGENERACY_FILTER_OP_BUDGET, C.DEGENERACY_FILTER_SECONDS,
            C.MAX_GENERATION_ATTEMPTS, C.CANDIDATE_STRIDE,
        )
        task["index"] = index
        tasks.append(task)
    return tasks


def _finalize(votes: dict) -> tuple[dict, list, dict, list]:
    tables, usable, coverage, conflicts = {}, [], {}, []
    for op in range(D.N_OPS):
        op_table, consistent = {}, True
        for key, counts in votes[op].items():
            if len(counts) > 1:
                consistent = False
            op_table[key] = max(counts, key=lambda value: (counts[value], -value))
        tables[op] = op_table
        coverage[op] = len(op_table) / PAIR_SPACE
        if consistent and op_table:
            usable.append(op)
        elif not consistent:
            conflicts.append(op)
    return tables, usable, coverage, conflicts


def learn_tables(solved: list[tuple[dict, object]]) -> dict:
    """Harvest first- and second-argument inverse tables from solved depth-1 programs."""
    votes1 = {op: {} for op in range(D.N_OPS)}
    votes2 = {op: {} for op in range(D.N_OPS)}
    solved_count = 0
    for task, program in solved:
        if program is None or program[0] != 1:
            continue
        solved_count += 1
        _, op, left_prog, right_prog = program
        examples = task["examples"]
        left = D.behavior_on_examples(left_prog, examples)
        right = D.behavior_on_examples(right_prog, examples)
        for t, l, r in zip(task["target_behavior"], left, right):
            cell1 = votes1[op].setdefault((t, r), {})
            cell1[l] = cell1.get(l, 0) + 1
            cell2 = votes2[op].setdefault((t, l), {})
            cell2[r] = cell2.get(r, 0) + 1
    arg1, usable1, cov1, conf1 = _finalize(votes1)
    arg2, usable2, cov2, conf2 = _finalize(votes2)
    return {
        "arg1": arg1, "arg2": arg2,
        "usable_arg1": usable1, "usable_arg2": usable2,
        "coverage_arg1": cov1, "coverage_arg2": cov2,
        "conflict_arg1": conf1, "conflict_arg2": conf2,
        "solved_programs": solved_count,
    }


def shuffle_model(model: dict, seed: int) -> dict:
    rng = random.Random(seed ^ 0x5EED)
    arg1 = {op: {key: rng.randrange(D.MODULUS) for key in table} for op, table in model["arg1"].items()}
    arg2 = {op: {key: rng.randrange(D.MODULUS) for key in table} for op, table in model["arg2"].items()}
    return {
        "arg1": arg1, "arg2": arg2,
        "usable_arg1": list(model["usable_arg1"]),
        "usable_arg2": list(model["usable_arg2"]),
        "coverage_arg1": dict(model["coverage_arg1"]),
        "coverage_arg2": dict(model["coverage_arg2"]),
        "conflict_arg1": list(model["conflict_arg1"]),
        "conflict_arg2": list(model["conflict_arg2"]),
    }


def train_model(seed: int) -> dict:
    solved = []
    started = time.monotonic()
    for offset in range(C.TRAIN_TASK_COUNT):
        task = l2_family.make_depth1_task(seed, C.TRAIN_INDEX_START + offset)
        program, _ops, _reason = l2_engine.brute_lookup_solve(
            task, C.TRAIN_OP_BUDGET, C.TRAIN_SECONDS_PER_TASK, max_rounds=1
        )
        if program is not None:
            solved.append((task, program))
    model = learn_tables(solved)
    model["train_seconds"] = round(time.monotonic() - started, 3)
    model["train_attempts"] = C.TRAIN_TASK_COUNT
    return model


def model_snapshot(model: dict) -> dict:
    return {
        "train_attempts": model["train_attempts"],
        "train_solved": model["solved_programs"],
        "train_seconds": model["train_seconds"],
        "usable_arg1": list(model["usable_arg1"]),
        "usable_arg2": list(model["usable_arg2"]),
        "conflict_arg1": list(model["conflict_arg1"]),
        "conflict_arg2": list(model["conflict_arg2"]),
        "coverage_arg1": {str(op): round(v, 4) for op, v in model["coverage_arg1"].items()},
        "coverage_arg2": {str(op): round(v, 4) for op, v in model["coverage_arg2"].items()},
    }


def sanity_checks(seeds, dev: bool) -> dict:
    motif_keys = {}
    for i, motif in enumerate(l2_family.MOTIFS):
        motif_keys.setdefault(tuple(D.evaluate(motif, x, y) for x, y in D.INPUT_PAIRS), []).append(i)
    small = set()
    for name in (D.LEAF_X, D.LEAF_Y):
        small.add(tuple(D.evaluate(D.leaf(name), x, y) for x, y in D.INPUT_PAIRS))
    for op in range(D.N_OPS):
        for a in (D.LEAF_X, D.LEAF_Y):
            for b in (D.LEAF_X, D.LEAF_Y):
                prog = D.node(op, D.leaf(a), D.leaf(b))
                small.add(tuple(D.evaluate(prog, x, y) for x, y in D.INPUT_PAIRS))
    motifs_ok = (
        len(motif_keys) == l2_family.N_MOTIFS
        and all(len(ids) == 1 for ids in motif_keys.values())
        and all(key not in small for key in motif_keys)
    )
    d1 = [l2_family.make_depth1_task(seeds[0], i) for i in range(5)]
    d3 = [l2_family.make_depth3_task(seeds[0], i) for i in range(5)]
    shape_ok = all(t["program_size"] == 5 and len(t["examples"]) == l2_family.EXAMPLE_COUNT for t in d1) and all(
        t["program_size"] == 11 and t["program_depth"] == 5
        and t["ops"][1] in D.INVERTIBLE_OPS and t["ops"][2] in D.INVERTIBLE_OPS
        for t in d3
    )
    tasks = make_eval_tasks(seeds[0], 20 if dev else 50)
    distinct = len({l2_family.task_sha256(task) for task in tasks})
    return {
        "motifs_distinct_and_non_degenerate": motifs_ok,
        "task_shapes_ok": shape_ok,
        "distinct_eval_task_hashes": distinct,
        "distinct_tasks_ok": distinct == len(tasks),
        "passed": motifs_ok and shape_ok,
    }


def evaluate_arms(seed, eval_tasks, model, random_model, deadline):
    arm_fns = {
        "C0_plain": l2_engine.plain_solve,
        "C1_brute_lookup": l2_engine.brute_lookup_solve,
        "C2_handcoded": l2_engine.inversion_planner_solve,
        "C3_learned": lambda task, budget, seconds: l2_engine.learned_table_solve(task, model, budget, seconds),
        "C4_random_tables": lambda task, budget, seconds: l2_engine.learned_table_solve(task, random_model, budget, seconds),
    }
    results = {}
    for name in ARMS:
        if time.monotonic() > deadline:
            raise TimeoutError("cap reached during L2 arm evaluation")
        results[name] = l2_engine.evaluate_arm(
            eval_tasks, arm_fns[name], C.EVAL_OP_BUDGET, C.EVAL_SECONDS_PER_TASK, deadline
        )
    return results


def run_l2(seeds, eval_count: int, dev: bool) -> dict:
    deadline = time.monotonic() + C.DEFAULT_CAP_SECONDS
    per_seed = {}
    totals = {name: {"tasks": 0, "solved": 0} for name in ARMS}
    setup = {"per_seed": {}, "coverage_ok": True, "usable_ok": True}
    for seed in seeds:
        eval_tasks = make_eval_tasks(seed, eval_count)
        model = train_model(seed)
        random_model = shuffle_model(model, seed)
        cov1 = model["coverage_arg1"]
        cov2 = model["coverage_arg2"]
        seed_cov_ok = all(
            cov1.get(op, 0.0) >= C.REQUIRED_OP_COVERAGE and cov2.get(op, 0.0) >= C.REQUIRED_OP_COVERAGE
            for op in D.INVERTIBLE_OPS
        )
        seed_usable_ok = all(
            op in model["usable_arg1"] and op in model["usable_arg2"] for op in D.INVERTIBLE_OPS
        )
        setup["per_seed"][str(seed)] = {
            "model": model_snapshot(model),
            "coverage_ok": seed_cov_ok,
            "usable_ok": seed_usable_ok,
        }
        setup["coverage_ok"] = setup["coverage_ok"] and seed_cov_ok
        setup["usable_ok"] = setup["usable_ok"] and seed_usable_ok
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
        "table_setup_ok": setup["coverage_ok"] and setup["usable_ok"],
    }
    setup["checks"] = checks
    setup["ok"] = all(checks.values())
    gain = summary["C3_learned"]["solve_rate"] - summary["C0_plain"]["solve_rate"]
    if not setup["ok"]:
        decision, status, exit_code = "setup_not_reproduced", "inconclusive", 3
    elif gain >= C.PASS_MARGIN_OVER_PLAIN and summary["C3_learned"]["solve_rate"] >= C.PASS_MIN_LEARNED_RATE:
        decision, status, exit_code = "learned_domain_transfer_pass", "pass", 0
    elif gain <= C.FAIL_MARGIN_OVER_PLAIN:
        decision, status, exit_code = "learned_domain_transfer_fail", "fail", 1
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


def write_report(report, output_dir, started_utc, dev):
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    prefix = "l2-dev" if dev else "l2"
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="AXION-deep2 L2 domain-transfer experiment.")
    parser.add_argument("--output-dir", default=C.DEFAULT_OUTPUT_DIR)
    parser.add_argument("--cap-seconds", type=float, default=C.DEFAULT_CAP_SECONDS)
    parser.add_argument("--dev", action="store_true", help="non-confirmatory smoke on DEV_SEEDS")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    seeds = C.DEV_SEEDS if args.dev else C.EVAL_SEEDS
    eval_count = 20 if args.dev else C.EVAL_TASK_COUNT
    started_utc = iso_now()
    started = time.monotonic()
    output_dir = Path(args.output_dir).expanduser().resolve()

    report = {
        "experiment": "L2_domain_transfer_learned_decomposition",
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
            "note": "Bounded pre-registered run; no capability claim; owner instruction 2026-11-10 (domain-transfer requirements).",
        },
        "evidence_status": {"executed_by_invoker": True, "independently_reviewed": False, "runtime_monitored": False},
        "environment": {"platform": platform.platform(), "python_version": platform.python_version(), "numpy_used": False},
        "artifacts": {
            "pre_registration_sha256": sha256_file(PRE_REGISTRATION_PATH),
            "manifest_sha256": sha256_file(MANIFEST_PATH),
            "code_sha256": {name: sha256_file(WORKSPACE_DIR / name) for name in MANIFEST_PATHS},
        },
        "freeze_integrity": None,
        "config": config_snapshot(seeds),
        "sanity": None,
        "l2": None,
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
                report["l2"] = run_l2(seeds, eval_count, args.dev)
                report["status"] = report["l2"]["status"]
                report["decision"] = report["l2"]["decision"]
                exit_code = report["l2"]["exit_code"]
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
        print(f"l2_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["l2"] is not None:
        rates = {name: round(entry["solve_rate"], 4) for name, entry in report["l2"]["summary"].items()}
        print(
            f"L2 decision={report['decision']} rates={rates} "
            f"learned_gain={report['l2']['learned_gain']:+.4f} "
            f"learned_minus_handcoded={report['l2']['learned_minus_handcoded']:+.4f} "
            f"setup_ok={report['l2']['setup']['ok']} elapsed={report['elapsed_seconds']:.1f}s dev={report['dev_mode']}"
        )
    else:
        print(f"L2 status={report['status']} decision={report['decision']} elapsed={report['elapsed_seconds']:.1f}s")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
