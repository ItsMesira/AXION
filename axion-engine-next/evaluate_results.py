#!/usr/bin/env python3
"""Evaluation and validation engine for AXION BSRN screening results.

This script validates result payloads against the protocol schema and applies
the pre-declared PASS / HOLD / FAIL decision criteria.

It uses only the Python standard library. No third-party dependencies are required.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Canonical Protocol Constants & Thresholds
# ---------------------------------------------------------------------------

SCHEMA_VERSION = "axion-bsrn-screen/0.2-learning"

EXPECTED_MODELS = (
    "BSRN_Joint",
    "AMSR_Joint",
    "BSRN_Oracle_DAG",
    "Exact_Symbolic_Oracle",
)

EXPECTED_FAMILIES = ("F1", "F2", "F3", "F4")
EXPECTED_SEEDS = (101, 102, 103)
EXPECTED_PRIMITIVES = ("P0", "P1", "P2", "P3", "P4", "P5")
EXPECTED_SKILLS = 6
EXPECTED_VOCAB = 8
EXPECTED_TRAIN_PAIRS = tuple(
    (p1, p2)
    for p1 in range(EXPECTED_SKILLS)
    for p2 in range(EXPECTED_SKILLS)
    if (p1 + p2) % 3 != 0
)
EXPECTED_HELDOUT_PAIRS = tuple(
    (p1, p2)
    for p1 in range(EXPECTED_SKILLS)
    for p2 in range(EXPECTED_SKILLS)
    if (p1 + p2) % 3 == 0
)
EXPECTED_EXECUTION_STATUSES = (
    "not_run",
    "executed_by_invoker_not_independently_reviewed",
)
EXPECTED_RUNTIME_MONITORING = "not_monitored_at_runtime"
EXPECTED_CLAIM_SCOPE = (
    "matched-schedule comparison on a finite synthetic task; no "
    "compute-to-capability, novelty, language, or assistant-superiority claim"
)

CANONICAL_THRESHOLDS: dict[str, float] = {
    "C1_query_accuracy_mean_min": 0.85,
    "C1_query_accuracy_min_seed_min": 0.85,
    "C2_query_accuracy_per_family_mean_min": 0.78,
    "C2_query_accuracy_per_family_min_seed_min": 0.78,
    "C3_margin_mean_min": 0.10,
    "C3_margin_min_seed_min": 0.0,
    "C4_margin_family_mean_min": 0.05,
    "C5_primitive_recovery_fraction_mean_min": 0.90,
    "C5_primitive_recovery_fraction_min_seed_min": 0.833,
    "C5_primitive_recovery_entry_accuracy_mean_min": 0.95,
    "C6_oracle_gap_max": 0.15,
    "C7_oracle_dag_margin_min": -0.02,
    "H1_query_accuracy_mean_min": 0.75,
    "H2_query_accuracy_per_family_mean_min": 0.70,
    "H3_margin_mean_min": 0.05,
    "H4_min_seeds_beating_amsr": 2.0,
    "H5_primitive_recovery_fraction_mean_min": 0.78,
}


# ---------------------------------------------------------------------------
# Validation Exceptions & Helpers
# ---------------------------------------------------------------------------

class ValidationError(Exception):
    """Raised when a results payload violates schema or numeric constraints."""


def _check_number(value: Any, name: str, min_val: float | None = None, max_val: float | None = None) -> float:
    # In Python, bool is a subclass of int. Reject booleans passed as numbers.
    if isinstance(value, bool):
        raise ValidationError(f"expected numeric value for {name}, found boolean: {value}")
    if not isinstance(value, (int, float)):
        raise ValidationError(f"expected numeric value for {name}, found {type(value).__name__}: {value}")
    num = float(value)
    if math.isnan(num) or math.isinf(num):
        raise ValidationError(f"numeric value for {name} cannot be NaN or Inf: {num}")
    if min_val is not None and num < min_val:
        raise ValidationError(f"value for {name} must be >= {min_val}, found {num}")
    if max_val is not None and num > max_val:
        raise ValidationError(f"value for {name} must be <= {max_val}, found {num}")
    return num


def _check_accuracy(value: Any, name: str) -> float:
    return _check_number(value, name, min_val=0.0, max_val=1.0)


def _check_int(value: Any, name: str, min_val: int | None = None, max_val: int | None = None) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"expected integer value for {name}, found boolean: {value}")
    if not isinstance(value, int):
        raise ValidationError(f"expected integer for {name}, found {type(value).__name__}: {value}")
    if min_val is not None and value < min_val:
        raise ValidationError(f"value for {name} must be >= {min_val}, found {value}")
    if max_val is not None and value > max_val:
        raise ValidationError(f"value for {name} must be <= {max_val}, found {value}")
    return value


def _check_bool(value: Any, name: str, expected: bool | None = None) -> bool:
    if not isinstance(value, bool):
        raise ValidationError(f"expected boolean for {name}, found {type(value).__name__}: {value}")
    if expected is not None and value is not expected:
        raise ValidationError(f"value for {name} must be {expected}, found {value}")
    return value


def _check_str(value: Any, name: str, expected: str | None = None) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"expected string for {name}, found {type(value).__name__}: {value}")
    if expected is not None and value != expected:
        raise ValidationError(f"value for {name} must be {expected!r}, found {value!r}")
    return value


def _check_pair(value: Any, name: str) -> tuple[int, int]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValidationError(f"{name} must be a two-item pair, found {value!r}")
    return (
        _check_int(value[0], f"{name}[0]", 0, EXPECTED_SKILLS - 1),
        _check_int(value[1], f"{name}[1]", 0, EXPECTED_SKILLS - 1),
    )


def _check_pairs(value: Any, name: str, expected: tuple[tuple[int, int], ...]) -> None:
    if not isinstance(value, list):
        raise ValidationError(f"{name} must be a list")
    parsed = tuple(_check_pair(item, f"{name}[{i}]") for i, item in enumerate(value))
    if parsed != expected:
        raise ValidationError(
            f"{name} does not match the fixed protocol split; "
            f"expected {len(expected)} ordered pairs, found {len(parsed)}"
        )


def _check_close(actual: Any, expected: float, name: str, tol: float = 1e-9) -> None:
    actual_num = _check_number(actual, name)
    if abs(actual_num - expected) > tol:
        raise ValidationError(
            f"{name} inconsistency: payload has {actual_num}, recomputed {expected}"
        )


# ---------------------------------------------------------------------------
# Payload Schema Validation
# ---------------------------------------------------------------------------

def validate_thresholds_block(payload: dict[str, Any]) -> None:
    """Require an exact, canonical threshold block; drift is a schema error."""
    if "thresholds" not in payload:
        raise ValidationError("payload is missing required 'thresholds' block")
    thresh = payload["thresholds"]
    if not isinstance(thresh, dict):
        raise ValidationError("field 'thresholds' must be an object")
    if set(thresh.keys()) != set(CANONICAL_THRESHOLDS.keys()):
        missing = sorted(set(CANONICAL_THRESHOLDS) - set(thresh))
        extra = sorted(set(thresh) - set(CANONICAL_THRESHOLDS))
        raise ValidationError(
            f"threshold keys must exactly match the protocol; missing={missing}, extra={extra}"
        )

    for key, expected_val in CANONICAL_THRESHOLDS.items():
        actual_val = _check_number(thresh[key], f"thresholds.{key}")
        if abs(actual_val - expected_val) > 1e-9:
            raise ValidationError(
                f"threshold mismatch for {key}: payload declares {actual_val}, "
                f"canonical evaluator expects {expected_val}"
            )


def validate_declared_constraints(payload: dict[str, Any]) -> None:
    """Validate the declared (not runtime-monitored) constraint flags."""
    declared = payload.get("declared_constraints")
    if not isinstance(declared, dict):
        raise ValidationError("payload must contain a 'declared_constraints' object")
    expected_flags = {
        "synthetic_data_only": True,
        "pretrained_weights_loaded": False,
        "network_calls_made": False,
        "external_model_calls": False,
        "paid_compute_used": False,
    }
    for key, expected in expected_flags.items():
        if key not in declared:
            raise ValidationError(f"declared_constraints missing required flag: {key}")
        _check_bool(declared[key], f"declared_constraints.{key}", expected)
    _check_str(declared.get("note"), "declared_constraints.note")


def validate_config(payload: dict[str, Any]) -> dict[str, Any]:
    """Bind the payload's config block to the fixed pre-run protocol."""
    config = payload.get("config")
    if not isinstance(config, dict):
        raise ValidationError("payload must contain a 'config' object")

    _check_str(config.get("protocol_version"), "config.protocol_version", SCHEMA_VERSION)
    _check_str(
        config.get("engine"),
        "config.engine",
        "minimal synthetic BSRN vs AMSR screen",
    )
    _check_int(config.get("vocabulary_size"), "config.vocabulary_size", EXPECTED_VOCAB, EXPECTED_VOCAB)
    _check_int(config.get("skill_count"), "config.skill_count", EXPECTED_SKILLS, EXPECTED_SKILLS)
    _check_close(config.get("temperature"), 1.0, "config.temperature")

    config_seeds = config.get("seeds")
    if not isinstance(config_seeds, list):
        raise ValidationError("config.seeds must be a list")
    parsed_seeds = tuple(
        _check_int(value, f"config.seeds[{i}]")
        for i, value in enumerate(config_seeds)
    )
    if parsed_seeds != EXPECTED_SEEDS:
        raise ValidationError(
            f"config.seeds must be exactly {list(EXPECTED_SEEDS)}, found {list(parsed_seeds)}"
        )
    _check_bool(config.get("protocol_seeds_complete"), "config.protocol_seeds_complete", True)

    graph_families = config.get("graph_families")
    if graph_families != list(EXPECTED_FAMILIES):
        raise ValidationError(
            f"config.graph_families must be {list(EXPECTED_FAMILIES)}, found {graph_families!r}"
        )

    pair_split = config.get("pair_split")
    if not isinstance(pair_split, dict):
        raise ValidationError("config.pair_split must be an object")
    _check_pairs(pair_split.get("train"), "config.pair_split.train", EXPECTED_TRAIN_PAIRS)
    _check_pairs(pair_split.get("heldout"), "config.pair_split.heldout", EXPECTED_HELDOUT_PAIRS)

    data = config.get("data")
    if not isinstance(data, dict):
        raise ValidationError("config.data must be an object")
    _check_int(
        data.get("phase1_examples_per_pair_family"),
        "config.data.phase1_examples_per_pair_family",
        96,
        96,
    )
    _check_int(
        data.get("phase2_support_per_task"),
        "config.data.phase2_support_per_task",
        48,
        48,
    )
    _check_int(
        data.get("phase2_query_per_task"),
        "config.data.phase2_query_per_task",
        128,
        128,
    )
    _check_int(
        data.get("phase2_tasks_per_seed"),
        "config.data.phase2_tasks_per_seed",
        48,
        48,
    )
    _check_bool(
        data.get("phase2_support_query_disjoint"),
        "config.data.phase2_support_query_disjoint",
        True,
    )

    phase1 = config.get("phase1")
    if not isinstance(phase1, dict):
        raise ValidationError("config.phase1 must be an object")
    _check_int(phase1.get("optimizer_steps"), "config.phase1.optimizer_steps", 400, 400)
    _check_int(phase1.get("batch_size"), "config.phase1.batch_size", 64, 64)
    _check_bool(phase1.get("updates_skill_bank"), "config.phase1.updates_skill_bank", True)
    _check_bool(phase1.get("updates_pair_routing"), "config.phase1.updates_pair_routing", True)
    holdout_f4 = _check_bool(phase1.get("holdout_f4"), "config.phase1.holdout_f4")
    expected_active = list(EXPECTED_FAMILIES[:3] if holdout_f4 else EXPECTED_FAMILIES)
    if phase1.get("active_families") != expected_active:
        raise ValidationError(
            f"config.phase1.active_families must be {expected_active}, "
            f"found {phase1.get('active_families')!r}"
        )
    if phase1.get("families_supplied_to_model") != expected_active:
        raise ValidationError(
            f"config.phase1.families_supplied_to_model must be {expected_active}, "
            f"found {phase1.get('families_supplied_to_model')!r}"
        )
    _check_bool(
        phase1.get("intermediate_states_observed"),
        "config.phase1.intermediate_states_observed",
        False,
    )
    _check_str(
        phase1.get("loss"),
        "config.phase1.loss",
        "mean cross-entropy on final output; intermediates marginalized",
    )
    expected_phase1_examples = 6912 if holdout_f4 else 9216
    _check_int(
        data.get("phase1_examples_total_per_seed"),
        "config.data.phase1_examples_total_per_seed",
        expected_phase1_examples,
        expected_phase1_examples,
    )

    phase2 = config.get("phase2")
    if not isinstance(phase2, dict):
        raise ValidationError("config.phase2 must be an object")
    _check_int(
        phase2.get("optimizer_steps_per_task"),
        "config.phase2.optimizer_steps_per_task",
        120,
        120,
    )
    _check_bool(phase2.get("skill_bank_frozen"), "config.phase2.skill_bank_frozen", True)
    _check_bool(phase2.get("routing_adapted"), "config.phase2.routing_adapted", True)
    _check_bool(phase2.get("topology_adapted"), "config.phase2.topology_adapted", True)
    _check_str(
        phase2.get("adaptation_labels"),
        "config.phase2.adaptation_labels",
        "support only",
    )
    _check_bool(
        phase2.get("query_labels_used_for_adaptation_or_selection"),
        "config.phase2.query_labels_used_for_adaptation_or_selection",
        False,
    )
    if phase2.get("families_evaluated") != list(EXPECTED_FAMILIES):
        raise ValidationError(
            f"config.phase2.families_evaluated must be {list(EXPECTED_FAMILIES)}, "
            f"found {phase2.get('families_evaluated')!r}"
        )

    optimizer = config.get("optimizer")
    if not isinstance(optimizer, dict):
        raise ValidationError("config.optimizer must be an object")
    _check_str(optimizer.get("name"), "config.optimizer.name", "Adam")
    _check_close(optimizer.get("learning_rate"), 0.05, "config.optimizer.learning_rate")
    _check_close(optimizer.get("beta1"), 0.9, "config.optimizer.beta1")
    _check_close(optimizer.get("beta2"), 0.999, "config.optimizer.beta2")
    _check_close(optimizer.get("epsilon"), 1e-8, "config.optimizer.epsilon")
    _check_close(optimizer.get("global_norm_clip"), 10.0, "config.optimizer.global_norm_clip")

    initialization = config.get("initialization")
    if not isinstance(initialization, dict):
        raise ValidationError("config.initialization must be an object")
    _check_str(
        initialization.get("bsrn_skill_logits"),
        "config.initialization.bsrn_skill_logits",
        "N(0, 0.1)",
    )
    _check_str(
        initialization.get("amsr_additive_factor_logits"),
        "config.initialization.amsr_additive_factor_logits",
        "N(0, 0.1/sqrt(2)) each factor",
    )
    _check_str(
        initialization.get("phase1_routing_logits"),
        "config.initialization.phase1_routing_logits",
        "N(0, 0.01), identical draw for both models",
    )
    _check_str(
        initialization.get("phase2_routing_and_topology_logits"),
        "config.initialization.phase2_routing_and_topology_logits",
        "zeros",
    )
    _check_bool(
        initialization.get("pretrained_weights"),
        "config.initialization.pretrained_weights",
        False,
    )

    parameter_counts = config.get("parameter_counts")
    if not isinstance(parameter_counts, dict):
        raise ValidationError("config.parameter_counts must be an object")
    _check_int(parameter_counts.get("BSRN_phase1"), "config.parameter_counts.BSRN_phase1", 3360, 3360)
    _check_int(parameter_counts.get("AMSR_phase1"), "config.parameter_counts.AMSR_phase1", 1056, 1056)
    _check_int(
        parameter_counts.get("phase2_per_task_joint"),
        "config.parameter_counts.phase2_per_task_joint",
        16,
        16,
    )
    _check_int(
        parameter_counts.get("phase2_per_task_oracle_dag"),
        "config.parameter_counts.phase2_per_task_oracle_dag",
        12,
        12,
    )

    if config.get("models") != list(EXPECTED_MODELS):
        raise ValidationError(
            f"config.models must be {list(EXPECTED_MODELS)}, found {config.get('models')!r}"
        )

    removed = config.get("removed_models")
    if not isinstance(removed, dict) or set(removed) != {"MT_MLP", "MT_Transformer"}:
        raise ValidationError(
            "config.removed_models must document exactly MT_MLP and MT_Transformer as removed"
        )
    for key, value in removed.items():
        _check_str(value, f"config.removed_models.{key}")

    _check_str(config.get("claim_scope"), "config.claim_scope", EXPECTED_CLAIM_SCOPE)
    return config


