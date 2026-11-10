#!/usr/bin/env python3
"""AXION-deep3 G0d admissibility-gate runner (draft harness v0.2).

Implements the G0d (family admissibility) measurement of
``axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md`` sections 1-3 plus the v2
variable-shape family, and nothing of NF1 (no learning arm is implemented).
The draft is NOT frozen and authorizes nothing; this harness therefore:

  * runs CONFIRMATORY seeds (11201-11203) only when a valid freeze manifest
    (``axion-deep3/manifest-g0d1.json``) and a frozen, owner-approved
    pre-registration (``axion-deep3/G0D-PRE-REGISTRATION.md``) are present and
    hash-matched; otherwise it refuses and writes a harness_error report;
  * runs DEV seeds (11101-11103) pre-freeze, but a dev report is labelled
    ``dev_mode: true`` and is never gate evidence;
  * is bounded by an internal wall-clock deadline (``--cap-seconds``, default
    1800 s; dev mode is additionally ceilinged at ``DEV_CAP_SECONDS`` = 300 s);
  * writes one JSON report under ``g0d-output/`` and touches nothing else;
  * is stdlib-only, network-free, install-free, deterministic for a given
    config/seed set, and does not auto-scale.

Family version switch (``--family-version`` / ``config.FAMILY_VERSION``):
  v1 (``G0d-v1``) kept verbatim: fixed left-comb chain shape; admission required
     C2 at the GATE budget (C2@gate filter-guaranteed).  The v1 dev pilot is
     recorded in ``G0D-V1-DEV-PILOT-NOTES.md`` (family still template-forced).
  v2 (``G0d-v2``, default): variable-shape family (5 full-binary-tree shapes
     over 4 motif leaves and 3 ops, all ops uniform over the full 12-op set);
     admission is a budget-TIER existence filter (C2 at 4x gate budget), so
     C2@gate is MEASURED; P1 is a structural check (P1 < 0.95).

Arms (equal counted 480,000 elementary-DSL-op budget/task, 2.0 s/task cap):
  C0 plain generic bounded search       (gate check: rate <= 0.20)
  C1 brute-force composition            (gate check: rate <= 0.10; filter-guaranteed)
  C2 generic structured search          (v1: >= 0.80 filter-guaranteed; v2:
     measured >= 0.80 against the 4x filter tier)
  P1 template-given + complete-table probe (v1: report-only forcedness probe;
     v2: structural check, must be < 0.95)
  v2 structural checks on the admitted set: (i) non-first-invertible root-op
     fraction >= 0.25, (ii) all 12 ops appear at composition positions,
     (iii) all 5 shapes appear, (iv) P1 < 0.95, plus (v)-(vii) the arm rates.

Exit codes: 0 gate passed, 1 gate failed/rejected, 3 incomplete (cap reached),
2 harness error / missing freeze marker.

The counted-op accounting, the filter evaluation order, and the non-forcedness
caveats are recorded verbatim in the report.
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

import g0d_config as C  # noqa: E402
import g0d_engine as E  # noqa: E402
import g0d_family as F  # noqa: E402

DRAFT_PREREGISTRATION_PATH = WORKSPACE_DIR / C.DRAFT_PREREGISTRATION_PATH
FROZEN_PREREGISTRATION_PATH = WORKSPACE_DIR / C.FROZEN_PREREGISTRATION_PATH
MANIFEST_PATH = WORKSPACE_DIR / C.MANIFEST_PATH
DEFAULT_OUTPUT_DIR = WORKSPACE_DIR / C.DEFAULT_OUTPUT_DIR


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


# ---------------------------------------------------------------------------
# Config snapshot / freeze integrity.
# ---------------------------------------------------------------------------
def family_name_for(family_version: str) -> str:
    if family_version == "G0d-v1":
        return C.V1_FAMILY_NAME
    if family_version == "G0d-v2":
        return C.V2_FAMILY_NAME
    if family_version == "G0d-v3":
        return C.V3_FAMILY_NAME
    raise ValueError(f"unknown family_version {family_version!r}")


def config_snapshot(
    seeds,
    dev_mode: bool,
    eval_count: int,
    cap_seconds: float,
    family_version: str = C.FAMILY_VERSION,
) -> dict:
    v1 = family_version == "G0d-v1"
    shapes = F.shapes_for(family_version)
    if family_version == "G0d-v2":
        shape_text = (
            "uniform over the 5 full-binary-tree shapes over 4 motif leaves "
            "and 3 composition ops (v2)"
        )
        depth_text = "varies by shape: %s" % (C.PROGRAM_DEPTH_RANGE,)
    elif family_version == "G0d-v3":
        shape_text = (
            "uniform over the 4 equal-depth full-binary-tree shapes over 4 motif "
            "leaves and 3 composition ops (v3; depth-4 balanced shape dropped)"
        )
        depth_text = C.V1_PROGRAM_DEPTH
    else:
        shape_text = "fixed left-comb chain op3(op2(op1(motif_i,motif_j),motif_k),motif_l) (v1)"
        depth_text = C.V1_PROGRAM_DEPTH
    return {
        "package_version": C.PACKAGE_VERSION,
        "harness_version": C.HARNESS_VERSION,
        "family_version": family_version,
        "family": {
            "name": family_name_for(family_version),
            "shape": shape_text,
            "shapes": list(shapes),
            "shape_draw": "uniform over shapes" if not v1 else "fixed",
            "chain_depth": C.CHAIN_DEPTH,
            "program_nodes": C.PROGRAM_NODES,
            "program_depth": depth_text,
            "examples": C.EXAMPLE_COUNT,
            "motifs": C.N_MOTIFS,
            "operator_set": list(C.OPERATOR_SET),
            "operator_restriction": "none (full 12-op set at all composition positions)",
            "modulus": 16,
        },
        "seeds": list(seeds),
        "dev_seeds": list(C.DEV_SEEDS),
        "confirmatory_seeds": list(C.CONFIRMATORY_SEEDS),
        "dev_mode": bool(dev_mode),
        "eval_task_count": eval_count,
        "node_budget_per_task": C.NODE_BUDGET_PER_TASK,
        "op_budget_per_task": C.OP_BUDGET_PER_TASK,
        "seconds_per_task": C.SECONDS_PER_TASK,
        "cap_seconds": cap_seconds,
        "generation": {
            "max_generation_attempts": C.MAX_GENERATION_ATTEMPTS,
            "candidate_stride": C.CANDIDATE_STRIDE,
            "candidate_draw": "candidate_id = index*1000 + attempt, deterministic",
            "degeneracy_depth_limit": C.DEGENERACY_DEPTH_LIMIT,
            "degeneracy_check_modes": list(C.DEGENERACY_CHECK_MODES),
            "brute_filter_op_budget": C.BRUTE_FILTER_OP_BUDGET,
            "brute_filter_max_rounds": C.BRUTE_FILTER_MAX_ROUNDS,
            "brute_filter_seconds": C.BRUTE_FILTER_SECONDS,
            "structured_filter_op_budget": F.structured_filter_op_budget(family_version),
            "structured_filter_seconds": C.C2_FILTER_SECONDS,
            "shallow_probe": (
                {
                    "max_size": C.SHALLOW_PROBE_MAX_SIZE,
                    "op_budget": C.SHALLOW_PROBE_OP_BUDGET,
                    "seconds": C.SHALLOW_PROBE_SECONDS,
                    "leaves": "8 motif atoms + X/Y leaves",
                    "coverage_note": "declared cheaper proxy: size-1 fully, deterministic prefix of size-2 within the sub-budget",
                }
                if family_version == "G0d-v3"
                else None
            ),
            "filter_evaluation_order": list(C.FILTER_EVALUATION_ORDER),
        },
        "solver_bounds": {
            "c0_max_program_nodes": C.PROGRAM_NODES,
            "c2_max_compound_depth": C.C2_MAX_COMPOUND_DEPTH,
            "p1_max_compound_depth": C.P1_MAX_COMPOUND_DEPTH,
            "c2_move_classes": [
                "M1 atom-peel + exact inverse tables (both argument positions)",
                "M2 guessed one-level operand + exact inverse tables",
                "M3 guess-and-check for non-invertible operators (bounded K1 forward candidates + exact preimage masks)",
            ],
            "c2_scheduling": (
                "v3 invertibility-aware root-op scheduling: phase 1 interleaves "
                "M1 for invertible candidate root ops with BOUNDED M3 (%d guesses/"
                "orientation) at non-invertible candidate root ops; phase 2 extends "
                "M3; phase 3 runs M2. No full M2/M1 sweep precedes the M3 chance."
                % C.V3_M3_INITIAL_GUESSES_PER_ORIENTATION
            ),
        },
        "thresholds": {
            "gate_max_plain_solve_rate": C.GATE_MAX_PLAIN_SOLVE_RATE,
            "gate_max_brute_solve_rate": C.GATE_MAX_BRUTE_SOLVE_RATE,
            "gate_min_structured_solve_rate": C.GATE_MIN_STRUCTURED_SOLVE_RATE,
            "p1_template_forced_threshold": C.P1_TEMPLATE_FORCED_THRESHOLD,
        },
        "structural_checks": {
            "applicable": not v1,
            "min_non_first_invertible_root_fraction": C.STRUCT_MIN_NON_FIRST_INVERTIBLE_ROOT_FRACTION,
            "require_all_12_ops_at_composition_positions": C.STRUCT_REQUIRE_ALL_12_OPS,
            "require_all_5_shapes": C.STRUCT_REQUIRE_ALL_5_SHAPES,
            "p1_max_solve_rate_strict": C.STRUCT_P1_MAX_SOLVE_RATE,
            "c2_min_gate_solve_rate": C.GATE_MIN_STRUCTURED_SOLVE_RATE,
        },
        "arms": [name for name, _ in E.gate_arms_for(family_version)],
        "report_only_probes": [name for name, _ in E.PROBE_ARMS],
        "output_dir": str(DEFAULT_OUTPUT_DIR),
        "manifest_path": str(MANIFEST_PATH),
        "frozen_preregistration_path": str(FROZEN_PREREGISTRATION_PATH),
        "draft_preregistration_path": str(DRAFT_PREREGISTRATION_PATH),
        "op_accounting": C.OP_ACCOUNTING,
    }


def freeze_integrity() -> dict:
    """Check the freeze markers required for a confirmatory run.

    Required: a frozen owner-approved pre-registration at
    ``axion-deep3/G0D-PRE-REGISTRATION.md`` and a manifest at
    ``axion-deep3/manifest-g0d1.json`` whose listed file hashes all match the
    current harness and whose pre-registration hash matches the frozen
    pre-registration.  A dev smoke may run without them (disclosed dev-only).
    """
    frozen_present = FROZEN_PREREGISTRATION_PATH.is_file()
    frozen_sha = sha256_file(FROZEN_PREREGISTRATION_PATH)
    draft_sha = sha256_file(DRAFT_PREREGISTRATION_PATH)
    result = {
        "required_for_confirmatory": [
            str(FROZEN_PREREGISTRATION_PATH),
            str(MANIFEST_PATH),
        ],
        "manifest_present": MANIFEST_PATH.is_file(),
        "frozen_preregistration_present": frozen_present,
        "frozen_preregistration_sha256": frozen_sha,
        "draft_preregistration_present": DRAFT_PREREGISTRATION_PATH.is_file(),
        "draft_preregistration_sha256": draft_sha,
        "draft_preregistration_status": "draft_not_frozen",
        "passed": False,
    }
    if not MANIFEST_PATH.is_file():
        result["status"] = "manifest_absent"
        result["note"] = (
            "No freeze manifest: confirmatory seeds refused; permitted only for "
            "a dev smoke (dev_mode true, not gate evidence)."
        )
        return result
    result["manifest_sha256"] = sha256_file(MANIFEST_PATH)
    try:
        with open(MANIFEST_PATH, encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        result["status"] = "manifest_unreadable"
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result
    expected = {}
    for entry in manifest.get("files", []):
        expected[entry.get("path")] = entry.get("sha256")
    mismatches = []
    matched = 0
    for relative in C.MANIFEST_PATHS:
        actual = sha256_file(WORKSPACE_DIR / relative)
        wanted = expected.get(relative)
        if wanted is None or actual != wanted:
            mismatches.append({"file": relative, "expected": wanted, "actual": actual})
        else:
            matched += 1
    manifest_prereg_sha = manifest.get("pre_registration_sha256")
    prereg_match = (
        frozen_sha is not None and manifest_prereg_sha is not None and frozen_sha == manifest_prereg_sha
    )
    result.update(
        {
            "files_checked": len(C.MANIFEST_PATHS),
            "files_matched": matched,
            "mismatches": mismatches,
            "manifest_pre_registration_sha256": manifest_prereg_sha,
            "pre_registration_match": prereg_match,
            "manifest_status_field": manifest.get("status"),
            "status": "verified" if (not mismatches and prereg_match) else "mismatch",
            "passed": bool(not mismatches and prereg_match),
        }
    )
    return result


# ---------------------------------------------------------------------------
# Sanity checks (harness integrity; must pass before any gate evaluation).
# ---------------------------------------------------------------------------
def sanity_checks(seed: int, family_version: str = C.FAMILY_VERSION) -> dict:
    v1 = family_version == "G0d-v1"
    v2 = family_version == "G0d-v2"
    v3 = family_version == "G0d-v3"
    expected_shapes = F.shapes_for(family_version)
    if v2:
        depth_min, depth_max = C.PROGRAM_DEPTH_RANGE
    else:
        depth_min = depth_max = C.V1_PROGRAM_DEPTH
    probes = [
        F.make_candidate(seed, candidate_id, family_version) for candidate_id in range(3)
    ]
    probe_shapes = [
        {
            "candidate_id": probe["candidate_index"],
            "shape": probe["shape"],
            "program_size": probe["program_size"],
            "program_depth": probe["program_depth"],
            "examples": len(probe["examples"]),
            "ops": probe["ops"],
        }
        for probe in probes
    ]
    shape_ok = all(
        probe["program_size"] == C.PROGRAM_NODES
        and depth_min <= probe["program_depth"] <= depth_max
        and len(probe["examples"]) == C.EXAMPLE_COUNT
        and len({(x, y) for x, y, _ in probe["examples"]}) == C.EXAMPLE_COUNT
        and all(0 <= op < C.N_OPERATORS for op in probe["ops"])
        and probe["shape"] in expected_shapes
        for probe in probes
    )

    # Determinism: identical re-generation and identical filtered task hash.
    repeat = F.make_candidate(seed, probes[0]["candidate_index"], family_version)
    determinism_ok = (
        repeat["program_repr"] == probes[0]["program_repr"]
        and repeat["target_behavior"] == probes[0]["target_behavior"]
        and repeat["examples"] == probes[0]["examples"]
        and repeat["shape"] == probes[0]["shape"]
    )
    task_a = F.make_admissible_task(seed, 0, family_version)
    task_b = F.make_admissible_task(seed, 0, family_version)
    determinism_ok = determinism_ok and (F.task_sha256(task_a) == F.task_sha256(task_b))
    probe_ok = (
        isinstance(task_a.get("filter"), dict)
        and task_a["filter"]["attempts"] >= 1
        and task_a["program_size"] == C.PROGRAM_NODES
        and len(F.task_sha256(task_a)) == 64
        and len(task_a["target_function_sha256"]) == 64
        and task_a["family_version"] == family_version
    )

    # Raw-draw diversity: no invertibility restriction anywhere in generation,
    # and all shapes for the version are drawn.
    raw_ops = set()
    raw_shapes = set()
    for candidate_id in range(64):
        candidate = F.make_candidate(seed, candidate_id, family_version)
        raw_ops.update(candidate["ops"])
        raw_shapes.add(candidate["shape"])
    operator_diversity_ok = len(raw_ops) == C.N_OPERATORS
    shape_diversity_ok = len(raw_shapes) == len(expected_shapes)

    # The admission-tier structured solver must actually solve the probe task at
    # the version's tier budget and its solution must verify on the examples.
    tier_budget = F.structured_filter_op_budget(family_version)
    solver = E.structured_solver_for(family_version)
    solved_program, solver_ops, solver_reason = solver(
        task_a, tier_budget, C.C2_FILTER_SECONDS
    )
    structured_ok = bool(
        solved_program is not None and F.program_behavior_is_target(solved_program, task_a)
    )

    # v3 shallow-representation probe sanity: a synthetic size-1 atom
    # composition must be caught by the bounded probe.
    shallow_probe_ok = True
    shallow_probe_detail = None
    if v3:
        from dsl import node as _node
        from structured import MOTIFS as _MOTIFS

        shallow_program = _node(0, _MOTIFS[0], _MOTIFS[1])
        shallow_task = {
            "examples": task_a["examples"],
            "target_behavior": E.program_behavior(shallow_program, task_a["examples"]),
        }
        sp_program, sp_ops, sp_reason, sp_info = E.shallow_probe(
            shallow_task,
            C.SHALLOW_PROBE_OP_BUDGET,
            C.SHALLOW_PROBE_SECONDS,
            C.SHALLOW_PROBE_MAX_SIZE,
        )
        shallow_probe_ok = sp_program is not None
        shallow_probe_detail = {
            "synthetic_size1_atom_composition_caught": sp_program is not None,
            "reason": sp_reason,
            "probe_ops": sp_ops,
            "info": sp_info,
            "declared": {
                "max_size": C.SHALLOW_PROBE_MAX_SIZE,
                "op_budget": C.SHALLOW_PROBE_OP_BUDGET,
                "seconds": C.SHALLOW_PROBE_SECONDS,
            },
        }

    inverse_sanity = E.inverse_tables_sanity()
    depth2 = F.depth_le_2_diagnostics()
    budget_ok = (
        C.OP_BUDGET_PER_TASK == C.NODE_BUDGET_PER_TASK * C.EXAMPLE_COUNT == 480_000
        and C.EXAMPLE_COUNT == 24
        and C.SECONDS_PER_TASK == 2.0
        and 0.0 <= C.GATE_MAX_PLAIN_SOLVE_RATE <= 1.0
        and 0.0 <= C.GATE_MAX_BRUTE_SOLVE_RATE <= 1.0
        and 0.0 <= C.GATE_MIN_STRUCTURED_SOLVE_RATE <= 1.0
        and 0.0 < C.P1_TEMPLATE_FORCED_THRESHOLD <= 1.0
        and (C.C2_FILTER_OP_BUDGET == 4 * C.OP_BUDGET_PER_TASK if v2 else True)
        and (C.C3_FILTER_OP_BUDGET == 2 * C.OP_BUDGET_PER_TASK if v3 else True)
        and (C.SHALLOW_PROBE_OP_BUDGET < C.OP_BUDGET_PER_TASK if v3 else True)
        and (len(C.SHAPES) == 5 if v2 else True)
        and (len(C.V3_SHAPES) == 4 if v3 else True)
    )
    seeds_ok = (
        len(set(C.DEV_SEEDS)) == 3
        and len(set(C.CONFIRMATORY_SEEDS)) == 3
        and not (set(C.DEV_SEEDS) & set(C.CONFIRMATORY_SEEDS))
    )
    checks = {
        "shape_ok": {
            "passed": shape_ok,
            "probes": probe_shapes,
            "note": "program size 11, homogeneous version depth, 24 unique example pairs, ops in full 0-11 set",
        },
        "determinism_ok": {"passed": determinism_ok},
        "admission_probe_ok": {
            "passed": probe_ok,
            "candidate_index": task_a["candidate_index"],
            "shape": task_a["shape"],
            "attempts": task_a["filter"]["attempts"],
        },
        "operator_diversity_ok": {
            "passed": operator_diversity_ok,
            "distinct_ops_in_64_draws": len(raw_ops),
            "ops_seen": sorted(raw_ops),
            "note": "generation draws uniformly from the full 12-op set (no invertibility restriction)",
        },
        "shape_diversity_ok": {
            "passed": shape_diversity_ok,
            "shapes_seen": sorted(raw_shapes),
            "shapes_expected": list(expected_shapes),
            "note": "v2 draws 5 shapes; v3 draws the 4 equal-depth shapes",
        },
        "structured_solver_ok": {
            "passed": structured_ok,
            "reason": solver_reason,
            "ops": solver_ops,
            "tier_op_budget": tier_budget,
            "note": "the admission-tier C2 solved the admitted probe task and its solution verifies on the visible examples",
        },
        "shallow_probe_sanity": {
            "passed": shallow_probe_ok,
            "detail": shallow_probe_detail,
            "note": "v3 shallow-representation probe catches a synthetic size-1 atom composition within the declared sub-budget",
        },
        "inverse_table_sanity": inverse_sanity,
        "full_domain_degeneracy_table": depth2,
        "budget_arithmetic_ok": {"passed": budget_ok},
        "seed_disjointness_ok": {"passed": seeds_ok},
    }
    passed = all(
        value["passed"] if isinstance(value, dict) else bool(value) for value in checks.values()
    )
    return {
        "checks": checks,
        "passed": passed,
        "probe_seed": seed,
        "family_version": family_version,
    }


# ---------------------------------------------------------------------------
# Gate run: admitted family per seed, then C0/C1/C2 (gate arms) and P1 (probe).
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Gate run: admitted family per seed, then C0/C1/C2 (gate arms) and P1 (probe).
# ---------------------------------------------------------------------------
def _arm_summary(arm_result: dict) -> dict:
    return {
        "arm": arm_result["arm"],
        "op_budget": arm_result["op_budget"],
        "tasks": arm_result["tasks"],
        "solved": arm_result["solved"],
        "solve_rate": arm_result["solve_rate"],
        "mean_ops": arm_result["mean_ops"],
        "max_ops": arm_result["max_ops"],
        "reasons": arm_result["reasons"],
    }


def _per_shape_rates(seed_blocks, arm_names) -> dict:
    per_shape = {}
    for block in seed_blocks.values():
        for record in block["per_task"]:
            entry = per_shape.setdefault(
                record["shape"],
                {"tasks": 0, "arms": {name: {"solved": 0} for name in arm_names}},
            )
            entry["tasks"] += 1
            for name in arm_names:
                if record[name]["solved"]:
                    entry["arms"][name]["solved"] += 1
    for entry in per_shape.values():
        for name in arm_names:
            entry["arms"][name]["solve_rate"] = (
                entry["arms"][name]["solved"] / entry["tasks"] if entry["tasks"] else 0.0
            )
    return per_shape


def _per_root_op_rates(seed_blocks, arm_names) -> dict:
    """C2/C0/C1/P1 rates grouped by the generator's ROOT composition operator."""
    per_root = {}
    for block in seed_blocks.values():
        for record in block["per_task"]:
            entry = per_root.setdefault(
                str(record["root_op"]),
                {
                    "tasks": 0,
                    "root_op_first_invertible": record["root_op_first_invertible"],
                    "arms": {name: {"solved": 0} for name in arm_names},
                },
            )
            entry["tasks"] += 1
            for name in arm_names:
                if record[name]["solved"]:
                    entry["arms"][name]["solved"] += 1
    for entry in per_root.values():
        for name in arm_names:
            entry["arms"][name]["solve_rate"] = (
                entry["arms"][name]["solved"] / entry["tasks"] if entry["tasks"] else 0.0
            )
    return per_root


