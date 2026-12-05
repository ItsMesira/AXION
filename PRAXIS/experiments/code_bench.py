"""Code benchmark v0 - two tracks, one report.

Track A (real code): every qualifying single-argument stdlib function has its
body replaced by an identity stub; demonstration pairs are split visible/holdout;
praxis.repair sees the visible pairs only, and a target counts as repaired only
when the result passes the holdout.  Reported as counts, never as a rate.

Track B (example -> function): seeded tasks at depth 3-4 with 10 visible
examples and 12 hidden cases.  Search never sees the hidden cases
(verify_holdout=False), so the score is an honest generalisation number.
Arms: frozen / prior (fitted on the dev split) / strprims.

Pre-registration: docs/PREREG_CODEBENCH_V0.md.  Usage:

  python -m experiments.code_bench --track a
  python -m experiments.code_bench --track b --tasks 200
  python -m experiments.code_bench --track all --out docs/CODEBENCH_V0.md
"""
from __future__ import annotations

import argparse
import importlib
import inspect
import json
import math
import tempfile
import time
from pathlib import Path

from contextlib import ExitStack

from praxis import repair
from praxis.litpool import extended_string_literals
from praxis.search import synthesize, verify_program
from praxis.strprims import string_prims_enabled
from praxis import tasks as tasklib

from experiments.repo_mutation_bench import _detect_pool, _mutate

# ---------------------------------------------------------------- track A

A_MODULES = ("string", "textwrap", "shlex", "fnmatch", "glob",
             "os.path", "posixpath", "heapq", "bisect", "operator")

# Failure causes assigned before any run (the reason each target is expected
# to fail, from DSL_EXTENSION.md).  Used only for the failure tally.
A_EXPECTED = {
    "shlex.quote": "literal", "shlex.join": "primitive", "shlex.split": "primitive",
    "string.capwords": "primitive", "fnmatch.translate": "literal",
    "glob.escape": "literal", "textwrap.dedent": "primitive",
    "glob.glob": "shape", "glob.has_magic": "literal",
}


def discover_track_a():
    """Mechanically select testable arity-1 stdlib targets."""
    found, excluded = [], []
    for modname in A_MODULES:
        try:
            mod = importlib.import_module(modname)
        except Exception as exc:  # pragma: no cover - import of stdlib
            excluded.append({"module": modname, "error": repr(exc)})
            continue
        for name in sorted(dir(mod)):
            if name.startswith("_"):
                continue
            fn = getattr(mod, name)
            if not callable(fn) or inspect.isclass(fn):
                continue
            try:
                params = [p for p in inspect.signature(fn).parameters.values()
                          if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
                src = inspect.getsourcefile(fn)
            except (ValueError, TypeError):
                continue
            # Unary in practice: one required argument, optionally a second
            # parameter with a default (e.g. string.capwords(s, sep=None)).
            unary = (len(params) == 1
                     or (len(params) == 2
                         and params[1].default is not inspect.Parameter.empty))
            if not unary or not src or not src.endswith(".py"):
                continue
            label, pairs = _detect_pool(fn)
            if not label or len(pairs) < 12:
                excluded.append({"module": modname, "fn": name,
                                 "error": "pool"})
                continue
            found.append({"module": modname, "fn": name, "kind": label,
                          "pairs": pairs, "source": src})
    return found, excluded


def _split(pairs):
    """60/40 split, stratified on discriminating pairs; both sides non-empty."""
    disc = [p for p in pairs if p[0] != p[1]]
    same = [p for p in pairs if p[0] == p[1]]
    m = max(1, round(0.6 * len(disc)))
    ms = max(1, round(0.6 * len(same)))
    visible = disc[:m] + same[:ms]
    holdout = disc[m:] + same[ms:]
    if len(holdout) < 4 or len([p for p in holdout if p[0] != p[1]]) < 2:
        return None, None
    return visible, holdout


def _tests(module_name, fn_name, pairs):
    lines = ["from " + module_name + " import " + fn_name, "", "",
             "def test_behaviour():"]
    for x, y in pairs:
        lines.append("    assert " + fn_name + "(" + repr(x) + ") == " + repr(y))
    return "\n".join(lines) + "\n"


def run_track_a():
    targets, excluded = discover_track_a()
    rows = []
    for t in targets:
        entry = {"target": t["module"] + "." + t["fn"], "kind": t["kind"]}
        visible, holdout = _split(t["pairs"])
        if visible is None:
            entry.update(ok=False, error="no discriminating split")
            rows.append(entry)
            continue
        module_name = t["module"]
        source = Path(t["source"]).read_text(encoding="utf-8")
        try:
            mutated = _mutate(source, t["fn"])
        except Exception as exc:
            entry.update(ok=False, error="mutation failed: " + repr(exc))
            rows.append(entry)
            continue
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="cb_a_") as td:
            target = Path(td) / (module_name.replace(".", "_") + ".py")
            target.write_text(mutated, encoding="utf-8")
            tfile = Path(td) / "test_target.py"
            tfile.write_text(_tests(target.stem, t["fn"], visible),
                             encoding="utf-8")
            try:
                res = repair.repair_file(target, tfile, max_cost=7, budget=5.0)
            except Exception as exc:
                entry.update(ok=False, error="repair crashed: " + repr(exc))
                rows.append(entry)
                continue
        entry["elapsed"] = round(time.perf_counter() - started, 2)
        entry["candidates"] = res.examples
        entry["program"] = (res.program or "")[:100]
        entry["visible_ok"] = bool(res.repaired)
        ok = False
        if res.repaired:
            try:
                ns = {}
                exec(compile(Path(res.path).read_text(encoding="utf-8"),
                             res.path, "exec"), ns)
                fn = ns.get(t["fn"])
                ok = fn is not None and all(fn(x) == y for x, y in holdout)
            except Exception:
                ok = False
        entry["holdout_ok"] = ok
        entry["overfit"] = bool(res.repaired and not ok)
        entry["ok"] = ok
        entry["cause"] = A_EXPECTED.get(entry["target"], "other")
        rows.append(entry)
    return rows, excluded


