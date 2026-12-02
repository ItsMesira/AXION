"""Transfer study: does learning transfer to coding families never practised?

Each condition trains a learner on the TRAIN families and evaluates it on a
disjoint set of TEST families.  The evaluation tasks are identical across
conditions and seeds (fixed eval seeds), so the numbers are paired.

Conditions
----------
transfer : full learner, trained on TRAIN only, evaluated zero-shot on TEST
mixed    : full learner, trained on TRAIN+TEST, evaluated on TEST (reference)
frozen   : no learning at all (library/memory/prior/curriculum off), evaluated
           on TEST; same tasks and same initial state as the other conditions

After training each learner is also evaluated on the TRAIN families
("held-in"), so the transfer condition can report both what it learned and
what it generalised to.

Usage
-----
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.exp_transfer --out runs/exp_transfer --seeds 0 1 2 3 4
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from praxis.loop import PraxisLearner
from experiments.common import base_config, compact, run_dir

TRAIN = ("ilist", "iagg", "ipred")
TEST = ("str", "slist")


def _config(condition: str, args) -> tuple[str, tuple[str, ...]]:
    train = tuple(args.train_families)
    test = tuple(args.test_families)
    if condition == "transfer":
        return "full", train
    if condition == "mixed":
        return "full", train + test
    if condition == "frozen":
        return "frozen", train
    raise SystemExit(f"unknown condition {condition!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/exp_transfer")
    ap.add_argument("--conditions", nargs="+",
                    default=["transfer", "mixed", "frozen"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    ap.add_argument("--rounds", type=int, default=120)
    ap.add_argument("--time-budget", type=float, default=0.8)
    ap.add_argument("--eval-n", type=int, default=2)
    ap.add_argument("--eval-budget", type=float, default=1.2,
                    help="seconds per held-out task at evaluation")
    ap.add_argument("--train-families", nargs="+", default=list(TRAIN))
    ap.add_argument("--test-families", nargs="+", default=list(TEST))
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    test_families = tuple(args.test_families)
    index = []
    for condition in args.conditions:
        arm, train_families = _config(condition, args)
        for seed in args.seeds:
            cfg = base_config(arm, seed=seed, rounds=args.rounds,
                              time_budget=args.time_budget,
                              eval_n=args.eval_n, families=train_families)
            cfg.eval_families = test_families
            cfg.eval_time_budget = args.eval_budget
            d = run_dir(str(out), condition, seed)
            print(f"=== {condition}: arm={arm} seed={seed} "
                  f"train={train_families} test={test_families} ===", flush=True)
            t0 = time.time()
            learner = PraxisLearner(cfg, run_dir=str(d))
            summary = learner.run()
            # Freeze the run's own evals before the held-in probe appends to
            # learner.evals (summary["evals"] aliases that list).
            summary_snapshot = json.loads(json.dumps(summary))
            heldin = None
            if tuple(train_families) != test_families:
                cfg.eval_families = tuple(train_families)
                learner.eval_sets = learner._build_eval_sets()
                heldin = learner.evaluate("heldin_final")
            comp = compact(summary_snapshot)
            comp["transfer"] = {
                "condition": condition,
                "arm": arm,
                "train_families": list(train_families),
                "test_families": list(test_families),
                "heldin_final": heldin,
            }
            (d / "summary.json").write_text(
                json.dumps(summary_snapshot, indent=1))
            (d / "result.json").write_text(json.dumps(comp, indent=1))
            final = next((e for e in comp["evals"] if e["tag"] == "final"),
                         comp["evals"][-1])
            heldin_rate = heldin["overall"] if heldin else None
            index.append({
                "condition": condition,
                "arm": arm,
                "seed": seed,
                "wall": round(time.time() - t0, 1),
                "dir": str(d),
                "test_final": final["overall"],
                "test_unlock": final.get("unlock_rate", 0.0),
                "heldin_final": heldin_rate,
            })
            print(f"--- {condition} seed={seed} wall={time.time()-t0:.1f}s "
                  f"test={final['overall']:.3f} "
                  f"heldin={heldin_rate if heldin_rate is None else round(heldin_rate, 3)}",
                  flush=True)
    (out / "index.json").write_text(json.dumps(index, indent=1))
    print(f"wrote {out / 'index.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
