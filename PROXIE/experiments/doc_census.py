"""D0 - documentation census: extract cards, validate examples by execution.

This is corpus building, not a benchmark.  It answers one question: how much
executable documentation already exists on this machine, and how much of it
survives execution?

Run:

    python -m experiments.doc_census --out runs/docs
    python -m experiments.doc_census --out runs/docs --packages numpy --limit 20

Outputs under runs/docs/:

    cards.jsonl   kept cards (at least one validated, counted example)
    census.json   machine summary, per-package stats, gate check
    census.md     human-readable report
    trace.log     append-only event log, readable while it runs
"""
from __future__ import annotations

import argparse
import importlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

from proxie.docs import Trace, extract_module_cards, validate_cards

# Package label -> modules to walk.  The label is what the report counts as a
# package; modules are the unit of import and failure isolation.
PACKAGES: dict[str, list[str]] = {
    "numpy": ["numpy", "numpy.linalg", "numpy.fft", "numpy.random"],
    "stdlib": [
        "json", "textwrap", "shlex", "fnmatch", "glob", "string", "re",
        "pathlib", "csv", "datetime", "itertools", "functools", "collections",
        "urllib.parse", "dataclasses", "enum", "argparse", "configparser",
        "statistics", "fractions", "decimal", "pprint", "copy", "base64",
        "hashlib", "uuid", "struct", "tempfile", "os.path", "posixpath",
    ],
    "matplotlib": ["matplotlib", "matplotlib.pyplot"],
    # Corpus-growth wave: doctest-rich numpy submodules that are not in the
    # v1 walk.  Kept as a separate package label so a growth run can be
    # measured without rebuilding the v1 corpus.
    "numpy_extra": [
        "numpy.ma", "numpy.strings", "numpy.lib.recfunctions",
        "numpy.polynomial.polynomial", "numpy.polynomial.chebyshev",
        "numpy.lib.stride_tricks", "numpy.lib.array_utils",
        "numpy.testing", "numpy.exceptions",
    ],
}

GATE = {"cards": 300, "validated_examples": 1500, "packages": 3,
        "validation_pass_rate": 0.80}


