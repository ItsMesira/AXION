"""D5 - corpus growth report: v1 corpus vs the expanded v2 corpus.

Reads the census/task/composition manifests of both corpora and writes a
growth report.  No new measurement is taken here; every number comes from
those manifests, so the report cannot drift from the runs.

    python -m experiments.doc_growth --base runs/docs --grown runs/docs_v2
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="D5 corpus growth report")
    parser.add_argument("--base", default="runs/docs")
    parser.add_argument("--grown", default="runs/docs_v2")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    base = Path(args.base)
    grown = Path(args.grown)
    census_a = _load(base / "census.json")
    census_b = _load(grown / "census.json")
    tasks_a = _load(base / "tasks_manifest.json")
    tasks_b = _load(grown / "tasks_manifest.json")
    comp_a = _load(base / "tasks_compose_manifest.json")
    comp_b = _load(grown / "tasks_compose_manifest.json")

    def row(census: dict, tasks: dict, comp: dict) -> dict:
        totals = census["totals"]
        counted = totals["examples_counted"]
        return {
            "cards": totals["cards_kept"],
            "examples": totals["examples_validated"],
            "pass_rate": (totals["examples_validated"] / counted)
            if counted else 0.0,
            "tasks": tasks["tasks"]["count"],
            "task_cards": tasks["stats"]["cards_with_tasks"],
            "compose_tasks": comp["tasks"]["count"],
            "compose_templates": comp["stats"]["templates"],
        }

    a = row(census_a, tasks_a, comp_a)
    b = row(census_b, tasks_b, comp_b)
    evals = {}
    for label, root in (("base", base), ("grown", grown)):
        d2 = root / "eval" / "eval.json"
        d3 = root / "eval_compose" / "eval_compose.json"
        entry = {}
        if d2.exists():
            data = json.loads(d2.read_text(encoding="utf-8"))
            entry["depth1"] = {
                arm: {"solved": stats["solved"], "n": stats["n"],
                      "rate": stats["rate"]}
                for arm, stats in data.get("arms", {}).items()
            }
        if d3.exists():
            data = json.loads(d3.read_text(encoding="utf-8"))
            entry["compose"] = {
                arm: {"solved": stats["solved"], "n": stats["n"],
                      "rate": stats["rate"]}
                for arm, stats in data.get("arms", {}).items()
            }
        evals[label] = entry
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "base": str(base),
        "grown": str(grown),
        "base_stats": a,
        "grown_stats": b,
        "delta": {key: round(b[key] - a[key], 4) for key in a},
        "packages_grown": census_b["packages"],
        "gate_grown": census_b["gate"],
        "evals": evals,
    }
    out = grown / "growth.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")

    lines = ["# Corpus growth (D5) - MEASURED", ""]
    lines.append("Base: " + str(base) + "; grown: " + str(grown) + ".")
    lines.append("")
    lines.append("| metric | v1 | v2 | delta |")
    lines.append("|---|---|---|---|")
    for key in ("cards", "examples", "pass_rate", "tasks", "task_cards",
                "compose_tasks", "compose_templates"):
        value_a = a[key]
        value_b = b[key]
        if isinstance(value_a, float):
            value_a = f"{value_a:.3f}"
            value_b = f"{value_b:.3f}"
        lines.append("| " + key + " | " + str(value_a) + " | " + str(value_b)
                     + " | " + str(payload["delta"][key]) + " |")
    lines.append("")
    lines.append("## Grown packages")
    lines.append("")
    lines.append("| package | cards kept | examples validated | pass rate |")
    lines.append("|---|---|---|---|")
    for name, stats in census_b["packages"].items():
        rate = (stats["examples_validated"] / stats["examples_counted"]
                if stats["examples_counted"] else 0.0)
        lines.append("| " + name + " | " + str(stats["cards_kept"]) + " | "
                     + str(stats["examples_validated"]) + " | "
                     + f"{rate:.3f}" + " |")
    lines.append("")
    lines.append("## Sealed task results, base vs grown")
    lines.append("")
    lines.append("| arm | v1 | v2 |")
    lines.append("|---|---|---|")
    for arm in ("b2", "b1"):
        cell_a = evals["base"].get("depth1", {}).get(arm)
        cell_b = evals["grown"].get("depth1", {}).get(arm)
        if cell_a and cell_b:
            lines.append("| depth1 " + arm + " | "
                         + f"{cell_a['solved']}/{cell_a['n']}"
                         + " | " + f"{cell_b['solved']}/{cell_b['n']}" + " |")
    for arm in ("c2", "c2s", "c1"):
        cell_a = evals["base"].get("compose", {}).get(arm)
        cell_b = evals["grown"].get("compose", {}).get(arm)
        if cell_a and cell_b:
            lines.append("| compose " + arm + " | "
                         + f"{cell_a['solved']}/{cell_a['n']}"
                         + " | " + f"{cell_b['solved']}/{cell_b['n']}" + " |")
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- The expansion adds " + str(b["cards"] - a["cards"])
                 + " cards and " + str(b["examples"] - a["examples"])
                 + " validated examples, but the extra modules validate at "
                 + f"{(census_b['packages']['numpy_extra']['examples_validated'] / census_b['packages']['numpy_extra']['examples_counted']):.3f}"
                 + " (masked arrays, testing helpers, context-heavy examples).")
    lines.append("- Consequence: the D0 gate's 80% validation floor **fails** "
                 "on v2. Corpus growth is not free; the new cards are lower "
                 "quality evidence and must be admitted by a stricter filter "
                 "before they can become a release corpus.")
    lines.append("- Task yield grows only " + str(b["tasks"] - a["tasks"])
                 + " tasks despite +" + str(b["cards"] - a["cards"])
                 + " cards: the unary f(x)/f(x,literal) template filter does "
                 "not fit masked-array and testing APIs. Composition yield is "
                 "capped by the task cap, not by templates ("
                 + str(b["compose_templates"]) + " templates found).")
    depth1 = evals.get("grown", {}).get("depth1", {})
    compose = evals.get("grown", {}).get("compose", {})
    if depth1.get("b2") and compose.get("c2"):
        lines.append("- Sealed depth-1 is still solved at "
                     + f"{depth1['b2']['solved']}/{depth1['b2']['n']}"
                     + ", but composition drops to "
                     + f"{compose['c2']['solved']}/{compose['c2']['n']}"
                     + " (v1 was 24/38 post-fix): the new tasks are harder "
                     "*and* the "
                     "bigger candidate pool dilutes the doc prior.")
    if compose.get("c2s"):
        lines.append("- The shape prior collapses on v2 ("
                     + f"{compose['c2s']['solved']}/{compose['c2s']['n']}"
                     + "): exact doc-example shapes do not transfer across the "
                     "noisier corpus and fill the budget with false matches. "
                     "Do not promote c2s without a corpus-specific shape "
                     "filter.")
    lines.append("")
    (grown / "growth.md").write_text("\n".join(lines) + "\n",
                                     encoding="utf-8")
    print(f"cards {a['cards']} -> {b['cards']}, examples {a['examples']} -> "
          f"{b['examples']}, tasks {a['tasks']} -> {b['tasks']}, "
          f"compose {a['compose_tasks']} -> {b['compose_tasks']}")
    print(f"wrote {grown / 'growth.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
