"""Self-learning demo on the canonical held-out grid.

A fresh learner and a practised learner are evaluated on the SAME held-out
tasks (the 900M eval seed base, depths 1-4) at the same budget.  The practised
learner's state is then saved, reloaded into a brand-new learner, and evaluated
again to show the learning persists across processes.  Finally one solved
depth-4 task is written as Python and verified with pytest.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from praxis.codegen import write_and_verify
from praxis.loop import LoopConfig, PraxisLearner
from praxis.state import load_learner, save_state


def _cfg(rounds: int) -> LoopConfig:
    return LoopConfig(
        families=("ilist", "iagg", "ipred"),
        initial_depth=1, max_depth=2, rounds=rounds, seed=0,
        time_budget=0.8, eval_time_budget=1.2, eval_max_candidates=250_000,
        eval_n=3, eval_max_depth=4, eval_every=10 ** 9, log_every=40,
        library_every=8, prior_every=25,
    )


def _rows(ev):
    out = {}
    for r in ev["rows"]:
        out.setdefault(r["depth"], [0, 0])
        out[r["depth"]][0] += r["solved"]
        out[r["depth"]][1] += r["n"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=240)
    ap.add_argument("--state", default="runs/self_learn_state")
    args = ap.parse_args()

    cfg = _cfg(args.rounds)
    cold = PraxisLearner(cfg)
    before = cold.evaluate("before")
    print(f"[before] fresh learner: {before['overall']:.3f} "
          f"({sum(v[0] for v in _rows(before).values())}/"
          f"{sum(v[1] for v in _rows(before).values())} held-out tasks)",
          flush=True)

    t0 = time.perf_counter()
    learner = PraxisLearner(_cfg(args.rounds))
    learner.run(rounds=args.rounds, eval_every=10 ** 9, initial_eval=False)
    after = learner.evaluate("after")
    print(f"[practice] {args.rounds} self-proposed rounds in "
          f"{time.perf_counter()-t0:.0f}s: library={len(learner.library.entries)} "
          f"memory={len(learner.memory)}", flush=True)
    for a in learner.library.entries[:8]:
        print(f"  learned: {a.ty}  {a.body}")

    state = save_state(learner, args.state)
    warm = load_learner(_cfg(args.rounds), state)
    reload_ev = warm.evaluate("after_reload")
    print(f"[reload] new process loaded {len(warm.library.entries)} abstractions "
          f"and {len(warm.memory)} programs: {reload_ev['overall']:.3f}", flush=True)

    b, a, r = _rows(before), _rows(after), _rows(reload_ev)
    print(f"\n{'depth':6s} {'before':>7s} {'after':>7s} {'reloaded':>9s}")
    for d in sorted(a):
        bs = f"{b[d][0]}/{b[d][1]}" if d in b else "-"
        as_ = f"{a[d][0]}/{a[d][1]}"
        rs = f"{r[d][0]}/{r[d][1]}" if d in r else "-"
        print(f"{d:<6d} {bs:>7s} {as_:>7s} {rs:>9s}")
    print(f"\nresult: {before['overall']:.3f} -> {after['overall']:.3f} "
          f"(+{after['overall']-before['overall']:.3f}) on the same tasks; "
          f"reloaded {reload_ev['overall']:.3f} (wall-clock eval, ±1 task)")

    for bucket in warm.eval_sets:
        for task in bucket["tasks"]:
            if task.depth < 4:
                continue
            prog, method, elapsed, cands, cost = warm.solve(
                task, budget=1.2, max_candidates=250_000)
            if prog is None:
                continue
            info = write_and_verify(prog, task, "solutions")
            if info.get("passed"):
                print(f"\nwrote {info['path']}  (depth {task.depth}, {method})  "
                      f"pytest: PASS")
                return 0
    print("\nno depth-4 solution written (none solved)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