def validate_primitive_recovery_object(obj: Any, context: str) -> None:
    if not isinstance(obj, dict):
        raise ValidationError(f"{context}: primitive_recovery must be an object")
    assignment = obj.get("assignment")
    if not isinstance(assignment, list):
        raise ValidationError(f"{context}: missing or non-list 'assignment'")
    if len(assignment) != len(EXPECTED_PRIMITIVES):
        raise ValidationError(f"{context}: assignment must have length {len(EXPECTED_PRIMITIVES)}")
    for item in assignment:
        if item not in EXPECTED_PRIMITIVES:
            raise ValidationError(f"{context}: invalid primitive in assignment: {item}")
    if len(set(assignment)) != len(EXPECTED_PRIMITIVES):
        raise ValidationError(f"{context}: assignment must be a one-to-one permutation")
    matched = _check_int(obj.get("matched"), f"{context}.matched", 0, 6)
    fraction = _check_accuracy(obj.get("fraction"), f"{context}.fraction")
    _check_accuracy(obj.get("entry_accuracy"), f"{context}.entry_accuracy")
    _check_close(fraction, matched / 6.0, f"{context}.fraction")


def validate_primitive_recovery_aggregate(obj: Any, context: str) -> None:
    if not isinstance(obj, dict):
        raise ValidationError(f"{context}: primitive_recovery aggregate must be an object")
    fraction_mean = _check_accuracy(obj.get("fraction_mean"), f"{context}.fraction_mean")
    fraction_min = _check_accuracy(
        obj.get("fraction_min_seed"), f"{context}.fraction_min_seed"
    )
    if fraction_min > fraction_mean + 1e-9:
        raise ValidationError(f"{context}: fraction_min_seed cannot exceed fraction_mean")
    _check_accuracy(obj.get("entry_accuracy_mean"), f"{context}.entry_accuracy_mean")
    _check_number(obj.get("matched_mean"), f"{context}.matched_mean", min_val=0.0, max_val=6.0)


