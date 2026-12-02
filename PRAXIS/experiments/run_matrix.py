"""Run the PRAXIS learning-curve matrix over learning arms.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.run_matrix --out runs/exp_main --arms full frozen no_library no_memory no_prior --rounds 70 --seeds 0 1

Each arm is a separate LoopConfig; results are written to
<out>/<arm>_seed<seed>/summary.json and result.json.
"""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path

from praxis.loop import PraxisLearner
from experiments.common import ARMS, base_config, compact, run_dir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/exp_main")
    ap.add_argument("--arms", nargs="+", default=["full", "frozen"])
    ap.add_argument("--rounds", type=int, default=70)
    ap.add_argument("--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--time-budget", type=float, default=0.9)
    ap.add_argument("--eval-n", type=int, default=3)
    ap.add_argument("--families", nargs="+", default=["ilist", "iagg", "ipred"])
    args = ap.parse_args(argv)

    Path(args.out).mkdir(parents=True, exist_ok=True)
    index = []
    for arm in args.arms:
        if arm not in ARMS:
            raise SystemExit(f"unknown arm {arm!r}; choose from {sorted(ARMS)}")
        for seed in args.seeds:
            cfg = base_config(arm, seed=seed, rounds=args.rounds,
                              time_budget=args.time_budget, eval_n=args.eval_n,
                              families=args.families)
            d = run_dir(args.out, arm, seed)
            print(f"=== {arm} seed={seed} rounds={cfg.rounds} depth<={cfg.max_depth} ===", flush=True)
            t0 = time.time()
            learner = PraxisLearner(cfg, run_dir=str(d))
            summary = learner.run()
            (d / "summary.json").write_text(json.dumps(summary, indent=1))
            comp = compact(summary)
            (d / "result.json").write_text(json.dumps(comp, indent=1))
            index.append({"arm": arm, "seed": seed, "wall": round(time.time() - t0, 1),
                          "dir": str(d), "final": comp["evals"][-1]})
            print(f"--- {arm} seed={seed} wall={time.time()-t0:.1f}s "
                  f"final={comp['evals'][-1]['overall']:.3f} "
                  f"unlocked={comp['evals'][-1]['unlocked']}/{comp['evals'][-1]['initial_failed_n']} "
                  f"lib={comp['library_stats'].get('entries',0)}", flush=True)
    (Path(args.out) / "index.json").write_text(json.dumps(index, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
