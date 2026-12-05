"""D3f - composition budget sweep and hard-task cause analysis.

Runs c2 (doc prior) and c1 (random) once up to a high attempt budget, records
the first solving attempt, and derives solve rates for a set of smaller caps.
For tasks still unsolved at the highest cap it computes the full c2 rank of the
reference composition and checks the reference directly, separating:

    prior failure   reference valid but ranked beyond the budget
    coverage gap    reference not in the candidate pool
    invalid task    reference does not pass its own hidden pairs

    python -m experiments.doc_budget_sweep --corpus runs/docs --split sealed
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from proxie.docs.compose import load_compose_tasks
from proxie.docs.compose_solve import (
    build_compose_pool,
    compose_expression,
    order_compositions,
)
from proxie.docs.solve import (
    FAIL,
    card_prior,
    evaluate_expression,
    load_cards,
    module_namespace,
    value_namespace,
)
from proxie.docs.values import decode, values_equal
from proxie.stats import wilson_ci


def _run_once(task, pool, arm, modules, max_cap):
    ordered = order_compositions(pool, task, arm, max_cap)
    value_ns = value_namespace()
    visible_values = [decode(pair.inp, value_ns) for pair in task.visible]
    hidden_values = [decode(pair.inp, value_ns) for pair in task.hidden]
    missing = object()

    def expected(pair):
        try:
            return decode(pair.out, value_ns)
        except Exception:
            return missing

    def match(result, want, key):
        if result is FAIL:
            return False
        if want is missing:
            return value_key(result) == key
        return values_equal(result, want)

    visible_expected = [expected(pair) for pair in task.visible]
    hidden_expected = [expected(pair) for pair in task.hidden]
    from proxie.docs.values import value_key, value_key_text
    visible_keys = [value_key_text(pair.out) for pair in task.visible]
    hidden_keys = [value_key_text(pair.out) for pair in task.hidden]
    for attempt, (i, j) in enumerate(ordered, start=1):
        expression = compose_expression(pool.inner[i], pool.outer[j])
        ok = True
        for value, want, key in zip(visible_values, visible_expected,
                                    visible_keys):
            result = evaluate_expression(expression, modules, value)
            if not match(result, want, key):
                ok = False
                break
        if not ok:
            continue
        for value, want, key in zip(hidden_values, hidden_expected,
                                    hidden_keys):
            result = evaluate_expression(expression, modules, value)
            if not match(result, want, key):
                ok = False
                break
        if ok:
            return attempt, expression
    return None, ""


def _reference_check(task, modules):
    from proxie.docs.values import value_key, value_key_text
    value_ns = value_namespace()
    try:
        values = [decode(pair.inp, value_ns) for pair in task.visible]
        values += [decode(pair.inp, value_ns) for pair in task.hidden]
    except Exception:
        return False
    missing = object()

    def expected(pair):
        try:
            return decode(pair.out, value_ns)
        except Exception:
            return missing

    wants = [expected(pair) for pair in task.visible]
    wants += [expected(pair) for pair in task.hidden]
    keys = [value_key_text(pair.out) for pair in task.visible]
    keys += [value_key_text(pair.out) for pair in task.hidden]
    for value, want, key in zip(values, wants, keys):
        result = evaluate_expression(task.reference, modules, value)
        if result is FAIL:
            return False
        if want is missing:
            if value_key(result) != key:
                return False
        elif not values_equal(result, want):
            return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D3f budget sweep")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--split", default="sealed")
    parser.add_argument("--out", default=None)
    parser.add_argument("--max-cap", type=int, default=2000)
    parser.add_argument("--caps", default="250,500,1000,2000")
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "eval_budget"
    out.mkdir(parents=True, exist_ok=True)
    cards = load_cards(corpus / "frozen.jsonl")
    tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)
    modules = module_namespace(cards)
    pool = build_compose_pool(cards, prior)
    expression_index: dict[str, tuple[int, int]] = {}
    for i, inner in enumerate(pool.inner):
        for j, outer in enumerate(pool.outer):
            expression_index[compose_expression(inner, outer)] = (i, j)
    caps = [int(part) for part in args.caps.split(",") if part.strip()]
    caps = [cap for cap in caps if cap <= args.max_cap]
    print(f"tasks {len(tasks)}  compositions {len(pool.combos)}  "
          f"max-cap {args.max_cap}")

    rows = []
    started = time.time()
    for arm in ("c2", "c1"):
        for index, task in enumerate(tasks, start=1):
            attempt, expression = _run_once(task, pool, arm, modules,
                                            args.max_cap)
            rows.append({"arm": arm, "id": task.id, "first_solve": attempt,
                         "expression": expression,
                         "reference": task.reference})
            if arm == "c2":
                reference_combo = expression_index.get(task.reference)
                reference_rank = None
                if reference_combo is not None:
                    full = order_compositions(pool, task, "c2",
                                              len(pool.combos))
                    try:
                        reference_rank = full.index(reference_combo) + 1
                    except ValueError:
                        reference_rank = None
            else:
                reference_combo = None
                reference_rank = None
            if attempt is None:
                rows[-1]["reference_in_pool"] = reference_combo is not None
                rows[-1]["reference_rank"] = reference_rank
                rows[-1]["reference_valid"] = _reference_check(task, modules)
            if index % 10 == 0:
                solved = sum(1 for row in rows
                             if row["arm"] == arm and row["first_solve"])
                print(f"  {arm} {index}/{len(tasks)} solved {solved}")
    by_arm: dict[str, list[dict]] = {"c2": [], "c1": []}
    for row in rows:
        by_arm[row["arm"]].append(row)

    table = []
    for cap in caps:
        entry = {"cap": cap}
        for arm in ("c2", "c1"):
            solved = sum(1 for row in by_arm[arm]
                         if row["first_solve"] is not None
                         and row["first_solve"] <= cap)
            rate, low, high = wilson_ci(solved, len(by_arm[arm]))
            entry[arm] = {"solved": solved, "n": len(by_arm[arm]),
                          "rate": rate, "ci_low": low, "ci_high": high}
        table.append(entry)

    unsolved = [row for row in by_arm["c2"] if row["first_solve"] is None]
    causes = {"prior_rank": 0, "coverage": 0, "invalid_reference": 0}
    for row in unsolved:
        if not row.get("reference_valid", False):
            causes["invalid_reference"] += 1
        elif not row.get("reference_in_pool", False):
            causes["coverage"] += 1
        else:
            causes["prior_rank"] += 1

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_budget_sweep "
                   + " ".join(sys.argv[1:]),
        "tasks": len(tasks),
        "max_cap": args.max_cap,
        "table": table,
        "unsolved_at_max": unsolved,
        "causes": causes,
        "runtime_seconds": round(time.time() - started, 1),
    }
    (out / "sweep.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines = ["# Composition budget sweep (D3f) - MEASURED", ""]
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("| cap | c2 solved | c2 rate | c1 solved | c1 rate |")
    lines.append("|---|---|---|---|---|")
    for entry in table:
        lines.append("| " + str(entry["cap"]) + " | "
                     + str(entry["c2"]["solved"]) + "/"
                     + str(entry["c2"]["n"]) + " | "
                     + f"{entry['c2']['rate']:.3f}" + " | "
                     + str(entry["c1"]["solved"]) + "/"
                     + str(entry["c1"]["n"]) + " | "
                     + f"{entry['c1']['rate']:.3f}" + " |")
    lines.append("")
    lines.append("## Unsolved at cap " + str(args.max_cap) + " (c2)")
    lines.append("")
    lines.append("| task | reference in pool | reference rank | reference valid |")
    lines.append("|---|---|---|---|")
    for row in unsolved:
        lines.append("| " + row["id"] + " | "
                     + ("yes" if row.get("reference_in_pool") else "no")
                     + " | " + str(row.get("reference_rank") or "-") + " | "
                     + ("yes" if row.get("reference_valid") else "no") + " |")
    lines.append("")
    lines.append("## Causes")
    lines.append("")
    lines.append("- prior rank failure: " + str(causes["prior_rank"]))
    lines.append("- reference not in pool: " + str(causes["coverage"]))
    lines.append("- reference invalid: " + str(causes["invalid_reference"]))
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- If c2 plateaus while the cap rises, the failures are "
                 "prior-ranking or coverage, not budget.")
    lines.append("- A valid reference ranked beyond the budget is a prior "
                 "failure; a reference missing from the pool is a coverage "
                 "failure; an invalid reference is a task-construction bug.")
    lines.append("")
    (out / "sweep.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print()
    for entry in table:
        print(f"cap {entry['cap']:5}  c2 {entry['c2']['solved']}/"
              f"{entry['c2']['n']} ({entry['c2']['rate']:.3f})  "
              f"c1 {entry['c1']['solved']}/{entry['c1']['n']} "
              f"({entry['c1']['rate']:.3f})")
    print("causes", causes)
    print(f"wrote {out / 'sweep.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