def validate_families(fam_dict: Any, context: str) -> None:
    if not isinstance(fam_dict, dict):
        raise ValidationError(f"{context}: must be an object mapping family name to accuracy")
    found_keys = tuple(sorted(fam_dict.keys()))
    if found_keys != tuple(sorted(EXPECTED_FAMILIES)):
        raise ValidationError(
            f"{context}: family mismatch. Expected {sorted(EXPECTED_FAMILIES)}, found {found_keys}"
        )
    for fam in EXPECTED_FAMILIES:
        _check_accuracy(fam_dict[fam], f"{context}[{fam}]")


def validate_phase1_summary(
    obj: Any, context: str, expected_examples: int
) -> None:
    if not isinstance(obj, dict):
        raise ValidationError(f"{context} must be an object")
    _check_int(obj.get("optimizer_steps"), f"{context}.optimizer_steps", 400, 400)
    _check_int(obj.get("batch_size"), f"{context}.batch_size", 64, 64)
    _check_int(obj.get("examples"), f"{context}.examples", expected_examples, expected_examples)
    _check_number(obj.get("final_train_loss"), f"{context}.final_train_loss", min_val=0.0)
    _check_number(
        obj.get("wall_clock_seconds_descriptive_only"),
        f"{context}.wall_clock_seconds_descriptive_only",
        min_val=0.0,
    )
    trace = obj.get("loss_trace")
    if not isinstance(trace, list) or not trace:
        raise ValidationError(f"{context}.loss_trace must be a non-empty list")
    for i, entry in enumerate(trace):
        if not isinstance(entry, dict):
            raise ValidationError(f"{context}.loss_trace[{i}] must be an object")
        _check_int(entry.get("step"), f"{context}.loss_trace[{i}].step", 1, 400)
        _check_number(
            entry.get("train_loss"),
            f"{context}.loss_trace[{i}].train_loss",
            min_val=0.0,
        )
    if trace[-1]["step"] != 400:
        raise ValidationError(f"{context}.loss_trace must end at optimizer step 400")
    _check_close(
        obj["final_train_loss"],
        trace[-1]["train_loss"],
        f"{context}.final_train_loss",
    )