def _c2_solved_by_path(seed_blocks) -> dict:
    paths = {}
    for block in seed_blocks.values():
        for record in block["per_task"]:
            c2 = record["c2_structured"]
            if not c2["solved"]:
                continue
            path = c2["reason"]
            paths[path] = paths.get(path, 0) + 1
    return paths


def run_gate(
    seeds,
    eval_count: int,
    deadline: float,
    include_p1: bool,
    family_version: str = C.FAMILY_VERSION,
) -> dict:
    started = time.monotonic()
    v1 = family_version == "G0d-v1"
    v2 = family_version == "G0d-v2"
    v3 = family_version == "G0d-v3"
    arms_for_seed = list(E.gate_arms_for(family_version)) + (
        list(E.PROBE_ARMS) if include_p1 else []
    )
    arm_names = [name for name, _ in arms_for_seed]
    seed_blocks = {}
    arm_totals = {name: {"tasks": 0, "solved": 0, "ops_total": 0, "max_ops": 0} for name in arm_names}
    filter_totals = {
        "tasks": 0,
        "generation_attempts": 0,
        "rejections": {reason: 0 for reason in C.FILTER_EVALUATION_ORDER},
        "degenerate_detail": {mode: 0 for mode in C.DEGENERACY_CHECK_MODES},
        "shallow_probe_admitted_probe_ops": 0,
        "shallow_probe_admitted_probe_creations": 0,
        "candidates_drawn": 0,
    }
    admitted_tasks_all = []
    for seed in seeds:
        if time.monotonic() > deadline:
            raise TimeoutError("wall-clock cap reached before seed task generation")
        seed_tasks, filter_stats = F.make_eval_tasks(
            seed, eval_count, family_version=family_version, deadline=deadline
        )
        per_seed = {
            "filter_stats": filter_stats,
            "family_ops": F.op_histograms(seed_tasks),
            "arms": {},
            "per_task": [],
        }
        if time.monotonic() > deadline:
            raise TimeoutError("wall-clock cap reached before arm evaluation")
        arm_results = {}
        for arm_name, solve_fn in arms_for_seed:
            result = E.evaluate_arm(
                seed_tasks,
                arm_name,
                solve_fn,
                op_budget=C.OP_BUDGET_PER_TASK,
                max_seconds=C.SECONDS_PER_TASK,
                deadline=deadline,
            )
            arm_results[arm_name] = result
            per_seed["arms"][arm_name] = _arm_summary(result)
            totals = arm_totals[arm_name]
            totals["tasks"] += result["tasks"]
            totals["solved"] += result["solved"]
            totals["ops_total"] += result["mean_ops"] * result["tasks"]
            totals["max_ops"] = max(totals["max_ops"], result["max_ops"])
        for index, task in enumerate(seed_tasks):
            record = {
                "seed": seed,
                "index": task["index"],
                "candidate_index": task["candidate_index"],
                "family_version": family_version,
                "shape": task["shape"],
                "root_op": task["ops_by_position"]["root"][0],
                "root_op_first_invertible": (
                    task["ops_by_position"]["root"][0] in E.FIRST_INVERTIBLE_OPS
                ),
                "ops_generator": task["ops"],
                "ops_by_position": task["ops_by_position"],
                "motif_indices": task["motif_indices"],
                "program_repr": task["program_repr"],
                "program_depth": task["program_depth"],
                "task_sha256": F.task_sha256(task),
                "target_function_sha256": task["target_function_sha256"],
                "filter_attempts": task["filter"]["attempts"],
            }
            for arm_name in arm_names:
                record[arm_name] = arm_results[arm_name]["per_task"][index]
            per_seed["per_task"].append(record)
        seed_blocks[str(seed)] = per_seed
        admitted_tasks_all.extend(seed_tasks)
        filter_totals["tasks"] += filter_stats["tasks"]
        filter_totals["generation_attempts"] += filter_stats["generation_attempts"]
        filter_totals["candidates_drawn"] += filter_stats["candidates_drawn"]
        for reason, value in filter_stats["rejections"].items():
            filter_totals["rejections"][reason] += value
        for reason, value in filter_stats["degenerate_detail"].items():
            filter_totals["degenerate_detail"][reason] += value
        if filter_stats.get("shallow_probe"):
            filter_totals["shallow_probe_admitted_probe_ops"] += filter_stats[
                "shallow_probe"
            ]["admitted_task_probe_ops_total"]
            filter_totals["shallow_probe_admitted_probe_creations"] += filter_stats[
                "shallow_probe"
            ]["admitted_task_probe_creations_total"]

    summary = {}
    for name in arm_names:
        totals = arm_totals[name]
        if not totals["tasks"]:
            continue
        summary[name] = {
            "op_budget": C.OP_BUDGET_PER_TASK,
            "tasks": totals["tasks"],
            "solved": totals["solved"],
            "solve_rate": totals["solved"] / totals["tasks"],
            "mean_ops": totals["ops_total"] / totals["tasks"],
            "max_ops": totals["max_ops"],
        }

    checks = {
        "hardness_ok": summary["c0_plain"]["solve_rate"] <= C.GATE_MAX_PLAIN_SOLVE_RATE,
        "non_forcedness_ok": summary["c1_brute"]["solve_rate"] <= C.GATE_MAX_BRUTE_SOLVE_RATE,
        "headroom_ok": summary["c2_structured"]["solve_rate"] >= C.GATE_MIN_STRUCTURED_SOLVE_RATE,
    }
    family_ops = F.op_histograms(admitted_tasks_all)
    structural_admitted = F.structural_stats(admitted_tasks_all, family_version)
    per_shape = _per_shape_rates(seed_blocks, arm_names)
    per_root_op = _per_root_op_rates(seed_blocks, arm_names)
    c2_solved_by_path = _c2_solved_by_path(seed_blocks)
    p1_rate = summary["p1_template"]["solve_rate"] if include_p1 else None
    forcedness = {
        "probe": "p1_template",
        "included": include_p1,
        "p1_solve_rate": p1_rate,
        "p1_threshold": C.P1_TEMPLATE_FORCED_THRESHOLD,
        "template_forced": bool(
            include_p1
            and p1_rate is not None
            and p1_rate >= C.P1_TEMPLATE_FORCED_THRESHOLD
        ),
        "note": (
            "v1: report-only forcedness probe per draft section 1; v2/v3: structural "
            "check (iv) requires P1 < the same threshold on the admitted set."
        ),
    }
    admission_bias = {
        "admitted_tasks": len(admitted_tasks_all),
        "op1_first_invertible_fraction": family_ops["invertible_counts"]["op1_first_invertible"]
        / max(1, len(admitted_tasks_all)),
        "op2_first_invertible_fraction": family_ops["invertible_counts"]["op2_first_invertible"]
        / max(1, len(admitted_tasks_all)),
        "op3_first_invertible_fraction": family_ops["invertible_counts"]["op3_first_invertible"]
        / max(1, len(admitted_tasks_all)),
        "note": (
            "Back-compatible flat op-slot view (v1 semantics). For v2/v3 the "
            "authoritative admitted-set structure is the 'structural' section "
            "(root/middle/inner op distributions, shapes, non-first-invertible root fraction)."
        ),
    }
    structural_checks = {}
    structural_applicable = not v1
    if structural_applicable:
        shape_check_key = "all_4_shapes_ok" if v3 else "all_5_shapes_ok"
        structural_checks = {
            "non_first_invertible_root_fraction_ok": (
                structural_admitted["non_first_invertible_root_fraction"]
                >= C.STRUCT_MIN_NON_FIRST_INVERTIBLE_ROOT_FRACTION
            ),
            "all_12_ops_at_composition_positions_ok": bool(
                structural_admitted["all_12_ops_at_composition_positions"]
            ),
            shape_check_key: bool(structural_admitted["all_shapes_present"]),
            "p1_below_forcedness_threshold_ok": bool(
                include_p1
                and p1_rate is not None
                and p1_rate < C.STRUCT_P1_MAX_SOLVE_RATE
            ),
        }
    structural = {
        "applicable": structural_applicable,
        "family_version": family_version,
        "admitted_set": structural_admitted,
        "per_shape_arm_rates": per_shape,
        "per_root_op_arm_rates": per_root_op,
        "c2_gate_solved_by_path": c2_solved_by_path,
        "c2_gate_rate_by_root_invertibility": (
            {
                "first_invertible_root": (
                    sum(
                        1
                        for block in seed_blocks.values()
                        for record in block["per_task"]
                        if record["root_op_first_invertible"]
                        and record["c2_structured"]["solved"]
                    )
                    / max(
                        1,
                        sum(
                            1
                            for block in seed_blocks.values()
                            for record in block["per_task"]
                            if record["root_op_first_invertible"]
                        ),
                    )
                ),
                "non_first_invertible_root": (
                    sum(
                        1
                        for block in seed_blocks.values()
                        for record in block["per_task"]
                        if not record["root_op_first_invertible"]
                        and record["c2_structured"]["solved"]
                    )
                    / max(
                        1,
                        sum(
                            1
                            for block in seed_blocks.values()
                            for record in block["per_task"]
                            if not record["root_op_first_invertible"]
                        ),
                    )
                ),
            }
            if not v1
            else None
        ),
        "checks": structural_checks,
        "passed": all(structural_checks.values()) if structural_applicable else None,
    }
    filter_guarantees = {
        "c1_solve_rate_filter_guaranteed": True,
        "c2_solve_rate_filter_guaranteed": v1,
        "interpretation": (
            "C1 is filter-guaranteed near 0 by the brute-resistance admission filter. "
            + (
                "v1: C2@gate was filter-guaranteed to 1.000 by the gate-budget "
                "structured-solvability filter (circular; the v1 pilot failure). "
                "v2/v3: the structured-solvability filter is an existence tier "
                "(v2 4x, v3 2x gate budget), so C2@gate is MEASURED and is not "
                "filter-guaranteed."
                if not v1
                else ""
            )
            + " The load-bearing numbers are C0, C2@gate, P1, and the admitted-set "
            "structural checks."
        ),
    }
    failed_checks = [name for name, value in checks.items() if not value]
    if structural_applicable:
        failed_checks += [name for name, value in structural_checks.items() if not value]
    family_passed = not failed_checks
    budget_equality = {
        "op_budget_per_task": C.OP_BUDGET_PER_TASK,
        "node_budget_equivalent": C.NODE_BUDGET_PER_TASK,
        "examples": C.EXAMPLE_COUNT,
        "arm_max_ops": {name: entry["max_ops"] for name, entry in summary.items()},
        "all_arms_within_budget": all(
            entry["max_ops"] <= C.OP_BUDGET_PER_TASK for entry in summary.values()
        ),
        "note": "budget spend is checked before each charge; no arm can exceed the counted budget",
    }
    return {
        "seeds": list(seeds),
        "eval_task_count": eval_count,
        "family_version": family_version,
        "per_seed": seed_blocks,
        "summary": summary,
        "checks": checks,
        "passed": all(checks.values()),
        "family_passed": family_passed,
        "failed_checks": failed_checks,
        "budget_equality": budget_equality,
        "forcedness": forcedness,
        "admission_bias": admission_bias,
        "structural": structural,
        "family_ops": family_ops,
        "filter_guarantees": filter_guarantees,
        "filter_stats": {
            "tasks": filter_totals["tasks"],
            "generation_attempts": filter_totals["generation_attempts"],
            "candidates_drawn": filter_totals["candidates_drawn"],
            "rejections": filter_totals["rejections"],
            "degenerate_detail": filter_totals["degenerate_detail"],
            "degeneracy_check_modes": list(C.DEGENERACY_CHECK_MODES),
            "structured_filter_op_budget": F.structured_filter_op_budget(family_version),
            "shallow_probe": (
                {
                    "max_size": C.SHALLOW_PROBE_MAX_SIZE,
                    "op_budget": C.SHALLOW_PROBE_OP_BUDGET,
                    "admitted_task_probe_ops_total": filter_totals[
                        "shallow_probe_admitted_probe_ops"
                    ],
                    "admitted_task_probe_creations_total": filter_totals[
                        "shallow_probe_admitted_probe_creations"
                    ],
                }
                if v3
                else None
            ),
            "admitted_fraction_of_draws": (
                filter_totals["tasks"] / filter_totals["candidates_drawn"]
                if filter_totals["candidates_drawn"]
                else 0.0
            ),
            "evaluation_order": list(C.FILTER_EVALUATION_ORDER),
        },
        "elapsed_arm_seconds": round(time.monotonic() - started, 3),
    }


