"""Compare PRAXIS against a from-scratch transformer trained on the same traces.

Protocol
--------
1. Run the full PRAXIS learner for N rounds; it produces solved traces and a
   held-out eval set (fixed seeds, never trained on).
2. Train a small decoder-only transformer policy on exactly those traces
   (same data, from scratch, no pretraining).
3. Evaluate both systems on the same eval tasks.  PRAXIS gets its usual
   search budget; the transformer samples K programs and executes them.
4. Report solve rate per depth, wall clock spent, and parameter counts.

The transformer is a deliberately fair foil: same supervision, same tasks, no
pretraining.  The point is not that transformers are bad in general; it is that
on a verifiable coding task at laptop scale, a policy that only learns from
traces cannot match a system that also learns *structure* (abstractions/memory)
and can search.
"""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path

from praxis.baselines import NeuralBaseline, TransformerPolicy
from praxis.loop import PraxisLearner
from praxis.search import verify_program
from experiments.common import base_config


def eval_learner(learner, max_depth: int):
    rows = []
    for bucket in learner.eval_sets:
        if bucket["depth"] > max_depth:
            continue
        solved = 0
        t0 = time.perf_counter()
        for task in bucket["tasks"]:
            prog, *_ = learner.solve(task)
            ok = prog is not None and verify_program(prog, task.holdout)
            solved += int(ok)
        rows.append({"family": bucket["family"], "depth": bucket["depth"],
                     "n": len(bucket["tasks"]), "solved": solved,
                     "elapsed": round(time.perf_counter() - t0, 2),
                     "system": "praxis"})
    return rows


def eval_baseline(baseline: NeuralBaseline, learner, k: int, max_depth: int):
    rows = []
    for bucket in learner.eval_sets:
        if bucket["depth"] > max_depth:
            continue
        solved = 0
        t0 = time.perf_counter()
        for task in bucket["tasks"]:
            prog = baseline.solve(task.problem(), k=k)
            ok = prog is not None and verify_program(prog, task.holdout)
            solved += int(ok)
        rows.append({"family": bucket["family"], "depth": bucket["depth"],
                     "n": len(bucket["tasks"]), "solved": solved,
                     "elapsed": round(time.perf_counter() - t0, 2),
                     "system": "transformer"})
    return rows


def summarize(rows, name):
    by_depth = {}
    for r in rows:
        d = by_depth.setdefault(r["depth"], [0, 0])
        d[0] += r["solved"]
        d[1] += r["n"]
    total = sum(r["solved"] for r in rows) / max(1, sum(r["n"] for r in rows))
    return {"system": name, "overall": total,
            "by_depth": {str(k): (v[0], v[1]) for k, v in sorted(by_depth.items())},
            "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--k", type=int, default=32)
    ap.add_argument("--out", default="runs/exp_baseline")
    ap.add_argument("--max-depth", type=int, default=3)
    ap.add_argument("--transformer-epochs", type=int, default=10)
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = base_config("full", seed=args.seed, rounds=args.rounds)
    cfg.max_depth = 2
    cfg.eval_max_depth = args.max_depth
    cfg.eval_n = 3
    cfg.eval_max_candidates = 120_000
    cfg.eval_time_budget = 2.0

    print("=== training PRAXIS learner ===", flush=True)
    t0 = time.time()
    learner = PraxisLearner(cfg, run_dir=str(out / "learner"))
    summary = learner.run()
    praxis_train_wall = time.time() - t0
    print(f"PRAXIS trained in {praxis_train_wall:.1f}s, traces={len(learner.traces)}, "
          f"library={len(learner.library.entries)}", flush=True)

    print(f"=== training transformer on {len(learner.traces)} traces ===", flush=True)
    traces = [(t.problem, t.program) for t in learner.traces]
    policy = TransformerPolicy(seed=args.seed)
    t0 = time.time()
    train_info = policy.fit(traces, epochs=args.transformer_epochs, batch_size=8)
    transformer_train_wall = time.time() - t0
    print(f"transformer trained in {transformer_train_wall:.1f}s: {train_info}", flush=True)
    baseline = NeuralBaseline(policy)

    print("=== evaluating both on held-out tasks ===", flush=True)
    t0 = time.time()
    p_rows = eval_learner(learner, args.max_depth)
    p_eval_wall = time.time() - t0
    t0 = time.time()
    b_rows = eval_baseline(baseline, learner, args.k, args.max_depth)
    b_eval_wall = time.time() - t0
    p = summarize(p_rows, "praxis")
    b = summarize(b_rows, "transformer")
    p["eval_wall"] = round(p_eval_wall, 2)
    p["train_wall"] = round(praxis_train_wall, 2)
    b["eval_wall"] = round(b_eval_wall, 2)
    b["train_wall"] = round(transformer_train_wall, 2)
    b["params"] = policy.stats().get("params") if hasattr(policy, "stats") else None
    b["k"] = args.k
    result = {"seed": args.seed, "rounds": args.rounds, "k": args.k,
              "traces": len(learner.traces), "praxis": p, "transformer": b,
              "learner_eval": learner.evals[-1]}
    (out / "result.json").write_text(json.dumps(result, indent=1))
    for name, s in (("praxis", p), ("transformer", b)):
        print(f"{name:12s} overall={s['overall']:.3f} "
              f"by_depth={ {k: f'{v[0]}/{v[1]}' for k, v in s['by_depth'].items()} } "
              f"train={s['train_wall']}s eval={s['eval_wall']}s", flush=True)
    print(f"saved {out/'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
