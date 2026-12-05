"""D1c - annotate every frozen card with documented input/output kinds.

    python -m experiments.doc_annotate --corpus runs/docs

Writes runs/docs/card_io.json:

    {"card_id": [[input_kind, output_kind], ...], ...}

These pairs come from executing each card's own documented examples with a
variable argument.  They are the documentation prior the solver may use; the
task generator is not involved, so the split is not leaked into the prior.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from proxie.docs.cards import Card
from proxie.docs.extract import Trace
from proxie.docs.tasks import card_io_pairs


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D1c card io annotation")
    parser.add_argument("--corpus", default="runs/docs")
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
    trace = Trace(corpus / "annotate.trace.log", stream=not args.quiet)
    started = time.time()
    trace.event("START", "doc-annotate", str(len(cards)) + " cards")
    io_map: dict[str, list[list[str]]] = {}
    for index, card in enumerate(cards, start=1):
        pairs = card_io_pairs(card)
        if pairs:
            io_map[card.id] = [list(pair) for pair in pairs]
            trace.event("IO", card.id, str(len(pairs)) + " kinds")
        if index % 100 == 0:
            trace.event("PROGRESS", str(index) + " cards",
                        str(len(io_map)) + " annotated")
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_annotate " + " ".join(sys.argv[1:]),
        "source": {"path": str(frozen), "sha256": _sha256(frozen)},
        "cards": len(cards),
        "annotated": len(io_map),
        "pairs": sum(len(value) for value in io_map.values()),
        "io": io_map,
        "runtime_seconds": round(time.time() - started, 1),
    }
    path = corpus / "card_io.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    trace.event("SUMMARY", "annotated", str(len(io_map)) + "/" + str(len(cards)))
    print(f"annotated {len(io_map)}/{len(cards)} cards, "
          f"{payload['pairs']} kind pairs, {payload['runtime_seconds']}s")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
