"""D10 - corpus curation: admit modules and cards by measured quality.

The v2 growth wave added cards but dropped the validation gate to 0.771 and
broke the shape prior.  This script builds a curated corpus from a source
corpus by two rules measured on the source census:

    module pass rate  >= --module-min
    card pass rate    >= --card-min   (validated / counted examples on the card)

then writes cards.jsonl plus a census-compatible summary for comparison.

    python -m experiments.doc_curate --source runs/docs_v2 --out runs/docs_v3
"""
from __future__ import annotations

import argparse
import hashlib
import json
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


def _card_rate(card: Card) -> float:
    counted = card.counted_count()
    return (card.validated_count() / counted) if counted else 0.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D10 corpus curation")
    parser.add_argument("--source", default="runs/docs_v2")
    parser.add_argument("--out", default="runs/docs_v3")
    parser.add_argument("--module-min", type=float, default=0.75)
    parser.add_argument("--card-min", type=float, default=0.5)
    parser.add_argument("--min-cards-per-module", type=int, default=3)
    args = parser.parse_args(argv)
    source = Path(args.source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    census = json.loads((source / "census.json").read_text(encoding="utf-8"))
    rows = census.get("module_rows", [])
    module_rate: dict[str, float] = {}
    module_cards: dict[str, int] = {}
    for row in rows:
        counted = row.get("examples_counted", 0)
        validated = row.get("examples_validated", 0)
        module_rate[row["module"]] = (validated / counted) if counted else 0.0
        module_cards[row["module"]] = row.get("cards_kept", 0)
    cards = [Card.from_dict(json.loads(line))
             for line in (source / "cards.jsonl").read_text(
                 encoding="utf-8").splitlines() if line.strip()]
    kept = []
    dropped_module = 0
    dropped_card = 0
    for card in cards:
        rate = module_rate.get(card.module, 0.0)
        if rate < args.module_min:
            dropped_module += 1
            continue
        if module_cards.get(card.module, 0) < args.min_cards_per_module:
            dropped_module += 1
            continue
        if _card_rate(card) < args.card_min:
            dropped_card += 1
            continue
        kept.append(card)
    with (out / "cards.jsonl").open("w", encoding="utf-8") as fh:
        for card in kept:
            fh.write(json.dumps(card.to_dict(), ensure_ascii=False) + "\n")

    packages: dict[str, dict[str, Any]] = {}
    module_rows: list[dict[str, Any]] = []
    for card in kept:
        entry = packages.setdefault(card.package, {
            "modules": 0, "module_failures": [], "cards_seen": 0,
            "cards_kept": 0, "cards_zero": 0, "examples_parsed": 0,
            "examples_counted": 0, "examples_validated": 0,
        })
        entry["cards_kept"] += 1
        entry["cards_seen"] += 1
        entry["examples_counted"] += card.counted_count()
        entry["examples_validated"] += card.validated_count()
    for row in rows:
        if module_rate.get(row["module"], 0.0) < args.module_min:
            continue
        module_rows.append(row)
    totals = {
        "cards_kept": len(kept),
        "cards_seen": len(cards),
        "examples_counted": sum(card.counted_count() for card in kept),
        "examples_validated": sum(card.validated_count() for card in kept),
    }
    rate = (totals["examples_validated"] / totals["examples_counted"]
            if totals["examples_counted"] else 0.0)
    gate = {
        "cards": {"need": 300, "got": totals["cards_kept"],
                  "pass": totals["cards_kept"] >= 300},
        "validated_examples": {"need": 1500,
                              "got": totals["examples_validated"],
                              "pass": totals["examples_validated"] >= 1500},
        "packages": {"need": 3, "got": len(packages),
                     "pass": len(packages) >= 3},
        "validation_pass_rate": {"need": 0.80, "got": round(rate, 4),
                                 "pass": rate >= 0.80},
    }
    gate["pass"] = all(check["pass"] for check in gate.values())
    curated_census = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_curate " + " ".join(sys.argv[1:]),
        "source": {"path": str(source),
                   "census_sha256": _sha256(source / "census.json")},
        "rules": {"module_min": args.module_min, "card_min": args.card_min,
                  "min_cards_per_module": args.min_cards_per_module},
        "packages": packages,
        "totals": totals,
        "module_rows": module_rows,
        "gate": gate,
        "dropped": {"module": dropped_module, "card": dropped_card},
        "runtime_seconds": 0.0,
    }
    (out / "census.json").write_text(
        json.dumps(curated_census, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Corpus curation (D10) - MEASURED", ""]
    lines.append("Source: " + str(source) + "; rules: module pass >= "
                 + str(args.module_min) + ", card pass >= " + str(args.card_min)
                 + ", >= " + str(args.min_cards_per_module) + " cards/module.")
    lines.append("")
    lines.append("| metric | value |")
    lines.append("|---|---|")
    lines.append("| source cards | " + str(len(cards)) + " |")
    lines.append("| kept cards | " + str(len(kept)) + " |")
    lines.append("| dropped by module rule | " + str(dropped_module) + " |")
    lines.append("| dropped by card rule | " + str(dropped_card) + " |")
    lines.append("| validated examples | " + str(totals["examples_validated"])
                 + " |")
    lines.append("| validation pass rate | " + f"{rate:.3f}" + " |")
    lines.append("| gate | " + ("PASS" if gate["pass"] else "FAIL") + " |")
    lines.append("")
    lines.append("## Packages")
    lines.append("")
    lines.append("| package | cards kept | examples validated |")
    lines.append("|---|---|---|")
    for name, stats in packages.items():
        lines.append("| " + name + " | " + str(stats["cards_kept"]) + " | "
                     + str(stats["examples_validated"]) + " |")
    lines.append("")
    (out / "curation.md").write_text("\n".join(lines) + "\n",
                                     encoding="utf-8")
    print(f"kept {len(kept)}/{len(cards)} cards, "
          f"{totals['examples_validated']} examples, rate {rate:.3f}, "
          f"gate {'PASS' if gate['pass'] else 'FAIL'}")
    print(f"wrote {out / 'cards.jsonl'}")
    return 0 if gate["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