def validate_phase2_summary(obj: Any, context: str, model_key: str) -> None:
    if not isinstance(obj, dict):
        raise ValidationError(f"{context} must be an object")
    _check_str(obj.get("model"), f"{context}.model", model_key)
    _check_int(obj.get("tasks"), f"{context}.tasks", 48, 48)
    expected_steps = 0 if model_key == "Exact_Symbolic_Oracle" else 120
    _check_int(
        obj.get("optimizer_steps_per_task"),
        f"{context}.optimizer_steps_per_task",
        expected_steps,
        expected_steps,
    )
    _check_int(
        obj.get("total_optimizer_steps"),
        f"{context}.total_optimizer_steps",
        expected_steps * 48,
        expected_steps * 48,
    )
    _check_accuracy(obj.get("support_accuracy_mean"), f"{context}.support_accuracy_mean")
    _check_accuracy(obj.get("query_accuracy_mean"), f"{context}.query_accuracy_mean")
    validate_families(
        obj.get("query_accuracy_per_family"),
        f"{context}.query_accuracy_per_family",
    )
    per_task = obj.get("per_task")
    if not isinstance(per_task, list) or len(per_task) != 48:
        raise ValidationError(f"{context}.per_task must contain exactly 48 tasks")

    expected_task_keys = {
        (heldout_index, family)
        for heldout_index in range(len(EXPECTED_HELDOUT_PAIRS))
        for family in EXPECTED_FAMILIES
    }
    seen_task_keys: set[tuple[int, str]] = set()
    for i, task in enumerate(per_task):
        task_context = f"{context}.per_task[{i}]"
        if not isinstance(task, dict):
            raise ValidationError(f"{task_context} must be an object")
        heldout_index = _check_int(
            task.get("heldout_index"),
            f"{task_context}.heldout_index",
            0,
            len(EXPECTED_HELDOUT_PAIRS) - 1,
        )
        pair = _check_pair(task.get("pair"), f"{task_context}.pair")
        if pair not in EXPECTED_HELDOUT_PAIRS:
            raise ValidationError(f"{task_context}.pair is not a held-out pair: {pair}")
        if pair != EXPECTED_HELDOUT_PAIRS[heldout_index]:
            raise ValidationError(
                f"{task_context}.pair does not match heldout_index {heldout_index}: "
                f"fixed held-out ordering expects {EXPECTED_HELDOUT_PAIRS[heldout_index]}, "
                f"found {pair}"
            )
        family = _check_str(task.get("family"), f"{task_context}.family")
        if family not in EXPECTED_FAMILIES:
            raise ValidationError(f"{task_context}.family is invalid: {family}")
        _check_accuracy(task.get("support_accuracy"), f"{task_context}.support_accuracy")
        _check_accuracy(task.get("query_accuracy"), f"{task_context}.query_accuracy")
        _check_int(
            task.get("optimizer_steps"),
            f"{task_context}.optimizer_steps",
            expected_steps,
            expected_steps,
        )
        if model_key == "Exact_Symbolic_Oracle":
            selected_graph = _check_str(
                task.get("selected_graph"), f"{task_context}.selected_graph"
            )
            if selected_graph not in EXPECTED_FAMILIES:
                raise ValidationError(
                    f"{task_context}.selected_graph is invalid: {selected_graph}"
                )
            for key in ("selected_p1", "selected_p2"):
                value = _check_str(task.get(key), f"{task_context}.{key}")
                if value not in EXPECTED_PRIMITIVES:
                    raise ValidationError(f"{task_context}.{key} is invalid: {value}")
        else:
            _check_number(
                task.get("support_loss_final"),
                f"{task_context}.support_loss_final",
                min_val=0.0,
            )
            _check_number(
                task.get("query_loss_final"),
                f"{task_context}.query_loss_final",
                min_val=0.0,
            )
        key = (heldout_index, family)
        if key in seen_task_keys:
            raise ValidationError(f"{context}: duplicate task key {key}")
        seen_task_keys.add(key)
    if model_key != "Exact_Symbolic_Oracle":
        _check_number(
            obj.get("wall_clock_seconds_descriptive_only"),
            f"{context}.wall_clock_seconds_descriptive_only",
            min_val=0.0,
        )
    if seen_task_keys != expected_task_keys:
        raise ValidationError(
            f"{context}: per_task set does not cover every held-out pair x family"
        )

    _check_close(
        obj["query_accuracy_mean"],
        sum(task["query_accuracy"] for task in per_task) / len(per_task),
        f"{context}.query_accuracy_mean",
    )
    _check_close(
        obj["support_accuracy_mean"],
        sum(task["support_accuracy"] for task in per_task) / len(per_task),
        f"{context}.support_accuracy_mean",
    )
    for family in EXPECTED_FAMILIES:
        family_tasks = [task for task in per_task if task["family"] == family]
        _check_close(
            obj["query_accuracy_per_family"][family],
            sum(task["query_accuracy"] for task in family_tasks) / len(family_tasks),
            f"{context}.query_accuracy_per_family[{family}]",
        )


