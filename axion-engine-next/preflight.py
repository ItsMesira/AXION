#!/usr/bin/env python3
"""AXION bounded preflight harness.

PREPARED ONLY. Do not execute this until the project owner authorizes a specific
run naming the interpreter, a hard time cap, and an output directory.

This is the smallest useful preflight for the BSRN-Joint vs AMSR-Joint screen.
When (and only when) authorized, it checks:

  1. Phase-1 analytic gradients for BSRN and AMSR against central finite
     differences, on a mixed-family batch and on an F4-only batch.
  2. Phase-2 analytic gradients (operator routing AND topology/beta) against
     finite differences for F1-F4, plus the fixed-topology oracle-DAG path.
  3. That each Phase-1 path performs real optimizer updates: two Adam steps via
     `train_bsrn_phase1` / `train_amsr_phase1`, compared against the
     deterministic initialization, with exact step counts.
  4. That the evaluator accepts the checked-in `not_run` template and rejects a
     per-task record whose held-out pair does not match its `heldout_index`.
  5. Cross-file constants: model keys, threshold block, fixed split ordering,
     and the fixed callback arities.

It does NOT run `run_seed` / `run_experiment`, the prototype CLI, or the full
three-seed benchmark. It makes no network calls, installs nothing, and writes
only a single JSON report inside --output-dir. Nothing here is evidence of
convergence or behavioral correctness; the full benchmark stays `not_run`.
"""

from __future__ import annotations

import argparse
import inspect
import json
import math
import platform
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = PROJECT_ROOT / "axion-engine-next"

try:
    import numpy as np
except ImportError as exc:  # pragma: no cover - environment guard
    print(f"preflight: numpy is required but could not be imported: {exc}", file=sys.stderr)
    raise SystemExit(2)

if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))
try:
    import prototype as P
    import evaluate_results as E
except Exception:  # pragma: no cover - environment guard
    print("preflight: could not import the package modules:", file=sys.stderr)
    traceback.print_exc()
    raise SystemExit(2)


# ---------------------------------------------------------------------------
# Bounded-check settings (fixed; not tuned after seeing any result)
# ---------------------------------------------------------------------------

FD_EPS = 1e-6
FD_ATOL = 2e-6
TIME_GUARD_EVERY = 128
DEFAULT_CAP_SECONDS = 120.0


class CheckFailed(AssertionError):
    """A preflight check did not hold."""


class TimeCapExceeded(RuntimeError):
    """The hard wall-clock cap was reached; remaining work is abandoned."""


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailed(message)


def _guard(deadline: float) -> None:
    if time.monotonic() > deadline:
        raise TimeCapExceeded("hard wall-clock cap exceeded; remaining checks abandoned")


def _as_float(value: object) -> float:
    return float(value)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Shared deterministic state
# ---------------------------------------------------------------------------

_CACHE: dict[str, object] = {}


def _phase1_data():
    if "phase1_data" not in _CACHE:
        _CACHE["phase1_data"] = P.build_phase1_dataset(101)
    return _CACHE["phase1_data"]


def _phase2_tasks():
    if "phase2_tasks" not in _CACHE:
        _CACHE["phase2_tasks"] = P.build_phase2_tasks(101)
    return _CACHE["phase2_tasks"]


def _template_payload() -> dict:
    path = PACKAGE_DIR / "run-results.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _deterministic_init(model: str, seed: int = 101):
    """Reproduce the Phase-1 initialization draws used by prototype.py."""
    rng = np.random.default_rng(seed + 21)
    routing = rng.normal(0.0, 0.01, size=(len(P.TRAIN_PAIRS), 2, P.K))
    if model == "bsrn":
        w = rng.normal(0.0, 0.1, size=(P.K, P.V, P.V, P.V))
        return [w], routing
    scale = 0.1 / math.sqrt(2.0)
    w_left = rng.normal(0.0, scale, size=(P.K, P.V, P.V))
    w_right = rng.normal(0.0, scale, size=(P.K, P.V, P.V))
    return [w_left, w_right], routing


def _batch_all_families(data, per_family: int = 2) -> np.ndarray:
    picks = []
    for family in range(P.N_FAMILIES):
        positions = np.nonzero(data.family == family)[0]
        _expect(positions.size >= per_family, f"dataset lacks examples for family {family}")
        picks.append(positions[:per_family])
    batch = np.concatenate(picks).astype(np.int64)
    _expect(
        set(int(v) for v in np.unique(data.family[batch])) == set(range(P.N_FAMILIES)),
        "mixed batch does not cover all four families",
    )
    return batch


