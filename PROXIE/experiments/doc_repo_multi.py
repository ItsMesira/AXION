"""D11 - multi-fault repair bundle: two real faults, one repair session.

The same-function two-site design did not pan out: discovery across numpy
lib/_function_base_impl.py and _core/shape_base.py found no function where two
internal asanyarray sites are independently covered by test methods (site 61
of atleast_1d is covered, its loop site 67 is not; trapezoid's y-only site
does not fail any test).  So this harness takes two faults in *different*
functions/modules and repairs both in one session with a shared budget, each
fault checked against its own real test node.  Edits are independent; the
multi-fault aspect is the session and the budget, not a combination lock.

    python -m experiments.doc_repo_multi --corpus runs/docs
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from experiments.doc_repo import (
    FUNC_SRC,
    FUNC_TEST,
    SHAPE_SRC,
    SHAPE_TEST,
    _candidates,
    _find_test_node,
    _order,
    _run_node,
)
from proxie.docs.extract import Trace
from proxie.docs.repair_edit import find_call_sites, render_call, replace_span
from proxie.docs.solve import card_prior, load_cards

FAULTS = [
    {"source": SHAPE_SRC, "test": SHAPE_TEST,
     "module": "numpy._core.shape_base", "function": "atleast_1d",
     "callee": "asanyarray", "fault": "atleast_2d", "site": 0},
    {"source": FUNC_SRC, "test": FUNC_TEST,
     "module": "numpy.lib._function_base_impl", "function": "angle",
     "callee": "asanyarray", "fault": "np.atleast_2d", "site": 0},
    {"source": FUNC_SRC, "test": FUNC_TEST,
     "module": "numpy.lib._function_base_impl", "function": "diff",
     "callee": "asanyarray", "fault": "np.atleast_2d", "site": 0},
    {"source": FUNC_SRC, "test": FUNC_TEST,
     "module": "numpy.lib._function_base_impl", "function": "rot90",
     "callee": "asanyarray", "fault": "np.atleast_2d", "site": 0},
]


def _verified(cards, prior, fault):
    source: Path = fault["source"]
    sites = find_call_sites(source, fault["callee"], fault["function"])
    if not sites:
        return None
    index = int(fault.get("site", 0))
    site = sites[index] if index < len(sites) else sites[0]
    node = _find_test_node(fault["test"], fault["function"])
    if node is None:
        return None
    pristine = source.read_bytes()
    original = pristine.decode("utf-8")
    clean, _ = _run_node(fault["test"], node)
    if not clean:
        return None
    source.write_text(replace_span(original, site.start, site.end,
                                   render_call(fault["fault"], site.args)),
                      encoding="utf-8")
    broken, _ = _run_node(fault["test"], node)
    source.write_bytes(pristine)
    if broken:
        return None
    candidates = _candidates(cards, prior, fault["module"], len(site.args))
    return {"fault": fault, "site": site, "node": node,
            "pristine": pristine, "original": original,
            "candidates": candidates}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D11 multi-fault bundle")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    parser.add_argument("--count", type=int, default=2)
    parser.add_argument("--budget", type=int, default=40)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "repo_multi"
    out.mkdir(parents=True, exist_ok=True)
    trace = Trace(out / "multi.trace.log", stream=not args.quiet)
    cards = load_cards(corpus / "frozen.jsonl")
    prior = card_prior(cards)
    selected = []
    for fault in FAULTS:
        entry = _verified(cards, prior, fault)
        if entry is not None:
            selected.append(entry)
        if len(selected) >= args.count:
            break
    if len(selected) < args.count:
        print("could not verify enough faults", file=sys.stderr)
        return 2
    trace.event("START", "multi-bundle",
                ", ".join(entry["fault"]["function"] for entry in selected))

    arms = {}
    for arm in ("doc", "random"):
        # make sure all source files start pristine
        for entry in selected:
            entry["fault"]["source"].write_bytes(entry["pristine"])
        total_attempts = 0
        per_fault = []
        repaired_all = True
        for index, entry in enumerate(selected):
            source: Path = entry["fault"]["source"]
            site = entry["site"]
            node = entry["node"]
            ordered = _order(entry["candidates"], arm,
                             int(hash(entry["fault"]["function"] + arm))
                             & 0xFFFF)
            attempts = 0
            repaired = False
            for candidate in ordered[: args.budget]:
                attempts += 1
                total_attempts += 1
                patched = replace_span(entry["original"], site.start,
                                       site.end,
                                       render_call(candidate["text"],
                                                   site.args))
                source.write_text(patched, encoding="utf-8")
                passed, _ = _run_node(entry["fault"]["test"], node)
                if passed:
                    repaired = True
                    break
                source.write_bytes(entry["pristine"])
            per_fault.append({"function": entry["fault"]["function"],
                              "repaired": repaired, "attempts": attempts,
                              "found": candidate["text"] if repaired else ""})
            if not repaired:
                repaired_all = False
                break
        # final check: every fault's node passes simultaneously
        final_ok = all(_run_node(entry["fault"]["test"], entry["node"])[0]
                       for entry in selected) if repaired_all else False
        for entry in selected:
            entry["fault"]["source"].write_bytes(entry["pristine"])
        arms[arm] = {"repaired": final_ok, "attempts": total_attempts,
                     "per_fault": per_fault}
        trace.event("REPAIR", "bundle", arm + ": "
                    + ("repaired" if final_ok else "failed")
                    + f" in {total_attempts} attempts", ok=final_ok)

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_repo_multi "
                   + " ".join(sys.argv[1:]),
        "faults": [{"function": entry["fault"]["function"],
                    "module": entry["fault"]["module"],
                    "test": entry["node"]} for entry in selected],
        "budget_per_fault": args.budget,
        "arms": arms,
        "note": "same-function two-site partition was attempted and failed "
                "on numpy source; independent verified faults are bundled "
                "instead",
    }
    (out / "multi.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Multi-fault repair bundle (D11) - MEASURED", ""]
    lines.append("Two verified faults in different real numpy functions are "
                 "repaired in one session; each has its own test node, and "
                 "both must pass at the end.")
    lines.append("")
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("| arm | both repaired | total attempts | per fault |")
    lines.append("|---|---|---|---|")
    for arm, entry in arms.items():
        lines.append("| " + arm + " | " + str(entry["repaired"]) + " | "
                     + str(entry["attempts"]) + " | "
                     + str([(row["function"], row["attempts"])
                            for row in entry["per_fault"]]) + " |")
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- The same-function two-site design was tried first and "
                 "failed on discovery: numpy does not expose two internal "
                 "call sites in one function that test methods cover "
                 "independently (atleast_1d site 2 untested; trapezoid's "
                 "y-only site passes tests). That is a fact about test "
                 "coverage, not a harness limitation.")
    lines.append("- The bundle repairs two independent faults with a shared "
                 "budget; edits do not interact, so this is a session-level "
                 "multi-edit test, not a combination lock.")
    lines.append("")
    (out / "multi.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("multi-bundle: " + json.dumps(
        {arm: {"repaired": entry["repaired"],
               "attempts": entry["attempts"]}
         for arm, entry in arms.items()}))
    print(f"wrote {out / 'multi.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