def validate_seed_data(
    seed_data: Any, context: str, config: dict[str, Any]
) -> int:
    if not isinstance(seed_data, dict):
        raise ValidationError(f"{context} must be an object")
    seed_id = _check_int(seed_data.get("seed"), f"{context}.seed")
    holdout_f4 = config["phase1"]["holdout_f4"]
    expected_examples = 6912 if holdout_f4 else 9216

    data = seed_data.get("data")
    if not isinstance(data, dict):
        raise ValidationError(f"{context}.data must be an object")
    _check_int(data.get("phase1_examples"), f"{context}.data.phase1_examples", expected_examples, expected_examples)
    _check_int(data.get("phase2_tasks"), f"{context}.data.phase2_tasks", 48, 48)
    _check_int(
        data.get("support_size_per_task"),
        f"{context}.data.support_size_per_task",
        48,
        48,
    )
    _check_int(
        data.get("query_size_per_task"),
        f"{context}.data.query_size_per_task",
        128,
        128,
    )
    _check_bool(data.get("holdout_f4"), f"{context}.data.holdout_f4", holdout_f4)
    if data.get("phase1_active_families") != config["phase1"]["active_families"]:
        raise ValidationError(
            f"{context}.data.phase1_active_families must match config.phase1.active_families"
        )

    phase1 = seed_data.get("phase1")
    if not isinstance(phase1, dict) or set(phase1) != {"BSRN_Joint", "AMSR_Joint"}:
        raise ValidationError(
            f"{context}.phase1 must contain exactly BSRN_Joint and AMSR_Joint"
        )
    for model_key in ("BSRN_Joint", "AMSR_Joint"):
        validate_phase1_summary(
            phase1[model_key],
            f"{context}.phase1[{model_key}]",
            expected_examples,
        )

    models = seed_data.get("models")
    if not isinstance(models, dict):
        raise ValidationError(f"{context}.models must be an object")
    if tuple(sorted(models.keys())) != tuple(sorted(EXPECTED_MODELS)):
        raise ValidationError(
            f"{context}.models mismatch: expected {sorted(EXPECTED_MODELS)}, "
            f"found {sorted(models.keys())}"
        )

    for model_key in EXPECTED_MODELS:
        model_data = models[model_key]
        if not isinstance(model_data, dict):
            raise ValidationError(f"{context}.models[{model_key}] must be an object")
        if model_key in ("BSRN_Joint", "AMSR_Joint"):
            validate_primitive_recovery_object(
                model_data.get("primitive_recovery"),
                f"{context}.models[{model_key}].primitive_recovery",
            )
        else:
            if model_data.get("primitive_recovery") is not None:
                raise ValidationError(
                    f"{context}.models[{model_key}].primitive_recovery must be null"
                )
        if model_key == "BSRN_Oracle_DAG":
            _check_str(
                model_data.get("skill_bank"),
                f"{context}.models[{model_key}].skill_bank",
                "BSRN_Joint",
            )
        validate_phase2_summary(
            model_data.get("phase2"),
            f"{context}.models[{model_key}].phase2",
            model_key,
        )
    return seed_id


