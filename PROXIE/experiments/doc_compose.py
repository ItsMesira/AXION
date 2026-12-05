"""D3a - mine composition tasks from documented calls.

    python -m experiments.doc_compose --corpus runs/docs

Outputs under runs/docs/:

    tasks_compose.jsonl          composition tasks
    tasks_compose_manifest.json  SHA-256, counts, git state
    tasks_compose.md             yield report
    compose.trace.log            per-composition events
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from proxie.docs.cards import Card
from proxie.docs.compose import build_compose_tasks, save_compose_tasks
from proxie.docs.extract import Trace


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git(repo: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(repo), *args],
                              capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:
        return ""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D3a composition task miner")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--max-tasks", type=int, default=120)
    parser.add_argument("--max-per-inner", type=int, default=2)
    parser.add_argument("--outer-tries", type=int, default=80)
    parser.add_argument("--quiet", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    corpus = Path(args.corpus)
    frozen = corpus / "frozen.jsonl"
    if not frozen.exists():
        print("missing frozen.jsonl; run doc_freeze first", file=sys.stderr)
        return 2
    cards = [Card.from_dict(json.loads(line))
             for line in frozen.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    trace = Trace(corpus / "compose.trace.log", stream=not args.quiet)
    started = time.time()
    trace.event("START", "doc-compose", str(len(cards)) + " cards")
    tasks, stats = build_compose_tasks(
        cards, max_tasks=args.max_tasks, max_per_inner=args.max_per_inner,
        outer_tries=args.outer_tries, trace=trace)
    path = corpus / "tasks_compose.jsonl"
    save_compose_tasks(tasks, path)
    splits = Counter(task.split for task in tasks)
    kind_pairs = Counter((task.in_kind, task.out_kind) for task in tasks)
    parts = Counter(tuple(task.parts) for task in tasks)
    manifest = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_compose " + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "git": {"head": _git(Path(__file__).resolve().parents[2],
                             "rev-parse", "HEAD")},
        "source": {"frozen": str(frozen), "sha256": _sha256(frozen)},
        "tasks": {"path": str(path), "sha256": _sha256(path),
                  "count": len(tasks)},
        "stats": stats,
        "splits": dict(splits),
        "kind_pairs": {" | ".join(pair): count
                       for pair, count in kind_pairs.most_common(20)},
        "top_parts": {" -> ".join(pair): count
                      for pair, count in parts.most_common(15)},
        "runtime_seconds": round(time.time() - started, 1),
        "filter": "outer documented call applied to a validated inner documented "
                  "call; six finite pairs; reference never appears verbatim in docs",
        "split_rule": "sha1(reference)[:8] % 3 == 0 -> sealed, else dev",
    }
    (corpus / "tasks_compose_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines = ["# Composition tasks (D3a) - MEASURED", ""]
    lines.append("Generated " + manifest["generated_at"] + " from "
                 + str(len(cards)) + " frozen cards.")
    lines.append("")
    lines.append("    " + manifest["command"])
    lines.append("")
    lines.append("## Yield")
    lines.append("")
    lines.append("| templates | tasks | dev | sealed |")
    lines.append("|---|---|---|---|")
    lines.append("| " + str(stats["templates"]) + " | " + str(len(tasks))
                 + " | " + str(splits.get("dev", 0)) + " | "
                 + str(splits.get("sealed", 0)) + " |")
    lines.append("")
    lines.append("A composition task chains two validated documented calls, "
                 "e.g. numpy.abs(numpy.rint(x)). The reference does not appear "
                 "verbatim in any docstring, so retrieving a single card is not "
                 "enough to solve it.")
    lines.append("")
    lines.append("## Kind pairs")
    lines.append("")
    lines.append("| in -> out | tasks |")
    lines.append("|---|---|")
    for pair, count in kind_pairs.most_common(15):
        lines.append("| " + pair[0] + " -> " + pair[1] + " | " + str(count) + " |")
    lines.append("")
    lines.append("## Top call pairs")
    lines.append("")
    lines.append("| inner -> outer | tasks |")
    lines.append("|---|---|")
    for pair, count in parts.most_common(15):
        lines.append("| " + pair[0] + " -> " + pair[1] + " | " + str(count) + " |")
    lines.append("")
    (corpus / "tasks_compose.md").write_text("\n".join(lines) + "\n",
                                             encoding="utf-8")
    trace.event("SUMMARY", "tasks", str(len(tasks)))
    print(f"templates {stats['templates']}  tasks {len(tasks)}  "
          f"dev {splits.get('dev',0)}  sealed {splits.get('sealed',0)}  "
          f"{manifest['runtime_seconds']}s")
    print(f"wrote {path}")
    print(f"wrote {corpus / 'tasks_compose_manifest.json'}")
    print(f"wrote {corpus / 'tasks_compose.md'}")
    return 0 if tasks else 1


if __name__ == "__main__":
    raise SystemExit(main())
