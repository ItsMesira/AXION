"""Calibrate a held-out transfer pool with verified headroom.

A transfer/ablation evaluation can only measure a learning effect on tasks the
learning-free baseline FAILS but that are solvable in principle.  This script
builds such a pool from generated tasks:

1. rebuild the task's reference program from its chain and compute its cost
   (praxis.reference) -- cheap, deterministic, no search;
2. drop identity-degenerate tasks (all sampled pairs equal);
3. solve with the *evaluation* settings (cost 7, 1.2 s, 250k candidates) and
   keep the failures;
4. keep failures whose reference cost is within a measurable band
   (<= --max-ref-cost), and label them:
      "search"  -- reference cost <= 7: the program exists within the cost
                   limit, so better search guidance can solve it;
      "cost"    -- reference cost > 7: the program is out of reach at the
                   evaluation cost limit unless a learned macro compresses it.

The JSON pool can be injected into a study via LoopConfig.eval_pool.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.calibrate_transfer \
      --out runs/transfer_pool.json --families str slist iint \
      --depths 1 2 3 4 5 6 --n 6
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from praxis import tasks as tasklib
from praxis.reference import reference_cost
from praxis.search import SearchStats, synthesize

POOL_SEED_BASE = 950_000_000


def _solve(task, *, max_cost, budget, candidates):
    stats = SearchStats()
    started = time.perf_counter()
    result = synthesize(task.problem(), max_cost=max_cost,
                        time_budget=budget, max_candidates=candidates,
                        stats=stats, verify_holdout=True)
    return result, stats, time.perf_counter() - started


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/transfer_pool.json")
    ap.add_argument("--families", nargs="+", default=["str", "slist", "iint"])
    ap.add_argument("--depths", nargs="+", type=int, default=[1, 2, 3, 4, 5, 6])
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--seed-base", type=int, default=POOL_SEED_BASE)
    ap.add_argument("--max-ref-cost", type=int, default=12)
    ap.add_argument("--base-cost", type=int, default=7)
    ap.add_argument("--base-budget", type=float, default=1.2)
    ap.add_argument("--base-candidates", type=int, default=250_000)
    args = ap.parse_args(argv)

    entries = []
    pool = []
    summary = {"families": args.families, "depths": args.depths,
               "n": args.n, "seed_base": args.seed_base,
               "candidates": 0, "identity_degenerate": 0,
               "ref_unknown": 0, "baseline_solved": 0,
               "pool": 0, "search_headroom": 0, "cost_headroom": 0,
               "excluded_ref_cost": 0}
    for family in args.families:
        for depth in args.depths:
            for index in range(args.n):
                seed = args.seed_base + 100_000 * index + 100 * depth + \
                    sum(map(ord, family)) % 97
                task = tasklib.make_task(family, depth, seed)
                if task is None:
                    continue
                summary["candidates"] += 1
                pairs = task.examples + task.holdout
                identity = all(x == y for x, y in pairs)
                if identity:
                    summary["identity_degenerate"] += 1
                    continue
                cost = reference_cost(task)
                if cost is None:
                    summary["ref_unknown"] += 1
                    continue
                base_res, base_stats, base_elapsed = _solve(
                    task, max_cost=args.base_cost, budget=args.base_budget,
                    candidates=args.base_candidates)
                entry = {
                    "family": family, "depth": depth, "index": index,
                    "seed": seed, "chain": list(task.chain),
                    "input_type": str(task.input_type),
                    "output_type": str(task.output_type),
                    "reference_cost": cost,
                    "baseline_solved": base_res is not None,
                    "baseline_candidates": base_stats.candidates,
                    "baseline_elapsed": round(base_elapsed, 3),
                }
                if base_res is not None:
                    summary["baseline_solved"] += 1
                    entries.append(entry)
                    continue
                if cost > args.max_ref_cost:
                    summary["excluded_ref_cost"] += 1
                    entries.append(entry)
                    continue
                band = "search" if cost <= args.base_cost else "cost"
                entry["band"] = band
                pool.append(entry)
                summary["pool"] += 1
                summary[("search_headroom" if band == "search"
                         else "cost_headroom")] += 1
                entries.append(entry)
                print(f"{family:6s} d{depth} i{index}: ref={cost:2d} "
                      f"band={band:6s} chain={task.chain}", flush=True)

    summary["wall"] = round(time.perf_counter() - (
        summary.get("_started", 0) or 0), 1)
    doc = {"summary": summary, "pool": pool, "entries": entries}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(doc, indent=1), encoding="utf-8")

    print()
    print(f"candidates: {summary['candidates']}")
    print(f"baseline solved: {summary['baseline_solved']}")
    print(f"identity-degenerate dropped: {summary['identity_degenerate']}")
    print(f"pool: {summary['pool']} "
          f"(search headroom {summary['search_headroom']}, "
          f"cost headroom {summary['cost_headroom']})")
    print(f"excluded (ref cost > {args.max_ref_cost}): "
          f"{summary['excluded_ref_cost']}")
    print(f"wrote {args.out}")
    return 0 if pool else 1


if __name__ == "__main__":
    raise SystemExit(main())