def validate_aggregate_consistency(payload: dict[str, Any]) -> None:
    seeds = payload["seeds"]
    aggregate = payload["aggregate"]
    for model_key in EXPECTED_MODELS:
        agg_m = aggregate[model_key]
        phase2 = [seed["models"][model_key]["phase2"] for seed in seeds]
        query_means = [entry["query_accuracy_mean"] for entry in phase2]
        support_means = [entry["support_accuracy_mean"] for entry in phase2]
        _check_close(
            agg_m.get("query_accuracy_mean_across_seeds"),
            sum(query_means) / len(query_means),
            f"aggregate[{model_key}].query_accuracy_mean_across_seeds",
        )
        _check_close(
            agg_m.get("query_accuracy_min_seed"),
            min(query_means),
            f"aggregate[{model_key}].query_accuracy_min_seed",
        )
        _check_close(
            agg_m.get("query_accuracy_max_seed"),
            max(query_means),
            f"aggregate[{model_key}].query_accuracy_max_seed",
        )
        _check_close(
            agg_m.get("support_accuracy_mean_across_seeds"),
            sum(support_means) / len(support_means),
            f"aggregate[{model_key}].support_accuracy_mean_across_seeds",
        )
        for family in EXPECTED_FAMILIES:
            values = [
                entry["query_accuracy_per_family"][family]
                for entry in phase2
            ]
            _check_close(
                agg_m["query_accuracy_per_family_mean"][family],
                sum(values) / len(values),
                f"aggregate[{model_key}].query_accuracy_per_family_mean[{family}]",
            )
            _check_close(
                agg_m["query_accuracy_per_family_min_seed"][family],
                min(values),
                f"aggregate[{model_key}].query_accuracy_per_family_min_seed[{family}]",
            )
        if model_key in ("BSRN_Joint", "AMSR_Joint"):
            recoveries = [
                seed["models"][model_key]["primitive_recovery"]
                for seed in seeds
            ]
            fractions = [item["fraction"] for item in recoveries]
            entries = [item["entry_accuracy"] for item in recoveries]
            matched = [item["matched"] for item in recoveries]
            agg_rec = agg_m["primitive_recovery"]
            _check_close(
                agg_rec["fraction_mean"],
                sum(fractions) / len(fractions),
                f"aggregate[{model_key}].primitive_recovery.fraction_mean",
            )
            _check_close(
                agg_rec["fraction_min_seed"],
                min(fractions),
                f"aggregate[{model_key}].primitive_recovery.fraction_min_seed",
            )
            _check_close(
                agg_rec["entry_accuracy_mean"],
                sum(entries) / len(entries),
                f"aggregate[{model_key}].primitive_recovery.entry_accuracy_mean",
            )
            _check_close(
                agg_rec["matched_mean"],
                sum(matched) / len(matched),
                f"aggregate[{model_key}].primitive_recovery.matched_mean",
            )