# ---------------------------------------------------------------- track B

B_BUCKETS = [(f, d) for f in tasklib.FAMILIES for d in (3, 4)
             if d <= tasklib.MAX_DEPTH[f]]


def arm_context(name):
    """Enter the vocabulary contexts named in a --*-context flag."""
    stack = ExitStack()
    if "literals" in name:
        stack.enter_context(extended_string_literals())
    if "strprims" in name:
        stack.enter_context(string_prims_enabled())
    return stack


def build_track_b(total=200, seed0=7_000_000):
    """Deterministic task set, dev/sealed by index parity."""
    per_bucket = max(1, math.ceil(total / len(B_BUCKETS)))
    picked = []
    for bi, (family, depth) in enumerate(B_BUCKETS):
        got = 0
        base = seed0 + bi * 1000
        seed = base
        while got < per_bucket and seed - base <= 400:
            t = tasklib.make_task(family, depth, seed, n_train=10, n_holdout=12)
            seed += 1
            if t is None:
                continue
            picked.append(t)
            got += 1
    picked = picked[:total]
    dev = [t for i, t in enumerate(picked) if i % 2 == 0]
    sealed = [t for i, t in enumerate(picked) if i % 2 == 1]
    return dev, sealed


def _solve(task, prior=None, max_candidates=300_000, time_budget=3.0):
    return synthesize(task.problem(), max_cost=7, time_budget=time_budget,
                      prior=prior, max_candidates=max_candidates,
                      verify_holdout=False)


def _score(task, prog):
    if prog is None:
        return False, "fail"
    try:
        return bool(verify_program(prog, task.holdout)), "solved"
    except Exception:
        return False, "error"


def run_track_b(tasks, prior=None, max_candidates=300_000, time_budget=3.0,
                collect_traces=False):
    rows, traces = [], []
    for task in tasks:
        started = time.perf_counter()
        try:
            res = _solve(task, prior=prior, max_candidates=max_candidates,
                         time_budget=time_budget)
        except Exception as exc:
            rows.append({"tid": task.tid, "family": task.family,
                         "depth": task.depth, "ok": False, "why": "error",
                         "error": repr(exc)[:120]})
            continue
        prog = res.program if res else None
        ok, why = _score(task, prog)
        rows.append({"tid": task.tid, "family": task.family, "depth": task.depth,
                     "ok": ok, "why": why,
                     "candidates": getattr(res, "candidates", 0),
                     "elapsed": round(time.perf_counter() - started, 2)})
        if collect_traces and prog is not None and ok:
            traces.append((task.problem(), prog))
    return rows, traces


