"""Headroom check for a held-out evaluation set.

A transfer/ablation evaluation is only informative if the unsolved tasks are
solvable in principle (otherwise every condition scores the same for reasons
that have nothing to do with the feature under test).  This script checks that
for a given family/depth grid:

1. solve every evaluation task with the *evaluation* settings used by the
   experiment (max_cost=7, 1.2 s, 250k candidates);
2. for every task the baseline fails, retry with a much larger budget
   (max_cost=10, 10 s, 2M candidates) and report whether it becomes solvable.

If the retried tasks stay unsolved, the evaluation set is saturated: its null
results are uninformative about the feature being studied.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.check_transfer_headroom
  python -m experiments.check_transfer_headroom --families str slist \
      --depths 1 2 3 4 --n 2 --json
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from praxis import tasks as tasklib
from praxis.search import SearchStats, synthesize

EVAL_SEED_BASE = 900_000_000


def _solve(task, *, max_cost: int, budget: float, candidates: int):
    stats = SearchStats()
    started = time.perf_counter()
    result = synthesize(task.problem(), max_cost=max_cost, time_budget=budget,
                        max_candidates=candidates, stats=stats,
                        verify_holdout=True)
    return result, stats, time.perf_counter() - started


def check(families, depths, n_per_bucket: int, *, base_cost: int = 7,
          base_budget: float = 1.2, base_candidates: int = 250_000,
          retry_cost: int = 10, retry_budget: float = 10.0,
          retry_candidates: int = 2_000_000):
    rows = []
    for family in families:
        for depth in depths:
            for index in range(n_per_bucket):
                seed = EVAL_SEED_BASE + 1000 * index + depth
                task = tasklib.make_task(family, depth, seed)
                if task is None:
                    continue
                result, stats, elapsed = _solve(
                    task, max_cost=base_cost, budget=base_budget,
                    candidates=base_candidates)
                row = {
                    "family": family, "depth": depth, "index": index,
                    "seed": seed,
                    "baseline_solved": result is not None,
                    "baseline_candidates": stats.candidates,
                    "baseline_elapsed": round(elapsed, 3),
                    "headroom_solved": None,
                    "headroom_cost": None,
                    "headroom_elapsed": None,
                }
                if result is None:
                    retry, retry_stats, retry_elapsed = _solve(
                        task, max_cost=retry_cost, budget=retry_budget,
                        candidates=retry_candidates)
                    row["headroom_solved"] = retry is not None
                    row["headroom_cost"] = getattr(retry, "cost", None)
                    row["headroom_elapsed"] = round(retry_elapsed, 3)
                rows.append(row)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+",
                    default=["str", "slist"])
    ap.add_argument("--depths", nargs="+", type=int, default=[1, 2, 3, 4])
    ap.add_argument("--n", type=int, default=2,
                    help="tasks per family/depth bucket (eval_n)")
    ap.add_argument("--base-cost", type=int, default=7)
    ap.add_argument("--base-budget", type=float, default=1.2)
    ap.add_argument("--base-candidates", type=int, default=250_000)
    ap.add_argument("--retry-cost", type=int, default=10)
    ap.add_argument("--retry-budget", type=float, default=10.0)
    ap.add_argument("--retry-candidates", type=int, default=2_000_000)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    rows = check(
        args.families, args.depths, args.n,
        base_cost=args.base_cost, base_budget=args.base_budget,
        base_candidates=args.base_candidates,
        retry_cost=args.retry_cost, retry_budget=args.retry_budget,
        retry_candidates=args.retry_candidates)

    total = len(rows)
    solved = sum(1 for r in rows if r["baseline_solved"])
    failed = [r for r in rows if not r["baseline_solved"]]
    headroom = [r for r in failed if r["headroom_solved"]]
    saturated = [r for r in failed if not r["headroom_solved"]]

    if args.json:
        print(json.dumps({
            "families": args.families, "depths": args.depths, "n": args.n,
            "tasks": total, "baseline_solved": solved,
            "baseline_rate": solved / total if total else 0.0,
            "failed": len(failed),
            "headroom_tasks": len(headroom),
            "saturated_tasks": len(saturated),
            "rows": rows,
        }, indent=1))
        return 0

    print(f"{'family':8s} {'depth':5s} {'idx':3s} {'base':5s} {'headroom':8s} "
          f"{'cost':4s} {'elapsed':7s}")
    for row in rows:
        base = "ok" if row["baseline_solved"] else "FAIL"
        if row["headroom_solved"] is None:
            head = "-"
        else:
            head = "ok" if row["headroom_solved"] else "FAIL"
        print(f"{row['family']:8s} {row['depth']:<5d} {row['index']:<3d} "
              f"{base:5s} {head:8s} {str(row['headroom_cost']):4s} "
              f"{str(row['headroom_elapsed']):7s}")
    print()
    print(f"baseline: {solved}/{total} solved ({solved/total:.3f})")
    print(f"failed at eval settings: {len(failed)}")
    print(f"  with headroom (solvable at larger budget): {len(headroom)}")
    print(f"  saturated (unsolvable at larger budget):   {len(saturated)}")
    if failed and not headroom:
        print("\nVERDICT: the evaluation set is SATURATED — its unsolved tasks "
              "are outside the solver's reach even with a much larger budget, "
              "so null results on this set are uninformative about the feature "
              "under test.")
    elif headroom:
        print("\nVERDICT: the evaluation set has headroom on "
              f"{len(headroom)}/{len(failed)} unsolved tasks; learning effects "
              "can in principle be measured there.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
