"""Select an *attainable* transfer pool.

The reference-cost calibration (experiments.calibrate_transfer) marks tasks as
headroom when the learning-free baseline fails, but it does not verify that any
learner can actually solve them at the evaluation budget.  A pool whose tasks
no arm ever solves cannot measure transfer.

This script selects an attainable pool in a selection-bias-safe way: train a
*mixed* learner (trained on all families, including the held-out ones), then
keep only candidate tasks that mixed solves but the frozen baseline does not.
Arms that do NOT see the held-out families (transfer) are not used for
selection.  A transfer measurement on this pool is then meaningful: frozen
fails by construction, and any transfer solve is learned content.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.select_attainable_pool \
      --calibration runs/transfer_pool.json \
      --out runs/attainable_pool.json --rounds 100
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from praxis import tasks as tasklib
from praxis.loop import PraxisLearner, TRAIN_FAMILIES
from praxis.reference import reference_cost
from praxis.search import verify_program
from experiments.common import base_config


def _mixed_families(entries) -> tuple[str, ...]:
    """Families the 'mixed' in-distribution ceiling arm must train on.

    It must see every family the task generator can produce.  A hand-written
    subset that omitted 'iint' misclassified iint tasks as unattainable and
    produced a spurious 0/25 attainability result (fixed 2026-12-03).
    """
    # Canonical order (TRAIN_FAMILIES) first: family order drives the training
    # RNG, so preserving it keeps runs comparable with the rest of the suite.
    ordered = list(TRAIN_FAMILIES)
    for entry in entries:
        if entry["family"] not in ordered:
            ordered.append(entry["family"])
    return tuple(ordered)


def _candidate_entries(calibration: Path):
    doc = json.loads(calibration.read_text(encoding="utf-8"))
    out = []
    for entry in doc.get("entries", []):
        if entry.get("baseline_solved"):
            continue
        out.append(entry)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibration", default="runs/transfer_pool.json")
    ap.add_argument("--out", default="runs/attainable_pool.json")
    ap.add_argument("--rounds", type=int, default=100)
    ap.add_argument("--time-budget", type=float, default=0.8)
    ap.add_argument("--eval-budget", type=float, default=1.2)
    ap.add_argument("--eval-candidates", type=int, default=250_000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    entries = _candidate_entries(Path(args.calibration))
    print(f"candidate tasks (frozen-baseline failures): {len(entries)}")
    cfg = base_config("full", seed=args.seed, rounds=args.rounds,
                      time_budget=args.time_budget, eval_n=2,
                      families=_mixed_families(entries))
    learner = PraxisLearner(cfg)
    _ = learner.evaluate("selection_initial")  # builds eval sets, warms state
    t0 = time.perf_counter()
    summary = learner.run()
    print(f"mixed training: {summary['wall']:.0f}s wall, "
          f"library={summary.get('library_stats', {}).get('entries', 0)}")

    pool = []
    for entry in entries:
        family = entry["family"]
        depth = int(entry["depth"])
        seed = int(entry["seed"])
        task = tasklib.make_task(family, depth, seed)
        if task is None:
            continue
        outs = [y for _, y in task.examples]
        if len({str(v) for v in outs}) == 1:
            # A constant function fits every visible example: the task is
            # under-determined from its training pairs, so it cannot measure
            # transfer (and a cost-0 constant claims the behaviour signature).
            print(f"skip constant-collapse: {family} d{depth} {task.chain}")
            continue
        program, method, elapsed, candidates, cost = learner.solve(
            task, budget=args.eval_budget, max_candidates=args.eval_candidates)
        solved = (program is not None
                  and verify_program(program, task.holdout))
        if not solved:
            continue
        pool.append({
            "family": family, "depth": depth, "seed": seed,
            "chain": list(task.chain),
            "reference_cost": entry.get("reference_cost"),
            "solved_by": "mixed",
            "method": method,
            "eval_cost": cost,
            "eval_candidates": candidates,
            "eval_elapsed": round(elapsed, 3),
        })

    doc = {
        "summary": {
            "candidates": len(entries),
            "attainable": len(pool),
            "selection_arm": "mixed (all families)",
            "selection_seed": args.seed,
            "rounds": args.rounds,
            "wall": round(time.perf_counter() - t0, 1),
        },
        "pool": pool,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"attainable pool: {len(pool)}/{len(entries)} tasks -> {args.out}")
    for row in pool:
        print(f"  {row['family']} d{row['depth']} "
              f"ref={row['reference_cost']} method={row['method']}")
    return 0 if pool else 1


if __name__ == "__main__":
    raise SystemExit(main())