def _batch_f4_only(data, size: int = 4) -> np.ndarray:
    positions = np.nonzero(data.family == 3)[0]
    _expect(positions.size >= size, "dataset lacks F4 examples")
    batch = positions[:size].astype(np.int64)
    _expect(set(int(v) for v in np.unique(data.family[batch])) == {3}, "batch is not F4-only")
    return batch


# ---------------------------------------------------------------------------
# Finite differences
# ---------------------------------------------------------------------------

def _finite_difference(loss_fn, arrays: list[np.ndarray], deadline: float, eps: float = FD_EPS) -> list[np.ndarray]:
    """Central-difference gradient of loss_fn() wrt the given mutable arrays."""
    grads = [np.zeros_like(array) for array in arrays]
    perturbed = 0
    for ai, array in enumerate(arrays):
        for index in np.ndindex(array.shape):
            if perturbed % TIME_GUARD_EVERY == 0:
                _guard(deadline)
            perturbed += 1
            original = array[index]
            try:
                array[index] = original + eps
                loss_plus = _as_float(loss_fn())
                array[index] = original - eps
                loss_minus = _as_float(loss_fn())
            finally:
                array[index] = original
            _expect(
                math.isfinite(loss_plus) and math.isfinite(loss_minus),
                f"non-finite loss during finite differences of array {ai} at {index}",
            )
            grads[ai][index] = (loss_plus - loss_minus) / (2.0 * eps)
    return grads


def _compare_gradients(tag: str, analytic: list[np.ndarray], numeric: list[np.ndarray]) -> dict:
    _expect(len(analytic) == len(numeric), f"{tag}: gradient count mismatch")
    max_abs = 0.0
    max_scale = 0.0
    for i, (analytic_i, numeric_i) in enumerate(zip(analytic, numeric)):
        _expect(analytic_i.shape == numeric_i.shape, f"{tag}: gradient {i} shape mismatch")
        if analytic_i.size == 0:
            continue
        max_abs = max(max_abs, _as_float(np.max(np.abs(analytic_i - numeric_i))))
        max_scale = max(max_scale, _as_float(np.max(np.abs(numeric_i))))
    _expect(math.isfinite(max_abs), f"{tag}: non-finite gradient difference")
    _expect(
        max_abs <= FD_ATOL,
        f"{tag}: finite-difference mismatch (max|analytic-numeric|={max_abs:.3e}, "
        f"numeric scale={max_scale:.3e}, atol={FD_ATOL:.1e})",
    )
    if max_scale < 1e-6:
        raise CheckFailed(f"{tag}: numeric gradient is effectively zero; check is not informative")
    return {"tag": tag, "max_abs_error": max_abs, "numeric_scale": max_scale}


# ---------------------------------------------------------------------------
# Phase 1 loss / gradient helpers (mirror prototype.py _train_phase1 lines 512-553)
# ---------------------------------------------------------------------------

def _phase1_loss_only(tables_fn, params, routing_logits, data, batch: np.ndarray) -> float:
    m = tables_fn(*params)
    routing = P.softmax(routing_logits[data.pair_id[batch]], axis=2)
    effective = P.effective_tables_batch(m, routing)
    t1, t2 = effective[:, 0], effective[:, 1]
    batch_a = data.a[batch]
    batch_b = data.b[batch]
    batch_c = data.c[batch]
    batch_y = data.y[batch]
    batch_family = data.family[batch]
    loss_sum = 0.0
    for family in range(P.N_FAMILIES):
        positions = np.nonzero(batch_family == family)[0]
        if positions.size == 0:
            continue
        pred, _ = P.forward_family(
            family,
            t1[positions],
            t2[positions],
            batch_a[positions],
            batch_b[positions],
            batch_c[positions],
        )
        family_loss, _ = P.cross_entropy_grad(
            pred, batch_y[positions], normalizer=batch.size
        )
        loss_sum += family_loss
    return loss_sum / float(batch.size)


