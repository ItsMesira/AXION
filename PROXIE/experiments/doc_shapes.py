"""D3e - annotate documented io pairs with value shapes.

The kind-only prior cannot tell a 1-D array from a 3-D array.  This annotator
re-executes each card's documented variable calls and records the observed
input and output shapes alongside the kinds, so a composition solver can
require an in-shape -> mid-shape -> out-shape chain.

    python -m experiments.doc_shapes --corpus runs/docs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from proxie.docs.cards import Card
from proxie.docs.tasks import card_io_shapes


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D3e shape annotation")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--quiet", action="store_true",
                        help="accepted for pipeline compatibility")
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    frozen = corpus / "frozen.jsonl"
    if not frozen.exists():
        print("missing frozen.jsonl", file=sys.stderr)
        return 2
    cards = [Card.from_dict(json.loads(line))
             for line in frozen.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    started = time.time()
    shape_map: dict[str, list[list]] = {}
    for card in cards:
        pairs = card_io_shapes(card)
        if pairs:
            shape_map[card.id] = [list(pair) for pair in pairs]
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_shapes " + " ".join(sys.argv[1:]),
        "source": {"path": str(frozen), "sha256": _sha256(frozen)},
        "cards": len(cards),
        "annotated": len(shape_map),
        "pairs": sum(len(value) for value in shape_map.values()),
        "runtime_seconds": round(time.time() - started, 1),
        "shapes": shape_map,
    }
    path = corpus / "card_shapes.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(f"annotated {len(shape_map)}/{len(cards)} cards, "
          f"{payload['pairs']} shape pairs, {payload['runtime_seconds']}s")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
