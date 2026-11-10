#!/usr/bin/env python3
"""Field-by-field comparison of independent AXION-LGS E2 / E2b rerun reports
against the archived reports from 2026-11-09.

Excluded from payload comparison (per task spec): timestamps, elapsed seconds,
and path fields (interpreter/output_dir). Timing statistics that are recorded
inside the payload (per-seed train_seconds) are compared and reported
separately, not used to decide reproduction.

Everything else -- config, g0b per-seed rates/counts/mean_nodes, E2 training
rounds/op_order/macro_reprs/solved counts, all per-seed condition counts and
rates, summary, gain, oracle rate, decision/status/exit_code, and all artifact
hashes -- is compared exactly.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path("/Users/blue/Projects/AXION")
INDEP = ROOT / "review-output" / "independent-rerun"

PAIRS = {
    "E2": (
        ROOT / "phase2-output/phase2-g0b-e2-20261109T141741Z.json",
        INDEP / "e2-rerun/phase2-g0b-e2-20261110T000447Z.json",
    ),
    "E2b": (
        ROOT / "phase2-output/phase2-g0b-e2-20261109T141903Z.json",
        INDEP / "e2b-rerun/phase2-g0b-e2-20261110T000328Z.json",
    ),
}

# Exact dotted key paths excluded from payload comparison.
EXCLUDED = {
    "started_at_utc",
    "finished_at_utc",
    "elapsed_seconds",
    "authorization.output_dir",
    "authorization.interpreter",
}
# Collected as "timing fields" but not used for the match verdict.
TIMING = {"train_seconds"}


def flatten(node, prefix=""):
    out = {}
    if isinstance(node, dict):
        for key, value in node.items():
            path = f"{prefix}.{key}" if prefix else key
            out.update(flatten(value, path))
    elif isinstance(node, list):
        # Lists are compared as a single leaf (order/type-sensitive).
        out[prefix] = node
    else:
        out[prefix] = node
    return out


def classify(path):
    if path in EXCLUDED:
        return "excluded"
    leaf = path.rsplit(".", 1)[-1]
    if leaf in TIMING:
        return "timing"
    return "payload"


def compare(archived_path, rerun_path):
    archived = json.loads(archived_path.read_text())
    rerun = json.loads(rerun_path.read_text())
    fa, fr = flatten(archived), flatten(rerun)
    rows = []
    for path in sorted(set(fa) | set(fr)):
        cls = classify(path)
        av, rv = fa.get(path, "<MISSING>"), fr.get(path, "<MISSING>")
        rows.append((cls, path, av, rv, av == rv))
    return archived, rerun, rows


def main() -> int:
    overall_ok = True
    for name, (arch_path, rerun_path) in PAIRS.items():
        archived, rerun, rows = compare(arch_path, rerun_path)
        payload = [r for r in rows if r[0] == "payload"]
        timing = [r for r in rows if r[0] == "timing"]
        excluded = [r for r in rows if r[0] == "excluded"]
        mismatches = [r for r in payload if not r[4]]
        timing_diffs = [r for r in timing if not r[4]]

        print(f"\n{'=' * 78}\n{name}: independent rerun vs archived\n{'=' * 78}")
        print(f"  archived : {arch_path.name}")
        print(f"  rerun    : {rerun_path.name}")
        print(f"  payload leaf fields compared : {len(payload)}")
        print(f"  payload EXACT MATCH          : {len(payload) - len(mismatches)}/{len(payload)}")
        print(f"  payload mismatches            : {len(mismatches)}")
        print(f"  excluded (ts/paths) fields    : {len(excluded)}")
        print(f"  timing fields (train_seconds) : {len(timing)}  differing: {len(timing_diffs)}")

        # Artifact hashes explicitly (the frozen-provenance part).
        art_a = archived["artifacts"]
        art_r = rerun["artifacts"]
        print("\n  artifact hash comparison:")
        print(f"    pre_registration_sha256 match: "
              f"{art_a['pre_registration_sha256'] == art_r['pre_registration_sha256']} "
              f"({art_r['pre_registration_sha256']})")
        print(f"    manifest_sha256 match        : "
              f"{art_a['manifest_sha256'] == art_r['manifest_sha256']} "
              f"({art_r['manifest_sha256']})")
        code_ok = art_a["code_sha256"] == art_r["code_sha256"]
        print(f"    code_sha256 map match        : {code_ok} "
              f"({len(art_r['code_sha256'])} files)")
        print(f"    report hash block equals     : {art_a == art_r}")
        if not (code_ok and art_a == art_r):
            overall_ok = False

        # Headline numbers.
        def headline(rep):
            return {
                "status": rep["status"],
                "decision": rep["decision"],
                "g0b_plain": rep["g0b"]["plain_rate"],
                "g0b_oracle": rep["g0b"]["oracle_macro_rate"],
                "e2_rates": {k: v["solve_rate"] for k, v in rep["e2"]["summary"].items()},
                "gain": rep["e2"]["gain_c3_minus_c0"],
                "e2_exit": rep["e2"]["exit_code"],
            }

        ha, hr = headline(archived), headline(rerun)
        print("\n  headline:")
        for key in ha:
            flag = "OK " if ha[key] == hr[key] else "DIFF"
            print(f"    [{flag}] {key}: archived={ha[key]!r} rerun={hr[key]!r}")

        if mismatches:
            overall_ok = False
            print("\n  PAYLOAD MISMATCHES:")
            for cls, path, av, rv, _ in mismatches:
                print(f"    {path}:\n      archived={av!r}\n      rerun   ={rv!r}")
        else:
            print("\n  PAYLOAD: every non-excluded, non-timing field is byte-identical.")

        print("\n  timing-field values (excluded from verdict):")
        for cls, path, av, rv, same in timing:
            print(f"    {path}: archived={av!r} rerun={rv!r} {'SAME' if same else 'DIFF'}")
        print("\n  excluded field values:")
        for cls, path, av, rv, same in excluded:
            print(f"    {path}: archived={av!r}\n      rerun={rv!r}")

    print(f"\n{'=' * 78}")
    print("OVERALL PAYLOAD VERDICT:", "REPRODUCED (exact)" if overall_ok else "DIVERGENCE DETECTED")
    print("=" * 78)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
