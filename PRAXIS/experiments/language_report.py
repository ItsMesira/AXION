"""Generate and verify the PRAXIS language card (E6).

The card is the official, measured statement of what PRAXIS understands. It
is generated from a sealed ECT report, never hand-written: the release gate
compares the file with a fresh generation and fails on drift.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

FRAGMENT_VERSION = "1.0"
CARD_PATH = "docs/LANGUAGE_CARD.md"
SEALED_REPORT = "runs/english/v1-parse2/report.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wilson(passed: int, total: int) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    z = 1.959963984540054
    p = passed / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    spread = (z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
              / denom)
    return max(0.0, centre - spread), min(1.0, centre + spread)


def _rate(value: float) -> str:
    return format(value, ".3f")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def build_card(report: dict, report_path: Path) -> str:
    manifest = report["manifest"]
    metrics = report["metrics"]
    low, high = _wilson(metrics["pass"], metrics["n"])
    split = report.get("by_split", {})
    dev = split.get("dev", {})
    held = split.get("heldout", {})
    lines = [
        "# PRAXIS language card",
        "",
        "- Fragment: **v" + FRAGMENT_VERSION + "** (`docs/LANGUAGE.md`)",
        "- Instrument: **ECT " + str(manifest.get("version")) + "**, "
        + str(manifest.get("count")) + " prompts, 10 categories, "
        + "manifest `" + str(manifest.get("sha256")) + "`",
        "- Arm: `" + str(report.get("arm")) + "`; budget `"
        + json.dumps(report.get("budget", {}), sort_keys=True) + "`",
        "- Measured at: " + str(report.get("timestamp")),
        "- Evidence class: **measured** on a sealed instrument. The instrument",
        "  is agent-authored and owner-approved; it is **non-independent** (the",
        "  builder also wrote the prompts).",
        "",
        "## Understanding",
        "",
        "| metric | value |",
        "|---|---|",
        "| verified answers | **" + str(metrics["pass"]) + "/"
        + str(metrics["n"]) + " (" + _rate(metrics["pass_rate"]) + ")** |",
        "| 95% Wilson interval | [" + _rate(low) + ", " + _rate(high) + "] |",
        "| dev / heldout pass | " + str(dev.get("pass", 0)) + "/"
        + str(dev.get("n", 0)) + " / " + str(held.get("pass", 0)) + "/"
        + str(held.get("n", 0)) + " |",
        "| answers produced | " + str(metrics["produced"]) + " |",
        "| wrong answers | **" + str(metrics["answers_wrong"]) + "** |",
        "| false-answer rate | **" + _rate(metrics["false_answer_rate"])
        + "** |",
        "| clarified | " + str(metrics["clarify_pass"]) + "/"
        + str(metrics["clarify_n"]) + " |",
        "| refused | " + str(metrics["refuse_pass"]) + "/"
        + str(metrics["refuse_n"]) + " |",
        "| overreach | " + str(metrics["overreach"]) + " |",
        "",
        "## By category",
        "",
        "| category | n | pass | pass% | wrong | miss | overreach |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, summary in report.get("by_category", {}).items():
        lines.append("| " + name + " | " + str(summary["n"]) + " | "
                     + str(summary["pass"]) + " | "
                     + _rate(summary["pass_rate"]) + " | "
                     + str(summary["wrong"]) + " | "
                     + str(summary["miss"]) + " | "
                     + str(summary["overreach"]) + " |")
    lines += [
        "",
        "## Envelope",
        "",
        "The measured fragment is `docs/LANGUAGE.md` v" + FRAGMENT_VERSION + ":",
        "closed-world instructions, questions, multi-sentence tasks, rules,",
        "arithmetic word problems with given quantities, and unary finite-domain",
        "deduction. It is not open-domain English: no world knowledge, no",
        "translation, no free prose, no model in the runtime path. Every verified",
        "answer was executed; ambiguity asks one question and out-of-fragment",
        "requests are refused with a named boundary.",
        "",
        "## Known limits",
        "",
        "- The instrument is non-independent; a fresh human-authored test would",
        "  be stronger evidence.",
        "- ECT v1 prompts were authored and probe-checked against the language",
        "  parser, so this measurement is an upper bound rather than blind",
        "  generalization evidence.",
        "- The sealed measurement uses the agent-authored ECT v1; the visible",
        "  development instrument (ECT v0) scored higher and must not be quoted.",
        "- Learned vocabulary (E5) is verified but not exercised by this card.",
        "- Word problems and deduction are closed-world and small-sample; treat",
        "  per-category rates as development estimates.",
        "",
        "## Provenance",
        "",
        "- Report: `" + _display(report_path) + "`",
        "  sha256 `" + _sha256(report_path) + "`",
        "- Instrument manifest: `tests/english/" + str(manifest.get("version"))
        + "/manifest.json` sha256 `" + str(manifest.get("sha256")) + "`",
        "- Command: `" + str(report.get("command", "")) + "`",
        "- Generated by `python -m experiments.language_report`; the release",
        "  gate fails if this file drifts from the report.",
        "",
    ]
    return chr(10).join(lines)


def check_card(card_path: str | Path, report_path: str | Path) -> tuple[bool, str]:
    card = Path(card_path)
    report = Path(report_path)
    if not report.is_file():
        return False, "sealed report missing: " + str(report)
    if not card.is_file():
        return False, "language card missing: " + str(card)
    expected = build_card(json.loads(report.read_text(encoding="utf-8")), report)
    actual = card.read_text(encoding="utf-8")
    if expected != actual:
        return False, "language card is stale (regenerate from the sealed report)"
    return True, "language card matches the sealed report"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m experiments.language_report")
    parser.add_argument("--report", default=SEALED_REPORT)
    parser.add_argument("--out", default=CARD_PATH)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    if args.check:
        ok, message = check_card(args.out, args.report)
        print(message)
        return 0 if ok else 1
    report_path = Path(args.report)
    if not report_path.is_file():
        print("missing report: " + str(report_path), file=sys.stderr)
        return 2
    report = json.loads(report_path.read_text(encoding="utf-8"))
    card = build_card(report, report_path)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(card, encoding="utf-8")
    print("wrote " + str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
