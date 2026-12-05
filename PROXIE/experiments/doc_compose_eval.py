"""D3c - sealed evaluation of the composition arms.

    python -m experiments.doc_compose_eval --corpus runs/docs --split sealed

    c0  strongest depth-1 arm (one documented call), 120 attempts
    c1  random depth-2 order, 300 attempts
    c2  doc-prior depth-2 order, 300 attempts

c1 and c2 share the exact same pool and budget; only order differs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

warnings.filterwarnings("ignore")
os.environ.setdefault("MPLBACKEND", "Agg")

from proxie.docs.compose import load_compose_tasks  # noqa: E402
from proxie.docs.compose_solve import (  # noqa: E402
    build_compose_pool,
    run_compose_task,
    run_single_call_baseline,
)
from proxie.docs.solve import (  # noqa: E402
    build_candidates,
    card_prior,
    load_cards,
    module_namespace,
)
from proxie.stats import paired_bootstrap_diff, wilson_ci  # noqa: E402


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D3 composition evaluation")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--tasks", default=None)
    parser.add_argument("--split", default="sealed",
                        choices=["sealed", "dev", "all"])
    parser.add_argument("--arms", default="c0,c1,c2,c2s")
    parser.add_argument("--cap", type=int, default=300)
    parser.add_argument("--time-cap", type=float, default=20.0)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", default=None)
    return parser.parse_args(argv)


def _summarise(per_task: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(per_task)
    solved = sum(1 for row in per_task if row["solved"])
    rate, low, high = wilson_ci(solved, n)
    attempts = [row["attempts"] for row in per_task if row["attempts"]]
    return {
        "n": n,
        "solved": solved,
        "rate": rate,
        "ci_low": low,
        "ci_high": high,
        "mean_attempts": (sum(attempts) / len(attempts)) if attempts else 0.0,
        "per_task": per_task,
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    corpus = Path(args.corpus)
    tasks_path = (Path(args.tasks) if args.tasks
                  else corpus / "tasks_compose.jsonl")
    out = (Path(args.out) if args.out else corpus / "eval_compose")
    out.mkdir(parents=True, exist_ok=True)
    frozen = corpus / "frozen.jsonl"
    if not frozen.exists() or not tasks_path.exists():
        print("missing frozen.jsonl or tasks_compose.jsonl", file=sys.stderr)
        return 2
    cards = load_cards(frozen)
    tasks = load_compose_tasks(tasks_path)
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if args.limit:
        tasks = tasks[: args.limit]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    arms = [arm.strip() for arm in args.arms.split(",") if arm.strip()]
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)
    shape_map = None
    shape_path = corpus / "card_shapes.json"
    if shape_path.exists():
        shape_map = json.loads(
            shape_path.read_text(encoding="utf-8")).get("shapes", {})
    depth1 = build_candidates(cards)
    modules = module_namespace(cards)
    pool = build_compose_pool(cards, prior)
    print(f"tasks {len(tasks)}  candidates depth1 {len(depth1)}  "
          f"compositions {len(pool.combos)}  cap {args.cap}  arms {arms}")

    workdir = Path(tempfile.mkdtemp(prefix="praxis-compose-eval-"))
    previous = os.getcwd()
    results: dict[str, dict[str, Any]] = {}
    started = time.time()
    try:
        os.chdir(workdir)
        for arm in arms:
            per_task: list[dict[str, Any]] = []
            arm_started = time.perf_counter()
            for index, task in enumerate(tasks, start=1):
                if arm == "c0":
                    result = run_single_call_baseline(
                        task, depth1, prior, modules, cap=120,
                        time_cap=args.time_cap)
                else:
                    result = run_compose_task(
                        task, pool, arm, modules, cap=args.cap,
                        time_cap=args.time_cap,
                        shape_map=shape_map if arm == "c2s" else None)
                per_task.append({
                    "id": task.id,
                    "reference": task.reference,
                    "parts": task.parts,
                    "out_kind": task.out_kind,
                    "solved": result.solved,
                    "attempts": result.attempts,
                    "seconds": round(result.seconds, 4),
                    "expression": result.expression,
                })
                if index % 10 == 0:
                    solved = sum(1 for row in per_task if row["solved"])
                    print(f"  {arm}  {index}/{len(tasks)}  solved {solved}")
            summary = _summarise(per_task)
            summary["wall_seconds"] = round(
                time.perf_counter() - arm_started, 1)
            results[arm] = summary
            try:
                import matplotlib.pyplot as plt
                plt.close("all")
            except Exception:
                pass
    finally:
        os.chdir(previous)
        shutil.rmtree(workdir, ignore_errors=True)

    paired: dict[str, Any] = {}
    for left, right in (("c2", "c1"), ("c2", "c0"), ("c1", "c0")):
        if left in results and right in results:
            a = [1.0 if row["solved"] else 0.0
                 for row in results[left]["per_task"]]
            b = [1.0 if row["solved"] else 0.0
                 for row in results[right]["per_task"]]
            paired[left + "-" + right] = paired_bootstrap_diff(a, b)

    by_kind: dict[str, dict[str, Any]] = defaultdict(dict)
    for arm in arms:
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in results[arm]["per_task"]:
            groups[row["out_kind"]].append(row)
        for kind, rows in groups.items():
            by_kind[kind][arm] = {
                "n": len(rows),
                "solved": sum(1 for row in rows if row["solved"]),
            }

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_compose_eval "
                   + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "split": args.split,
        "tasks": {"path": str(tasks_path), "sha256": _sha256(tasks_path),
                  "n": len(tasks)},
        "frozen": {"path": str(frozen), "sha256": _sha256(frozen)},
        "candidate_pool": {"depth1": len(depth1),
                           "compositions": len(pool.combos)},
        "cap": args.cap,
        "time_cap": args.time_cap,
        "arms": results,
        "paired": paired,
        "by_kind": dict(by_kind),
        "wall_seconds": round(time.time() - started, 1),
    }
    (out / "eval_compose.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines: list[str] = []
    add = lines.append
    add("# Composition evaluation (D3c) - MEASURED")
    add("")
    add("Generated " + payload["generated_at"] + " on split "
        + args.split + ".")
    add("")
    add("    " + payload["command"])
    add("")
    add("Frozen corpus: " + str(len(cards)) + " cards. Tasks: "
        + str(len(tasks)) + " (" + args.split + "). Candidate space: "
        + str(len(depth1)) + " depth-1 calls, " + str(len(pool.combos))
        + " depth-2 compositions. Budget: c0 120 attempts, c1/c2 "
        + str(args.cap) + " attempts, " + str(args.time_cap) + " s per task.")
    add("")
    add("## Overall")
    add("")
    add("| arm | solved | n | rate | Wilson 95% | mean attempts | wall s |")
    add("|---|---|---|---|---|---|---|")
    for arm in arms:
        entry = results[arm]
        add("| " + arm + " | " + str(entry["solved"]) + " | " + str(entry["n"])
            + " | " + f"{entry['rate']:.3f}" + " | ["
            + f"{entry['ci_low']:.3f}, {entry['ci_high']:.3f}" + "] | "
            + f"{entry['mean_attempts']:.1f}" + " | "
            + str(entry["wall_seconds"]) + " |")
    add("")
    add("## Paired comparisons (same tasks)")
    add("")
    add("| contrast | diff | 95% CI | p | n |")
    add("|---|---|---|---|---|")
    for name, diff in paired.items():
        add("| " + name + " | " + f"{diff['diff']:+.3f}" + " | ["
            + f"{diff['low']:+.3f}, {diff['high']:+.3f}" + "] | "
            + f"{diff['p']:.4f}" + " | " + str(diff["n"]) + " |")
    add("")
    add("## By output kind")
    add("")
    add("| output kind | n | " + " | ".join(arms) + " |")
    add("|---|---|" + "---|" * len(arms))
    for kind, entries in sorted(by_kind.items()):
        cells = []
        for arm in arms:
            entry = entries.get(arm)
            cells.append("-" if entry is None else
                         str(entry["solved"]) + "/" + str(entry["n"]))
        add("| " + kind + " | " + str(entries[arms[0]]["n"]) + " | "
            + " | ".join(cells) + " |")
    add("")
    add("## Where c2 failed")
    add("")
    if "c2" in results:
        failed = [row for row in results["c2"]["per_task"] if not row["solved"]]
        add("| task | reference (analysis only) | attempts |")
        add("|---|---|---|")
        for row in failed[:15]:
            add("| " + row["id"] + " | "
                + row["reference"].replace("|", "\\|") + " | "
                + str(row["attempts"]) + " |")
        if not failed:
            add("none")
    add("")
    add("## Method and limits")
    add("")
    add("- Composition tasks chain two validated documented calls; the "
        "reference is not verbatim in any docstring, so single-call retrieval "
        "cannot answer it.")
    add("- c1 and c2 share a fixed pool and budget; c1 shuffles depth-2 "
        "compositions, c2 orders them by documented io-kind chains.")
    add("- The doc prior still reads the same corpus the tasks were mined "
        "from; this measures prior-guided composition search, not general "
        "program synthesis.")
    add("- Only " + str(len(tasks)) + " sealed tasks: the CI is wide. This is "
        "the first composition reading, not a capability claim.")
    add("")
    (out / "eval_compose.md").write_text("\n".join(lines) + "\n",
                                         encoding="utf-8")

    print()
    for arm in arms:
        entry = results[arm]
        print(f"{arm}: {entry['solved']}/{entry['n']} = {entry['rate']:.3f} "
              f"[{entry['ci_low']:.3f}, {entry['ci_high']:.3f}]  "
              f"attempts {entry['mean_attempts']:.1f}")
    if "c2-c1" in paired:
        diff = paired["c2-c1"]
        print(f"c2-c1: {diff['diff']:+.3f} [{diff['low']:+.3f}, "
              f"{diff['high']:+.3f}] p={diff['p']:.4f}")
    print(f"wrote {out / 'eval_compose.json'}")
    print(f"wrote {out / 'eval_compose.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