def _phase1_loss_and_grads(tables_fn, table_backward_fn, params, routing_logits, data, batch: np.ndarray):
    m = tables_fn(*params)
    pair_ids = data.pair_id[batch]
    routing = P.softmax(routing_logits[pair_ids], axis=2)
    effective = P.effective_tables_batch(m, routing)
    t1, t2 = effective[:, 0], effective[:, 1]
    batch_a = data.a[batch]
    batch_b = data.b[batch]
    batch_c = data.c[batch]
    batch_y = data.y[batch]
    batch_family = data.family[batch]
    g_t = np.zeros_like(effective)
    loss_sum = 0.0
    for family in range(P.N_FAMILIES):
        positions = np.nonzero(batch_family == family)[0]
        if positions.size == 0:
            continue
        pos_a = batch_a[positions]
        pos_b = batch_b[positions]
        pos_c = batch_c[positions]
        pred, cache = P.forward_family(
            family, t1[positions], t2[positions], pos_a, pos_b, pos_c
        )
        family_loss, grad = P.cross_entropy_grad(
            pred, batch_y[positions], normalizer=batch.size
        )
        loss_sum += family_loss
        g1, g2 = P.backward_family(
            family,
            grad,
            cache,
            t1[positions],
            t2[positions],
            pos_a,
            pos_b,
            pos_c,
        )
        g_t[positions, 0] = g1
        g_t[positions, 1] = g2
    param_grads, g_routing = table_backward_fn(m, g_t, routing, *params)
    g_routing_logits = routing * (
        g_routing - np.sum(g_routing * routing, axis=2, keepdims=True)
    )
    g_routing_full = np.zeros_like(routing_logits)
    np.add.at(g_routing_full, pair_ids, g_routing_logits)
    return loss_sum / float(batch.size), list(param_grads) + [g_routing_full]


# ---------------------------------------------------------------------------
# Phase 2 loss helper
# ---------------------------------------------------------------------------

def _phase2_loss(m, routing_logits, beta_logits, task, oracle_family=None) -> float:
    out = P.task_forward(
        m,
        routing_logits,
        beta_logits,
        task.support_a,
        task.support_b,
        task.support_c,
        oracle_family=oracle_family,
    )
    probabilities = np.clip(
        out["pred_mix"][np.arange(task.support_size), task.support_y], 1e-12, None
    )
    return float(-np.log(probabilities).mean())


# ---------------------------------------------------------------------------
# Evaluator fixture
# ---------------------------------------------------------------------------

def _phase2_summary(mismatch_pair_at_index: int | None = None) -> dict:
    """A schema-valid Phase 2 summary for BSRN_Joint, optionally index-mismatched."""
    per_task = []
    for heldout_index in range(len(E.EXPECTED_HELDOUT_PAIRS)):
        for family in E.EXPECTED_FAMILIES:
            pair = list(E.EXPECTED_HELDOUT_PAIRS[heldout_index])
            if mismatch_pair_at_index is not None and heldout_index == mismatch_pair_at_index:
                pair = list(E.EXPECTED_HELDOUT_PAIRS[1])
            per_task.append(
                {
                    "heldout_index": heldout_index,
                    "pair": pair,
                    "family": family,
                    "support_accuracy": 0.5,
                    "query_accuracy": 0.5,
                    "support_loss_final": 1.0,
                    "query_loss_final": 1.0,
                    "optimizer_steps": 120,
                }
            )
    return {
        "model": "BSRN_Joint",
        "tasks": 48,
        "optimizer_steps_per_task": 120,
        "total_optimizer_steps": 5760,
        "support_accuracy_mean": 0.5,
        "query_accuracy_mean": 0.5,
        "query_accuracy_per_family": {family: 0.5 for family in E.EXPECTED_FAMILIES},
        "per_task": per_task,
        "wall_clock_seconds_descriptive_only": 0.0,
    }


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_environment(deadline: float):
    _guard(deadline)
    return (
        f"Python {platform.python_version()} | numpy {np.__version__} | "
        f"interpreter {sys.executable}",
        {
            "python_version": platform.python_version(),
            "numpy_version": np.__version__,
            "interpreter": sys.executable,
            "platform": platform.platform(),
        },
    )