# ---------------------------------------------------------------------------
# Manifest helper (--write-manifest; not run unless asked).
# ---------------------------------------------------------------------------
def write_manifest(force: bool = False) -> int:
    if MANIFEST_PATH.is_file() and not force:
        print(
            f"g0d_gate: {MANIFEST_PATH} already exists; refusing to overwrite a "
            "freeze marker (pass --force-manifest only if intentionally re-freezing "
            "before any run).",
            file=sys.stderr,
        )
        return 2
    config = config_snapshot(
        C.SEEDS, dev_mode=False, eval_count=C.EVAL_TASK_COUNT, cap_seconds=C.DEFAULT_CAP_SECONDS
    )
    frozen_sha = sha256_file(FROZEN_PREREGISTRATION_PATH)
    files = []
    for relative in C.MANIFEST_PATHS:
        path = WORKSPACE_DIR / relative
        files.append(
            {
                "path": relative,
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size if path.is_file() else None,
            }
        )
    draft_sha = sha256_file(DRAFT_PREREGISTRATION_PATH)
    files.append(
        {
            "path": C.DRAFT_PREREGISTRATION_PATH,
            "role": "draft_protocol",
            "sha256": draft_sha,
            "bytes": (
                DRAFT_PREREGISTRATION_PATH.stat().st_size
                if DRAFT_PREREGISTRATION_PATH.is_file()
                else None
            ),
        }
    )
    if FROZEN_PREREGISTRATION_PATH.is_file():
        files.append(
            {
                "path": C.FROZEN_PREREGISTRATION_PATH,
                "role": "frozen_protocol",
                "sha256": frozen_sha,
                "bytes": FROZEN_PREREGISTRATION_PATH.stat().st_size,
            }
        )
    manifest = {
        "manifest_version": "1.0",
        "package": "axion-deep3",
        "package_version": C.PACKAGE_VERSION,
        "family_version": C.FAMILY_VERSION,
        "kind": "G0d2_admissibility_gate_harness",
        "generated_at_utc": iso_now(),
        "config": config,
        "pre_registration": C.FROZEN_PREREGISTRATION_PATH,
        "pre_registration_sha256": frozen_sha,
        "draft_pre_registration": C.DRAFT_PREREGISTRATION_PATH,
        "draft_pre_registration_sha256": draft_sha,
        "files": files,
        "status": (
            "complete_freeze_candidate"
            if frozen_sha is not None
            else "incomplete_missing_frozen_pre_registration"
        ),
        "note": (
            "Written by the harness --write-manifest helper. A confirmatory run also "
            "requires the frozen pre-registration above and explicit owner "
            "authorization naming interpreter, cap, output directory, and stop "
            "conditions."
        ),
        "non_claims": list(C.NON_CLAIMS),
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    print(f"manifest: {MANIFEST_PATH} status={manifest['status']}")
    return 0


# ---------------------------------------------------------------------------
# Report writing / CLI.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Report writing / CLI.
# ---------------------------------------------------------------------------
def write_report(
    report: dict,
    output_dir: Path,
    started_utc: str,
    dev_mode: bool,
    family_version: str = C.FAMILY_VERSION,
) -> Path:
    stamp = datetime.strptime(started_utc[:19], "%Y-%m-%dT%H:%M:%S").strftime("%Y%m%dT%H%M%SZ")
    if family_version == "G0d-v2":
        prefix = C.V2_DEV_REPORT_PREFIX if dev_mode else C.V2_REPORT_PREFIX
    elif family_version == "G0d-v3":
        prefix = C.V3_DEV_REPORT_PREFIX if dev_mode else C.V3_REPORT_PREFIX
    else:
        prefix = C.DEV_REPORT_PREFIX if dev_mode else C.REPORT_PREFIX
    path = output_dir / f"{prefix}-{stamp}.json"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return path


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AXION-deep3 G0d depth-3 composition family admissibility gate (draft harness v0.2)."
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="isolated report directory (default: g0d-output)",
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
        help="non-confirmatory smoke on DEV_SEEDS only (dev_mode true in report)",
    )
    parser.add_argument(
        "--family-version",
        choices=C.SUPPORTED_FAMILY_VERSIONS,
        default=C.FAMILY_VERSION,
        help="family version switch: G0d-v2 (default, variable shapes) or G0d-v1 (kept for reruns)",
    )
    parser.add_argument(
        "--no-p1",
        action="store_true",
        help="skip the P1 template probe (v2 structural check (iv) then cannot be certified)",
    )
    parser.add_argument(
        "--write-manifest",
        action="store_true",
        help="write axion-deep3/manifest-g0d1.json freeze-markers manifest and exit",
    )
    parser.add_argument(
        "--force-manifest",
        action="store_true",
        help="with --write-manifest, overwrite an existing manifest (re-freeze)",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.write_manifest:
        return write_manifest(force=args.force_manifest)

    dev_mode = bool(args.dev_mode)
    family_version = args.family_version
    v1 = family_version == "G0d-v1"
    v2 = family_version == "G0d-v2"
    v3 = family_version == "G0d-v3"
    seeds = C.DEV_SEEDS if dev_mode else C.CONFIRMATORY_SEEDS
    eval_count = C.DEV_TASK_COUNT if dev_mode else C.EVAL_TASK_COUNT
    requested_cap = float(args.cap_seconds)
    cap_seconds = min(requested_cap, C.DEV_CAP_SECONDS) if dev_mode else requested_cap
    started_utc = iso_now()
    started = time.monotonic()
    # The internal wall-clock deadline covers the whole run (sanity + gate).
    deadline = started + cap_seconds
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "experiment": "G0d_depth3_family_admissibility_gate",
        "harness_version": C.HARNESS_VERSION,
        "package_version": C.PACKAGE_VERSION,
        "family_version": family_version,
        "status": "running",
        "decision": None,
        "decision_scope": (
            "dev_smoke_only_not_gate_evidence" if dev_mode else "confirmatory_gate"
        ),
        "dev_mode": dev_mode,
        "started_at_utc": started_utc,
        "authorization": {
            "interpreter": sys.executable,
            "python_version": platform.python_version(),
            "requested_cap_seconds": requested_cap,
            "effective_cap_seconds": cap_seconds,
            "cap_semantics": (
                "single internal deadline = run start + effective cap; applies to sanity "
                "checks, task generation, and every arm evaluation"
            ),
            "family_version": family_version,
            "output_dir": str(output_dir),
            "run_scope": (
                "dev smoke on declared dev seeds only; pre-freeze; not gate evidence"
                if dev_mode
                else "confirmatory seeds require freeze markers and explicit owner authorization"
            ),
            "note": C.STATUS_NOTE,
        },
        "evidence_status": {
            "executed_by_invoker": True,
            "independently_reviewed": False,
            "runtime_monitored": False,
            "dev_smoke": dev_mode,
        },
        "environment": {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "stdlib_only": True,
            "numpy_used": False,
            "network_used": False,
        },
        "artifacts": {
            "code_sha256": {
                name: sha256_file(WORKSPACE_DIR / name) for name in C.MANIFEST_PATHS
            },
            "manifest_sha256": sha256_file(MANIFEST_PATH),
            "draft_preregistration_sha256": sha256_file(DRAFT_PREREGISTRATION_PATH),
            "frozen_preregistration_sha256": sha256_file(FROZEN_PREREGISTRATION_PATH),
        },
        "freeze_integrity": None,
        "config": config_snapshot(seeds, dev_mode, eval_count, cap_seconds, family_version),
        "op_accounting": C.OP_ACCOUNTING,
        "filter_documentation": {
            "evaluation_order": list(C.FILTER_EVALUATION_ORDER),
            "draft_section_2_listed_order": [
                "degenerate_full_domain",
                "brute_solvable",
                "structured_solvable",
            ],
            "degeneracy_check_modes": list(C.DEGENERACY_CHECK_MODES),
            "degeneracy_reading_note": (
                "The draft's 'full 256-input function is not representable by a "
                "program of depth <= 2' is implemented under BOTH readings as generic "
                "full-domain brute checks; a candidate is rejected if either fires."
            ),
            "structured_filter_op_budget": F.structured_filter_op_budget(family_version),
            "structured_filter_tier_note": (
                "v1 admission required C2 at the GATE budget (filter-guaranteed; the "
                "documented v1 pilot failure). v2 admission is a 4x-gate-budget "
                "existence tier and v3 a 2x-gate-budget existence tier, so C2@gate is "
                "measured, not guaranteed."
                if not v1
                else "v1: C2 at the gate budget (kept verbatim for reruns)."
            ),
            "order_note": (
                "The filters are conjunctive; the harness evaluates them cheapest/most "
                "selective first for runtime. Reordering a conjunction cannot change the "
                "admitted set. Per-reason rejection counts are recorded below."
            ),
        },
        "sanity": None,
        "gate": None,
        "decision_rule": {
            "gate_checks": {
                "hardness_ok": "c0_plain solve_rate <= %s" % C.GATE_MAX_PLAIN_SOLVE_RATE,
                "non_forcedness_ok": "c1_brute solve_rate <= %s" % C.GATE_MAX_BRUTE_SOLVE_RATE,
                "headroom_ok": "c2_structured solve_rate >= %s" % C.GATE_MIN_STRUCTURED_SOLVE_RATE,
            },
            "structural_checks_v2_v3": {
                "non_first_invertible_root_fraction_ok": ">= %s"
                % C.STRUCT_MIN_NON_FIRST_INVERTIBLE_ROOT_FRACTION,
                "all_12_ops_at_composition_positions_ok": True,
                "all_4_shapes_ok_v3_or_all_5_shapes_ok_v2": True,
                "p1_below_forcedness_threshold_ok": "p1 template solve_rate < %s"
                % C.STRUCT_P1_MAX_SOLVE_RATE,
            },
            "v1_forcedness_rejection": (
                "v1 only: p1_template solve_rate >= %s => family rejected upstream (draft section 3)"
                % C.P1_TEMPLATE_FORCED_THRESHOLD
            ),
            "dev_mode_note": "dev-mode outcomes are disclosed dev-only and cannot move thresholds",
        },
        "elapsed_seconds": None,
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        report["freeze_integrity"] = freeze_integrity()
        if not dev_mode and not report["freeze_integrity"]["passed"]:
            report["status"] = "harness_error"
            report["decision"] = "no_decision_freeze_mismatch"
            report["decision_reason"] = (
                "confirmatory seeds refused: required freeze manifest and/or frozen "
                "pre-registration absent or mismatched; dev mode is the only permitted use"
            )
            exit_code = 2
        else:
            report["sanity"] = sanity_checks(seeds[0], family_version)
            if not report["sanity"]["passed"]:
                failed = [
                    name
                    for name, value in report["sanity"]["checks"].items()
                    if not (value["passed"] if isinstance(value, dict) else bool(value))
                ]
                report["status"] = "harness_error"
                report["decision"] = "no_decision_sanity_failed"
                report["decision_reason"] = f"failed sanity checks: {failed}"
                exit_code = 2
            else:
                gate_phase_started = time.monotonic()
                report["gate"] = run_gate(
                    seeds,
                    eval_count,
                    deadline,
                    include_p1=not args.no_p1,
                    family_version=family_version,
                )
                report["gate"]["wall_clock_seconds"] = round(
                    time.monotonic() - gate_phase_started, 3
                )
                report["gate"]["seconds_per_task_cap"] = C.SECONDS_PER_TASK
                report["gate"]["internal_deadline_utc_offset_seconds"] = round(
                    deadline - started, 3
                )
                gate = report["gate"]
                if not v1:
                    checks_all = dict(gate["checks"])
                    checks_all.update(gate["structural"]["checks"])
                    failed_checks = [name for name, value in checks_all.items() if not value]
                    if not failed_checks:
                        report["status"] = "gate_passed"
                        report["decision"] = "family_admissible_for_nf1"
                        exit_code = 0
                    else:
                        report["status"] = "gate_failed"
                        report["decision"] = "family_not_admissible"
                        report["decision_reason"] = (
                            "failed structural checks: " + ", ".join(failed_checks)
                        )
                        exit_code = 1
                else:
                    gate_checks = gate["checks"]
                    forcedness = gate["forcedness"]
                    if not all(gate_checks.values()):
                        report["status"] = "gate_failed"
                        report["decision"] = "family_not_admissible"
                        exit_code = 1
                    elif forcedness["template_forced"]:
                        report["status"] = "gate_failed_forcedness"
                        report["decision"] = "family_rejected_by_forcedness_probe"
                        exit_code = 1
                    else:
                        report["status"] = "gate_passed"
                        report["decision"] = "family_admissible_for_nf1"
                        exit_code = 0
                if time.monotonic() > deadline:
                    raise TimeoutError("wall-clock cap exceeded after gate completion")
    except TimeoutError as exc:
        report["status"] = "incomplete"
        report["decision"] = "inconclusive_incomplete"
        report["error"] = str(exc)
        exit_code = 3
    except Exception as exc:  # noqa: BLE001 - harness must record unexpected errors
        report["status"] = "harness_error"
        report["decision"] = "no_decision"
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        exit_code = 2

    report["elapsed_seconds"] = round(time.monotonic() - started, 3)
    report["finished_at_utc"] = iso_now()
    cap_tolerance = C.SECONDS_PER_TASK + 1.0  # one in-flight task + bookkeeping
    report["cap_tolerance_seconds"] = cap_tolerance
    report["cap_honored"] = report["elapsed_seconds"] <= cap_seconds + cap_tolerance
    report["non_claims"] = list(C.NON_CLAIMS)
    try:
        path = write_report(
            report, output_dir, started_utc, dev_mode, family_version=family_version
        )
        print(f"report: {path}")
    except OSError as exc:
        print(f"g0d_gate: could not write report: {exc}", file=sys.stderr)
        exit_code = 2

    if report["gate"] is not None:
        gate = report["gate"]
        rates = {
            name: round(entry["solve_rate"], 4) for name, entry in gate["summary"].items()
        }
        print(
            f"G0d decision={report['decision']} family_version={family_version} "
            f"dev_mode={dev_mode} rates={rates} checks={gate['checks']} "
            f"structural={gate['structural']['checks'] if gate['structural']['applicable'] else 'n/a'} "
            f"failed={gate['failed_checks']} "
            f"elapsed={report['elapsed_seconds']:.1f}s cap={cap_seconds:.0f}s"
        )
    else:
        print(
            f"G0d status={report['status']} decision={report['decision']} "
            f"family_version={family_version} dev_mode={dev_mode} "
            f"elapsed={report['elapsed_seconds']:.1f}s"
        )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
