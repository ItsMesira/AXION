"""detbench.cli — Command-line interface (produced_by: template)."""
from __future__ import annotations
import argparse, json, pathlib, sys
from detbench.core import StepBudgetMismatchError, compare_runs, run_benchmark

PRODUCED_BY = "template"

def _default_workload(seed: int, steps: int) -> float:
    acc = 0.0
    x = float((seed % 97) + 1)
    for i in range(steps):
        x = (x * 1.0003 + (i % 5)) % 1000.0
        acc += x
    return acc / steps

def main() -> None:
    ap = argparse.ArgumentParser(prog="detbench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run")
    p_run.add_argument("--trials", type=int, required=True)
    p_run.add_argument("--steps", type=int, required=True)
    p_run.add_argument("--seed", type=int, default=998)
    p_run.add_argument("--bias", type=float, default=0.0)
    p_run.add_argument("--out", required=True)

    p_cmp = sub.add_parser("compare")
    p_cmp.add_argument("--a", required=True)
    p_cmp.add_argument("--b", required=True)

    p_demo = sub.add_parser("demo-compare")
    p_demo.add_argument("--trials", type=int, default=20)
    p_demo.add_argument("--steps", type=int, default=50)
    p_demo.add_argument("--seed", type=int, default=998)

    args = ap.parse_args()
    if args.cmd == "run":
        res = run_benchmark(lambda s, st: _default_workload(s, st) + args.bias, args.trials, args.steps, args.seed)
        pathlib.Path(args.out).write_text(json.dumps(res, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"median": res["median"], "ci95": res["ci95"], "step_budget": res["step_budget"]}))
    elif args.cmd == "compare":
        ra = json.loads(pathlib.Path(args.a).read_text(encoding="utf-8"))
        rb = json.loads(pathlib.Path(args.b).read_text(encoding="utf-8"))
        try:
            cmp_res = compare_runs(ra, rb)
        except StepBudgetMismatchError as exc:
            print(str(exc), file=sys.stderr)
            sys.exit(2)
        print(json.dumps(cmp_res, sort_keys=True))
    elif args.cmd == "demo-compare":
        ra = run_benchmark(_default_workload, args.trials, args.steps, args.seed)
        rb = run_benchmark(lambda s, st: _default_workload(s, st) + 2.5, args.trials, args.steps, args.seed)
        print(json.dumps(compare_runs(ra, rb), sort_keys=True))

if __name__ == "__main__":
    main()