def run_track_b_learner(sealed, max_candidates=100_000, time_budget=3.0):
    """PRAXIS-as-shipped: practice on its own shallow tasks, then face the
    sealed set with the held-out cases stripped from the task it sees."""
    import dataclasses
    from praxis.loop import LoopConfig, PraxisLearner
    cfg = LoopConfig(rounds=30, time_budget=1.0, eval_time_budget=1.0,
                     eval_max_depth=2, eval_n=2, eval_every=10**9,
                     max_depth=2, seed=0)
    learner = PraxisLearner(cfg, run_dir="runs/codebench/learner")
    info = learner.run()
    rows = []
    for task in sealed:
        blind = dataclasses.replace(task, holdout=())
        started = time.perf_counter()
        try:
            prog, method, _el, cands, _cost = learner.solve(
                blind, budget=time_budget, max_candidates=max_candidates)
        except Exception as exc:
            rows.append({"tid": task.tid, "family": task.family,
                         "depth": task.depth, "ok": False, "why": "error",
                         "error": repr(exc)[:120]})
            continue
        ok = bool(prog) and verify_program(prog, task.holdout)
        rows.append({"tid": task.tid, "family": task.family, "depth": task.depth,
                     "ok": ok, "why": method,
                     "candidates": cands,
                     "elapsed": round(time.perf_counter() - started, 2)})
    return rows, {"traces": info.get("n_traces"),
                  "library": len(learner.library.entries),
                  "memory": len(learner.memory)}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (p, max(0.0, centre - half), min(1.0, centre + half))


def summarize(rows):
    n = len(rows)
    k = sum(1 for r in rows if r.get("ok"))
    by = {}
    for r in rows:
        key = str(r["family"]) + "/d" + str(r["depth"])
        b = by.setdefault(key, [0, 0])
        b[0] += int(bool(r.get("ok")))
        b[1] += 1
    return {"n": n, "repaired": k, "rate": k / n if n else 0.0,
            "ci": wilson(k, n), "by": by,
            "wall": round(sum(r.get("elapsed", 0.0) for r in rows), 1)}


# ---------------------------------------------------------------- report