def validate_executed_payload(payload: dict[str, Any]) -> None:
    """Validate numeric schema, task coverage, and aggregate consistency."""
    config = validate_config(payload)
    seeds = payload.get("seeds")
    if not isinstance(seeds, list) or len(seeds) != 3:
        raise ValidationError("executed payload must contain exactly three seeds")

    seed_ids = [
        validate_seed_data(seed_data, f"seeds[{i}]", config)
        for i, seed_data in enumerate(seeds)
    ]
    if tuple(seed_ids) != EXPECTED_SEEDS:
        raise ValidationError(
            f"executed seed IDs must be exactly {list(EXPECTED_SEEDS)}, "
            f"found {seed_ids}"
        )

    aggregate = payload.get("aggregate")
    if not isinstance(aggregate, dict):
        raise ValidationError("executed payload must contain an aggregate object")
    if tuple(sorted(aggregate.keys())) != tuple(sorted(EXPECTED_MODELS)):
        raise ValidationError(
            f"aggregate models mismatch: expected {sorted(EXPECTED_MODELS)}, "
            f"found {sorted(aggregate.keys())}"
        )

    for model_key in EXPECTED_MODELS:
        agg_m = aggregate[model_key]
        if not isinstance(agg_m, dict):
            raise ValidationError(f"aggregate[{model_key}] must be an object")
        _check_accuracy(
            agg_m.get("query_accuracy_mean_across_seeds"),
            f"{model_key}.query_accuracy_mean_across_seeds",
        )
        _check_accuracy(
            agg_m.get("query_accuracy_min_seed"),
            f"{model_key}.query_accuracy_min_seed",
        )
        _check_accuracy(
            agg_m.get("query_accuracy_max_seed"),
            f"{model_key}.query_accuracy_max_seed",
        )
        _check_accuracy(
            agg_m.get("support_accuracy_mean_across_seeds"),
            f"{model_key}.support_accuracy_mean_across_seeds",
        )
        validate_families(
            agg_m.get("query_accuracy_per_family_mean"),
            f"{model_key}.query_accuracy_per_family_mean",
        )
        validate_families(
            agg_m.get("query_accuracy_per_family_min_seed"),
            f"{model_key}.query_accuracy_per_family_min_seed",
        )
        if model_key in ("BSRN_Joint", "AMSR_Joint"):
            validate_primitive_recovery_aggregate(
                agg_m.get("primitive_recovery"),
                f"{model_key}.primitive_recovery",
            )
    validate_aggregate_consistency(payload)


# ---------------------------------------------------------------------------
# Decision Logic: PASS / HOLD / FAIL
# ---------------------------------------------------------------------------

