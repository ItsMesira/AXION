#!/usr/bin/env python3
"""Minimal synthetic BSRN-vs-AMSR screen with real parameter updates.

This file is an implementation draft. It has not been executed in the authoring
workspace. See ``IMPLEMENTATION-NOTES.md`` for the unrun status, schedule-parity
mapping, and integration blockers.

Only the Python standard library and numpy are used. No pretrained weights,
external models, network calls, or paid compute are invoked.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

try:
    import numpy as np
except ImportError as exc:  # pragma: no cover - environment guard
    raise SystemExit(
        "numpy is required and was not found. Do not install dependencies; "
        "use an existing interpreter that already has numpy (see "
        "IMPLEMENTATION-NOTES.md)."
    ) from exc


# ---------------------------------------------------------------------------
# Fixed protocol constants
# ---------------------------------------------------------------------------

V = 8
K = 6
TAU = 1.0
N_FAMILIES = 4
FAMILY_NAMES = ("F1", "F2", "F3", "F4")
PROTOCOL_SEEDS = (101, 102, 103)

PHASE1_EXAMPLES_PER_PAIR_FAMILY = 96
PHASE1_BATCH_SIZE = 64
PHASE1_STEPS = 400

PHASE2_SUPPORT_SIZE = 48
PHASE2_QUERY_SIZE = 128
PHASE2_STEPS_PER_TASK = 120

LEARNING_RATE = 0.05
ADAM_BETA1 = 0.9
ADAM_BETA2 = 0.999
ADAM_EPS = 1e-8
GRAD_CLIP_NORM = 10.0

LEARNED_MODEL_KEYS = ("BSRN_Joint", "AMSR_Joint", "BSRN_Oracle_DAG")
ALL_MODEL_KEYS = LEARNED_MODEL_KEYS + ("Exact_Symbolic_Oracle",)

SCHEMA_VERSION = "axion-bsrn-screen/0.2-learning"

# Frozen pre-run thresholds. The protocol, results template, and evaluator must
# carry this exact block; the evaluator rejects drift.
THRESHOLDS = {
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


def active_families(holdout_f4: bool) -> tuple[int, ...]:
    """Return the Phase 1 families; F4 is optional held-out-from-training."""
    return tuple(range(N_FAMILIES - 1)) if holdout_f4 else tuple(range(N_FAMILIES))


# ---------------------------------------------------------------------------
# Ground-truth primitives and graph templates
# ---------------------------------------------------------------------------

def _build_primitives() -> np.ndarray:
    tables = np.empty((K, V, V), dtype=np.int64)
    for x in range(V):
        for y in range(V):
            tables[0, x, y] = (x + y) % V          # P0
            tables[1, x, y] = (x - y) % V          # P1
            tables[2, x, y] = (x * y) % V          # P2
            tables[3, x, y] = x ^ y                # P3
            tables[4, x, y] = (2 * x + y + 1) % V  # P4
            tables[5, x, y] = max(x, y)            # P5
    return tables


PRIMITIVES = _build_primitives()
PRIMITIVE_NAMES = tuple(f"P{i}" for i in range(K))

ALL_PAIRS = tuple(itertools.product(range(K), repeat=2))
TRAIN_PAIRS = tuple(p for p in ALL_PAIRS if (p[0] + p[1]) % 3 != 0)
HELDOUT_PAIRS = tuple(p for p in ALL_PAIRS if (p[0] + p[1]) % 3 == 0)

if len(TRAIN_PAIRS) != 24 or len(HELDOUT_PAIRS) != 12:
    raise RuntimeError("unexpected train/held-out pair split")


def apply_family(family: int, p1: int, p2: int, a: int, b: int, c: int) -> int:
    """Evaluate one of the four protocol graph templates."""
    if family == 0:  # F1 left fold: P_p2(P_p1(a, b), c)
        return int(PRIMITIVES[p2, PRIMITIVES[p1, a, b], c])
    if family == 1:  # F2 right branch: P_p1(a, P_p2(b, c))
        return int(PRIMITIVES[p1, a, PRIMITIVES[p2, b, c]])
    if family == 2:  # F3 diamond: P_p2(P_p1(a, b), P_p1(b, c))
        return int(PRIMITIVES[p2, PRIMITIVES[p1, a, b], PRIMITIVES[p1, b, c]])
    if family == 3:  # F4 recurrent feedback
        s1 = int(PRIMITIVES[p1, a, b])
        s2 = int(PRIMITIVES[p2, s1, c])
        return int(PRIMITIVES[p1, s2, s1])
    raise ValueError(f"unknown family {family}")


def decode_triples(indices: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    a = indices // (V * V)
    b = (indices // V) % V
    c = indices % V
    return a.astype(np.int64), b.astype(np.int64), c.astype(np.int64)


@dataclass(frozen=True)
class Phase1Dataset:
    a: np.ndarray
    b: np.ndarray
    c: np.ndarray
    y: np.ndarray
    pair_id: np.ndarray
    family: np.ndarray

    def __len__(self) -> int:
        return int(self.a.shape[0])


@dataclass(frozen=True)
class Phase2Task:
    heldout_index: int
    pair: tuple[int, int]
    family: int
    support_a: np.ndarray
    support_b: np.ndarray
    support_c: np.ndarray
    support_y: np.ndarray
    query_a: np.ndarray
    query_b: np.ndarray
    query_c: np.ndarray
    query_y: np.ndarray

    @property
    def support_size(self) -> int:
        return int(self.support_a.shape[0])

    @property
    def query_size(self) -> int:
        return int(self.query_a.shape[0])


def build_phase1_dataset(seed: int, holdout_f4: bool = False) -> Phase1Dataset:
    """Build 96 unique examples per training pair and active Phase 1 family."""
    rng = np.random.default_rng(seed + 11)
    chunks: list[tuple[np.ndarray, ...]] = []
    families = active_families(holdout_f4)
    for pair_id, (p1, p2) in enumerate(TRAIN_PAIRS):
        for family in families:
            indices = rng.choice(
                V ** 3, size=PHASE1_EXAMPLES_PER_PAIR_FAMILY, replace=False
            )
            a, b, c = decode_triples(indices)
            y = np.fromiter(
                (
                    apply_family(family, p1, p2, int(a[i]), int(b[i]), int(c[i]))
                    for i in range(indices.size)
                ),
                dtype=np.int64,
                count=indices.size,
            )
            chunks.append(
                (
                    a,
                    b,
                    c,
                    y,
                    np.full(indices.size, pair_id, dtype=np.int64),
                    np.full(indices.size, family, dtype=np.int64),
                )
            )

    a, b, c, y, pair_id, family = (np.concatenate(parts) for parts in zip(*chunks))
    return Phase1Dataset(a=a, b=b, c=c, y=y, pair_id=pair_id, family=family)


def make_batch_plan(
    n_examples: int, batch_size: int, steps: int, seed: int
) -> list[np.ndarray]:
    """Create one deterministic example-index schedule shared by both models."""
    rng = np.random.default_rng(seed + 12)
    batches: list[np.ndarray] = []
    while len(batches) < steps:
        permutation = rng.permutation(n_examples)
        for start in range(0, n_examples, batch_size):
            batch = permutation[start : start + batch_size]
            if batch.size:
                batches.append(batch)
            if len(batches) == steps:
                break
    return batches


def build_phase2_tasks(seed: int) -> list[Phase2Task]:
    """Build disjoint support/query splits for each held-out pair and family."""
    rng = np.random.default_rng(seed + 13)
    tasks: list[Phase2Task] = []
    for heldout_index, (p1, p2) in enumerate(HELDOUT_PAIRS):
        for family in range(N_FAMILIES):
            permutation = rng.permutation(V ** 3)
            support_idx = permutation[:PHASE2_SUPPORT_SIZE]
            query_idx = permutation[
                PHASE2_SUPPORT_SIZE : PHASE2_SUPPORT_SIZE + PHASE2_QUERY_SIZE
            ]

            def make_rows(indices: np.ndarray) -> tuple[np.ndarray, ...]:
                a, b, c = decode_triples(indices)
                y = np.fromiter(
                    (
                        apply_family(
                            family, p1, p2, int(a[i]), int(b[i]), int(c[i])
                        )
                        for i in range(indices.size)
                    ),
                    dtype=np.int64,
                    count=indices.size,
                )
                return a, b, c, y

            support_a, support_b, support_c, support_y = make_rows(support_idx)
            query_a, query_b, query_c, query_y = make_rows(query_idx)
            tasks.append(
                Phase2Task(
                    heldout_index=heldout_index,
                    pair=(p1, p2),
                    family=family,
                    support_a=support_a,
                    support_b=support_b,
                    support_c=support_c,
                    support_y=support_y,
                    query_a=query_a,
                    query_b=query_b,
                    query_c=query_c,
                    query_y=query_y,
                )
            )
    return tasks


# ---------------------------------------------------------------------------
# Softmax and skill-table parameterizations
# ---------------------------------------------------------------------------

def softmax(x: np.ndarray, axis: int) -> np.ndarray:
    shifted = x - np.max(x, axis=axis, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=axis, keepdims=True)


def softmax_backward(grad: np.ndarray, probability: np.ndarray) -> np.ndarray:
    """Gradient wrt logits for softmax along the last axis."""
    return probability * (
        grad - np.sum(grad * probability, axis=probability.ndim - 1, keepdims=True)
    )


def skill_tables_bsrn(w: np.ndarray) -> np.ndarray:
    """BSRN bilinear skill bank: W[k, i, j, m] logits over output m."""
    return softmax(w / TAU, axis=3)


def skill_tables_amsr(w_left: np.ndarray, w_right: np.ndarray) -> np.ndarray:
    """AMSR additive logits: W_L[k, i, m] + W_R[k, j, m]."""
    logits = w_left[:, :, None, :] + w_right[:, None, :, :]
    return softmax(logits / TAU, axis=3)


def effective_tables_batch(m: np.ndarray, routing: np.ndarray) -> np.ndarray:
    """Per-example effective tables, shape (B, 2, V, V, V)."""
    return np.einsum("bsk,kijm->bsijm", routing, m, optimize=True)


def effective_tables_task(m: np.ndarray, routing: np.ndarray) -> np.ndarray:
    """Per-task effective tables, shape (2, V, V, V)."""
    return np.einsum("sk,kijm->sijm", routing, m, optimize=True)


# ---------------------------------------------------------------------------
# Graph-template forward and backward passes
# ---------------------------------------------------------------------------

def forward_family(
    family: int,
    t1: np.ndarray,
    t2: np.ndarray,
    a: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
) -> tuple[np.ndarray, tuple[np.ndarray, ...]]:
    """Return (B, V) predicted output distributions and a backward cache."""
    batch = t1.shape[0]
    idx = np.arange(batch)
    if family == 0:
        p1 = t1[idx, a, b, :]
        t2_c = np.transpose(t2, (0, 2, 1, 3))
        t2_sel = t2_c[idx, c, :, :]
        pred = np.einsum("bi,bim->bm", p1, t2_sel, optimize=True)
        return pred, (p1, t2_sel)
    if family == 1:
        p2 = t2[idx, b, c, :]
        t1_sel = t1[idx, a, :, :]
        pred = np.einsum("bj,bjm->bm", p2, t1_sel, optimize=True)
        return pred, (p2, t1_sel)
    if family == 2:
        p = t1[idx, a, b, :]
        q = t1[idx, b, c, :]
        pred = np.einsum("bi,bj,bijm->bm", p, q, t2, optimize=True)
        return pred, (p, q)
    if family == 3:
        p = t1[idx, a, b, :]
        t2_c = np.transpose(t2, (0, 2, 1, 3))
        t2_sel = t2_c[idx, c, :, :]
        t1_ji = np.transpose(t1, (0, 2, 1, 3))
        pred = np.einsum("bi,bij,bijm->bm", p, t2_sel, t1_ji, optimize=True)
        return pred, (p, t2_sel)
    raise ValueError(f"unknown family {family}")


def backward_family(
    family: int,
    grad: np.ndarray,
    cache: tuple[np.ndarray, ...],
    t1: np.ndarray,
    t2: np.ndarray,
    a: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return gradients wrt the two per-example effective tables."""
    batch = grad.shape[0]
    idx = np.arange(batch)
    g_t1 = np.zeros(t1.shape, dtype=np.float64)
    g_t2 = np.zeros(t2.shape, dtype=np.float64)

    if family == 0:
        p1, t2_sel = cache
        t2_c = np.transpose(t2, (0, 2, 1, 3))
        g_t2_c = np.zeros_like(t2_c)
        g_t2_c[idx, c, :, :] += p1[:, :, None] * grad[:, None, :]
        g_t2 += np.transpose(g_t2_c, (0, 2, 1, 3))
        g_p1 = np.einsum("bim,bm->bi", t2_sel, grad, optimize=True)
        g_t1[idx, a, b, :] += g_p1
        return g_t1, g_t2

    if family == 1:
        p2, t1_sel = cache
        g_t1[idx, a, :, :] += p2[:, :, None] * grad[:, None, :]
        g_p2 = np.einsum("bjm,bm->bj", t1_sel, grad, optimize=True)
        g_t2[idx, b, c, :] += g_p2
        return g_t1, g_t2

    if family == 2:
        p, q = cache
        g_t2 += p[:, :, None, None] * q[:, None, :, None] * grad[:, None, None, :]
        g_p = np.einsum("bj,bijm,bm->bi", q, t2, grad, optimize=True)
        g_q = np.einsum("bi,bijm,bm->bj", p, t2, grad, optimize=True)
        g_t1[idx, a, b, :] += g_p
        g_t1[idx, b, c, :] += g_q
        return g_t1, g_t2

    if family == 3:
        p, t2_sel = cache
        t1_ji = np.transpose(t1, (0, 2, 1, 3))
        g_t1_ji = (
            p[:, :, None, None]
            * t2_sel[:, :, :, None]
            * grad[:, None, None, :]
        )
        g_t1 += np.transpose(g_t1_ji, (0, 2, 1, 3))
        g_p = np.einsum("bij,bijm,bm->bi", t2_sel, t1_ji, grad, optimize=True)
        g_t2_sel = np.einsum("bi,bijm,bm->bij", p, t1_ji, grad, optimize=True)
        g_t1[idx, a, b, :] += g_p
        t2_c = np.transpose(t2, (0, 2, 1, 3))
        g_t2_c = np.zeros_like(t2_c)
        g_t2_c[idx, c, :, :] += g_t2_sel
        g_t2 += np.transpose(g_t2_c, (0, 2, 1, 3))
        return g_t1, g_t2

    raise ValueError(f"unknown family {family}")