def check_protocol_constants(deadline: float):
    _guard(deadline)
    template = _template_payload()
    _expect(P.V == 8 and P.K == 6 and P.N_FAMILIES == 4, "unexpected V/K/N_FAMILIES")
    _expect(tuple(P.PROTOCOL_SEEDS) == (101, 102, 103), "unexpected protocol seeds")
    _expect(len(P.TRAIN_PAIRS) == 24, "unexpected training-pair count")
    _expect(len(P.HELDOUT_PAIRS) == 12, "unexpected held-out-pair count")
    _expect(
        tuple(P.HELDOUT_PAIRS) == tuple(E.EXPECTED_HELDOUT_PAIRS),
        "source/evaluator held-out pair ordering mismatch",
    )
    _expect(
        tuple(P.TRAIN_PAIRS) == tuple(E.EXPECTED_TRAIN_PAIRS),
        "source/evaluator training pair ordering mismatch",
    )
    _expect(
        tuple(P.ALL_MODEL_KEYS) == tuple(E.EXPECTED_MODELS),
        "source/evaluator model-key mismatch",
    )
    _expect(dict(P.THRESHOLDS) == dict(E.CANONICAL_THRESHOLDS), "source/evaluator threshold mismatch")
    _expect(dict(template["thresholds"]) == dict(P.THRESHOLDS), "template/source threshold mismatch")
    _expect(list(template["config"]["models"]) == list(P.ALL_MODEL_KEYS), "template model-key mismatch")
    _expect(
        set(template["config"]["removed_models"]) == {"MT_MLP", "MT_Transformer"},
        "removed_models provenance mismatch",
    )
    _expect(template["execution_status"] == "not_run", "template is not not_run")
    _expect(template["seeds"] is None and template["aggregate"] is None, "template has empirical data")

    # Arity of the fixed callback contract: _train_phase1 calls fn(m, g_t, routing, *params).
    sig_bsrn = inspect.signature(P.table_backward_bsrn)
    sig_amsr = inspect.signature(P.table_backward_amsr)
    _expect(len(sig_bsrn.parameters) == 4, "table_backward_bsrn does not accept 4 positional args")
    _expect(len(sig_amsr.parameters) == 5, "table_backward_amsr does not accept 5 positional args")
    try:
        sig_bsrn.bind(None, None, None, None)
        sig_amsr.bind(None, None, None, None, None)
    except TypeError as exc:  # pragma: no cover - defensive
        raise CheckFailed(f"callback arity check failed: {exc}") from exc

    return (
        "constants, split ordering, model keys, thresholds, template status, and callback arities agree",
        {
            "train_pairs": len(P.TRAIN_PAIRS),
            "heldout_pairs": len(P.HELDOUT_PAIRS),
            "threshold_keys": len(P.THRESHOLDS),
            "models": list(P.ALL_MODEL_KEYS),
            "bsrn_callback_arity": len(sig_bsrn.parameters),
            "amsr_callback_arity": len(sig_amsr.parameters),
        },
    )


def check_phase1_gradients(deadline: float):
    data = _phase1_data()
    batches = {
        "mixed_f1_f4": _batch_all_families(data, per_family=2),
        "f4_only": _batch_f4_only(data, size=4),
    }
    rng = np.random.default_rng(20261109)
    cases = [
        (
            "BSRN_Joint",
            P.skill_tables_bsrn,
            P.table_backward_bsrn,
            [rng.normal(0.0, 0.1, size=(P.K, P.V, P.V, P.V))],
        ),
        (
            "AMSR_Joint",
            P.skill_tables_amsr,
            P.table_backward_amsr,
            [
                rng.normal(0.0, 0.1 / math.sqrt(2.0), size=(P.K, P.V, P.V)),
                rng.normal(0.0, 0.1 / math.sqrt(2.0), size=(P.K, P.V, P.V)),
            ],
        ),
    ]
    metrics = []
    for model, tables_fn, backward_fn, params in cases:
        routing_logits = rng.normal(0.0, 0.05, size=(len(P.TRAIN_PAIRS), 2, P.K))
        for batch_name, batch in batches.items():
            _guard(deadline)
            loss, analytic = _phase1_loss_and_grads(
                tables_fn, backward_fn, params, routing_logits, data, batch
            )
            loss_only = _phase1_loss_only(tables_fn, params, routing_logits, data, batch)
            _expect(
                abs(loss - loss_only) <= 1e-12,
                f"{model}/{batch_name}: loss helper inconsistency {loss} vs {loss_only}",
            )
            _expect(math.isfinite(loss), f"{model}/{batch_name}: non-finite loss")
            numeric = _finite_difference(
                lambda: _phase1_loss_only(tables_fn, params, routing_logits, data, batch),
                list(params) + [routing_logits],
                deadline,
            )
            tables_metric = _compare_gradients(
                f"{model}/{batch_name}/table_params", analytic[:-1], numeric[:-1]
            )
            routing_metric = _compare_gradients(
                f"{model}/{batch_name}/routing_logits", analytic[-1:], numeric[-1:]
            )
            metrics.append(
                {
                    "model": model,
                    "batch": batch_name,
                    "loss": _as_float(loss),
                    "table_param_grad": tables_metric,
                    "routing_grad": routing_metric,
                }
            )
            # Restore the deterministic state before the next batch/model.
            del loss, analytic, numeric
    return (f"finite-difference checks passed for {len(metrics)} model/batch cases", {"cases": metrics})


