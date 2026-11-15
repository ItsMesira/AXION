#!/usr/bin/env python3
"""Instrument characterisation only — no hypothesis, no gate, no eval seeds.

Measures, on dev seeds, how many evaluations BFS/random/oracle need to solve
targets of each size, and how many unique behaviours exist near that budget.
Purpose: quantify why four probe designs could not create a discriminating
regime.
"""
import json, random, statistics, probe_v4 as P

DEV = []
for s in (43001, 43002, 43003, 43004, 43005, 43006, 43007, 43008, 43009, 43010, 43011, 43012):
    DEV.append(P.gen_tasks(s, 1, P.EVAL_K, P.EVAL_M)[0])

rows = []
for i, (xs, ys, tgt) in enumerate(DEV):
    size = len(tgt[0]) + 1 + len(tgt[2])
    out = {"size": size}
    for arm in ("S", "R", "O"):
        ok, ev, ex = P.search(xs, ys, arm, 20000, tgt, seed=i)
        out[arm] = {"solved": ok, "evals": ev}
    rows.append(out)

def med(key):
    v = [r[key]["evals"] for r in rows if r[key]["solved"]]
    return int(statistics.median(v)) if v else None

summary = {
    "dev_tasks": len(rows),
    "by_size": {str(s): sum(1 for r in rows if r["size"] == s) for s in sorted({r["size"] for r in rows})},
    "solved_rate_at_20k": {a: round(sum(1 for r in rows if r[a]["solved"]) / len(rows), 3) for a in ("S", "R", "O")},
    "median_evals_to_solve": {a: med(a) for a in ("S", "R", "O")},
    "max_evals_to_solve_S": max((r["S"]["evals"] for r in rows if r["S"]["solved"]), default=None),
    "rows": rows,
}
print(json.dumps(summary, indent=2))
with open("output/diagnose-space.json", "w") as fh:
    json.dump(summary, fh, indent=2)
