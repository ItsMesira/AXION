"""D1c / D2 - sealed evaluation of the doc-grounded one-call arms.

    python -m experiments.doc_eval --corpus runs/docs --split sealed

Arms share one candidate set and one budget; they differ only in order:

    b0  identity predictor (output = input)
    b1  random candidate order (no documentation prior)
    b2  documentation prior: documented variable calls + documented output kind

Every candidate is executed against the visible pairs; only a visible-perfect
candidate is checked on the hidden pairs.  The reference expression is never
shown to an arm.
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

from proxie.docs.solve import (  # noqa: E402
    build_candidates,
    card_prior,
    load_cards,
    module_namespace,
    run_task,
)
from proxie.docs.tasks import load_tasks  # noqa: E402
from proxie.docs.values import coarse_kind  # noqa: E402
from proxie.stats import paired_bootstrap_diff, wilson_ci  # noqa: E402


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Doc-grounded arm evaluation")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--tasks", default=None)
    parser.add_argument("--split", default="sealed",
                        choices=["sealed", "dev", "all"])
    parser.add_argument("--arms", default="b0,b1,b2")
    parser.add_argument("--cap", type=int, default=120,
                        help="max candidate attempts per task")
    parser.add_argument("--time-cap", type=float, default=15.0,
                        help="max seconds per task")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", default=None)
    return parser.parse_args(argv)


def _summarise(per_task: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(per_task)
    solved = sum(1 for row in per_task if row["solved"])
    rate, low, high = wilson_ci(solved, n)
    attempts = [row["attempts"] for row in per_task if row["attempts"]]
    seconds = [row["seconds"] for row in per_task]
    return {
        "n": n,
        "solved": solved,
        "rate": rate,
        "ci_low": low,
        "ci_high": high,
        "mean_attempts": (sum(attempts) / len(attempts)) if attempts else 0.0,
        "mean_seconds": (sum(seconds) / len(seconds)) if seconds else 0.0,
        "per_task": per_task,
    }


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    corpus = Path(args.corpus)
    tasks_path = Path(args.tasks) if args.tasks else corpus / "tasks.jsonl"
    out = Path(args.out) if args.out else corpus / "eval"
    out.mkdir(parents=True, exist_ok=True)
    frozen_path = corpus / "frozen.jsonl"
    if not frozen_path.exists() or not tasks_path.exists():
        print("missing frozen.jsonl or tasks.jsonl; run doc_freeze and "
              "doc_tasks first", file=sys.stderr)
        return 2
    cards = load_cards(frozen_path)
    tasks = load_tasks(tasks_path)
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if args.limit:
        tasks = tasks[: args.limit]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    arms = [arm.strip() for arm in args.arms.split(",") if arm.strip()]
    candidates = build_candidates(cards)
    modules = module_namespace(cards)
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)
    print(f"tasks {len(tasks)}  candidates {len(candidates)}  "
          f"cap {args.cap}  time-cap {args.time_cap:g}s  arms {arms}")

    workdir = Path(tempfile.mkdtemp(prefix="praxis-doc-eval-"))
    previous = os.getcwd()
    results: dict[str, dict[str, Any]] = {}
    started = time.time()
    try:
        os.chdir(workdir)
        for arm in arms:
            per_task: list[dict[str, Any]] = []
            arm_started = time.perf_counter()
            for index, task in enumerate(tasks, start=1):
                result = run_task(task, candidates, arm, prior, modules,
                                  cap=args.cap, time_cap=args.time_cap)
                per_task.append({
                    "id": task.id,
                    "card_id": task.card_id,
                    "module": task.module,
                    "reference": task.reference,
                    "out_kind": coarse_kind(task.visible[0].out),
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
    for left, right in (("b2", "b1"), ("b2", "b0"), ("b1", "b0")):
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

    payload: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_eval " + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "split": args.split,
        "tasks": {"path": str(tasks_path), "sha256": _sha256(tasks_path),
                  "n": len(tasks)},
        "frozen": {"path": str(frozen_path), "sha256": _sha256(frozen_path)},
        "candidate_pool": len(candidates),
        "cap": args.cap,
        "time_cap": args.time_cap,
        "arms": results,
        "paired": paired,
        "by_kind": dict(by_kind),
        "wall_seconds": round(time.time() - started, 1),
    }
    (out / "eval.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines: list[str] = []
    add = lines.append
    add("# Doc-grounded one-call evaluation (D1c/D2) - MEASURED")
    add("")
    add("Generated " + payload["generated_at"] + " on split "
        + args.split + ".")
    add("")
    add("    " + payload["command"])
    add("")
    add("Frozen corpus card set: " + str(len(cards)) + " cards. Task set: "
        + str(len(tasks)) + " tasks (" + args.split + ").")
    add("Candidate pool: " + str(len(candidates))
        + " one-call expressions; budget " + str(args.cap)
        + " attempts and " + str(args.time_cap) + " s per task, identical "
        "across arms. The reference expression is never shown to an arm.")
    add("")
    add("## Overall")
    add("")
    add("| arm | solved | n | rate | Wilson 95% | mean attempts | mean s | wall s |")
    add("|---|---|---|---|---|---|---|---|")
    for arm in arms:
        entry = results[arm]
        add("| " + arm + " | " + str(entry["solved"]) + " | " + str(entry["n"])
            + " | " + f"{entry['rate']:.3f}" + " | ["
            + f"{entry['ci_low']:.3f}, {entry['ci_high']:.3f}" + "] | "
            + f"{entry['mean_attempts']:.1f}" + " | "
            + f"{entry['mean_seconds']:.2f}" + " | "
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
    header = "| output kind | n | " + " | ".join(arms) + " |"
    add(header)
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
    add("## Where b2 failed")
    add("")
    if "b2" in results:
        failed = [row for row in results["b2"]["per_task"] if not row["solved"]]
        add("| task | reference (analysis only) | attempts | module |")
        add("|---|---|---|---|")
        for row in failed[:15]:
            add("| " + row["id"] + " | " + row["reference"].replace("|", "\\|")
                + " | " + str(row["attempts"]) + " | " + row["module"] + " |")
        if not failed:
            add("none")
    add("")
    add("## Method and limits")
    add("")
    add("- Tasks are mined from validated doc examples of the frozen corpus: "
        "a single call f(x) or f(x, literal), six finite input/output pairs, "
        "three visible and three hidden.")
    add("- b1 and b2 use the same candidate pool and budget; b1 shuffles it "
        "(seeded per task), b2 orders it by documented output kind and by "
        "whether the card's docs demonstrate a variable call.")
    add("- A solved task means a candidate matched all visible and all hidden "
        "pairs under the canonical repr comparison; no model, no network.")
    add("- Only " + str(len(tasks)) + " sealed tasks exist: the CI is wide and "
        "the number is a first instrument reading, not a capability claim.")
    add("- Tasks are generated from the same corpus the prior reads, and the "
        "b2 io prior annotates the source card from the *same* documented "
        "example that produced the task. A perfect b2 reading is therefore "
        "retrieval under ideal docs, not generalization: it measures the "
        "search-space reduction documents buy, not reasoning.")
    add("- A composition or paraphrase instrument where the reference is not "
        "verbatim in the docs is D3, not this evaluation.")
    add("")
    (out / "eval.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print()
    for arm in arms:
        entry = results[arm]
        print(f"{arm}: {entry['solved']}/{entry['n']} = {entry['rate']:.3f} "
              f"[{entry['ci_low']:.3f}, {entry['ci_high']:.3f}]  "
              f"attempts {entry['mean_attempts']:.1f}")
    if "b2-b1" in paired:
        diff = paired["b2-b1"]
        print(f"b2-b1: {diff['diff']:+.3f} [{diff['low']:+.3f}, "
              f"{diff['high']:+.3f}] p={diff['p']:.4f}")
    print(f"wrote {out / 'eval.json'}")
    print(f"wrote {out / 'eval.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