def check_phase2_gradients(deadline: float):
    tasks = _phase2_tasks()
    rng = np.random.default_rng(20261110)
    w = rng.normal(0.0, 0.1, size=(P.K, P.V, P.V, P.V))
    m = P.skill_tables_bsrn(w)
    metrics = []
    for family in range(P.N_FAMILIES):
        _guard(deadline)
        task = next(task for task in tasks if task.family == family)
        routing_logits = rng.normal(0.0, 0.3, size=(2, P.K))
        beta_logits = rng.normal(0.0, 0.3, size=(P.N_FAMILIES,))
        out = P.task_forward(
            m,
            routing_logits,
            beta_logits,
            task.support_a,
            task.support_b,
            task.support_c,
        )
        loss, grads = P.task_backward(
            out,
            task.support_y,
            normalizer=task.support_size,
            need_beta=True,
        )
        loss_only = _phase2_loss(m, routing_logits, beta_logits, task)
        # task_backward returns the summed support cross-entropy; our helper returns the mean.
        expected_loss_sum = loss_only * float(task.support_size)
        _expect(
            abs(loss - expected_loss_sum) <= 1e-9 * max(1.0, abs(loss)),
            f"family {family}: Phase-2 loss helper inconsistency {loss} vs {expected_loss_sum}",
        )
        _expect(math.isfinite(loss), f"family {family}: non-finite support loss")
        numeric = _finite_difference(
            lambda: _phase2_loss(m, routing_logits, beta_logits, task),
            [routing_logits, beta_logits],
            deadline,
        )
        routing_metric = _compare_gradients(
            f"phase2/family{family}/routing", grads[0:1], numeric[0:1]
        )
        beta_metric = _compare_gradients(
            f"phase2/family{family}/topology_beta", grads[1:2], numeric[1:2]
        )

        # Fixed-topology (oracle-DAG) path: routing only.
        oracle_out = P.task_forward(
            m,
            routing_logits,
            None,
            task.support_a,
            task.support_b,
            task.support_c,
            oracle_family=family,
        )
        oracle_loss, oracle_grads = P.task_backward(
            oracle_out,
            task.support_y,
            normalizer=task.support_size,
            need_beta=False,
        )
        oracle_loss_only = _phase2_loss(m, routing_logits, None, task, oracle_family=family)
        expected_oracle_loss_sum = oracle_loss_only * float(task.support_size)
        _expect(
            abs(oracle_loss - expected_oracle_loss_sum)
            <= 1e-9 * max(1.0, abs(oracle_loss)),
            f"family {family}: oracle-DAG loss helper inconsistency {oracle_loss} "
            f"vs {expected_oracle_loss_sum}",
        )
        oracle_numeric = _finite_difference(
            lambda: _phase2_loss(m, routing_logits, None, task, oracle_family=family),
            [routing_logits],
            deadline,
        )
        oracle_routing_metric = _compare_gradients(
            f"phase2/oracle_family{family}/routing", oracle_grads[0:1], oracle_numeric[0:1]
        )
        metrics.append(
            {
                "family": E.EXPECTED_FAMILIES[family],
                "task_heldout_index": task.heldout_index,
                "loss": _as_float(loss),
                "routing_grad": routing_metric,
                "topology_beta_grad": beta_metric,
                "oracle_dag_routing_grad": oracle_routing_metric,
            }
        )
    return (
        f"finite-difference checks passed for Phase-2 routing/topology on {len(metrics)} families",
        {"cases": metrics},
    )


