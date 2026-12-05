"""D1b - mine programming-by-example tasks from the frozen documentation cards.

    python -m experiments.doc_tasks --corpus runs/docs

Outputs under runs/docs/:

    tasks.jsonl          one task per line (visible/hidden pairs, reference)
    tasks_manifest.json  SHA-256, counts, git state, generator filters
    tasks.md             human report
    tasks.trace.log      per-card task events, streamed while it runs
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
from typing import Any

from proxie.docs.cards import Card
from proxie.docs.extract import Trace
from proxie.docs.tasks import build_tasks, save_tasks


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
    parser = argparse.ArgumentParser(description="D1b doc task generation")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--max-per-card", type=int, default=2)
    parser.add_argument("--limit-cards", type=int, default=None)
    parser.add_argument("--quiet", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    corpus = Path(args.corpus)
    frozen_path = corpus / "frozen.jsonl"
    if not frozen_path.exists():
        print(f"missing {frozen_path}; run experiments.doc_freeze first",
              file=sys.stderr)
        return 2
    cards = [Card.from_dict(json.loads(line))
             for line in frozen_path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    if args.limit_cards:
        cards = cards[: args.limit_cards]
    trace = Trace(corpus / "tasks.trace.log", stream=not args.quiet)
    started = time.time()
    trace.event("START", "doc-tasks",
                f"{len(cards)} frozen cards, max_per_card={args.max_per_card}")
    tasks, stats = build_tasks(cards, max_per_card=args.max_per_card, trace=trace)
    save_tasks(tasks, corpus / "tasks.jsonl")

    kinds = Counter((task.visible[0].inp_kind, task.visible[0].out_kind)
                    for task in tasks)
    packages = Counter(task.package for task in tasks)
    modules = Counter(task.module for task in tasks)
    splits = Counter(task.split for task in tasks)
    manifest: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_tasks " + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "git": {"head": _git(Path(__file__).resolve().parents[2],
                             "rev-parse", "HEAD"),
                "dirty": bool(_git(Path(__file__).resolve().parents[2],
                                   "status", "--porcelain"))},
        "source": {"frozen": str(frozen_path),
                   "sha256": _sha256(frozen_path)},
        "tasks": {"path": str(corpus / "tasks.jsonl"),
                  "sha256": _sha256(corpus / "tasks.jsonl"),
                  "count": len(tasks)},
        "stats": stats,
        "splits": dict(splits),
        "packages": dict(packages),
        "top_modules": modules.most_common(12),
        "kind_pairs": {" | ".join(pair): count
                       for pair, count in kinds.most_common(20)},
        "filter": "template f(x) or f(x, literal in values.LITERALS); "
                  "documented module callable only; 6 finite perturbed pairs",
        "split_rule": "sha1(card_id)[:8] % 3 == 0 -> sealed, else dev",
        "runtime_seconds": round(time.time() - started, 1),
    }
    (corpus / "tasks_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines = ["# Documentation tasks (D1b) - MEASURED", ""]
    lines.append("Generated " + manifest["generated_at"] + " from "
                 + str(len(cards)) + " frozen cards.")
    lines.append("")
    lines.append("Command:")
    lines.append("")
    lines.append("    " + manifest["command"])
    lines.append("")
    lines.append("## Yield")
    lines.append("")
    lines.append("| cards | cards with tasks | tasks | dev | sealed |")
    lines.append("|---|---|---|---|---|")
    lines.append("| " + str(stats["cards"]) + " | " + str(stats["cards_with_tasks"])
                 + " | " + str(len(tasks)) + " | " + str(splits.get("dev", 0))
                 + " | " + str(splits.get("sealed", 0)) + " |")
    lines.append("")
    lines.append("Task generation is deliberately narrow: a task exists only "
                 "when a validated doc example is a single call of the form "
                 "f(x) or f(x, literal), with one documented data variable that "
                 "can be perturbed into six finite pairs. Cards whose docs only "
                 "show literals, methods, multi-variable calls or setup-only "
                 "examples yield nothing. The low yield is a finding about how "
                 "docs are written, not a bug.")
    lines.append("")
    lines.append("## Kind pairs (input kind -> output kind)")
    lines.append("")
    lines.append("| pair | tasks |")
    lines.append("|---|---|")
    for pair, count in kinds.most_common(15):
        lines.append("| " + pair[0] + " -> " + pair[1] + " | " + str(count) + " |")
    lines.append("")
    lines.append("## Tasks by module")
    lines.append("")
    lines.append("| module | tasks |")
    lines.append("|---|---|")
    for module, count in modules.most_common(15):
        lines.append("| " + module + " | " + str(count) + " |")
    lines.append("")
    lines.append("## Files")
    lines.append("")
    for name in ("tasks.jsonl", "tasks_manifest.json", "tasks.trace.log"):
        lines.append("- " + name)
    lines.append("")
    (corpus / "tasks.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    trace.event("SUMMARY", "tasks", str(len(tasks)),
                ok=len(tasks) > 0)
    trace.event("SUMMARY", "yield", str(stats["cards_with_tasks"]) + "/"
                + str(stats["cards"]) + " cards")
    print()
    print(f"tasks {len(tasks)} from {stats['cards_with_tasks']}/"
          f"{stats['cards']} cards (dev {splits.get('dev',0)}, "
          f"sealed {splits.get('sealed',0)})")
    print(f"wrote {corpus / 'tasks.jsonl'}")
    print(f"wrote {corpus / 'tasks_manifest.json'}")
    print(f"wrote {corpus / 'tasks.md'}")
    return 0 if tasks else 1


if __name__ == "__main__":
    raise SystemExit(main())
