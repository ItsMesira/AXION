#!/usr/bin/env python3
"""AXION-deep4: DESCRIPTIVE data-efficiency curve for the L1 learned inverse-table
mechanism on the frozen G0c-v2 admissible family.

This is a measurement harness, not a gate. It has no PASS/FAIL/HOLD rule, moves
no threshold, runs no confirmatory seed, and writes no manifest unless the
explicit ``--write-manifest`` helper is invoked (this task does not invoke it).

Design (config in ``dataeff_config.py``; all frozen code imported read-only)
---------------------------------------------------------------------------
Per dev/confirmatory seed:

  1. Generate the 100 G0c-v2 degeneracy-filtered depth-3 eval tasks with the
     frozen ``g0c_filter.make_admissible_task`` (same parameters as
     ``g0c2_gate.make_eval_tasks``; a sanity check compares the two generators'
     task hashes). These 100 tasks are used by EVERY arm and every N.
  2. Self-solve a fixed sequence of ``MAX_TRAIN_TASKS`` depth-1 tasks with the
     frozen L1 bounded composition search (``learned_decomp.solve_depth1_task``,
     480,000 ops/task) from the L1 disjoint index block; record the actual
     search ops per task. The learned model at N is built from the NESTED
     PREFIX of the first N tasks (vote aggregation makes this identical to
     self-solving exactly N tasks and rebuilding).
  3. Evaluate the two budget-independent arms ONCE per seed on the 100 eval
     tasks at 480,000 counted ops/task: C0 plain enumeration, C2 hand-coded
     inversion planner (frozen G0c arms).
  4. For every N in the sweep: build the learned per-operator
     ``(target, right) -> left`` tables, build the randomized-table control
     (same usable-op set / keys / coverage, random values), record table
     coverage/consistency/usable-op counts and snapshot hashes, then evaluate
     C3 learned tables and C4 randomized tables on the SAME 100 eval tasks at
     the same 480,000-op budget.

Reported: per-N and per-seed arm solve rates, table coverage/consistency/
usable-op counts, exact cumulative training ops for the first N self-solved
tasks, per-N and per-seed wall times (in the timing section), aggregate curve
summary (pooled and per-seed), reproducible eval-task / training-task /
learned-table snapshot hashes, and the code + frozen-dependency hash list.
Every field outside the top-level ``timing`` object is deterministic for the
same command/config; two runs differ only in timestamps/elapsed.

Claim boundary (authoritative; see ``NON_CLAIMS`` in the config)
---------------------------------------------------------------
Descriptive only. NO non-forcedness, capability, learned-guidance, novelty, or
efficiency claim. The 2026-11-10 independent-context audit correction of L1/L2
remains authoritative: the complete-table depth-3 1.000 is architecture-forced,
the family is non-forced only against brute-force composition
(generation-filter-guaranteed), fresh seeds are deterministic-pipeline reruns,
and the clean learned-content contrast is C3 - C4. C0/C2 are per-seed constants
and the C3/C4 curve is the object of interest.

Exit codes: 0 completed, 3 incomplete (internal wall-clock cap reached),
2 harness/freeze/argument error.

Stdlib only, network-free, single machine, no auto-scaling, no training data
collection, no external calls. Writes one JSON report into ``--output-dir``
(default ``dataeff-output/``); the only other write path is the explicit
``--write-manifest`` helper under ``axion-deep4/``.
"""

from __future__ import annotations

import sys

# Keep every directory untouched by bytecode caches: the frozen axion-deep /
# axion-lgs sources are reused read-only and must not be modified in any way.
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

PACKAGE_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = PACKAGE_DIR.parent
FROZEN_DEEP_DIR = WORKSPACE_DIR / "axion-deep"
FROZEN_LGS_DIR = WORKSPACE_DIR / "axion-lgs"

