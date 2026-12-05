"""D7 - sandboxed candidate evaluation: lift the D3f execution ceiling.

D3f showed that an in-process 2000-attempt run aborts the interpreter.  This
harness runs each task's candidate search in a child process
(proxie.docs.worker).  If a candidate kills the child, the parent records the
crash, restarts the child past that attempt, and keeps going.

    python -m experiments.doc_safe_sweep --corpus runs/docs --max-cap 2000
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from proxie.docs.compose import load_compose_tasks
from proxie.docs.solve import load_cards


def _run_task_isolated(corpus: Path, task_id: str, cap: int,
                       timeout: float = 300.0) -> dict:
    attempts = 0
    skip = 0
    crashes: list[dict] = []
    solved = None
    last_expression = ""
    started = time.perf_counter()
    while attempts < cap and time.perf_counter() - started < timeout:
        proc = subprocess.Popen(
            [sys.executable, "-m", "proxie.docs.worker", str(corpus),
             task_id, str(cap), str(skip)],
            cwd=str(Path(__file__).resolve().parents[1]),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            assert proc.stdout is not None
            for line in proc.stdout:
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "attempt" in data:
                    attempts = max(attempts, int(data["attempt"]))
                    last_expression = data.get("expression", "")
                if "solved" in data:
                    solved = data["solved"]
            proc.wait(timeout=30)
        except Exception:
            proc.kill()
        if solved is not None:
            break
        if proc.returncode != 0:
            crashes.append({"attempt": attempts, "rc": proc.returncode,
                            "expression": last_expression})
            if attempts <= skip:
                break
            skip = attempts
            continue
        break
    return {"attempts": attempts, "solved": solved, "crashes": crashes,
            "seconds": round(time.perf_counter() - started, 2)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D7 sandboxed sweep")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--split", default="sealed")
    parser.add_argument("--max-cap", type=int, default=2000)
    parser.add_argument("--out", default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "eval_sandbox"
    out.mkdir(parents=True, exist_ok=True)
    cards = load_cards(corpus / "frozen.jsonl")
    del cards
    tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if args.limit:
        tasks = tasks[: args.limit]
    print(f"tasks {len(tasks)}  max-cap {args.max_cap}  isolated workers")
    rows = []
    started = time.time()
    for index, task in enumerate(tasks, start=1):
        result = _run_task_isolated(corpus, task.id, args.max_cap)
        result["id"] = task.id
        result["reference"] = task.reference
        rows.append(result)
        if result["crashes"]:
            print(f"  crash {task.id} at attempts "
                  f"{[crash['attempt'] for crash in result['crashes']]} "
                  f"rc {[crash['rc'] for crash in result['crashes']]}")
        if index % 10 == 0:
            solved = sum(1 for row in rows if row["solved"] is not None)
            print(f"  {index}/{len(tasks)} solved {solved}")
    caps = sorted({cap for cap in (250, 500, 1000, args.max_cap)
                   if cap <= args.max_cap})
    table = []
    for cap in caps:
        solved = sum(1 for row in rows
                     if row["solved"] is not None and row["solved"] <= cap)
        table.append({"cap": cap, "solved": solved, "n": len(rows),
                      "rate": solved / len(rows) if rows else 0.0})
    crashes = [{"id": row["id"], **crash} for row in rows
               for crash in row["crashes"]]
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_safe_sweep "
                   + " ".join(sys.argv[1:]),
        "max_cap": args.max_cap,
        "tasks": len(rows),
        "table": table,
        "crashes": crashes,
        "rows": rows,
        "runtime_seconds": round(time.time() - started, 1),
    }
    (out / "safe_sweep.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Sandboxed candidate sweep (D7) - MEASURED", ""]
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("| cap | solved | n | rate |")
    lines.append("|---|---|---|---|")
    for entry in table:
        lines.append("| " + str(entry["cap"]) + " | " + str(entry["solved"])
                     + " | " + str(entry["n"]) + " | "
                     + f"{entry['rate']:.3f}" + " |")
    lines.append("")
    lines.append("## Isolated crashes")
    lines.append("")
    if crashes:
        lines.append("| task | attempt | rc | expression |")
        lines.append("|---|---|---|---|")
        for crash in crashes:
            lines.append("| " + crash["id"] + " | " + str(crash["attempt"])
                         + " | " + str(crash["rc"]) + " | "
                         + str(crash.get("expression", ""))[:120]
                         .replace("|", "\\|") + " |")
        lines.append("")
        lines.append("Each crash killed only the child; the parent recorded "
                     "it and resumed past the attempt. This is the D3f "
                     "ceiling lifted.")
    else:
        lines.append("No interpreter crashes reached in this run.")
    lines.append("")
    (out / "safe_sweep.md").write_text("\n".join(lines) + "\n",
                                       encoding="utf-8")
    print()
    for entry in table:
        print(f"cap {entry['cap']:5}  {entry['solved']}/{entry['n']} "
              f"({entry['rate']:.3f})")
    print(f"crashes {len(crashes)}")
    print(f"wrote {out / 'safe_sweep.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