# ---------------------------------------------------------------------------
# Loss, gradient utilities, optimizer
# ---------------------------------------------------------------------------

def cross_entropy_grad(
    pred: np.ndarray, target: np.ndarray, normalizer: int
) -> tuple[float, np.ndarray]:
    """Return summed cross-entropy and d(loss)/d(pred) for a mean loss."""
    batch = pred.shape[0]
    p_true = np.clip(pred[np.arange(batch), target], 1e-12, None)
    loss_sum = float(-np.log(p_true).sum())
    grad = np.zeros_like(pred)
    grad[np.arange(batch), target] = -1.0 / (normalizer * p_true)
    return loss_sum, grad


def clip_global_norm(grads: list[np.ndarray], max_norm: float) -> list[np.ndarray]:
    total = math.sqrt(sum(float(np.sum(g * g)) for g in grads))
    if total <= max_norm:
        return grads
    scale = max_norm / (total + 1e-12)
    return [g * scale for g in grads]


class Adam:
    def __init__(self, params: list[np.ndarray], lr: float) -> None:
        self.params = params
        self.lr = lr
        self.m = [np.zeros_like(p) for p in params]
        self.v = [np.zeros_like(p) for p in params]
        self.t = 0

    def step(self, grads: list[np.ndarray]) -> None:
        if len(grads) != len(self.params):
            raise ValueError("gradient/parameter count mismatch")
        self.t += 1
        correction1 = 1.0 - ADAM_BETA1 ** self.t
        correction2 = 1.0 - ADAM_BETA2 ** self.t
        for param, grad, m, v in zip(self.params, grads, self.m, self.v):
            m *= ADAM_BETA1
            m += (1.0 - ADAM_BETA1) * grad
            v *= ADAM_BETA2
            v += (1.0 - ADAM_BETA2) * grad * grad
            m_hat = m / correction1
            v_hat = v / correction2
            param -= self.lr * m_hat / (np.sqrt(v_hat) + ADAM_EPS)


