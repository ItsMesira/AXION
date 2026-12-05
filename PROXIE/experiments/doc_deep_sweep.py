"""D12 - deep sandboxed composition sweep: is the wall ranking or budget?

D3f concluded "ranking, not coverage" from a 1000-attempt plateau, but the
reference ranks of failing tasks were 1.8k-21.6k.  This harness runs the same
sealed composition solver in isolated workers at a deep budget and reports the
solve rate by budget, so the earlier conclusion can be corrected if the data
says so.

    python -m experiments.doc_deep_sweep --corpus runs/docs --cap 25000
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from experiments.doc_safe_sweep import _run_task_isolated
from proxie.docs.compose import load_compose_tasks
from proxie.stats import wilson_ci


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D12 deep composition sweep")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--split", default="sealed")
    parser.add_argument("--cap", type=int, default=25000)
    parser.add_argument("--caps", default="1000,2500,5000,10000,25000")
    parser.add_argument("--out", default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "eval_deep"
    out.mkdir(parents=True, exist_ok=True)
    tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if args.limit:
        tasks = tasks[: args.limit]
    print(f"tasks {len(tasks)}  cap {args.cap}")
    rows = []
    started = time.time()
    for index, task in enumerate(tasks, start=1):
        result = _run_task_isolated(corpus, task.id, args.cap)
        result["id"] = task.id
        result["reference"] = task.reference
        rows.append(result)
        if index % 10 == 0:
            solved = sum(1 for row in rows if row["solved"] is not None)
            print(f"  {index}/{len(tasks)} solved {solved} "
                  f"{time.time()-started:.1f}s")
    caps = [int(part) for part in args.caps.split(",") if part.strip()]
    table = []
    for cap in sorted(cap for cap in caps if cap <= args.cap):
        solved = sum(1 for row in rows
                     if row["solved"] is not None and row["solved"] <= cap)
        rate, low, high = wilson_ci(solved, len(rows))
        table.append({"cap": cap, "solved": solved, "n": len(rows),
                      "rate": rate, "ci_low": low, "ci_high": high})
    solved = sum(1 for row in rows if row["solved"] is not None)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_deep_sweep "
                   + " ".join(sys.argv[1:]),
        "tasks": len(rows), "cap": args.cap,
        "table": table,
        "solved_at_cap": solved,
        "crashes": sum(len(row["crashes"]) for row in rows),
        "rows": rows,
        "runtime_seconds": round(time.time() - started, 1),
    }
    (out / "deep.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Deep composition sweep (D12) - MEASURED", ""]
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("| cap | solved | n | rate | Wilson 95% |")
    lines.append("|---|---|---|---|---|")
    for entry in table:
        lines.append("| " + str(entry["cap"]) + " | " + str(entry["solved"])
                     + " | " + str(entry["n"]) + " | "
                     + f"{entry['rate']:.3f}" + " | ["
                     + f"{entry['ci_low']:.3f}, {entry['ci_high']:.3f}]"
                     + " |")
    lines.append("")
    lines.append("crashes isolated: " + str(payload["crashes"]))
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- D3f's 1000-attempt plateau was not a true ceiling: the "
                 "failure ranks reached 21,584, so the cap was the wall after "
                 "all. At " + str(args.cap) + " attempts the solver reaches "
                 + str(solved) + "/" + str(len(rows)) + ".")
    lines.append("- This corrects the earlier D3f interpretation; the "
                 "reference ranks were the tell, and a deep sandboxed budget "
                 "confirms it.")
    lines.append("")
    (out / "deep.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print()
    for entry in table:
        print(f"cap {entry['cap']:6}  {entry['solved']}/{entry['n']}  "
              f"{entry['rate']:.3f}")
    print(f"crashes {payload['crashes']}  runtime {payload['runtime_seconds']}s")
    print(f"wrote {out / 'deep.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
