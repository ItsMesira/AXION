"""Transfer study: does learning transfer to coding families never practised?

Each condition trains a learner on the TRAIN families and evaluates it on a
disjoint set of TEST families.  The evaluation tasks are identical across
conditions and seeds (fixed eval seeds), so the numbers are paired.

Conditions
----------
transfer   : full learner, trained on TRAIN only, evaluated zero-shot on TEST
mixed      : full learner, trained on TRAIN+TEST, evaluated on TEST (reference)
chain_only : no learning at all, but the generic chain-composition search is
             enabled; isolates "having the learner's search procedure" from
             learned content
frozen     : no learning, chain search also disabled (learning-free baseline)

With --pool PATH the evaluation set is a calibrated headroom pool from
experiments.calibrate_transfer instead of a generated eval grid.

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
    if condition == "chain_only":
        return "chain_only", train
    raise SystemExit(f"unknown condition {condition!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/exp_transfer")
    ap.add_argument("--conditions", nargs="+",
                    default=["transfer", "chain_only", "mixed", "frozen"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    ap.add_argument("--rounds", type=int, default=120)
    ap.add_argument("--time-budget", type=float, default=0.8)
    ap.add_argument("--eval-n", type=int, default=2)
    ap.add_argument("--eval-budget", type=float, default=1.2,
                    help="seconds per held-out task at evaluation")
    ap.add_argument("--train-families", nargs="+", default=list(TRAIN))
    ap.add_argument("--test-families", nargs="+", default=list(TEST))
    ap.add_argument("--pool", default="",
                    help="calibrated eval-pool JSON from calibrate_transfer")
    ap.add_argument("--eval-every", type=int, default=0,
                    help="override the eval period (0 keeps the config default)")
    ap.add_argument("--deterministic-eval", action="store_true",
                    help="budget evaluation by candidate cap, not wall clock")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    test_families = tuple(args.test_families)
    pool_triples = ()
    if args.pool:
        pool_doc = json.loads(Path(args.pool).read_text(encoding="utf-8"))
        pool_triples = tuple(
            (e["family"], int(e["depth"]), int(e["seed"]))
            for e in pool_doc["pool"])
        if not pool_triples:
            raise SystemExit(f"empty eval pool in {args.pool}")
        test_families = tuple(sorted({e["family"] for e in pool_doc["pool"]}))
    index = []
    for condition in args.conditions:
        arm, train_families = _config(condition, args)
        for seed in args.seeds:
            cfg = base_config(arm, seed=seed, rounds=args.rounds,
                              time_budget=args.time_budget,
                              eval_n=args.eval_n, families=train_families)
            if pool_triples:
                cfg.eval_pool = pool_triples
                cfg.eval_families = ()
            else:
                cfg.eval_families = test_families
            cfg.eval_time_budget = args.eval_budget
            if args.deterministic_eval:
                cfg.eval_deterministic = True
            if args.eval_every:
                cfg.eval_every = args.eval_every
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
                if pool_triples:
                    cfg.eval_pool = ()
                cfg.eval_families = tuple(train_families)
                learner.eval_sets = learner._build_eval_sets()
                heldin = learner.evaluate("heldin_final")
            comp = compact(summary_snapshot)
            comp["transfer"] = {
                "condition": condition,
                "arm": arm,
                "train_families": list(train_families),
                "test_families": list(test_families),
                "eval_pool": args.pool or "generated-grid",
                "eval_pool_size": len(pool_triples),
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