def _new_stats() -> dict[str, Any]:
    return {
        "modules": 0,
        "module_failures": [],
        "cards_seen": 0,
        "cards_kept": 0,
        "cards_zero": 0,
        "examples_parsed": 0,
        "examples_counted": 0,
        "examples_validated": 0,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D0 documentation census")
    parser.add_argument("--out", default="runs/docs", help="output directory")
    parser.add_argument("--packages", default="numpy,stdlib,matplotlib",
                        help="comma-separated package labels")
    parser.add_argument("--limit", type=int, default=None,
                        help="max fresh cards per module (smoke runs)")
    parser.add_argument("--timeout", type=float, default=20.0,
                        help="per-card validation timeout in seconds")
    parser.add_argument("--jobs", type=int, default=8,
                        help="parallel validation subprocesses")
    parser.add_argument("--no-validate", action="store_true",
                        help="extract only; do not execute examples")
    parser.add_argument("--quiet", action="store_true",
                        help="write trace.log but do not stream events")
    return parser.parse_args(argv)


def _rate(validated: int, counted: int) -> float:
    return (validated / counted) if counted else 0.0


def _write_report(path: Path, census: dict[str, Any]) -> None:
    lines: list[str] = []
    add = lines.append
    add("# Documentation census (D0) - MEASURED")
    add("")
    add("Generated " + census["generated_at"] + " by:")
    add("")
    add("    " + census["command"])
    add("")
    add("This is a corpus census, not a benchmark. It measures how much "
        "documentation can be turned into executable evidence.")
    add("")
    add("## Environment")
    add("")
    add("    python    " + census["python"])
    add("    platform  " + census["platform"])
    for name, version in census["versions"].items():
        add("    " + name.ljust(9) + " " + (version or "(not installed)"))
    add("")
    add("## Gate (from PLAN_DOC_GROUNDED.md)")
    add("")
    add("| check | need | got | pass |")
    add("|---|---|---|---|")
    for key in ("cards", "validated_examples", "packages", "validation_pass_rate"):
        gate = census["gate"][key]
        got = gate["got"]
        if isinstance(got, float):
            got = f"{got:.3f}"
        add("| " + key + " | " + str(gate["need"]) + " | " + str(got)
            + " | " + ("PASS" if gate["pass"] else "FAIL") + " |")
    add("")
    if census["partial"]:
        add("**Partial run** (limit / no-validate set): the gate is printed "
            "for orientation only and is not the D0 result.")
        add("")
    add("## Corpus")
    add("")
    add("| package | modules | cards seen | cards kept | examples counted | validated | pass rate |")
    add("|---|---|---|---|---|---|---|")
    for name, stats in census["packages"].items():
        add("| " + name + " | " + str(stats["modules"]) + " | "
            + str(stats["cards_seen"]) + " | " + str(stats["cards_kept"]) + " | "
            + str(stats["examples_counted"]) + " | "
            + str(stats["examples_validated"]) + " | "
            + f"{_rate(stats['examples_validated'], stats['examples_counted']):.3f}"
            + " |")
    totals = census["totals"]
    add("| **total** | **" + str(totals["modules"]) + "** | **"
        + str(totals["cards_seen"]) + "** | **" + str(totals["cards_kept"])
        + "** | **" + str(totals["examples_counted"]) + "** | **"
        + str(totals["examples_validated"]) + "** | **"
        + f"{_rate(totals['examples_validated'], totals['examples_counted']):.3f}"
        + "** |")
    add("")
    add("## Yield by module (top 20 by validated examples)")
    add("")
    add("| module | cards kept | counted | validated |")
    add("|---|---|---|---|")
    rows = sorted(census["module_rows"],
                  key=lambda row: row["examples_validated"], reverse=True)
    for row in rows[:20]:
        add("| " + row["module"] + " | " + str(row["cards_kept"]) + " | "
            + str(row["examples_counted"]) + " | "
            + str(row["examples_validated"]) + " |")
    add("")
    add("## Sample cards")
    add("")
    for card in census["samples"]:
        add("### " + card["id"])
        add("")
        add("- package: " + card["package"] + "  kind: " + card["kind"])
        add("- signature: " + (card["signature"] or "(not introspectable)"))
        add("- summary: " + card["summary"])
        add("")
        for example in card["examples"]:
            add("    >>> " + example["source"].rstrip())
            if example["want"]:
                for want_line in example["want"].rstrip().splitlines():
                    add("    " + want_line)
        add("")
    add("## Method")
    add("")
    add("- Cards are extracted from public callables whose docstrings contain "
        "doctest examples; each card records signature, summary, raises, and "
        "examples with source line.")
    add("- Every example executes in a fresh subprocess: temp cwd, sockets "
        "disabled, MPLBACKEND=Agg, per-card timeout, examples run in order so "
        "doctest state carries.")
    add("- An example is counted when it has expected output, and validated "
        "only when the observed output matches under doctest ELLIPSIS.")
    add("- A card enters the corpus only if at least one counted example is "
        "validated; failed examples stay on the card as negative evidence.")
    add("")
    add("## What this is not")
    add("")
    add("- Not a skill measurement: nothing learned, nothing solved. Learning "
        "starts at D2.")
    add("- Not a curation pass: opaque one-liner examples and stale docs pass "
        "only if execution agrees with them.")
    add("- Supply (number of doctest lines) is an upper bound; this report is "
        "the validated yield.")
    add("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    trace = Trace(out / "trace.log", stream=not args.quiet)
    started = time.time()
    packages = [part.strip() for part in args.packages.split(",") if part.strip()]
    unknown = [name for name in packages if name not in PACKAGES]
    if unknown:
        print(f"unknown package labels: {unknown}; known: {sorted(PACKAGES)}",
              file=sys.stderr)
        return 2
    trace.event("START", "doc-census",
                f"python {sys.version.split()[0]} packages={','.join(packages)}")
    all_cards: list[Any] = []
    seen_ids: set[str] = set()
    package_stats: dict[str, dict[str, Any]] = {}
    module_rows: list[dict[str, Any]] = []

    for package in packages:
        stats = _new_stats()
        package_stats[package] = stats
        for module_name in PACKAGES[package]:
            try:
                module = importlib.import_module(module_name)
            except Exception as exc:
                stats["module_failures"].append({
                    "module": module_name,
                    "error": f"{type(exc).__name__}: {exc}",
                })
                trace.event("SKIP", module_name,
                            f"import failed: {type(exc).__name__}: {exc}",
                            ok=False)
                continue
            stats["modules"] += 1
            extracted = extract_module_cards(module, package)
            fresh = [card for card in extracted if card.id not in seen_ids]
            seen_ids.update(card.id for card in extracted)
            if args.limit is not None:
                fresh = fresh[: args.limit]
            parsed = sum(len(card.examples) for card in fresh)
            trace.event("EXTRACT", module.__name__,
                        f"{len(fresh)} cards, {parsed} examples")
            stats["cards_seen"] += len(fresh)
            stats["examples_parsed"] += parsed
            if args.no_validate:
                cards = fresh
                counted = 0
                validated = 0
            else:
                cards, run_stats = validate_cards(
                    fresh, trace=trace, timeout=args.timeout, jobs=args.jobs)
                counted = run_stats["counted"]
                validated = run_stats["validated"]
            kept = [card for card in cards if card.validated_examples()]
            stats["cards_kept"] += len(kept)
            stats["cards_zero"] += len(cards) - len(kept)
            stats["examples_counted"] += counted
            stats["examples_validated"] += validated
            module_rows.append({
                "package": package,
                "module": module.__name__,
                "cards_seen": len(cards),
                "cards_kept": len(kept),
                "examples_counted": counted,
                "examples_validated": validated,
            })
            trace.event("KEEP", module.__name__,
                        f"{len(kept)}/{len(cards)} cards, "
                        f"{validated}/{counted} examples")
            all_cards.extend(kept)

    totals = {
        "modules": sum(stats["modules"] for stats in package_stats.values()),
        "cards_seen": sum(stats["cards_seen"] for stats in package_stats.values()),
        "cards_kept": sum(stats["cards_kept"] for stats in package_stats.values()),
        "cards_zero": sum(stats["cards_zero"] for stats in package_stats.values()),
        "examples_parsed": sum(stats["examples_parsed"] for stats in package_stats.values()),
        "examples_counted": sum(stats["examples_counted"] for stats in package_stats.values()),
        "examples_validated": sum(stats["examples_validated"] for stats in package_stats.values()),
    }
    validation_rate = _rate(totals["examples_validated"], totals["examples_counted"])
    keeping_packages = sum(1 for stats in package_stats.values()
                           if stats["cards_kept"] > 0)
    partial = args.limit is not None or args.no_validate
    gate = {
        "cards": {"need": GATE["cards"], "got": totals["cards_kept"],
                  "pass": totals["cards_kept"] >= GATE["cards"]},
        "validated_examples": {
            "need": GATE["validated_examples"],
            "got": totals["examples_validated"],
            "pass": totals["examples_validated"] >= GATE["validated_examples"]},
        "packages": {"need": GATE["packages"], "got": keeping_packages,
                     "pass": keeping_packages >= GATE["packages"]},
        "validation_pass_rate": {
            "need": GATE["validation_pass_rate"],
            "got": round(validation_rate, 4),
            "pass": validation_rate >= GATE["validation_pass_rate"]},
    }
    gate["pass"] = all(check["pass"] for check in gate.values())

    versions: dict[str, str] = {}
    for module_name in ("numpy", "matplotlib"):
        try:
            versions[module_name] = str(importlib.import_module(module_name).__version__)
        except Exception:
            versions[module_name] = ""

    census: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_census " + " ".join(sys.argv[1:]),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "versions": versions,
        "partial": partial,
        "limits": {
            "limit_per_module": args.limit,
            "timeout_seconds": args.timeout,
            "jobs": args.jobs,
            "validated": not args.no_validate,
        },
        "packages": package_stats,
        "totals": totals,
        "module_rows": module_rows,
        "gate": gate,
        "runtime_seconds": round(time.time() - started, 1),
        "samples": [card.to_dict() for card in all_cards[:6]],
    }
    cards_path = out / "cards.jsonl"
    with cards_path.open("w", encoding="utf-8") as fh:
        for card in all_cards:
            fh.write(json.dumps(card.to_dict(), ensure_ascii=False) + "\n")
    (out / "census.json").write_text(
        json.dumps(census, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _write_report(out / "census.md", census)

    trace.event("SUMMARY", "cards kept", str(totals["cards_kept"]))
    trace.event("SUMMARY", "examples",
                f"{totals['examples_validated']} validated / "
                f"{totals['examples_counted']} counted "
                f"({validation_rate:.1%})")
    trace.event("GATE", "D0", "PASS" if gate["pass"] else "FAIL",
                ok=gate["pass"])
    print()
    print(f"wrote {cards_path}")
    print(f"wrote {out / 'census.json'}")
    print(f"wrote {out / 'census.md'}")
    print(f"wrote {out / 'trace.log'}")
    print(f"D0 gate: {'PASS' if gate['pass'] else 'FAIL'} "
          f"(cards {totals['cards_kept']}/{GATE['cards']}, "
          f"validated examples {totals['examples_validated']}/"
          f"{GATE['validated_examples']}, "
          f"packages {keeping_packages}/{GATE['packages']}, "
          f"pass rate {validation_rate:.3f}/{GATE['validation_pass_rate']:.2f})")
    if partial:
        print("note: partial run (--limit/--no-validate); gate is provisional")
    return 0 if gate["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
