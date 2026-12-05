"""D3d - practice: learn ordering priors from dev tasks, measure on sealed.

The static arms (b2/c2) read documentation only.  This experiment adds the
practice loop the project claims: solve the dev split, record which documented
calls actually solved which (input kind, output kind) tasks, and let that
frequency table reorder the sealed split.  Fitting sees dev only; sealed is
evaluated once.

    python -m experiments.doc_practice --corpus runs/docs
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from proxie.docs.compose import load_compose_tasks
from proxie.docs.compose_solve import (
    build_compose_pool,
    compose_expression,
    order_compositions,
    run_compose_task,
)
from proxie.docs.solve import (
    build_candidates,
    card_prior,
    load_cards,
    module_namespace,
    order_candidates,
    run_task,
)
from proxie.docs.tasks import load_tasks
from proxie.stats import paired_bootstrap_diff, wilson_ci


def _rate(solved: int, n: int) -> str:
    rate, low, high = wilson_ci(solved, n)
    return f"{rate:.3f} [{low:.3f}, {high:.3f}]"


def _train_depth1(tasks: list[Any], candidates: list[Any],
                  prior: dict[str, Any], modules: dict[str, Any],
                  cap: int = 120) -> dict[tuple[str, str], Counter[str]]:
    by_expression = {candidate.expression: candidate.card_id
                     for candidate in candidates}
    learned: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    solved = 0
    for task in tasks:
        result = run_task(task, candidates, "b2", prior, modules, cap=cap)
        if result.solved and result.expression in by_expression:
            key = (task.visible[0].inp_kind, task.visible[0].out_kind)
            learned[key][by_expression[result.expression]] += 1
            solved += 1
    print(f"  train depth1: {solved}/{len(tasks)} dev solved")
    return learned


def _train_compose(tasks: list[Any], pool: Any, modules: dict[str, Any],
                   expression_map: dict[str, tuple[int, int]],
                   cap: int = 1000) -> dict[tuple[str, str], Counter[tuple[str, str]]]:
    learned: dict[tuple[str, str], Counter[tuple[str, str]]] = defaultdict(Counter)
    solved = 0
    for task in tasks:
        result = run_compose_task(task, pool, "c2", modules, cap=cap,
                                  time_cap=25.0)
        if not result.solved or result.expression not in expression_map:
            continue
        i, j = expression_map[result.expression]
        key = (task.in_kind, task.out_kind)
        learned[key][(pool.inner[i].card_id, pool.outer[j][0])] += 1
        solved += 1
    print(f"  train compose: {solved}/{len(tasks)} dev solved")
    return learned


def _order_depth1_learned(task: Any, candidates: list[Any],
                          learned: dict[tuple[str, str], Counter[str]],
                          prior: dict[str, Any], cap: int
                          ) -> tuple[list[Any], int]:
    key = (task.visible[0].inp_kind, task.visible[0].out_kind)
    table = learned.get(key, Counter())
    base = order_candidates(candidates, "b2", task, prior)
    if not table:
        return base[:cap], 0
    cards = {card_id for card_id, _ in table.most_common()}
    picked = [candidate for candidate in base if candidate.card_id in cards]
    rest = [candidate for candidate in base if candidate.card_id not in cards]
    return (picked + rest)[:cap], len(picked)


def _order_compose_learned(task: Any, pool: Any,
                           learned: dict[tuple[str, str], Counter[tuple[str, str]]],
                           pair_index: dict[tuple[str, str], tuple[int, int]],
                           cap: int) -> tuple[list[tuple[int, int]], int]:
    key = (task.in_kind, task.out_kind)
    table = learned.get(key, Counter())
    base = order_compositions(pool, task, "c2", cap)
    if not table:
        return base, 0
    picked: list[tuple[int, int]] = []
    for pair, _ in table.most_common():
        combo = pair_index.get(pair)
        if combo is not None and combo not in picked:
            picked.append(combo)
    chosen = set(picked)
    rest = [combo for combo in base if combo not in chosen]
    return (picked + rest)[:cap], len(picked)


def _eval_depth1(tasks: list[Any], candidates: list[Any],
                 learned: dict[tuple[str, str], Counter[str]],
                 prior: dict[str, Any], modules: dict[str, Any],
                 cap: int = 120) -> dict[str, Any]:
    rows = []
    for task in tasks:
        ordered, learned_hits = _order_depth1_learned(
            task, candidates, learned, prior, cap)
        result = run_task(task, ordered, "b2", prior, modules, cap=cap,
                          ordered=ordered)
        rows.append({"solved": result.solved, "attempts": result.attempts,
                     "learned_hits": learned_hits})
    solved = sum(1 for row in rows if row["solved"])
    return {"solved": solved, "n": len(rows), "rate": _rate(solved, len(rows)),
            "mean_attempts": sum(r["attempts"] for r in rows) / max(1, len(rows)),
            "rows": rows}


def _eval_compose(tasks: list[Any], pool: Any,
                  learned: dict[tuple[str, str], Counter[tuple[str, str]]],
                  pair_index: dict[tuple[str, str], tuple[int, int]],
                  modules: dict[str, Any], cap: int = 1000) -> dict[str, Any]:
    rows = []
    for task in tasks:
        ordered, learned_hits = _order_compose_learned(
            task, pool, learned, pair_index, cap)
        result = run_compose_task(task, pool, "c2", modules, cap=cap,
                                  time_cap=25.0, ordered=ordered)
        rows.append({"solved": result.solved, "attempts": result.attempts,
                     "learned_hits": learned_hits})
    solved = sum(1 for row in rows if row["solved"])
    return {"solved": solved, "n": len(rows), "rate": _rate(solved, len(rows)),
            "mean_attempts": sum(r["attempts"] for r in rows) / max(1, len(rows)),
            "rows": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="practice prior experiment")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "practice"
    out.mkdir(parents=True, exist_ok=True)
    cards = load_cards(corpus / "frozen.jsonl")
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)
    modules = module_namespace(cards)
    depth1_candidates = build_candidates(cards)

    depth1 = load_tasks(corpus / "tasks.jsonl")
    dev1 = [task for task in depth1 if task.split == "dev"]
    sealed1 = [task for task in depth1 if task.split == "sealed"]
    compose_tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    devc = [task for task in compose_tasks if task.split == "dev"]
    sealedc = [task for task in compose_tasks if task.split == "sealed"]

    print("building composition indices")
    pool = build_compose_pool(cards, prior)
    started = time.time()
    expression_map: dict[str, tuple[int, int]] = {}
    pair_index: dict[tuple[str, str], tuple[int, int]] = {}
    for i, inner in enumerate(pool.inner):
        for j, outer in enumerate(pool.outer):
            expression_map[compose_expression(inner, outer)] = (i, j)
            pair_index.setdefault((inner.card_id, outer[0]), (i, j))
    print(f"  {len(expression_map)} compositions indexed "
          f"({time.time()-started:.1f}s)")

    print("training on dev only")
    learned1 = _train_depth1(dev1, depth1_candidates, prior, modules)
    learnedc = _train_compose(devc, pool, modules, expression_map)

    print("evaluating sealed")
    b2 = _eval_depth1(sealed1, depth1_candidates, {}, prior, modules)
    b3 = _eval_depth1(sealed1, depth1_candidates, learned1, prior, modules)
    c2 = _eval_compose(sealedc, pool, {}, pair_index, modules)
    c3 = _eval_compose(sealedc, pool, learnedc, pair_index, modules)

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_practice " + " ".join(sys.argv[1:]),
        "train": {"depth1_dev": len(dev1), "compose_dev": len(devc)},
        "sealed": {"depth1": len(sealed1), "compose": len(sealedc)},
        "learned_depth1": {str(key): count.most_common(10)
                           for key, count in learned1.items()},
        "learned_compose": {str(key): count.most_common(10)
                            for key, count in learnedc.items()},
        "arms": {"b2": b2, "b3": b3, "c2": c2, "c3": c3},
        "paired": {
            "b3-b2": paired_bootstrap_diff(
                [1.0 if r["solved"] else 0.0 for r in b3["rows"]],
                [1.0 if r["solved"] else 0.0 for r in b2["rows"]]),
            "c3-c2": paired_bootstrap_diff(
                [1.0 if r["solved"] else 0.0 for r in c3["rows"]],
                [1.0 if r["solved"] else 0.0 for r in c2["rows"]]),
        },
    }
    (out / "practice.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines = ["# Practice prior experiment (D3d) - MEASURED", ""]
    lines.append("Trained on dev only (" + str(len(dev1)) + " depth-1 tasks, "
                 + str(len(devc)) + " composition tasks); sealed evaluated once.")
    lines.append("")
    lines.append("## Sealed depth-1 (one documented call)")
    lines.append("")
    lines.append("| arm | solved | rate | mean attempts |")
    lines.append("|---|---|---|---|")
    for name in ("b2", "b3"):
        row = payload["arms"][name]
        lines.append("| " + name + " | " + str(row["solved"]) + "/"
                     + str(row["n"]) + " | " + row["rate"] + " | "
                     + f"{row['mean_attempts']:.1f} |")
    lines.append("")
    lines.append("## Sealed composition")
    lines.append("")
    lines.append("| arm | solved | rate | mean attempts |")
    lines.append("|---|---|---|---|")
    for name in ("c2", "c3"):
        row = payload["arms"][name]
        lines.append("| " + name + " | " + str(row["solved"]) + "/"
                     + str(row["n"]) + " | " + row["rate"] + " | "
                     + f"{row['mean_attempts']:.1f} |")
    lines.append("")
    lines.append("## Paired (same sealed tasks)")
    lines.append("")
    for name, diff in payload["paired"].items():
        lines.append("- " + name + f": {diff['diff']:+.3f} ["
                     f"{diff['low']:+.3f}, {diff['high']:+.3f}], p={diff['p']:.4f}")
    lines.append("")
    lines.append("## Caveat")
    lines.append("")
    lines.append("Dev and sealed are disjoint tasks but mined from the same "
                 "corpus, so this measures whether practice transfers across "
                 "tasks, not whether it transfers to new code.")
    lines.append("")
    (out / "practice.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print()
    for name, row in (("b2", b2), ("b3", b3), ("c2", c2), ("c3", c3)):
        print(f"{name} {row['solved']}/{row['n']} {row['rate']}  "
              f"attempts {row['mean_attempts']:.1f}")
    for name, diff in payload["paired"].items():
        print(f"{name}: {diff['diff']:+.3f} [{diff['low']:+.3f}, "
              f"{diff['high']:+.3f}] p={diff['p']:.4f}")
    print(f"wrote {out / 'practice.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
