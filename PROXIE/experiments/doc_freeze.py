"""D1 - freeze the D0 corpus into an instrument card set.

The census (D0) is the supply measurement.  D1 starts by freezing what it
produced so later stages cannot silently retune the corpus:

    runs/docs/frozen.jsonl   cards with at least one validated example
    runs/docs/manifest.json  SHA-256, counts, versions, git state

If a manifest already exists, a re-run refuses when the frozen content
changes, unless --force is passed.  This is the same drift guard the code
benchmark uses.

Run:

    python -m experiments.doc_freeze --corpus runs/docs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from proxie.docs.cards import Card


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git(repo: Path, *args: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
    except Exception:
        return ""


def _package_counts(cards: list[Card]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for card in cards:
        entry = counts.setdefault(card.package, {"cards": 0, "examples": 0})
        entry["cards"] += 1
        entry["examples"] += card.validated_count()
    return counts


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D1 corpus freeze")
    parser.add_argument("--corpus", default="runs/docs", help="D0 output directory")
    parser.add_argument("--force", action="store_true",
                        help="overwrite a manifest whose frozen hash differs")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    corpus = Path(args.corpus)
    cards_path = corpus / "cards.jsonl"
    if not cards_path.exists():
        print(f"missing {cards_path}; run experiments.doc_census first",
              file=sys.stderr)
        return 2
    cards = []
    for line in cards_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            cards.append(Card.from_dict(json.loads(line)))
    kept = [card for card in cards if card.validated_examples()]
    dropped = len(cards) - len(kept)

    frozen_path = corpus / "frozen.jsonl"
    with frozen_path.open("w", encoding="utf-8") as fh:
        for card in kept:
            fh.write(json.dumps(card.to_dict(), ensure_ascii=False) + "\n")
    frozen_sha = _sha256(frozen_path)

    manifest_path = corpus / "manifest.json"
    if manifest_path.exists() and not args.force:
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        if previous.get("frozen", {}).get("sha256") != frozen_sha:
            print("refusing: frozen corpus drift from manifest; pass --force",
                  file=sys.stderr)
            return 3

    repo = Path(__file__).resolve().parents[2]
    manifest: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_freeze " + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "git": {
            "head": _git(repo, "rev-parse", "HEAD"),
            "dirty": bool(_git(repo, "status", "--porcelain")),
        },
        "source": {
            "path": str(cards_path),
            "sha256": _sha256(cards_path),
            "bytes": cards_path.stat().st_size,
        },
        "frozen": {
            "path": str(frozen_path),
            "sha256": frozen_sha,
            "bytes": frozen_path.stat().st_size,
            "cards": len(kept),
            "examples": sum(card.validated_count() for card in kept),
        },
        "source_cards": len(cards),
        "dropped_cards": dropped,
        "by_package": _package_counts(kept),
        "filter": "card.validated_count() >= 1 (undefined examples retained on the card)",
        "note": "task generation must treat counted=False examples as setup state, not supervision",
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"frozen  {len(kept)} cards, {manifest['frozen']['examples']} examples")
    print(f"dropped {dropped} cards with no validated example")
    print(f"sha256  {frozen_sha}")
    print(f"wrote   {frozen_path}")
    print(f"wrote   {manifest_path}")
    for package, counts in manifest["by_package"].items():
        print(f"  {package:12} cards {counts['cards']:4}  examples {counts['examples']:5}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