def table_backward_bsrn(
    m: np.ndarray,
    g_t: np.ndarray,
    routing: np.ndarray,
    w: np.ndarray,  # unused: gradient uses m = softmax(w / TAU); kept for call arity
) -> tuple[list[np.ndarray], np.ndarray]:
    """Gradients wrt the BSRN skill bank and per-example routing weights."""
    g_m = np.einsum("bsk,bsijm->kijm", routing, g_t, optimize=True)
    g_routing = np.einsum("bsijm,kijm->bsk", g_t, m, optimize=True)
    g_w = softmax_backward(g_m, m) / TAU
    return [g_w], g_routing


def table_backward_amsr(
    m: np.ndarray,
    g_t: np.ndarray,
    routing: np.ndarray,
    w_left: np.ndarray,
    w_right: np.ndarray,
) -> tuple[list[np.ndarray], np.ndarray]:
    """Gradients wrt the AMSR additive factors and routing weights."""
    g_m = np.einsum("bsk,bsijm->kijm", routing, g_t, optimize=True)
    g_routing = np.einsum("bsijm,kijm->bsk", g_t, m, optimize=True)
    g_logits = softmax_backward(g_m, m) / TAU
    g_left = np.sum(g_logits, axis=2)
    g_right = np.sum(g_logits, axis=1)
    return [g_left, g_right], g_routing


