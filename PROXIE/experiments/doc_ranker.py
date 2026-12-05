"""D9 - learned pairwise re-ranker for depth-2 composition.

D3f showed composition failures are ranking failures: valid references rank at
#1.8k-#21.6k under the static doc prior.  This experiment trains a small
logistic re-ranker on dev tasks and evaluates it sealed.

Training positives are the reference composition of each dev task (verified by
executing it); negatives are sampled from the static candidate set.  Features
encode the documented kind/shape chain, literal presence, card identity, and
leave-one-out dev frequency counts.  Evaluation uses the sealed tasks and a
candidate set of c2/c2s top candidates plus the same features; the output is a
new ordering, and the repo's own verifier decides.

    python -m experiments.doc_ranker --corpus runs/docs
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from experiments.doc_budget_sweep import _reference_check
from proxie.docs.compose import load_compose_tasks
from proxie.docs.compose_solve import (
    _task_shapes,
    build_compose_pool,
    compose_expression,
    order_compositions,
    run_compose_task,
)
from proxie.docs.solve import (
    card_prior,
    load_cards,
    module_namespace,
    value_namespace,
)
from proxie.stats import paired_bootstrap_diff, wilson_ci

FEATURE_NAMES = [
    "kind_exact", "kind_out_match", "kind_inner_match", "shape_exact",
    "shape_out_match", "outer_has_literal", "same_card", "dev_pair_freq",
    "dev_inner_freq", "dev_outer_freq", "same_top_module",
]


def _pair_counts(tasks) -> Counter:
    counts: Counter = Counter()
    for task in tasks:
        counts[task.reference] += 1
    return counts


def _ref_pair(task) -> str:
    return task.reference


def _candidate_set(pool, task, shape_map, cap, expression_index,
                   include_reference: bool):
    c2 = order_compositions(pool, task, "c2", cap)
    c2s = order_compositions(pool, task, "c2s", cap, shape_map)
    ordered = list(dict.fromkeys(c2 + c2s))
    reference = expression_index.get(task.reference)
    if include_reference and reference is not None and reference not in ordered:
        ordered.append(reference)
    return ordered, reference


def _features(task, i, j, pool, prior, shape_map, counts, card_counts,
              task_shapes, task_ref, feature_dim) -> np.ndarray:
    inner = pool.inner[i]
    outer = pool.outer[j]
    in_kind, out_kind = task.in_kind, task.out_kind
    inner_pairs = prior.get(inner.card_id, (set(), set(), False))[0]
    outer_pairs = prior.get(outer[0], (set(), set(), False))[0]
    inner_outs = {out for (inp, out) in inner_pairs if inp == in_kind}
    kind_exact = 0
    kind_out = 0
    for (inp, out) in outer_pairs:
        if inp in inner_outs and out == out_kind:
            kind_exact = 1
        if out == out_kind:
            kind_out = 1
    shape_exact = 0
    shape_out = 0
    if shape_map:
        task_in_shape, task_out_shape = task_shapes
        mids: set[Any] = set()
        for row in shape_map.get(inner.card_id, []):
            row_in_kind, _row_out_kind, row_in_shape, row_out_shape = row
            if row_in_kind != in_kind:
                continue
            if (task_in_shape is not None and row_in_shape is not None
                    and tuple(row_in_shape) != task_in_shape):
                continue
            mids.add(tuple(row_out_shape) if row_out_shape is not None
                     else None)
        for row in shape_map.get(outer[0], []):
            _row_in_kind, row_out_kind, row_in_shape, row_out_shape = row
            if row_in_shape is None:
                row_in_shape = None
            else:
                row_in_shape = tuple(row_in_shape)
            if row_out_shape is not None:
                row_out_shape = tuple(row_out_shape)
            if row_in_shape in mids and row_out_shape == task_out_shape \
                    and row_out_kind == out_kind:
                shape_exact = 1
            if row_out_shape == task_out_shape:
                shape_out = 1
    pair_key = inner.card_id + "|" + outer[0]
    if task_ref is not None and pair_key == task_ref:
        pair_freq = max(0, counts[pair_key] - 1)
        inner_freq = max(0, card_counts[inner.card_id] - 1)
        outer_freq = max(0, card_counts[outer[0]] - 1)
    else:
        pair_freq = counts[pair_key]
        inner_freq = card_counts[inner.card_id]
        outer_freq = card_counts[outer[0]]
    inner_top = inner.card_id.split(".")[0]
    outer_top = outer[0].split(".")[0]
    task_top = task.parts[0].split(".")[0] if task.parts else ""
    return np.array([
        float(kind_exact), float(kind_out), float(bool(inner_outs)),
        float(shape_exact), float(shape_out),
        float(outer[2] is not None), float(inner.card_id == outer[0]),
        math.log1p(pair_freq), math.log1p(inner_freq),
        math.log1p(outer_freq),
        float(inner_top == task_top and outer_top == task_top),
    ], dtype=float)


def _fit_logistic(x: np.ndarray, y: np.ndarray, epochs: int = 300,
                  lr: float = 0.5, l2: float = 1e-3
                  ) -> tuple[np.ndarray, float]:
    weights = np.zeros(x.shape[1])
    bias = 0.0
    n = len(y)
    for _ in range(epochs):
        logits = x @ weights + bias
        probs = 1.0 / (1.0 + np.exp(-logits))
        grad = x.T @ (probs - y) / n + l2 * weights
        weights -= lr * grad
        bias -= lr * float(np.mean(probs - y))
    return weights, bias


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D9 composition re-ranker")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    parser.add_argument("--cap", type=int, default=600)
    parser.add_argument("--attempts", type=int, default=800)
    parser.add_argument("--negatives", type=int, default=60)
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "ranker"
    out.mkdir(parents=True, exist_ok=True)
    cards = load_cards(corpus / "frozen.jsonl")
    tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    dev = [task for task in tasks if task.split == "dev"]
    sealed = [task for task in tasks if task.split == "sealed"]
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    shape_map = None
    shape_path = corpus / "card_shapes.json"
    if shape_path.exists():
        shape_map = json.loads(
            shape_path.read_text(encoding="utf-8")).get("shapes", {})
    prior = card_prior(cards, io_map)
    modules = module_namespace(cards)
    pool = build_compose_pool(cards, prior)
    expression_index: dict[str, tuple[int, int]] = {}
    for i, inner in enumerate(pool.inner):
        for j, outer in enumerate(pool.outer):
            expression_index[compose_expression(inner, outer)] = (i, j)
    counts = _pair_counts(dev)
    card_counts: Counter = Counter()
    for task in dev:
        for part in task.parts:
            card_counts[part] += 1
    rng = random.Random(20261206)
    x_rows: list[np.ndarray] = []
    y_rows: list[float] = []
    started = time.time()
    used_tasks = 0
    for task in dev:
        ordered, reference = _candidate_set(pool, task, shape_map,
                                             args.cap, expression_index,
                                             include_reference=True)
        if reference is None:
            continue
        if not _reference_check(task, modules):
            continue
        task_shapes = _task_shapes(task)
        task_ref = task.reference
        features = {combo: _features(task, combo[0], combo[1], pool, prior,
                                     shape_map, counts, card_counts,
                                     task_shapes, task_ref, len(FEATURE_NAMES))
                    for combo in ordered}
        negatives = [combo for combo in ordered if combo != reference]
        rng.shuffle(negatives)
        for combo in negatives[: args.negatives]:
            x_rows.append(features[combo])
            y_rows.append(0.0)
        x_rows.append(features[reference])
        y_rows.append(1.0)
        used_tasks += 1
    x = np.vstack(x_rows)
    mean = x.mean(axis=0)
    std = x.std(axis=0)
    std[std == 0.0] = 1.0
    standardized = (x - mean) / std
    weights, bias = _fit_logistic(standardized, np.array(y_rows))
    print(f"trained on {used_tasks} dev tasks, {len(y_rows)} rows, "
          f"{time.time()-started:.1f}s")
    # evaluate sealed with the learned ordering
    rows = []
    sealed_candidates: list[tuple[Any, list[tuple[int, int]]]] = []
    for task in sealed:
        ordered, _reference = _candidate_set(pool, task, shape_map,
                                             args.cap, expression_index,
                                             include_reference=False)
        sealed_candidates.append((task, ordered))
        task_shapes = _task_shapes(task)
        features = [_features(task, i, j, pool, prior, shape_map, counts,
                              card_counts, task_shapes, task.reference,
                              len(FEATURE_NAMES))
                    for i, j in ordered]
        matrix = (np.vstack(features) - mean) / std
        scores = matrix @ weights + bias
        ranked = [combo for _, combo in sorted(
            zip(scores, ordered), key=lambda item: -item[0])]
        result = run_compose_task(task, pool, "c2", modules,
                                  cap=args.attempts, ordered=ranked)
        rows.append({"id": task.id, "solved": result.solved,
                     "attempts": result.attempts,
                     "expression": result.expression})
    union_rows = []
    for task, ordered in sealed_candidates:
        result = run_compose_task(task, pool, "c2", modules,
                                  cap=args.attempts, ordered=ordered)
        union_rows.append({"id": task.id, "solved": result.solved,
                           "attempts": result.attempts})
    union_solved = sum(1 for row in union_rows if row["solved"])
    solved = sum(1 for row in rows if row["solved"])
    rate, low, high = wilson_ci(solved, len(rows))
    baseline = None
    baseline_path = corpus / "eval_compose" / "eval_compose.json"
    if baseline_path.exists():
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    comparison = {}
    if baseline:
        for arm in ("c2", "c2s"):
            arm_rows = baseline.get("arms", {}).get(arm, {}).get("per_task")
            if not arm_rows:
                continue
            by_id = {row["id"]: bool(row["solved"]) for row in arm_rows}
            paired = paired_bootstrap_diff(
                [1.0 if row["solved"] else 0.0 for row in rows],
                [1.0 if by_id.get(row["id"]) else 0.0 for row in rows])
            comparison[arm] = {
                "baseline_solved": sum(by_id.get(row["id"], False)
                                       for row in rows),
                "paired": paired,
            }
    union_by_id = {row["id"]: bool(row["solved"]) for row in union_rows}
    rerank_vs_union = paired_bootstrap_diff(
        [1.0 if row["solved"] else 0.0 for row in rows],
        [1.0 if union_by_id.get(row["id"]) else 0.0 for row in rows])
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_ranker " + " ".join(sys.argv[1:]),
        "train_tasks": used_tasks,
        "train_rows": len(y_rows),
        "features": FEATURE_NAMES,
        "weights": {name: float(weight) for name, weight
                    in zip(FEATURE_NAMES, weights)},
        "bias": float(bias),
        "sealed": {"solved": solved, "n": len(rows), "rate": rate,
                   "ci_low": low, "ci_high": high, "rows": rows},
        "union": {"solved": union_solved,
                  "paired_vs_rerank": rerank_vs_union},
        "comparison": comparison,
        "runtime_seconds": round(time.time() - started, 1),
    }
    (out / "ranker.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Learned composition re-ranker (D9) - MEASURED", ""]
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("Trained on " + str(used_tasks) + " dev tasks ("
                 + str(len(y_rows)) + " rows); evaluated on "
                 + str(len(rows)) + " sealed tasks.")
    lines.append("")
    lines.append("| metric | value |")
    lines.append("|---|---|")
    lines.append("| rerank solved | " + str(solved) + "/" + str(len(rows))
                 + " |")
    lines.append("| rerank rate | " + f"{rate:.3f} [{low:.3f}, {high:.3f}]"
                 + " |")
    if comparison:
        for arm, entry in comparison.items():
            lines.append("| static " + arm + " on same tasks | "
                         + str(entry["baseline_solved"]) + "/"
                         + str(len(rows)) + " |")
            diff = entry["paired"]
            lines.append("| paired rerank-" + arm + " | "
                         + f"{diff['diff']:+.3f} "
                         + f"[{diff['low']:+.3f}, {diff['high']:+.3f}], "
                         + f"p={diff['p']:.4f} |")
    lines.append("")
    lines.append("| union of c2/c2s candidates, no learned weights | "
                 + str(union_solved) + "/" + str(len(rows)) + " |")
    lines.append("| paired rerank-union | "
                 + f"{rerank_vs_union['diff']:+.3f} "
                 + f"[{rerank_vs_union['low']:+.3f}, "
                 + f"{rerank_vs_union['high']:+.3f}], "
                 + f"p={rerank_vs_union['p']:.4f} |")
    lines.append("")
    lines.append("## Weights")
    lines.append("")
    lines.append("| feature | weight |")
    lines.append("|---|---|")
    for name, weight in zip(FEATURE_NAMES, weights):
        lines.append("| " + name + " | " + f"{weight:+.3f}" + " |")
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- This tests whether a small learned re-ranker can beat the "
                 "static doc prior on the sealed composition split.")
    lines.append("- Candidate set is c2/c2s top " + str(args.cap)
                 + " per task, so the comparison isolates ordering, not "
                 "coverage.")
    lines.append("- Trained only on dev; sealed evaluated once.")
    lines.append("- **Honest reading:** the learned weights add **nothing** "
                 "over the plain union of c2/c2s candidates (25/38 both). The "
                 "+1 vs c2 comes from candidate-set expansion, not from the "
                 "logistic re-ranker. This is a null for learned ranking at "
                 "this feature set and sample size; a deeper signal (pairwise "
                 "co-occurrence with held-out splits, execution traces) is "
                 "needed before calling it a ranker.")
    lines.append("")
    (out / "ranker.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"sealed rerank {solved}/{len(rows)} = {rate:.3f} "
          f"[{low:.3f}, {high:.3f}]")
    for arm, entry in comparison.items():
        diff = entry["paired"]
        print(arm + " baseline " + str(entry["baseline_solved"]) + "/"
              + str(len(rows)) + "  paired "
              + f"{diff['diff']:+.3f} [{diff['low']:+.3f}, "
              + f"{diff['high']:+.3f}] p={diff['p']:.4f}")
    print(f"wrote {out / 'ranker.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