def check_phase1_real_updates(deadline: float):
    data = _phase1_data()
    step_count = 2
    batches = P.make_batch_plan(len(data), P.PHASE1_BATCH_SIZE, step_count, 101)
    _expect(len(batches) == step_count, "batch plan did not produce the requested step count")
    trainers = {
        "BSRN_Joint": (P.train_bsrn_phase1, P.skill_tables_bsrn),
        "AMSR_Joint": (P.train_amsr_phase1, P.skill_tables_amsr),
    }
    metrics = []
    for model, (trainer, tables_fn) in trainers.items():
        _guard(deadline)
        init_params, init_routing = _deterministic_init(
            "bsrn" if model == "BSRN_Joint" else "amsr", 101
        )
        init_m = tables_fn(*init_params)
        result = trainer(data, batches, 101)
        _guard(deadline)
        _expect(
            int(result["optimizer_steps"]) == step_count,
            f"{model}: optimizer_steps {result['optimizer_steps']} != {step_count}",
        )
        param_deltas = [
            _as_float(np.max(np.abs(result["params"][i] - init_params[i])))
            for i in range(len(init_params))
        ]
        routing_delta = _as_float(
            np.max(np.abs(result["routing_logits"] - init_routing))
        )
        m_delta = _as_float(np.max(np.abs(result["m"] - init_m)))
        _expect(max(param_deltas) > 1e-8, f"{model}: table parameters did not change")
        _expect(routing_delta > 1e-8, f"{model}: routing logits did not change")
        _expect(m_delta > 1e-8, f"{model}: effective tables did not change")
        for name, value in list(zip(("w", "w_left", "w_right"), param_deltas))[: len(init_params)]:
            _expect(math.isfinite(value), f"{model}: non-finite parameter delta for {name}")
        _expect(
            all(np.all(np.isfinite(array)) for array in result["params"]),
            f"{model}: non-finite trained parameters",
        )
        _expect(
            np.all(np.isfinite(result["routing_logits"])),
            f"{model}: non-finite trained routing logits",
        )
        trace = result["loss_trace"]
        _expect(len(trace) >= 1, f"{model}: empty loss trace")
        last = trace[-1]
        _expect(last["step"] == step_count, f"{model}: last traced step {last['step']}")
        _expect(
            math.isfinite(_as_float(last["train_loss"])) and _as_float(last["train_loss"]) >= 0.0,
            f"{model}: non-finite/negative train loss",
        )
        metrics.append(
            {
                "model": model,
                "optimizer_steps": int(result["optimizer_steps"]),
                "param_deltas_max": param_deltas,
                "routing_delta_max": routing_delta,
                "effective_table_delta_max": m_delta,
                "final_train_loss": _as_float(last["train_loss"]),
            }
        )
    return (
        f"2 real Adam updates per Phase-1 path (BSRN, AMSR) changed params/routing/tables",
        {"cases": metrics},
    )


def check_evaluator_unrun_template(deadline: float):
    _guard(deadline)
    template = _template_payload()
    result = E.evaluate_results(template)
    _expect(isinstance(result, dict), "evaluator did not return a dict")
    _expect(result.get("verdict") == "NOT_RUN", f"unexpected verdict {result.get('verdict')!r}")
    _expect(result.get("schema_valid") is True, "template did not validate as schema-valid")
    _expect(result.get("thresholds_bound") is True, "template thresholds were not bound")
    _expect(result.get("execution_status") == "not_run", "unexpected execution status")
    return (
        "evaluator accepted the checked-in not_run template and returned NOT_RUN",
        {"verdict": "NOT_RUN", "schema_valid": True, "thresholds_bound": True},
    )


def check_evaluator_rejects_pair_index_mismatch(deadline: float):
    _guard(deadline)
    valid = _phase2_summary()
    E.validate_phase2_summary(valid, "preflight.phase2", "BSRN_Joint")  # must not raise

    mismatched = _phase2_summary(mismatch_pair_at_index=0)
    recorded_pair = tuple(mismatched["per_task"][0]["pair"])
    _expect(recorded_pair in E.EXPECTED_HELDOUT_PAIRS, "fixture pair is not itself a held-out pair")
    _expect(
        recorded_pair != E.EXPECTED_HELDOUT_PAIRS[0],
        "fixture must differ from the pair expected at index 0",
    )
    try:
        E.validate_phase2_summary(mismatched, "preflight.phase2", "BSRN_Joint")
    except E.ValidationError as exc:
        message = str(exc)
        _expect(
            "does not match heldout_index" in message,
            f"mismatch rejected but not by the index/pair binding: {message}",
        )
        _expect(
            str(E.EXPECTED_HELDOUT_PAIRS[0]) in message,
            "mismatch message does not name the expected pair",
        )
    else:
        raise CheckFailed("deliberately mismatched held-out pair/index was accepted")
    return (
        "evaluator rejected an index/pair mismatch that the pre-fix membership check would have accepted",
        {
            "heldout_index": 0,
            "expected_pair": list(E.EXPECTED_HELDOUT_PAIRS[0]),
            "supplied_pair": list(recorded_pair),
            "valid_summary_accepted": True,
        },
    )