def _train_phase1(
    params: list[np.ndarray],
    routing_logits: np.ndarray,
    data: Phase1Dataset,
    batches: list[np.ndarray],
    tables_fn,
    table_backward_fn,
) -> dict:
    """Shared Phase 1 loop. Only the table parameterization differs."""
    optimizer = Adam(params + [routing_logits], lr=LEARNING_RATE)
    loss_trace: list[dict] = []
    start = time.perf_counter()

    for step, batch in enumerate(batches):
        batch_a = data.a[batch]
        batch_b = data.b[batch]
        batch_c = data.c[batch]
        batch_y = data.y[batch]
        batch_family = data.family[batch]
        pair_ids = data.pair_id[batch]

        m = tables_fn(*params)
        routing = softmax(routing_logits[pair_ids], axis=2)
        effective = effective_tables_batch(m, routing)
        t1, t2 = effective[:, 0], effective[:, 1]

        g_t = np.zeros_like(effective)
        loss_sum = 0.0
        for family in range(N_FAMILIES):
            positions = np.nonzero(batch_family == family)[0]
            if positions.size == 0:
                continue
            pos_a = batch_a[positions]
            pos_b = batch_b[positions]
            pos_c = batch_c[positions]
            pred, cache = forward_family(
                family, t1[positions], t2[positions], pos_a, pos_b, pos_c
            )
            family_loss, grad = cross_entropy_grad(
                pred, batch_y[positions], normalizer=batch.size
            )
            loss_sum += family_loss
            g1, g2 = backward_family(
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

        grads = clip_global_norm(param_grads + [g_routing_full], GRAD_CLIP_NORM)
        optimizer.step(grads)

        if (step + 1) % 25 == 0 or step == len(batches) - 1:
            loss_trace.append(
                {"step": step + 1, "train_loss": loss_sum / float(batch.size)}
            )

    elapsed = time.perf_counter() - start
    return {
        "m": tables_fn(*params),
        "params": params,
        "routing_logits": routing_logits,
        "optimizer_steps": optimizer.t,
        "loss_trace": loss_trace,
        "wall_clock_seconds_descriptive_only": elapsed,
    }


def train_bsrn_phase1(
    data: Phase1Dataset, batches: list[np.ndarray], seed: int
) -> dict:
    rng = np.random.default_rng(seed + 21)
    routing_logits = rng.normal(0.0, 0.01, size=(len(TRAIN_PAIRS), 2, K))
    w = rng.normal(0.0, 0.1, size=(K, V, V, V))
    return _train_phase1(
        [w], routing_logits, data, batches, skill_tables_bsrn, table_backward_bsrn
    )


def train_amsr_phase1(
    data: Phase1Dataset, batches: list[np.ndarray], seed: int
) -> dict:
    rng = np.random.default_rng(seed + 21)
    routing_logits = rng.normal(0.0, 0.01, size=(len(TRAIN_PAIRS), 2, K))
    factor_scale = 0.1 / math.sqrt(2.0)
    w_left = rng.normal(0.0, factor_scale, size=(K, V, V))
    w_right = rng.normal(0.0, factor_scale, size=(K, V, V))
    return _train_phase1(
        [w_left, w_right],
        routing_logits,
        data,
        batches,
        skill_tables_amsr,
        table_backward_amsr,
    )


# ---------------------------------------------------------------------------
# Phase 2: freeze the skill bank, adapt routing/topology from support only
# ---------------------------------------------------------------------------

def task_forward(
    m: np.ndarray,
    routing_logits: np.ndarray,
    beta_logits: np.ndarray | None,
    a: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    oracle_family: int | None = None,
) -> dict:
    routing = softmax(routing_logits, axis=1)
    effective = effective_tables_task(m, routing)
    t1, t2 = effective[0], effective[1]
    batch = a.shape[0]
    t1_b = np.broadcast_to(t1, (batch,) + t1.shape)
    t2_b = np.broadcast_to(t2, (batch,) + t2.shape)

    predictions = []
    caches = []
    for family in range(N_FAMILIES):
        pred, cache = forward_family(family, t1_b, t2_b, a, b, c)
        predictions.append(pred)
        caches.append(cache)
    preds = np.stack(predictions, axis=1)

    if oracle_family is not None:
        weights = np.zeros(N_FAMILIES, dtype=np.float64)
        weights[oracle_family] = 1.0
    else:
        if beta_logits is None:
            raise ValueError("beta_logits is required for the Joint model")
        weights = softmax(beta_logits, axis=0)

    pred_mix = np.einsum("f,bfm->bm", weights, preds, optimize=True)
    return {
        "m": m,
        "routing": routing,
        "t1": t1_b,
        "t2": t2_b,
        "preds": preds,
        "caches": caches,
        "weights": weights,
        "pred_mix": pred_mix,
        "a": a,
        "b": b,
        "c": c,
    }


def task_backward(
    out: dict,
    target: np.ndarray,
    normalizer: int,
    need_beta: bool,
) -> tuple[float, list[np.ndarray]]:
    loss_sum, grad = cross_entropy_grad(
        out["pred_mix"], target, normalizer=normalizer
    )
    g_t1 = np.zeros(out["t1"].shape, dtype=np.float64)
    g_t2 = np.zeros(out["t2"].shape, dtype=np.float64)

    for family in range(N_FAMILIES):
        family_grad = grad * out["weights"][family]
        if not np.any(family_grad):
            continue
        g1, g2 = backward_family(
            family,
            family_grad,
            out["caches"][family],
            out["t1"],
            out["t2"],
            out["a"],
            out["b"],
            out["c"],
        )
        g_t1 += g1
        g_t2 += g2

    g_t = np.stack([g_t1.sum(axis=0), g_t2.sum(axis=0)], axis=0)
    g_routing = np.einsum("sijm,kijm->sk", g_t, out["m"], optimize=True)
    g_routing_logits = out["routing"] * (
        g_routing
        - np.sum(g_routing * out["routing"], axis=1, keepdims=True)
    )

    if not need_beta:
        return loss_sum, [g_routing_logits]

    term_family = np.einsum("bm,bfm->bf", grad, out["preds"], optimize=True)
    term_mix = np.einsum("bm,bm->b", grad, out["pred_mix"], optimize=True)
    # grad is already normalized by normalizer (support size), so summing over the
    # batch matches the normalization of g_routing_logits (which sums g_t1 and g_t2).
    g_beta = np.sum(
        out["weights"][None, :] * (term_family - term_mix[:, None]), axis=0
    )
    return loss_sum, [g_routing_logits, g_beta]


def _mean_accuracy(pred: np.ndarray, target: np.ndarray) -> float:
    return float(np.mean(np.argmax(pred, axis=1) == target))


def adapt_task(m: np.ndarray, task: Phase2Task, oracle_dag: bool) -> dict:
    routing_logits = np.zeros((2, K), dtype=np.float64)
    beta_logits = None if oracle_dag else np.zeros(N_FAMILIES, dtype=np.float64)
    params = [routing_logits] if oracle_dag else [routing_logits, beta_logits]
    optimizer = Adam(params, lr=LEARNING_RATE)
    oracle_family = task.family if oracle_dag else None
    start = time.perf_counter()

    for _ in range(PHASE2_STEPS_PER_TASK):
        out = task_forward(
            m,
            routing_logits,
            beta_logits,
            task.support_a,
            task.support_b,
            task.support_c,
            oracle_family=oracle_family,
        )
        _, grads = task_backward(
            out,
            task.support_y,
            normalizer=task.support_size,
            need_beta=not oracle_dag,
        )
        optimizer.step(clip_global_norm(grads, GRAD_CLIP_NORM))

    elapsed = time.perf_counter() - start
    support_out = task_forward(
        m,
        routing_logits,
        beta_logits,
        task.support_a,
        task.support_b,
        task.support_c,
        oracle_family=oracle_family,
    )
    query_out = task_forward(
        m,
        routing_logits,
        beta_logits,
        task.query_a,
        task.query_b,
        task.query_c,
        oracle_family=oracle_family,
    )

    support_p = np.clip(
        support_out["pred_mix"][np.arange(task.support_size), task.support_y],
        1e-12,
        None,
    )
    query_p = np.clip(
        query_out["pred_mix"][np.arange(task.query_size), task.query_y],
        1e-12,
        None,
    )
    return {
        "support_accuracy": _mean_accuracy(support_out["pred_mix"], task.support_y),
        "query_accuracy": _mean_accuracy(query_out["pred_mix"], task.query_y),
        "support_loss_final": float(-np.log(support_p).mean()),
        "query_loss_final": float(-np.log(query_p).mean()),
        "optimizer_steps": optimizer.t,
        "wall_clock_seconds_descriptive_only": elapsed,
    }


def run_phase2_for_model(
    model_key: str, m: np.ndarray, tasks: list[Phase2Task], oracle_dag: bool
) -> dict:
    per_task: list[dict] = []
    per_family = {name: [] for name in FAMILY_NAMES}
    start = time.perf_counter()

    for task in tasks:
        result = adapt_task(m, task, oracle_dag=oracle_dag)
        per_family[FAMILY_NAMES[task.family]].append(result["query_accuracy"])
        per_task.append(
            {
                "heldout_index": task.heldout_index,
                "pair": list(task.pair),
                "family": FAMILY_NAMES[task.family],
                "support_accuracy": result["support_accuracy"],
                "query_accuracy": result["query_accuracy"],
                "support_loss_final": result["support_loss_final"],
                "query_loss_final": result["query_loss_final"],
                "optimizer_steps": result["optimizer_steps"],
            }
        )

    elapsed = time.perf_counter() - start
    return {
        "model": model_key,
        "tasks": len(tasks),
        "optimizer_steps_per_task": PHASE2_STEPS_PER_TASK,
        "total_optimizer_steps": sum(t["optimizer_steps"] for t in per_task),
        "support_accuracy_mean": float(
            np.mean([t["support_accuracy"] for t in per_task])
        ),
        "query_accuracy_mean": float(
            np.mean([t["query_accuracy"] for t in per_task])
        ),
        "query_accuracy_per_family": {
            name: float(np.mean(values)) for name, values in per_family.items()
        },
        "per_task": per_task,
        "wall_clock_seconds_descriptive_only": elapsed,
    }


def exact_symbolic_oracle(tasks: list[Phase2Task]) -> dict:
    """Non-learned reference: enumerate 4 graphs x 36 operator pairs."""
    candidates = [
        (family, p1, p2)
        for family in range(N_FAMILIES)
        for p1 in range(K)
        for p2 in range(K)
    ]
    per_task: list[dict] = []
    per_family = {name: [] for name in FAMILY_NAMES}

    for task in tasks:
        best_support = -1.0
        best_candidate = candidates[0]
        for candidate in candidates:
            family, p1, p2 = candidate
            predictions = [
                apply_family(
                    family, p1, p2, int(task.support_a[i]),
                    int(task.support_b[i]), int(task.support_c[i])
                )
                for i in range(task.support_size)
            ]
            accuracy = float(np.mean(np.asarray(predictions) == task.support_y))
            if accuracy > best_support:
                best_support = accuracy
                best_candidate = candidate

        family, p1, p2 = best_candidate
        query_predictions = [
            apply_family(
                family, p1, p2, int(task.query_a[i]),
                int(task.query_b[i]), int(task.query_c[i])
            )
            for i in range(task.query_size)
        ]
        query_accuracy = float(
            np.mean(np.asarray(query_predictions) == task.query_y)
        )
        per_family[FAMILY_NAMES[task.family]].append(query_accuracy)
        per_task.append(
            {
                "heldout_index": task.heldout_index,
                "pair": list(task.pair),
                "family": FAMILY_NAMES[task.family],
                "selected_graph": FAMILY_NAMES[family],
                "selected_p1": PRIMITIVE_NAMES[p1],
                "selected_p2": PRIMITIVE_NAMES[p2],
                "support_accuracy": best_support,
                "query_accuracy": query_accuracy,
                "optimizer_steps": 0,
            }
        )

    return {
        "model": "Exact_Symbolic_Oracle",
        "tasks": len(tasks),
        "optimizer_steps_per_task": 0,
        "total_optimizer_steps": 0,
        "support_accuracy_mean": float(
            np.mean([t["support_accuracy"] for t in per_task])
        ),
        "query_accuracy_mean": float(
            np.mean([t["query_accuracy"] for t in per_task])
        ),
        "query_accuracy_per_family": {
            name: float(np.mean(values)) for name, values in per_family.items()
        },
        "per_task": per_task,
    }


def primitive_recovery(m: np.ndarray) -> dict:
    """One-to-one exact-table assignment over the six learned skills."""
    learned = np.argmax(m, axis=3)
    best_score = (-1, -1)
    best_permutation: tuple[int, ...] | None = None
    for permutation in itertools.permutations(range(K)):
        matched = 0
        entries = 0
        for skill, primitive in enumerate(permutation):
            equal = learned[skill] == PRIMITIVES[primitive]
            matched += int(bool(np.all(equal)))
            entries += int(np.sum(equal))
        score = (matched, entries)
        if score > best_score:
            best_score = score
            best_permutation = permutation

    matched, entries = best_score
    if best_permutation is None:
        raise RuntimeError("primitive assignment failed")
    return {
        "assignment": [PRIMITIVE_NAMES[p] for p in best_permutation],
        "matched": matched,
        "fraction": matched / float(K),
        "entry_accuracy": entries / float(K * V * V),
    }


# ---------------------------------------------------------------------------
# Experiment orchestration
# ---------------------------------------------------------------------------

def _phase1_summary(result: dict, n_examples: int) -> dict:
    return {
        "optimizer_steps": result["optimizer_steps"],
        "batch_size": PHASE1_BATCH_SIZE,
        "examples": n_examples,
        "final_train_loss": result["loss_trace"][-1]["train_loss"],
        "loss_trace": result["loss_trace"],
        "wall_clock_seconds_descriptive_only": result[
            "wall_clock_seconds_descriptive_only"
        ],
    }


def run_seed(seed: int, holdout_f4: bool = False) -> dict:
    data = build_phase1_dataset(seed, holdout_f4=holdout_f4)
    batches = make_batch_plan(
        len(data), PHASE1_BATCH_SIZE, PHASE1_STEPS, seed
    )
    tasks = build_phase2_tasks(seed)

    bsrn = train_bsrn_phase1(data, batches, seed)
    amsr = train_amsr_phase1(data, batches, seed)

    models = {
        "BSRN_Joint": {
            "primitive_recovery": primitive_recovery(bsrn["m"]),
            "phase2": run_phase2_for_model(
                "BSRN_Joint", bsrn["m"], tasks, oracle_dag=False
            ),
        },
        "AMSR_Joint": {
            "primitive_recovery": primitive_recovery(amsr["m"]),
            "phase2": run_phase2_for_model(
                "AMSR_Joint", amsr["m"], tasks, oracle_dag=False
            ),
        },
        "BSRN_Oracle_DAG": {
            "primitive_recovery": None,
            "skill_bank": "BSRN_Joint",
            "phase2": run_phase2_for_model(
                "BSRN_Oracle_DAG", bsrn["m"], tasks, oracle_dag=True
            ),
        },
        "Exact_Symbolic_Oracle": {
            "primitive_recovery": None,
            "phase2": exact_symbolic_oracle(tasks),
        },
    }

    return {
        "seed": seed,
        "phase1": {
            "BSRN_Joint": _phase1_summary(bsrn, len(data)),
            "AMSR_Joint": _phase1_summary(amsr, len(data)),
        },
        "models": models,
        "data": {
            "phase1_examples": len(data),
            "phase2_tasks": len(tasks),
            "support_size_per_task": PHASE2_SUPPORT_SIZE,
            "query_size_per_task": PHASE2_QUERY_SIZE,
            "holdout_f4": holdout_f4,
            "phase1_active_families": [
                FAMILY_NAMES[f] for f in active_families(holdout_f4)
            ],
        },
    }


def aggregate_seed_results(seed_results: list[dict]) -> dict:
    aggregate = {}
    for model_key in ALL_MODEL_KEYS:
        phase2 = [s["models"][model_key]["phase2"] for s in seed_results]
        query_scores = [entry["query_accuracy_mean"] for entry in phase2]
        support_scores = [entry["support_accuracy_mean"] for entry in phase2]
        per_family = {
            family: [
                entry["query_accuracy_per_family"][family] for entry in phase2
            ]
            for family in FAMILY_NAMES
        }
        summary = {
            "query_accuracy_mean_across_seeds": float(np.mean(query_scores)),
            "query_accuracy_min_seed": float(np.min(query_scores)),
            "query_accuracy_max_seed": float(np.max(query_scores)),
            "support_accuracy_mean_across_seeds": float(np.mean(support_scores)),
            "query_accuracy_per_family_mean": {
                family: float(np.mean(values))
                for family, values in per_family.items()
            },
            "query_accuracy_per_family_min_seed": {
                family: float(np.min(values))
                for family, values in per_family.items()
            },
        }
        if model_key in ("BSRN_Joint", "AMSR_Joint"):
            recoveries = [
                s["models"][model_key]["primitive_recovery"]
                for s in seed_results
            ]
            summary["primitive_recovery"] = {
                "fraction_mean": float(
                    np.mean([r["fraction"] for r in recoveries])
                ),
                "fraction_min_seed": float(
                    np.min([r["fraction"] for r in recoveries])
                ),
                "entry_accuracy_mean": float(
                    np.mean([r["entry_accuracy"] for r in recoveries])
                ),
                "matched_mean": float(
                    np.mean([r["matched"] for r in recoveries])
                ),
            }
        aggregate[model_key] = summary
    return aggregate


def build_config(seeds: list[int], holdout_f4: bool = False) -> dict:
    phase1_families = [FAMILY_NAMES[f] for f in active_families(holdout_f4)]
    return {
        "protocol_version": SCHEMA_VERSION,
        "engine": "minimal synthetic BSRN vs AMSR screen",
        "vocabulary_size": V,
        "skill_count": K,
        "temperature": TAU,
        "seeds": list(seeds),
        "protocol_seeds_complete": tuple(seeds) == PROTOCOL_SEEDS,
        "graph_families": list(FAMILY_NAMES),
        "pair_split": {
            "train": [list(pair) for pair in TRAIN_PAIRS],
            "heldout": [list(pair) for pair in HELDOUT_PAIRS],
        },
        "data": {
            "phase1_examples_per_pair_family": PHASE1_EXAMPLES_PER_PAIR_FAMILY,
            "phase1_examples_total_per_seed": (
                len(TRAIN_PAIRS)
                * len(phase1_families)
                * PHASE1_EXAMPLES_PER_PAIR_FAMILY
            ),
            "phase2_support_per_task": PHASE2_SUPPORT_SIZE,
            "phase2_query_per_task": PHASE2_QUERY_SIZE,
            "phase2_tasks_per_seed": len(HELDOUT_PAIRS) * N_FAMILIES,
            "phase2_support_query_disjoint": True,
        },
        "phase1": {
            "optimizer_steps": PHASE1_STEPS,
            "batch_size": PHASE1_BATCH_SIZE,
            "updates_skill_bank": True,
            "updates_pair_routing": True,
            "holdout_f4": holdout_f4,
            "active_families": phase1_families,
            "families_supplied_to_model": list(phase1_families),
            "intermediate_states_observed": False,
            "loss": "mean cross-entropy on final output; intermediates marginalized",
        },
        "phase2": {
            "optimizer_steps_per_task": PHASE2_STEPS_PER_TASK,
            "skill_bank_frozen": True,
            "routing_adapted": True,
            "topology_adapted": True,
            "adaptation_labels": "support only",
            "query_labels_used_for_adaptation_or_selection": False,
            "families_evaluated": list(FAMILY_NAMES),
        },
        "optimizer": {
            "name": "Adam",
            "learning_rate": LEARNING_RATE,
            "beta1": ADAM_BETA1,
            "beta2": ADAM_BETA2,
            "epsilon": ADAM_EPS,
            "global_norm_clip": GRAD_CLIP_NORM,
        },
        "initialization": {
            "bsrn_skill_logits": "N(0, 0.1)",
            "amsr_additive_factor_logits": "N(0, 0.1/sqrt(2)) each factor",
            "phase1_routing_logits": "N(0, 0.01), identical draw for both models",
            "phase2_routing_and_topology_logits": "zeros",
            "pretrained_weights": False,
        },
        "parameter_counts": {
            "BSRN_phase1": K * V * V * V + len(TRAIN_PAIRS) * 2 * K,
            "AMSR_phase1": 2 * K * V * V + len(TRAIN_PAIRS) * 2 * K,
            "phase2_per_task_joint": 2 * K + N_FAMILIES,
            "phase2_per_task_oracle_dag": 2 * K,
        },
        "models": list(ALL_MODEL_KEYS),
        "removed_models": {
            "MT_MLP": "removed: was an untrained one-hot linear readout",
            "MT_Transformer": "removed: same readout as MT_MLP, not a Transformer",
        },
        "claim_scope": (
            "matched-schedule comparison on a finite synthetic task; no "
            "compute-to-capability, novelty, language, or assistant-superiority claim"
        ),
    }


def run_experiment(seeds: list[int], holdout_f4: bool = False) -> dict:
    seed_results = [run_seed(seed, holdout_f4=holdout_f4) for seed in seeds]
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "executed_by_invoker_not_independently_reviewed",
        "runtime_monitoring": "not_monitored_at_runtime",
        "verdict": "PENDING_EVALUATION",
        "declared_constraints": {
            "synthetic_data_only": True,
            "pretrained_weights_loaded": False,
            "network_calls_made": False,
            "external_model_calls": False,
            "paid_compute_used": False,
            "note": "Declared by implementation; not runtime-monitored.",
        },
        "thresholds": dict(THRESHOLDS),
        "config": build_config(seeds, holdout_f4=holdout_f4),
        "seeds": seed_results,
        "aggregate": aggregate_seed_results(seed_results),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the minimal synthetic BSRN-vs-AMSR screen."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write JSON here. Refuses to overwrite unless --overwrite is set.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacing an existing output file.",
    )
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=list(PROTOCOL_SEEDS),
        help="Seed list. The protocol requires 101 102 103.",
    )
    parser.add_argument(
        "--allow-partial-seeds",
        action="store_true",
        help="Allow a non-protocol seed list for development only.",
    )
    parser.add_argument(
        "--holdout-f4",
        action="store_true",
        help="Hold F4 out of Phase 1; F4 remains in the known Phase 2 menu.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if tuple(args.seeds) != PROTOCOL_SEEDS and not args.allow_partial_seeds:
        raise SystemExit(
            "refusing non-protocol seeds; pass --allow-partial-seeds for "
            "development runs"
        )
    if args.output is not None and args.output.exists() and not args.overwrite:
        raise SystemExit(
            f"refusing to overwrite existing file: {args.output}; "
            "pass --overwrite to replace it"
        )

    results = run_experiment(args.seeds, holdout_f4=args.holdout_f4)
    text = json.dumps(results, indent=2)
    if args.output is None:
        print(text)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(text + "\n", encoding="utf-8")
        temporary.replace(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