def evaluate_results(payload: dict[str, Any]) -> dict[str, Any]:
    """Inspect payload and return structured evaluation verdict and gate details."""
    if not isinstance(payload, dict):
        raise ValidationError("payload must be a JSON object")
    schema_ver = payload.get("schema_version")
    if schema_ver != SCHEMA_VERSION:
        raise ValidationError(f"schema_version mismatch: expected {SCHEMA_VERSION}, found {schema_ver}")

    _check_str(payload.get("generated_at_utc"), "generated_at_utc")
    validate_thresholds_block(payload)
    validate_declared_constraints(payload)
    status = payload.get("execution_status")
    if status not in EXPECTED_EXECUTION_STATUSES:
        raise ValidationError(
            f"execution_status must be one of {list(EXPECTED_EXECUTION_STATUSES)}, "
            f"found {status!r}"
        )
    if payload.get("runtime_monitoring") != EXPECTED_RUNTIME_MONITORING:
        raise ValidationError(
            "runtime_monitoring must be exactly "
            f"{EXPECTED_RUNTIME_MONITORING!r}; a configured policy flag is not runtime evidence"
        )
    validate_config(payload)

    if status == "not_run":
        if "seeds" not in payload or payload["seeds"] is not None:
            raise ValidationError("not_run payload must contain null 'seeds'")
        if "aggregate" not in payload or payload["aggregate"] is not None:
            raise ValidationError("not_run payload must contain null 'aggregate'")
        if payload.get("verdict") not in (None, "NOT_RUN"):
            raise ValidationError("not_run payload verdict must be 'NOT_RUN'")
        return {
            "verdict": "NOT_RUN",
            "execution_status": "not_run",
            "schema_valid": True,
            "thresholds_bound": True,
            "notes": "Payload matches schema and config; no empirical execution has been performed.",
        }

    validate_executed_payload(payload)

    agg = payload["aggregate"]
    seeds = payload["seeds"]

    bsrn = agg["BSRN_Joint"]
    amsr = agg["AMSR_Joint"]
    oracle_dag = agg["BSRN_Oracle_DAG"]
    symbolic = agg["Exact_Symbolic_Oracle"]

    # --- PASS Gates (C1 - C7) ---
    c1_mean = bsrn["query_accuracy_mean_across_seeds"] >= CANONICAL_THRESHOLDS["C1_query_accuracy_mean_min"]
    c1_min = bsrn["query_accuracy_min_seed"] >= CANONICAL_THRESHOLDS["C1_query_accuracy_min_seed_min"]
    c1_pass = c1_mean and c1_min

    c2_per_fam_mean = all(
        bsrn["query_accuracy_per_family_mean"][fam] >= CANONICAL_THRESHOLDS["C2_query_accuracy_per_family_mean_min"]
        for fam in EXPECTED_FAMILIES
    )
    c2_per_fam_min = all(
        bsrn["query_accuracy_per_family_min_seed"][fam] >= CANONICAL_THRESHOLDS["C2_query_accuracy_per_family_min_seed_min"]
        for fam in EXPECTED_FAMILIES
    )
    c2_pass = c2_per_fam_mean and c2_per_fam_min

    mean_margin = bsrn["query_accuracy_mean_across_seeds"] - amsr["query_accuracy_mean_across_seeds"]
    seed_margins = [
        s["models"]["BSRN_Joint"]["phase2"]["query_accuracy_mean"] - s["models"]["AMSR_Joint"]["phase2"]["query_accuracy_mean"]
        for s in seeds
    ]
    c3_margin_mean = mean_margin >= CANONICAL_THRESHOLDS["C3_margin_mean_min"]
    c3_margin_all_pos = all(m > CANONICAL_THRESHOLDS["C3_margin_min_seed_min"] for m in seed_margins)
    c3_pass = c3_margin_mean and c3_margin_all_pos

    family_margins = {
        fam: bsrn["query_accuracy_per_family_mean"][fam] - amsr["query_accuracy_per_family_mean"][fam]
        for fam in EXPECTED_FAMILIES
    }
    c4_pass = all(
        family_margins[fam] >= CANONICAL_THRESHOLDS["C4_margin_family_mean_min"]
        for fam in EXPECTED_FAMILIES
    )

    bsrn_rec = bsrn["primitive_recovery"]
    c5_frac_mean = bsrn_rec["fraction_mean"] >= CANONICAL_THRESHOLDS["C5_primitive_recovery_fraction_mean_min"]
    c5_frac_min = bsrn_rec["fraction_min_seed"] >= CANONICAL_THRESHOLDS["C5_primitive_recovery_fraction_min_seed_min"]
    c5_entry = bsrn_rec["entry_accuracy_mean"] >= CANONICAL_THRESHOLDS["C5_primitive_recovery_entry_accuracy_mean_min"]
    c5_pass = c5_frac_mean and c5_frac_min and c5_entry

    oracle_gap = symbolic["query_accuracy_mean_across_seeds"] - bsrn["query_accuracy_mean_across_seeds"]
    c6_pass = oracle_gap <= CANONICAL_THRESHOLDS["C6_oracle_gap_max"]

    oracle_dag_margin = oracle_dag["query_accuracy_mean_across_seeds"] - bsrn["query_accuracy_mean_across_seeds"]
    c7_pass = oracle_dag_margin >= CANONICAL_THRESHOLDS["C7_oracle_dag_margin_min"]

    all_c_gates = {
        "C1_query_accuracy": c1_pass,
        "C2_family_accuracy": c2_pass,
        "C3_margin_over_amsr": c3_pass,
        "C4_family_margin": c4_pass,
        "C5_primitive_recovery": c5_pass,
        "C6_symbolic_oracle_gap": c6_pass,
        "C7_oracle_dag_consistency": c7_pass,
    }
    is_pass = all(all_c_gates.values())

    # --- HOLD Gates (H1 - H5) ---
    h1_pass = bsrn["query_accuracy_mean_across_seeds"] >= CANONICAL_THRESHOLDS["H1_query_accuracy_mean_min"]
    h2_pass = all(
        bsrn["query_accuracy_per_family_mean"][fam] >= CANONICAL_THRESHOLDS["H2_query_accuracy_per_family_mean_min"]
        for fam in EXPECTED_FAMILIES
    )
    h3_pass = mean_margin >= CANONICAL_THRESHOLDS["H3_margin_mean_min"]
    seeds_beating_amsr = sum(1 for m in seed_margins if m > 0.0)
    h4_pass = seeds_beating_amsr >= int(CANONICAL_THRESHOLDS["H4_min_seeds_beating_amsr"])
    h5_pass = bsrn_rec["fraction_mean"] >= CANONICAL_THRESHOLDS["H5_primitive_recovery_fraction_mean_min"]

    all_h_gates = {
        "H1_query_accuracy": h1_pass,
        "H2_family_accuracy": h2_pass,
        "H3_margin_over_amsr": h3_pass,
        "H4_seeds_beating_amsr": h4_pass,
        "H5_primitive_recovery": h5_pass,
    }
    is_hold = all(all_h_gates.values())

    if is_pass:
        verdict = "PASS"
    elif is_hold:
        verdict = "HOLD"
    else:
        verdict = "FAIL"

    return {
        "verdict": verdict,
        "execution_status": status,
        "pass_gates": all_c_gates,
        "hold_gates": all_h_gates,
        "metrics": {
            "bsrn_query_mean": bsrn["query_accuracy_mean_across_seeds"],
            "bsrn_query_min_seed": bsrn["query_accuracy_min_seed"],
            "amsr_query_mean": amsr["query_accuracy_mean_across_seeds"],
            "margin_mean": mean_margin,
            "seed_margins": seed_margins,
            "family_margins": family_margins,
            "bsrn_recovery": bsrn_rec,
            "oracle_gap": oracle_gap,
            "oracle_dag_margin": oracle_dag_margin,
        },
    }


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate AXION screening benchmark results.")
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Path to results JSON file.",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output presentation format.",
    )
    args = parser.parse_args(argv)

    if not args.input.exists():
        print(f"Error: results file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        raw_text = args.input.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
        result = evaluate_results(payload)
    except Exception as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"==================================================")
        print(f" AXION SCREENING BENCHMARK EVALUATOR")
        print(f"==================================================")
        print(f"Verdict:          {result['verdict']}")
        print(f"Execution Status: {result['execution_status']}")
        if result["verdict"] == "NOT_RUN":
            print(f"\n{result.get('notes')}")
        else:
            print("\nPass Gates (C1-C7):")
            for gate, passed in result["pass_gates"].items():
                mark = "[PASS]" if passed else "[FAIL]"
                print(f"  {gate:25s} : {mark}")
            print("\nHold Gates (H1-H5):")
            for gate, passed in result["hold_gates"].items():
                mark = "[PASS]" if passed else "[FAIL]"
                print(f"  {gate:25s} : {mark}")
            print("\nKey Metrics:")
            m = result["metrics"]
            print(f"  BSRN Query Mean:     {m['bsrn_query_mean']:.4f}")
            print(f"  AMSR Query Mean:     {m['amsr_query_mean']:.4f}")
            print(f"  Margin (BSRN-AMSR):  {m['margin_mean']:.4f}")
            print(f"  Oracle Gap:          {m['oracle_gap']:.4f}")
            print(f"  Primitive Recovery:  {m['bsrn_recovery']['fraction_mean']:.3f} (mean fraction)")
        print(f"==================================================")

    return 0


if __name__ == "__main__":
    sys.exit(main())