# ---------------------------------------------------------------------------
# Report / CLI
# ---------------------------------------------------------------------------

CHECKS = (
    ("environment", check_environment),
    ("protocol_constants", check_protocol_constants),
    ("phase1_gradients", check_phase1_gradients),
    ("phase2_gradients", check_phase2_gradients),
    ("phase1_real_updates", check_phase1_real_updates),
    ("evaluator_unrun_template", check_evaluator_unrun_template),
    ("evaluator_rejects_pair_index_mismatch", check_evaluator_rejects_pair_index_mismatch),
)


def _git(*args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", "-C", str(PROJECT_ROOT), *args],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return completed.stdout.strip() if completed.returncode == 0 else None
    except Exception:  # pragma: no cover - provenance only
        return None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bounded preflight for the AXION BSRN/AMSR screening package."
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "preflight-output"),
        help="Directory for the single JSON preflight report.",
    )
    parser.add_argument(
        "--cap-seconds",
        type=float,
        default=DEFAULT_CAP_SECONDS,
        help=f"Hard wall-clock cap in seconds (default {DEFAULT_CAP_SECONDS:.0f}).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started = datetime.now(timezone.utc)
    start_monotonic = time.monotonic()
    deadline = start_monotonic + float(args.cap_seconds)
    output_dir = Path(args.output_dir).expanduser().resolve()

    report: dict = {
        "preflight_version": "0.1",
        "started_at_utc": started.isoformat(),
        "cap_seconds": _as_float(args.cap_seconds),
        "output_dir": str(output_dir),
        "command": " ".join([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]]),
        "scope": (
            "bounded preflight only; no run_seed/run_experiment, no three-seed benchmark, "
            "no evaluator CLI run on benchmark output"
        ),
        "workspace": {
            "project_root": str(PROJECT_ROOT),
            "git_head": _git("rev-parse", "--short", "HEAD"),
            "git_status_porcelain": _git("status", "--porcelain"),
        },
        "checks": [],
        "overall": "fail",
    }

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"preflight: cannot create output directory {output_dir}: {exc}", file=sys.stderr)
        return 2

    for check_id, check_fn in CHECKS:
        record = {"id": check_id, "status": "fail", "seconds": 0.0, "detail": "", "metrics": {}}
        check_started = time.monotonic()
        try:
            detail, metrics = check_fn(deadline)
            record.update(
                status="pass",
                detail=detail,
                metrics=metrics,
            )
        except TimeCapExceeded as exc:
            record.update(status="time_cap_exceeded", detail=str(exc))
        except CheckFailed as exc:
            record.update(status="fail", detail=str(exc))
        except Exception as exc:  # unexpected: keep the evidence and continue
            record.update(
                status="fail",
                detail=f"unexpected {type(exc).__name__}: {exc}",
                traceback=traceback.format_exc(),
            )
        finally:
            record["seconds"] = round(time.monotonic() - check_started, 3)
        report["checks"].append(record)
        print(
            f"[{record['status'].upper():17s}] {check_id} ({record['seconds']:.2f}s) {record['detail']}",
            flush=True,
        )
        if record["status"] == "time_cap_exceeded":
            break

    report["duration_seconds"] = round(time.monotonic() - start_monotonic, 3)
    statuses = [record["status"] for record in report["checks"]]
    if statuses and all(status == "pass" for status in statuses):
        report["overall"] = "pass"
        exit_code = 0
    elif "time_cap_exceeded" in statuses:
        report["overall"] = "incomplete_time_cap"
        exit_code = 3
    else:
        report["overall"] = "fail"
        exit_code = 1

    report_path = output_dir / f"preflight-{started.strftime('%Y%m%dT%H%M%SZ')}.json"
    try:
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nOverall: {report['overall'].upper()} | report: {report_path}")
    except OSError as exc:
        print(f"\npreflight: could not write report {report_path}: {exc}", file=sys.stderr)
        exit_code = 2

    print("Reminder: this preflight does not run the full benchmark; results remain not_run.")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