def _md_track_a(rows, excluded):
    testable = [r for r in rows if "error" not in r]
    ok = sum(1 for r in testable if r.get("ok"))
    lines = ["## Track A - real stdlib repair", "",
             "| target | kind | visible | holdout | overfit | candidates | s | cause |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "error" in r:
            lines.append("| " + r["target"] + " | " + r.get("kind", "-") +
                         " | - | - | - | - | - | excluded: " + r["error"] + " |")
            continue
        lines.append("| " + r["target"] + " | " + r["kind"] +
                     " | " + ("yes" if r.get("visible_ok") else "no") +
                     " | " + ("yes" if r.get("holdout_ok") else "no") +
                     " | " + ("yes" if r.get("overfit") else "no") +
                     " | " + str(r.get("candidates", "-")) +
                     " | " + str(r.get("elapsed", "-")) +
                     " | " + r.get("cause", "-") + " |")
    lines += ["", "**Repaired " + str(ok) + "/" + str(len(testable)) +
              " testable targets (counts, not a rate).** " +
              str(len(excluded)) + " further functions were filtered out."]
    return lines


def _md_track_b(name, rows, summary):
    lines = ["### Arm " + name, "",
             "n=" + str(summary["n"]) + ", solved " + str(summary["repaired"]) +
             " (" + f"{summary['rate']:.3f}" + ", Wilson 95% [" +
             f"{summary['ci'][1]:.3f}" + ", " + f"{summary['ci'][2]:.3f}" + "])", "",
             "| family | depth | solved | n |", "|---|---|---|---|"]
    for key, (k, n) in sorted(summary["by"].items()):
        lines.append("| " + key.split("/d")[0] + " | " + key.split("/d")[1] +
                     " | " + str(k) + " | " + str(n) + " |")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", default="all", choices=("a", "b", "all"))
    ap.add_argument("--tasks", type=int, default=200)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-candidates", type=int, default=100_000)
    ap.add_argument("--learner", action="store_true",
                    help="add the PRAXIS-as-shipped arm (practice + sealed)")
    ap.add_argument("--a-context", default="default",
                    choices=("default", "literals", "strprims", "both"))
    ap.add_argument("--b-context", default="default",
                    choices=("default", "literals", "strprims", "both"))
    ap.add_argument("--seed-base", type=int, default=7_000_000)
    ap.add_argument("--time-budget", type=float, default=3.0)
    ap.add_argument("--out", default="docs/CODEBENCH_V0.md")
    ap.add_argument("--json-out", default="runs/codebench/v0.json")
    args = ap.parse_args(argv)

    payload = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "max_candidates": args.max_candidates,
               "python": str(__import__("sys").version.split()[0])}
    md = ["# Code benchmark v0 - results", "",
          "Generated by experiments.code_bench. Pre-registration:",
          "docs/PREREG_CODEBENCH_V0.md. Hidden tests are never shown to search.",
          ""]

    if args.track in ("a", "all"):
        with arm_context(args.a_context):
            rows, excluded = run_track_a()
        payload["track_a"] = {"rows": rows, "excluded": excluded,
                              "context": args.a_context}
        md += ["Context: " + args.a_context, ""]
        md += _md_track_a(rows, excluded) + [""]

    if args.track in ("b", "all"):
        dev, sealed = build_track_b(total=args.tasks, seed0=args.seed_base)
        if args.limit:
            dev, sealed = dev[:args.limit], sealed[:args.limit]
        payload["manifest"] = {"dev": [t.tid for t in dev],
                               "sealed": [t.tid for t in sealed]}
        md += ["## Track B - example to function", "",
               "dev " + str(len(dev)) + " tasks, sealed " + str(len(sealed)) +
               " tasks, 10 visible examples, 12 hidden cases each.", ""]

        ctx = arm_context(args.b_context)
        ctx.__enter__()
        rows0, traces = run_track_b(dev, max_candidates=args.max_candidates,
                                    time_budget=args.time_budget,
                                    collect_traces=True)
        s0 = summarize(rows0)
        md += _md_track_b("B0 frozen (dev)", rows0, s0) + [""]

        prior = None
        prior_stats = {}
        if traces:
            from praxis.neural_prior import NeuralPrior
            prior = NeuralPrior(seed=0)
            prior_stats = prior.fit(traces)
        payload["prior"] = {k: prior_stats.get(k) for k in
                            ("n_traces", "epochs", "initial_loss", "final_loss")}

        rows1, _ = run_track_b(sealed, prior=prior,
                               max_candidates=args.max_candidates,
                               time_budget=args.time_budget)
        s1 = summarize(rows1)
        md += _md_track_b("B1 prior (sealed)", rows1, s1) + [""]

        rows2, _ = run_track_b(sealed, max_candidates=args.max_candidates,
                               time_budget=args.time_budget)
        s2 = summarize(rows2)
        md += _md_track_b("B0 frozen (sealed)", rows2, s2) + [""]

        rows3 = []
        with string_prims_enabled():
            rows3, _ = run_track_b(sealed, max_candidates=args.max_candidates,
                                   time_budget=args.time_budget)
        s3 = summarize(rows3)
        md += _md_track_b("B2 strprims (sealed)", rows3, s3) + [""]

        extra = {}
        if args.learner:
            rows4, info4 = run_track_b_learner(
                sealed, max_candidates=args.max_candidates,
                time_budget=args.time_budget)
            s4 = summarize(rows4)
            md += _md_track_b("B3 PRAXIS as shipped (sealed)", rows4, s4) + [""]
            extra["learner"] = s4
            extra["learner_info"] = info4
            payload["track_b_learner"] = {"summary": s4, "info": info4,
                                          "rows": rows4}

        payload["track_b"] = {"dev": s0, "prior": s1, "frozen": s2,
                              "strprims": s3, **extra,
                              "rows": {"dev": rows0, "prior": rows1,
                                       "frozen": rows2, "strprims": rows3},
                              "prior_stats": payload.get("prior")}
        ctx.__exit__(None, None, None)
        md += ["Paired comparison (same sealed tasks): prior vs frozen vs strprims -",
               "solved " + str(s1["repaired"]) + " / " + str(s2["repaired"]) +
               " / " + str(s3["repaired"]) + " of " + str(s1["n"]) + ".", ""]

    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(payload, indent=1, default=str),
                                   encoding="utf-8")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[-45:]))
    print("wrote " + args.out + " and " + args.json_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