# Import order matters: axion-deep modules add axion-lgs to sys.path themselves,
# and ``learned_decomp``/``deep_family`` import ``config``/``dsl``/``structured``
# from the frozen LGS package. Nothing is imported with side effects.
for _path in (str(FROZEN_LGS_DIR), str(FROZEN_DEEP_DIR), str(PACKAGE_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import dataeff_config as C  # noqa: E402
import g0c2_config as FROZEN_G0C2  # noqa: E402
import l1_config as FROZEN_L1  # noqa: E402
import deep_engine  # noqa: E402
import deep_family  # noqa: E402
import dsl  # noqa: E402
import g0c2_gate  # noqa: E402
import g0c_filter  # noqa: E402
import learned_decomp  # noqa: E402
from config import INPUT_PAIRS as LGS_INPUT_PAIRS  # noqa: E402

MANIFEST_PATH = WORKSPACE_DIR / C.MANIFEST_PATH
DEFAULT_OUTPUT_DIR = WORKSPACE_DIR / C.DEFAULT_OUTPUT_DIR


# ---------------------------------------------------------------------------
# Small deterministic helpers.
# ---------------------------------------------------------------------------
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


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha256_joined(items) -> str:
    """Stable digest over an ordered sequence of digest strings."""
    return sha256_bytes("\n".join(items).encode("ascii"))


def depth1_task_canonical(task: dict) -> str:
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    return (
        f"seed={task['seed']};index={task['index']};split={task['split']};"
        f"op={task['op']};program={dsl.program_repr(task['program'])};"
        f"examples={examples}"
    )


def depth1_task_digest(task: dict) -> str:
    return sha256_bytes(depth1_task_canonical(task).encode("ascii"))


def model_digest(model: dict) -> str:
    """Canonical digest of a learned/randomized model (usable set + tables)."""
    payload = {
        "usable_ops": list(model["usable_ops"]),
        "conflict_ops": list(model["conflict_ops"]),
        "coverage": {str(op): model["coverage"][op] for op in range(C.N_OPS)},
        "tables": {
            str(op): {f"{t},{w}": value for (t, w), value in sorted(model["tables"][op].items())}
            for op in range(C.N_OPS)
        },
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256_bytes(blob.encode("ascii"))


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


# ---------------------------------------------------------------------------
# Frozen alignment: refuse to run if the reused frozen values have drifted.
# ---------------------------------------------------------------------------
def frozen_alignment() -> dict:
    checks: dict[str, dict] = {}

    def check(name: str, expected, actual, note: str | None = None) -> None:
        entry = {"passed": bool(expected == actual), "expected": expected, "actual": actual}
        if note:
            entry["note"] = note
        checks[name] = entry

    # G0c-v2 evaluation convention (frozen).
    check("eval_task_count", C.EVAL_TASK_COUNT, FROZEN_G0C2.EVAL_TASK_COUNT)
    check("node_budget_per_task", C.NODE_BUDGET_PER_TASK, FROZEN_G0C2.NODE_BUDGET_PER_TASK)
    check(
        "eval_op_budget",
        C.EVAL_OP_BUDGET,
        FROZEN_G0C2.OP_BUDGET_PER_TASK,
        "480,000 = 20,000 nodes x 24 examples",
    )
    check(
        "eval_op_budget_arithmetic",
        C.NODE_BUDGET_PER_TASK * C.EXAMPLE_COUNT,
        C.EVAL_OP_BUDGET,
    )
    check("eval_seconds_per_task", C.EVAL_SECONDS_PER_TASK, FROZEN_G0C2.SECONDS_PER_TASK)
    check(
        "degeneracy_filter_op_budget",
        C.DEGENERACY_FILTER_OP_BUDGET,
        FROZEN_G0C2.DEGENERACY_FILTER_OP_BUDGET,
    )
    check(
        "degeneracy_filter_seconds",
        C.DEGENERACY_FILTER_SECONDS,
        FROZEN_G0C2.DEGENERACY_FILTER_SECONDS,
    )
    check(
        "max_generation_attempts",
        C.MAX_GENERATION_ATTEMPTS,
        FROZEN_G0C2.MAX_GENERATION_ATTEMPTS,
    )
    check("candidate_stride", C.CANDIDATE_STRIDE, FROZEN_G0C2.CANDIDATE_STRIDE)
    check("example_count", C.EXAMPLE_COUNT, FROZEN_G0C2.EXAMPLE_COUNT)

    # L1 training convention (frozen).
    check("train_op_budget", C.TRAIN_OP_BUDGET, FROZEN_L1.TRAIN_OP_BUDGET)
    check("train_seconds_per_task", C.TRAIN_SECONDS_PER_TASK, FROZEN_L1.TRAIN_SECONDS_PER_TASK)
    check("train_index_start", C.TRAIN_INDEX_START, FROZEN_L1.TRAIN_INDEX_START)
    check(
        "train_budget_equals_eval_budget",
        C.EVAL_OP_BUDGET,
        C.TRAIN_OP_BUDGET,
        "L1 used the same 480,000-op bounded search for self-solving",
    )

    # Family shape and outer operators (frozen G0c-v2 family).
    check("family_depth", 3, deep_family.DEPTH)
    check("family_example_count", C.EXAMPLE_COUNT, deep_family.EXAMPLE_COUNT)
    check("family_n_motifs", C.N_MOTIFS, deep_family.N_MOTIFS)
    check(
        "family_outer_ops",
        tuple(C.OUTER_OPS),
        tuple(deep_family.INVERTIBLE_FIRST_ARG_OPS),
        "outer ops of the frozen depth-3 family",
    )
    check("deep_engine_max_program_size", deep_engine.MAX_PROGRAM_SIZE, 11)
    check("n_ops", len(dsl.OPS), C.N_OPS)
    check(
        "input_pair_count",
        C.INPUT_PAIR_COUNT,
        len(LGS_INPUT_PAIRS),
        "Z_16 x Z_16 input domain; table key space",
    )

    # Prior seed blocks must be disjoint from this line's seeds.
    prior = {seed for block in C.PRIOR_SEEDS.values() for seed in block}
    ours = set(C.DEV_SEEDS) | set(C.CONFIRMATORY_SEEDS)
    check(
        "seed_disjointness",
        True,
        not (ours & prior),
        f"prior_blocks={len(C.PRIOR_SEEDS)}; ours={sorted(ours)}",
    )
    check("dev_confirmatory_disjoint", True, not (set(C.DEV_SEEDS) & set(C.CONFIRMATORY_SEEDS)))
    check("seed_counts", (3, 3), (len(set(C.DEV_SEEDS)), len(set(C.CONFIRMATORY_SEEDS))))
    check("dev_seed_count", 1, C.DEV_SEED_COUNT)

    # Sweep schedule sanity (an ascending nested-prefix grid).
    check(
        "sweep_schedule_sorted",
        True,
        tuple(sorted(set(C.SWEEP_N))) == tuple(C.SWEEP_N) and all(n > 0 for n in C.SWEEP_N),
    )
    check("max_train_tasks", C.MAX_TRAIN_TASKS, max(C.SWEEP_N))
    check("dev_sweep_subset", True, set(C.DEV_SWEEP_N) <= set(C.SWEEP_N))
    check("dev_sweep_sorted", True, tuple(sorted(set(C.DEV_SWEEP_N))) == tuple(C.DEV_SWEEP_N))

    # Governance values.
    check("default_cap_seconds", 1800.0, C.DEFAULT_CAP_SECONDS)
    check("dev_cap_seconds", 300.0, C.DEV_CAP_SECONDS)
    check("dev_cap_below_default", True, C.DEV_CAP_SECONDS <= C.DEFAULT_CAP_SECONDS)
    check(
        "manifest_paths_cover_code_and_frozen",
        True,
        set(C.MANIFEST_PATHS) == set(C.CODE_PATHS) | set(C.FROZEN_DEPENDENCY_PATHS),
    )
    missing = [rel for rel in C.MANIFEST_PATHS if not (WORKSPACE_DIR / rel).is_file()]
    check("required_files_present", [], missing)

    # The exact arm callables this study reuses must exist and be callable.
    reuse = {
        "deep_engine.plain_solve": deep_engine.plain_solve,
        "deep_engine.inversion_planner_solve": deep_engine.inversion_planner_solve,
        "learned_decomp.learn_inverse_tables": learned_decomp.learn_inverse_tables,
        "learned_decomp.shuffle_tables": learned_decomp.shuffle_tables,
        "learned_decomp.solve_learned": learned_decomp.solve_learned,
        "learned_decomp.solve_random_tables": learned_decomp.solve_random_tables,
        "learned_decomp.make_depth1_task": learned_decomp.make_depth1_task,
        "learned_decomp.solve_depth1_task": learned_decomp.solve_depth1_task,
        "g0c_filter.make_admissible_task": g0c_filter.make_admissible_task,
        "g0c2_gate.make_eval_tasks": g0c2_gate.make_eval_tasks,
    }
    check("frozen_reuse_callables", [], [name for name, fn in reuse.items() if not callable(fn)])

    failed = [name for name, entry in checks.items() if not entry["passed"]]
    return {"checks": checks, "failed": failed, "passed": not failed}


def freeze_integrity() -> dict:
    """Confirmatory runs require a hash-matched freeze manifest; dev does not."""
    result: dict = {
        "manifest_path": C.MANIFEST_PATH,
        "manifest_present": MANIFEST_PATH.is_file(),
        "required_for_confirmatory": True,
        "note": (
            "A confirmatory run is refused without a manifest whose file hashes all "
            "match. Dev smoke (dev_mode true) is permitted without one and is not "
            "evidence."
        ),
    }
    if not MANIFEST_PATH.is_file():
        result.update(
            {
                "status": "manifest_absent",
                "passed": False,
                "missing_manifest_note": (
                    "No freeze manifest exists; confirmatory seeds 12001-12003 are "
                    "refused by design. This task does not run/write a manifest."
                ),
            }
        )
        return result
    result["manifest_sha256"] = sha256_file(MANIFEST_PATH)
    try:
        with open(MANIFEST_PATH, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        result.update(
            {"status": "manifest_unreadable", "passed": False, "error": f"{type(exc).__name__}: {exc}"}
        )
        return result
    expected = {entry.get("path"): entry.get("sha256") for entry in manifest.get("files", [])}
    mismatches = []
    matched = 0
    for rel in C.MANIFEST_PATHS:
        actual = sha256_file(WORKSPACE_DIR / rel)
        wanted = expected.get(rel)
        if wanted is None or actual != wanted:
            mismatches.append({"file": rel, "expected": wanted, "actual": actual})
        else:
            matched += 1
    status = manifest.get("status")
    prereg_expected = manifest.get("pre_registration_sha256")
    prereg_actual = sha256_file(WORKSPACE_DIR / C.PRE_REGISTRATION_PATH)
    prereg_match = prereg_expected is not None and prereg_actual == prereg_expected
    verified = not mismatches and status == "frozen" and prereg_match
    result.update(
        {
            "status": "manifest_verified" if verified else "manifest_mismatch",
            "manifest_status": status,
            "pre_registration_path": C.PRE_REGISTRATION_PATH,
            "pre_registration_sha256": prereg_actual,
            "pre_registration_match": prereg_match,
            "files_checked": len(C.MANIFEST_PATHS),
            "files_matched": matched,
            "mismatches": mismatches,
            "passed": verified,
        }
    )
    return result


# ---------------------------------------------------------------------------
# Config / environment snapshots.
# ---------------------------------------------------------------------------
def config_snapshot(
    seeds, n_schedule, eval_count: int, dev_mode: bool, requested_cap: float, effective_cap: float
) -> dict:
    return {
        "package_version": C.PACKAGE_VERSION,
        "study": "descriptive_data_efficiency_curve",
        "dev_mode": bool(dev_mode),
        "seeds": [int(seed) for seed in seeds],
        "seed_role": "dev" if dev_mode else "confirmatory",
        "dev_seeds_all": list(C.DEV_SEEDS),
        "confirmatory_seeds_all": list(C.CONFIRMATORY_SEEDS),
        "n_schedule": [int(n) for n in n_schedule],
        "max_train_tasks": C.MAX_TRAIN_TASKS,
        "eval_task_count": int(eval_count),
        "eval_op_budget": C.EVAL_OP_BUDGET,
        "node_budget_per_task": C.NODE_BUDGET_PER_TASK,
        "example_count": C.EXAMPLE_COUNT,
        "eval_seconds_per_task": C.EVAL_SECONDS_PER_TASK,
        "degeneracy_filter_op_budget": C.DEGENERACY_FILTER_OP_BUDGET,
        "degeneracy_filter_seconds": C.DEGENERACY_FILTER_SECONDS,
        "max_generation_attempts": C.MAX_GENERATION_ATTEMPTS,
        "candidate_stride": C.CANDIDATE_STRIDE,
        "train_op_budget": C.TRAIN_OP_BUDGET,
        "train_seconds_per_task": C.TRAIN_SECONDS_PER_TASK,
        "train_index_start": C.TRAIN_INDEX_START,
        "outer_ops": list(C.OUTER_OPS),
        "table_key_space": C.TABLE_KEY_SPACE,
        "arms": list(C.ARMS),
        "constant_arms": list(C.CONSTANT_ARMS),
        "curve_arms": list(C.CURVE_ARMS),
        "caps": {
            "default_seconds": C.DEFAULT_CAP_SECONDS,
            "dev_ceiling_seconds": C.DEV_CAP_SECONDS,
            "requested_seconds": requested_cap,
            "effective_seconds": effective_cap,
            "semantics": (
                "single internal wall-clock deadline = run start + effective cap; covers "
                "eval-task generation, sanity checks, self-solved training, and all arm "
                "evaluation; exceeding it raises TimeoutError -> status incomplete, exit 3"
            ),
        },
        "output_dir_default": C.DEFAULT_OUTPUT_DIR,
        "report_prefixes": {
            "confirmatory": C.REPORT_PREFIX,
            "dev": C.DEV_REPORT_PREFIX,
        },
        "design": {
            "eval_tasks": (
                "100 G0c-v2 degeneracy-filtered depth-3 tasks per seed, generated once "
                "with the frozen g0c_filter.make_admissible_task (identical parameters to "
                "g0c2_gate.make_eval_tasks; hash-equality sanity-checked); the SAME tasks "
                "are used by every arm and every N"
            ),
            "training_sequence": (
                "learned_decomp.make_depth1_task(seed, TRAIN_INDEX_START + i) for "
                f"i in range({C.MAX_TRAIN_TASKS}), solved once with the frozen bounded "
                "search; model at N learns from the nested prefix of the first N tasks "
                "(vote aggregation makes prefix == self-solve N and rebuild)"
            ),
            "table_learner": "learned_decomp.learn_inverse_tables (frozen L1 learner)",
            "randomized_control": (
                "learned_decomp.shuffle_tables(model_N, seed): same usable-op set, table "
                "keys, coverage and counted cost as C3; random predicted values; "
                "deterministic RNG"
            ),
            "constants": "C0 and C2 are budget-independent and evaluated once per seed",
            "decision_rule": None,
        },
        "frozen_reuse": {
            "read_only": True,
            "note": "axion-deep/ and axion-lgs/ are imported read-only; no frozen file is edited",
            "copied_values_checked_at_runtime": True,
        },
    }


def artifacts_snapshot() -> dict:
    return {
        "code_sha256": {rel: sha256_file(WORKSPACE_DIR / rel) for rel in C.CODE_PATHS},
        "frozen_dependency_sha256": {
            rel: sha256_file(WORKSPACE_DIR / rel) for rel in C.FROZEN_DEPENDENCY_PATHS
        },
        "manifest_sha256": sha256_file(MANIFEST_PATH),
    }


# ---------------------------------------------------------------------------
# Eval-task generation (identical to g0c2_gate.make_eval_tasks, with deadline).
# ---------------------------------------------------------------------------
def make_eval_tasks(seed: int, count: int, deadline: float) -> dict:
    tasks = []
    attempts_total = 0
    filter_reasons: dict[str, int] = {}
    started = time.monotonic()
    for index in range(count):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("wall-clock cap reached during eval-task generation")
        filter_seconds = max(0.01, min(C.DEGENERACY_FILTER_SECONDS, remaining))
        task = g0c_filter.make_admissible_task(
            seed,
            index,
            C.DEGENERACY_FILTER_OP_BUDGET,
            filter_seconds,
            C.MAX_GENERATION_ATTEMPTS,
            C.CANDIDATE_STRIDE,
        )
        attempts_total += task["filter"]["attempts"]
        reason = task["filter"]["filter_reason"]
        filter_reasons[reason] = filter_reasons.get(reason, 0) + 1
        task["index"] = index  # logical index after filtering
        tasks.append(task)
    hashes = [deep_family.task_sha256(task) for task in tasks]
    shape = {
        "all_program_size_11": all(task["program_size"] == 11 for task in tasks),
        "all_program_depth_5": all(task["program_depth"] == 5 for task in tasks),
        "all_example_count_24": all(len(task["examples"]) == C.EXAMPLE_COUNT for task in tasks),
        "all_outer_ops_invertible": all(
            task["ops"][1] in C.OUTER_OPS and task["ops"][2] in C.OUTER_OPS for task in tasks
        ),
        "all_filter_reasons_not_solved": all(
            task["filter"]["filter_reason"] != "solved" for task in tasks
        ),
    }
    return {
        "tasks": tasks,
        "report": {
            "tasks": len(tasks),
            "generation_attempts": attempts_total,
            "rejected_degenerate_candidates": attempts_total - len(tasks),
            "degenerate_candidate_rate": round((attempts_total - len(tasks)) / attempts_total, 6)
            if attempts_total
            else 0.0,
            "filter_reasons": filter_reasons,
            "distinct_task_hashes": len(set(hashes)),
            "eval_task_snapshot_sha256": sha256_joined(hashes),
            "shape_checks": shape,
            "generation_seconds": round(time.monotonic() - started, 3),
        },
    }


# ---------------------------------------------------------------------------
# Training: self-solve the fixed depth-1 sequence, build nested-prefix models.
# ---------------------------------------------------------------------------
def train_task_sequence(seed: int) -> list[dict]:
    return [
        learned_decomp.make_depth1_task(seed, C.TRAIN_INDEX_START + offset)
        for offset in range(C.MAX_TRAIN_TASKS)
    ]


def train_task_snapshot(tasks: list[dict], n_schedule) -> dict:
    digests = [depth1_task_digest(task) for task in tasks]
    chain = [sha256_bytes(b"")]
    for digest in digests:
        chain.append(sha256_bytes(bytes.fromhex(chain[-1]) + b":" + digest.encode("ascii")))
    prefix = {str(n): chain[n] for n in n_schedule if 0 <= n <= len(tasks)}
    prefix[str(len(tasks))] = chain[len(tasks)]
    return {
        "max_train_tasks": len(tasks),
        "task_digest_list_sha256": sha256_joined(digests),
        "first_task_digest": digests[0] if digests else None,
        "prefix_chain_digest_by_N": prefix,
    }


def self_solve_training(seed: int, tasks: list[dict], deadline: float) -> dict:
    started = time.monotonic()
    solved: list[tuple[dict, object]] = []
    ops_list: list[int] = []
    seconds_list: list[float] = []
    reasons: dict[str, int] = {}
    failed: list[int] = []
    for offset, task in enumerate(tasks):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("wall-clock cap reached during self-solved training")
        task_started = time.monotonic()
        per_task_seconds = max(0.01, min(C.TRAIN_SECONDS_PER_TASK, remaining))
        program, ops, reason = learned_decomp.solve_depth1_task(
            task, C.TRAIN_OP_BUDGET, per_task_seconds
        )
        seconds_list.append(time.monotonic() - task_started)
        ops_list.append(ops)
        reasons[reason] = reasons.get(reason, 0) + 1
        if program is None:
            failed.append(offset)
        solved.append((task, program))
    cumulative = []
    total = 0
    for ops in ops_list:
        total += ops
        cumulative.append(total)
    return {
        "solved": solved,
        "cumulative_ops": cumulative,
        "cumulative_seconds": [round(value, 6) for value in _running_sum(seconds_list)],
        "report": {
            "train_task_count_max": len(tasks),
            "train_tasks_solved": len(tasks) - len(failed),
            "train_tasks_failed": failed,
            "reasons": reasons,
            "ops_total_max_n": cumulative[-1] if cumulative else 0,
            "mean_ops_per_task_max_n": round(cumulative[-1] / len(tasks), 3) if tasks else 0.0,
            "selfsolve_seconds": round(time.monotonic() - started, 3),
        },
    }


def _running_sum(values) -> list[float]:
    total = 0.0
    out = []
    for value in values:
        total += value
        out.append(total)
    return out


def build_model(solved_prefix) -> dict:
    return learned_decomp.learn_inverse_tables(
        [(task, program) for task, program in solved_prefix if program is not None]
    )


# ---------------------------------------------------------------------------
# Table diagnostics.
# ---------------------------------------------------------------------------
def table_report(model: dict, random_model: dict, n: int) -> dict:
    coverage = model["coverage"]
    usable = list(model["usable_ops"])
    conflicts = list(model["conflict_ops"])
    outer_coverage = {str(op): round(coverage[op], 6) for op in C.OUTER_OPS}
    return {
        "N": n,
        "train_tasks_used": n,
        "usable_ops": usable,
        "usable_op_count": len(usable),
        "conflict_ops": conflicts,
        "conflict_op_count": len(conflicts),
        "observed_op_count": sum(1 for op in range(C.N_OPS) if model["observed_pairs"][op] > 0),
        "consistent_op_count": len(usable),
        "usable_ops_outside_outer_ops": [op for op in usable if op not in C.OUTER_OPS],
        "outer_ops_all_usable": all(op in usable for op in C.OUTER_OPS),
        "outer_op_coverage": outer_coverage,
        "mean_outer_op_coverage": round(mean(outer_coverage.values()), 6),
        "min_outer_op_coverage": round(min(outer_coverage.values()), 6),
        "outer_op_observed_pairs": {str(op): model["observed_pairs"][op] for op in C.OUTER_OPS},
        "coverage_all_ops": {str(op): round(coverage[op], 6) for op in range(C.N_OPS)},
        "table_sha256": model_digest(model),
        "random_table_sha256": model_digest(random_model),
    }


# ---------------------------------------------------------------------------
# Measurement.
# ---------------------------------------------------------------------------
def evaluate_constants(eval_tasks: list[dict], deadline: float) -> dict:
    results = {}
    for name, solve_fn in (
        ("C0_plain", deep_engine.plain_solve),
        ("C2_handcoded", deep_engine.inversion_planner_solve),
    ):
        if time.monotonic() > deadline:
            raise TimeoutError("wall-clock cap reached before constant-arm evaluation")
        results[name] = deep_engine.evaluate_arm(
            eval_tasks, solve_fn, C.EVAL_OP_BUDGET, C.EVAL_SECONDS_PER_TASK, deadline
        )
    return results


def evaluate_curve_point(
    eval_tasks: list[dict], model: dict, random_model: dict, deadline: float
) -> dict:
    results = {}
    for name, solve_fn in (
        (
            "C3_learned",
            lambda task, op_budget, max_seconds: learned_decomp.solve_learned(
                task, model, op_budget, max_seconds
            ),
        ),
        (
            "C4_random_tables",
            lambda task, op_budget, max_seconds: learned_decomp.solve_random_tables(
                task, random_model, op_budget, max_seconds
            ),
        ),
    ):
        if time.monotonic() > deadline:
            raise TimeoutError(f"wall-clock cap reached before {name} evaluation")
        results[name] = deep_engine.evaluate_arm(
            eval_tasks, solve_fn, C.EVAL_OP_BUDGET, C.EVAL_SECONDS_PER_TASK, deadline
        )
    return results


def _arm_result(result: dict) -> dict:
    return {
        "tasks": result["tasks"],
        "solved": result["solved"],
        "solve_rate": result["solve_rate"],
        "mean_ops": result["mean_ops"],
        "reasons": dict(result["reasons"]),
    }


def run_dataeff(
    seeds,
    n_schedule,
    eval_count: int,
    dev_mode: bool,
    deadline: float,
    holder: dict,
) -> None:
    """Fill ``holder['data']`` incrementally (partial results survive a timeout)."""
    data: dict = {
        "study": "descriptive_data_efficiency_curve",
        "dev_mode": bool(dev_mode),
        "n_schedule": [int(n) for n in n_schedule],
        "seeds_requested": [int(seed) for seed in seeds],
        "seeds_completed": [],
        "per_seed": {},
        "aggregate": None,
        "design_notes": {
            "eval_tasks_shared": "each seed's 100 eval tasks are shared by every arm and every N",
            "nested_prefix_training": (
                "model at N uses the first N self-solved depth-1 tasks; cumulative training "
                "ops at N are the exact search ops spent on that prefix"
            ),
            "constants_once": "C0 and C2 are evaluated once per seed",
            "descriptive_only": "no decision rule; see claim_boundary",
        },
    }
    holder["data"] = data
    timing: dict = {"per_seed": {}, "per_n_eval_seconds": {str(n): {} for n in n_schedule}}
    holder["timing"] = timing

    for seed in seeds:
        seed_started = time.monotonic()
        if time.monotonic() > deadline:
            raise TimeoutError("wall-clock cap reached before seed start")

        generation = make_eval_tasks(seed, eval_count, deadline)
        eval_tasks = generation["tasks"]

        train_tasks = train_task_sequence(seed)
        training = self_solve_training(seed, train_tasks, deadline)
        training_snapshot = train_task_snapshot(train_tasks, n_schedule)

        constants_started = time.monotonic()
        constants = evaluate_constants(eval_tasks, deadline)
        constants_seconds = round(time.monotonic() - constants_started, 3)

        curve: dict = {}
        for n in n_schedule:
            if time.monotonic() > deadline:
                raise TimeoutError("wall-clock cap reached during curve evaluation")
            point_started = time.monotonic()
            model = build_model(training["solved"][:n])
            random_model = learned_decomp.shuffle_tables(model, seed)
            table = table_report(model, random_model, n)
            model_seconds = round(time.monotonic() - point_started, 3)

            eval_started = time.monotonic()
            results = evaluate_curve_point(eval_tasks, model, random_model, deadline)
            eval_seconds = round(time.monotonic() - eval_started, 3)

            cumulative_ops = training["cumulative_ops"][n - 1]
            curve[str(n)] = {
                "N": int(n),
                "train_tasks_used": int(n),
                "train_tasks_prefix_solved": int(
                    sum(1 for _task, program in training["solved"][:n] if program is not None)
                ),
                "train_ops_cumulative": int(cumulative_ops),
                "train_ops_mean_per_task": round(cumulative_ops / n, 3),
                "train_prefix_sha256": training_snapshot["prefix_chain_digest_by_N"].get(str(n)),
                "table": table,
                "C3_learned": _arm_result(results["C3_learned"]),
                "C4_random_tables": _arm_result(results["C4_random_tables"]),
            }
            timing["per_n_eval_seconds"][str(n)][str(seed)] = {
                "model_seconds": model_seconds,
                "eval_seconds": eval_seconds,
                "train_ops_cumulative": int(cumulative_ops),
                "train_seconds_cumulative": training["cumulative_seconds"][n - 1],
            }

        data["per_seed"][str(seed)] = {
            "seed": int(seed),
            "eval_task_snapshot_sha256": generation["report"]["eval_task_snapshot_sha256"],
            "generation": {
                key: value
                for key, value in generation["report"].items()
                if key != "generation_seconds"  # timing lives in the top-level timing object
            },
            "training": {
                **{
                    key: value
                    for key, value in training["report"].items()
                    if key != "selfsolve_seconds"  # timing lives in the top-level timing object
                },
                "task_snapshot": training_snapshot,
                "cumulative_ops_by_N": {
                    str(n): training["cumulative_ops"][n - 1] for n in n_schedule
                },
            },
            "constants": {
                "C0_plain": _arm_result(constants["C0_plain"]),
                "C2_handcoded": _arm_result(constants["C2_handcoded"]),
            },
            "curve": curve,
        }
        data["seeds_completed"].append(int(seed))
        data["aggregate"] = aggregate_curve(data["per_seed"], n_schedule)
        timing["per_seed"][str(seed)] = {
            "generation_seconds": generation["report"]["generation_seconds"],
            "training_seconds": training["report"]["selfsolve_seconds"],
            "train_seconds_cumulative_by_N": {
                str(n): training["cumulative_seconds"][n - 1] for n in n_schedule
            },
            "constants_seconds": constants_seconds,
            "seed_total_seconds": round(time.monotonic() - seed_started, 3),
        }
        print(
            f"seed {seed}: eval_tasks={len(eval_tasks)} train_solved="
            f"{training['report']['train_tasks_solved']}/{C.MAX_TRAIN_TASKS} "
            f"seed_seconds={timing['per_seed'][str(seed)]['seed_total_seconds']:.1f}"
        )


def aggregate_curve(per_seed: dict, n_schedule) -> dict:
    seeds = list(per_seed.keys())
    per_n: dict = {}
    curve_by_seed: dict = {seed: {str(n): {} for n in n_schedule} for seed in seeds}
    constants_by_seed: dict = {seed: {} for seed in seeds}

    for seed in seeds:
        entry = per_seed[seed]
        constants_by_seed[seed] = {
            arm: entry["constants"][arm]["solve_rate"] for arm in C.CONSTANT_ARMS
        }
        for n in n_schedule:
            point = entry["curve"][str(n)]
            for arm in C.CURVE_ARMS:
                curve_by_seed[seed][str(n)][arm] = point[arm]["solve_rate"]

    def pooled_arm(n: int, arm: str) -> dict:
        tasks = 0
        solved = 0
        for seed in seeds:
            entry = per_seed[seed]
            result = (
                entry["constants"][arm] if arm in C.CONSTANT_ARMS else entry["curve"][str(n)][arm]
            )
            tasks += result["tasks"]
            solved += result["solved"]
        return {
            "tasks": tasks,
            "solved": solved,
            "solve_rate": solved / tasks if tasks else 0.0,
        }

    for n in n_schedule:
        arms_summary = {arm: pooled_arm(n, arm) for arm in C.ARMS}
        per_seed_rates = {}
        for seed in seeds:
            rates = {
                arm: (
                    per_seed[seed]["constants"][arm]["solve_rate"]
                    if arm in C.CONSTANT_ARMS
                    else per_seed[seed]["curve"][str(n)][arm]["solve_rate"]
                )
                for arm in C.ARMS
            }
            per_seed_rates[seed] = rates
        tables = [per_seed[seed]["curve"][str(n)]["table"] for seed in seeds]
        training_entries = [per_seed[seed]["curve"][str(n)] for seed in seeds]
        per_n[str(n)] = {
            **arms_summary,
            "per_seed_rates": per_seed_rates,
            "table": {
                "mean_outer_op_coverage": round(
                    mean(t["mean_outer_op_coverage"] for t in tables), 6
                ),
                "min_outer_op_coverage_across_seeds": round(
                    min(t["min_outer_op_coverage"] for t in tables), 6
                ),
                "pooled_outer_op_coverage": {
                    str(op): round(mean(t["outer_op_coverage"][str(op)] for t in tables), 6)
                    for op in C.OUTER_OPS
                },
                "mean_usable_op_count": round(mean(t["usable_op_count"] for t in tables), 6),
                "mean_conflict_op_count": round(mean(t["conflict_op_count"] for t in tables), 6),
                "seeds_with_all_outer_ops_usable": sum(
                    1 for t in tables if t["outer_ops_all_usable"]
                ),
                "table_sha256_by_seed": {
                    seed: per_seed[seed]["curve"][str(n)]["table"]["table_sha256"] for seed in seeds
                },
                "random_table_sha256_by_seed": {
                    seed: per_seed[seed]["curve"][str(n)]["table"]["random_table_sha256"]
                    for seed in seeds
                },
            },
            "training": {
                "cumulative_ops_by_seed": {
                    seed: per_seed[seed]["curve"][str(n)]["train_ops_cumulative"] for seed in seeds
                },
                "mean_cumulative_ops": round(
                    mean(t["train_ops_cumulative"] for t in training_entries), 3
                ),
                "mean_ops_per_task": round(
                    mean(t["train_ops_mean_per_task"] for t in training_entries), 3
                ),
                "prefix_sha256_by_seed": {
                    seed: per_seed[seed]["curve"][str(n)]["train_prefix_sha256"] for seed in seeds
                },
            },
            "descriptive_deltas": {
                "C3_minus_C0_pooled": arms_summary["C3_learned"]["solve_rate"]
                - arms_summary["C0_plain"]["solve_rate"],
                "C3_minus_C4_pooled": arms_summary["C3_learned"]["solve_rate"]
                - arms_summary["C4_random_tables"]["solve_rate"],
                "C3_minus_C0_per_seed": {
                    seed: per_seed_rates[seed]["C3_learned"] - per_seed_rates[seed]["C0_plain"]
                    for seed in seeds
                },
                "C3_minus_C4_per_seed": {
                    seed: per_seed_rates[seed]["C3_learned"]
                    - per_seed_rates[seed]["C4_random_tables"]
                    for seed in seeds
                },
                "note": (
                    "arithmetic only; there is no decision rule and no claim; C3-C4 is the "
                    "clean learned-content contrast convention from the L1/L2 audit"
                ),
            },
        }

    summary_rows = []
    for n in n_schedule:
        row = per_n[str(n)]
        summary_rows.append(
            {
                "N": int(n),
                "C0_plain": row["C0_plain"]["solve_rate"],
                "C2_handcoded": row["C2_handcoded"]["solve_rate"],
                "C3_learned": row["C3_learned"]["solve_rate"],
                "C4_random_tables": row["C4_random_tables"]["solve_rate"],
                "mean_outer_op_coverage": row["table"]["mean_outer_op_coverage"],
                "mean_cumulative_training_ops": row["training"]["mean_cumulative_ops"],
            }
        )

    return {
        "n_schedule": [int(n) for n in n_schedule],
        "seeds": seeds,
        "arms": list(C.ARMS),
        "per_n": per_n,
        "curves_by_seed": curve_by_seed,
        "constants_by_seed": constants_by_seed,
        "curve_summary_rows": summary_rows,
    }


# ---------------------------------------------------------------------------
# Sanity checks (cheap, pre-run; a failure is a harness error).
# ---------------------------------------------------------------------------
def sanity_checks(seeds, dev_mode: bool, deadline: float) -> dict:
    probe_seed = seeds[0]

    probes = [
        learned_decomp.make_depth1_task(probe_seed, index) for index in range(5)
    ]
    depth1_ok = all(
        dsl.program_size(probe["program"]) == 5 and len(probe["examples"]) == C.EXAMPLE_COUNT
        for probe in probes
    )
    regen_ok = all(
        depth1_task_digest(probes[index])
        == depth1_task_digest(learned_decomp.make_depth1_task(probe_seed, index))
        for index in range(len(probes))
    )

    motif_keys = {
        tuple(dsl.evaluate(motif, x, y) for x, y in LGS_INPUT_PAIRS)
        for motif in deep_family.MOTIFS
    }
    motifs_ok = (
        len(motif_keys) == C.N_MOTIFS
        and all(dsl.program_size(motif) == 2 for motif in deep_family.MOTIFS)
    )

    family_probes = [deep_family.make_deep_task(probe_seed, index) for index in range(3)]
    family_shape_ok = all(
        probe["program_size"] == 11
        and probe["program_depth"] == 5
        and len(probe["examples"]) == C.EXAMPLE_COUNT
        and probe["ops"][1] in C.OUTER_OPS
        and probe["ops"][2] in C.OUTER_OPS
        for probe in family_probes
    )

    # Our deadline-aware generator must produce exactly the frozen wrapper's tasks.
    local = make_eval_tasks(probe_seed, 2, deadline)
    frozen_tasks, frozen_stats = g0c2_gate.make_eval_tasks(probe_seed, 2)
    local_hashes = [deep_family.task_sha256(task) for task in local["tasks"]]
    frozen_hashes = [deep_family.task_sha256(task) for task in frozen_tasks]
    generator_matches = local_hashes == frozen_hashes and (
        local["report"]["generation_attempts"] == frozen_stats["generation_attempts"]
    )

    checks = {
        "depth1_generator_ok": {"passed": depth1_ok},
        "depth1_regeneration_ok": {"passed": regen_ok},
        "motifs_ok": {
            "passed": motifs_ok,
            "distinct_motif_behaviors": len(motif_keys),
            "motif_count": C.N_MOTIFS,
        },
        "family_shape_ok": {"passed": family_shape_ok, "probes": 3},
        "eval_generation_matches_frozen_wrapper": {
            "passed": generator_matches,
            "probe_tasks": 2,
            "task_sha256": local_hashes,
            "frozen_task_sha256": frozen_hashes,
        },
        "cap_sanity_ok": {
            "passed": 0.0 < C.DEV_CAP_SECONDS <= C.DEFAULT_CAP_SECONDS,
        },
    }
    return {
        "probe_seed": int(probe_seed),
        "dev_mode": bool(dev_mode),
        "checks": checks,
        "passed": all(entry["passed"] for entry in checks.values()),
    }


# ---------------------------------------------------------------------------
# Manifest helper (--write-manifest; NOT run by the current dev-smoke task).
# ---------------------------------------------------------------------------
def write_manifest(force: bool = False) -> int:
    if MANIFEST_PATH.is_file() and not force:
        print(
            f"dataeff_experiment: {C.MANIFEST_PATH} already exists; refusing to overwrite a "
            "freeze marker (pass --force-manifest only if intentionally re-freezing before "
            "any run).",
            file=sys.stderr,
        )
        return 2
    files = []
    missing = []
    for rel in C.MANIFEST_PATHS:
        path = WORKSPACE_DIR / rel
        digest = sha256_file(path)
        if digest is None:
            missing.append(rel)
        files.append(
            {
                "path": rel,
                "sha256": digest,
                "bytes": path.stat().st_size if path.is_file() else None,
            }
        )
    gaps = frozen_alignment()
    prereg_path = WORKSPACE_DIR / C.PRE_REGISTRATION_PATH
    prereg_sha = sha256_file(prereg_path)
    if prereg_sha is None:
        print(
            f"dataeff_experiment: refusing to freeze: pre-registration "
            f"{C.PRE_REGISTRATION_PATH} is missing.",
            file=sys.stderr,
        )
        return 2
    manifest = {
        "manifest_version": "1.0",
        "package": "axion-deep4",
        "package_version": C.PACKAGE_VERSION,
        "kind": "descriptive_data_efficiency_curve_harness",
        "generated_at_utc": iso_now(),
        "config": config_snapshot(
            C.CONFIRMATORY_SEEDS,
            C.SWEEP_N,
            C.EVAL_TASK_COUNT,
            False,
            C.DEFAULT_CAP_SECONDS,
            C.DEFAULT_CAP_SECONDS,
        ),
        "pre_registration": C.PRE_REGISTRATION_PATH,
        "pre_registration_sha256": prereg_sha,
        "files": files,
        "missing_files": missing,
        "frozen_alignment": gaps,
        "status": "frozen" if not missing and gaps["passed"] else "incomplete",
        "note": (
            "Written by the --write-manifest helper. NOT run by the current dev-smoke task. "
            "A confirmatory run also requires explicit owner authorization naming "
            "interpreter, cap, output directory, and stop conditions, and a frozen "
            "pre-registration if the owner ever creates one."
        ),
        "non_claims": list(C.NON_CLAIMS),
    }
    if missing or not gaps["passed"]:
        print(
            f"dataeff_experiment: refusing to write a 'frozen' manifest "
            f"(missing={missing}, frozen_alignment_failed={gaps['failed']}).",
            file=sys.stderr,
        )
        return 2
    with open(MANIFEST_PATH, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=C.REPORT_JSON_INDENT)
        handle.write("\n")
    print(f"manifest: {C.MANIFEST_PATH} status={manifest['status']}")
    return 0


# ---------------------------------------------------------------------------
# Report writing / summary printing.
# ---------------------------------------------------------------------------
def write_report(report: dict, output_dir: Path, started_utc: str, dev_mode: bool) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    prefix = C.DEV_REPORT_PREFIX if dev_mode else C.REPORT_PREFIX
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=C.REPORT_JSON_INDENT)
        handle.write("\n")
    return path


def print_summary(report: dict, report_path: Path | None) -> None:
    data = report.get("dataeff") or {}
    timing = report.get("timing") or {}
    if report_path is not None:
        print(f"report: {report_path}")
    print(
        f"DATAEFF status={report['status']} dev_mode={report['dev_mode']} "
        f"elapsed={timing.get('elapsed_seconds')}s "
        f"effective_cap={timing.get('effective_cap_seconds')}s "
        f"seeds_completed={data.get('seeds_completed')}"
    )
    aggregate = data.get("aggregate")
    if not aggregate:
        print("no curve points completed (incomplete or harness error)")
        return
    print("N      C0      C2      C3      C4      cov(mean outer)  train_ops")
    for row in aggregate["curve_summary_rows"]:
        print(
            f"{row['N']:<6} {row['C0_plain']:.4f}  {row['C2_handcoded']:.4f}  "
            f"{row['C3_learned']:.4f}  {row['C4_random_tables']:.4f}  "
            f"{row['mean_outer_op_coverage']:.4f}           "
            f"{row['mean_cumulative_training_ops']:.0f}"
        )
    print(
        "descriptive only: no non-forcedness/capability/guidance/novelty/efficiency claim; "
        "no decision rule; see report claim_boundary"
    )


# ---------------------------------------------------------------------------
# CLI / main.
# ---------------------------------------------------------------------------
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "AXION-deep4 descriptive data-efficiency curve for the frozen L1 learned "
            "inverse-table mechanism (no decision rule; dev smoke by default is dev-scope)."
        )
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="report directory (default: dataeff-output under the workspace root)",
    )
    parser.add_argument(
        "--cap-seconds",
        type=float,
        default=C.DEFAULT_CAP_SECONDS,
        help="internal wall-clock cap in seconds (default: 1800; dev ceiling 300)",
    )
    parser.add_argument(
        "--dev-mode",
        action="store_true",
        help=(
            "dev smoke only: dev seeds (11901-11903, one seed used), reduced N subset "
            f"{C.DEV_SWEEP_N}, dev label in the report, 300 s cap ceiling"
        ),
    )
    parser.add_argument(
        "--write-manifest",
        action="store_true",
        help="write the axion-deep4 freeze manifest and exit (NOT run by this task)",
    )
    parser.add_argument(
        "--force-manifest",
        action="store_true",
        help="with --write-manifest, overwrite an existing manifest (intentional re-freeze)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.write_manifest:
        return write_manifest(force=args.force_manifest)

    dev_mode = bool(args.dev_mode)
    seeds = tuple(C.DEV_SEEDS[: C.DEV_SEED_COUNT]) if dev_mode else tuple(C.CONFIRMATORY_SEEDS)
    n_schedule = tuple(C.DEV_SWEEP_N if dev_mode else C.SWEEP_N)
    requested_cap = float(args.cap_seconds)
    if requested_cap <= 0:
        print("dataeff_experiment: --cap-seconds must be positive.", file=sys.stderr)
        return 2
    effective_cap = min(requested_cap, C.DEV_CAP_SECONDS) if dev_mode else requested_cap

    started_utc = iso_now()
    started = time.monotonic()
    deadline = started + effective_cap
    output_dir = Path(args.output_dir).expanduser().resolve()
    holder: dict = {"data": None, "timing": {}}

    report: dict = {
        "experiment": "AXION-deep4_descriptive_data_efficiency_curve",
        "package_version": C.PACKAGE_VERSION,
        "study": "descriptive_data_efficiency_curve",
        "started_at_utc_note": "see top-level timing.started_at_utc",
        "dev_mode": dev_mode,
        "status": "running",
        "decision": None,
        "claim_boundary": {
            "status_note": C.STATUS_NOTE,
            "non_claims": list(C.NON_CLAIMS),
            "decision_rule": None,
            "evidence_class": (
                "dev smoke (dev_mode true) - not confirmatory evidence"
                if dev_mode
                else "confirmatory-scope run (requires freeze manifest + owner authorization)"
            ),
        },
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "requested_cap_seconds": requested_cap,
            "effective_cap_seconds": effective_cap,
            "output_dir": str(output_dir),
            "note": (
                "Owner standing approval (2026-11-10) for bounded local, network-free, "
                "time-capped synthetic research. This is a descriptive measurement only; "
                "no confirmatory seed, no manifest write, no freeze, no frozen file edit."
            ),
        },
        "evidence_status": {
            "executed_by_invoker": True,
            "independently_reviewed": False,
            "runtime_monitored": False,
            "confirmatory": not dev_mode,
        },
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "executable": sys.executable,
            "numpy_used": False,
            "stdlib_only": True,
            "bytecode_cache_writes_disabled": True,
        },
        "artifacts": None,
        "freeze_integrity": None,
        "config": None,
        "frozen_alignment": None,
        "sanity": None,
        "op_accounting": C.OP_ACCOUNTING,
        "dataeff": None,
        "timing": None,
    }

    exit_code = 2
    report_path: Path | None = None
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["artifacts"] = artifacts_snapshot()
        report["freeze_integrity"] = freeze_integrity()
        report["config"] = config_snapshot(
            seeds, n_schedule, C.EVAL_TASK_COUNT, dev_mode, requested_cap, effective_cap
        )
        if not dev_mode and not report["freeze_integrity"]["passed"]:
            report["status"] = "harness_error"
            report["decision"] = "no_decision_confirmatory_refused_missing_or_mismatched_freeze"
            report["error"] = (
                "confirmatory seeds require a hash-matched freeze manifest; none is present "
                "or the manifest mismatches. No confirmatory seed was run."
            )
            exit_code = 2
        else:
            report["frozen_alignment"] = frozen_alignment()
            report["sanity"] = sanity_checks(seeds, dev_mode, deadline)
            if not report["frozen_alignment"]["passed"]:
                report["status"] = "harness_error"
                report["decision"] = "no_decision_frozen_alignment_failed"
                report["error"] = f"frozen drift: {report['frozen_alignment']['failed']}"
                exit_code = 2
            elif not report["sanity"]["passed"]:
                failed = [
                    name
                    for name, entry in report["sanity"]["checks"].items()
                    if not entry["passed"]
                ]
                report["status"] = "harness_error"
                report["decision"] = "no_decision_sanity_failed"
                report["error"] = f"sanity failures: {failed}"
                exit_code = 2
            else:
                run_dataeff(seeds, n_schedule, C.EVAL_TASK_COUNT, dev_mode, deadline, holder)
                report["dataeff"] = holder["data"]
                report["dataeff"]["status"] = "completed"
                report["status"] = "completed"
                report["decision"] = "descriptive_no_decision_rule"
                exit_code = 0
    except TimeoutError as exc:
        report["dataeff"] = holder["data"] or {
            "study": "descriptive_data_efficiency_curve",
            "seeds_completed": [],
            "per_seed": {},
            "aggregate": None,
        }
        report["dataeff"]["status"] = "incomplete"
        report["dataeff"]["error"] = str(exc)
        report["status"] = "incomplete"
        report["decision"] = "inconclusive_incomplete"
        report["error"] = str(exc)
        exit_code = 3
    except Exception as exc:  # noqa: BLE001 - harness must report, not crash opaquely
        report["status"] = "harness_error"
        report["decision"] = "no_decision_harness_error"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        exit_code = 2

    timing = {
        "started_at_utc": started_utc,
        "finished_at_utc": iso_now(),
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "requested_cap_seconds": requested_cap,
        "effective_cap_seconds": effective_cap,
        "deadline_seconds_from_start": round(deadline - started, 3),
        **holder["timing"],
    }
    report["timing"] = timing
    report["started_at_utc_note"] = (
        "all fields outside this top-level 'timing' object are deterministic for the same "
        "command/config; two runs differ only in timestamps and elapsed/wall times"
    )

    try:
        report_path = write_report(report, output_dir, started_utc, dev_mode)
    except OSError as exc:
        print(f"dataeff_experiment: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    print_summary(report, report_path)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
