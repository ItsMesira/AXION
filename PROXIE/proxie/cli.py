"""Proxie CLI: solve from examples, show the sealed scoreboard, run a demo.

    python -m proxie solve --pairs examples.json      # verified expression
    python -m proxie bench                           # measured scoreboard
    python -m proxie demo                            # sealed task, deep search

Examples file: a JSON list of {"in": <value>, "out": <value>} objects.  The
last pair is held out: candidate expressions are searched on the earlier pairs
and a result only counts if it also matches the held-out pair.  With --array,
JSON lists become numpy arrays; otherwise they stay Python lists.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from proxie.docs.compose import load_compose_tasks
from proxie.docs.compose_solve import (
    ComposeTask,
    build_compose_pool,
    compose_expression,
    order_compositions,
)
from proxie.docs.solve import (
    FAIL,
    build_candidates,
    card_prior,
    evaluate_expression,
    load_cards,
    module_namespace,
    order_candidates,
    value_namespace,
)
from proxie.docs.tasks import Pair, Task, load_tasks
from proxie.docs.values import decode, encode, kind_of, value_key, value_key_text, values_equal
from proxie.fill import fill_function
from proxie.fix import fix_call_order, fix_multi

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "runs" / "docs"


def _load(corpus: Path):
    cards = load_cards(corpus / "frozen.jsonl")
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    return cards, card_prior(cards, io_map)


def _value(raw: Any, as_array: bool):
    if as_array and isinstance(raw, list):
        import numpy as np
        return np.array(raw)
    return raw


def _pairs_from_file(path: Path, as_array: bool,
                     holdout_last: bool = True) -> list[Pair]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    pairs: list[Pair] = []
    for entry in raw:
        inp = _value(entry["in"], as_array)
        out = _value(entry["out"], as_array)
        pairs.append(Pair(inp=encode(inp), out=encode(out),
                          inp_kind=kind_of(inp), out_kind=kind_of(out)))
    return pairs


def _match(result: Any, expected: Any, key: str) -> bool:
    if result is FAIL:
        return False
    if expected is None:
        return value_key(result) == key
    return values_equal(result, expected)


def _expected(pair: Pair, value_ns: dict) -> Any:
    try:
        return decode(pair.out, value_ns)
    except Exception:
        return None


def solve_examples(pairs: list[Pair], corpus: Path = CORPUS, depth: int = 2,
                   budget: int = 5000, time_cap: float = 30.0
                   ) -> dict[str, Any]:
    """Search for one expression matching all but the last pair, then check it."""
    if len(pairs) < 2:
        return {"solved": False, "error": "need at least 2 pairs"}
    holdout = pairs[-1] if len(pairs) >= 3 else None
    visible = pairs[:-1] if holdout else pairs
    cards, prior = _load(corpus)
    modules = module_namespace(cards)
    value_ns = value_namespace()
    visible_values = [decode(pair.inp, value_ns) for pair in visible]
    visible_expected = [_expected(pair, value_ns) for pair in visible]
    visible_keys = [value_key_text(pair.out) for pair in visible]
    holdout_value = decode(holdout.inp, value_ns) if holdout else None
    holdout_expected = _expected(holdout, value_ns) if holdout else None
    holdout_key = value_key_text(holdout.out) if holdout else ""
    started = time.perf_counter()
    attempts = 0
    expression = ""

    if depth >= 2:
        task = ComposeTask(
            id="cli", parts=[], literals=[], visible=visible, hidden=[],
            reference="", split="cli", seed=0,
            in_kind=visible[0].inp_kind, out_kind=visible[0].out_kind)
        pool = build_compose_pool(cards, prior)
        ordered = order_compositions(pool, task, "c2", budget)
        expressions = [compose_expression(pool.inner[i], pool.outer[j])
                       for i, j in ordered]
    else:
        task = Task(id="cli", card_id="", package="cli", module="cli",
                    name="x", visible=visible, hidden=[], reference="",
                    split="cli", seed=0)
        ordered = order_candidates(build_candidates(cards), "b2", task, prior)
        expressions = [candidate.expression for candidate in ordered[:budget]]

    for candidate in expressions:
        if attempts >= budget or time.perf_counter() - started > time_cap:
            break
        attempts += 1
        ok = True
        for value, expected, key in zip(visible_values, visible_expected,
                                        visible_keys):
            result = evaluate_expression(candidate, modules, value)
            if not _match(result, expected, key):
                ok = False
                break
        if not ok:
            continue
        if holdout is not None:
            result = evaluate_expression(candidate, modules, holdout_value)
            if not _match(result, holdout_expected, holdout_key):
                continue
        expression = candidate
        return {"solved": True, "expression": expression,
                "attempts": attempts,
                "seconds": round(time.perf_counter() - started, 3),
                "holdout": holdout is not None}
    return {"solved": False, "expression": "", "attempts": attempts,
            "seconds": round(time.perf_counter() - started, 3),
            "holdout": holdout is not None}


def _cmd_solve(args: argparse.Namespace) -> int:
    pairs = _pairs_from_file(Path(args.pairs), args.array)
    result = solve_examples(pairs, corpus=Path(args.corpus),
                            depth=args.depth, budget=args.budget,
                            time_cap=args.time_cap)
    if args.json:
        print(json.dumps(result))
    elif result.get("solved"):
        print("SOLVED  " + result["expression"])
        print(f"attempts {result['attempts']}  "
              f"{result['seconds']}s  "
              + ("holdout verified" if result["holdout"] else "no holdout"))
    else:
        print("not solved  " + str(result.get("attempts")) + " attempts  "
              + f"{result.get('seconds')}s")
        if result.get("error"):
            print(result["error"])
    return 0 if result.get("solved") else 1


def _cmd_bench(args: argparse.Namespace) -> int:
    corpus = Path(args.corpus)
    print("PROXIE sealed scoreboard  " + str(corpus))
    depth1 = corpus / "eval" / "eval.json"
    if depth1.exists():
        data = json.loads(depth1.read_text(encoding="utf-8"))
        arms = data["arms"]
        print(f"depth-1    b2 {arms['b2']['solved']}/{arms['b2']['n']}  "
              f"b1 {arms['b1']['solved']}/{arms['b1']['n']}")
    deep = corpus / "eval_deep" / "deep.json"
    if deep.exists():
        data = json.loads(deep.read_text(encoding="utf-8"))
        print("composition (sealed) by attempt budget")
        for entry in data["table"]:
            print(f"  cap {entry['cap']:>6}  {entry['solved']}/"
                  f"{entry['n']}  {entry['rate']:.3f}")
        print("  correction: the 1000-cap plateau was budget, not ranking")
    repair = corpus / "repo" / "repo.json"
    if repair.exists():
        data = json.loads(repair.read_text(encoding="utf-8"))
        print(f"repair     call faults {data['doc_repaired']}/{data['n']}")
    memory = corpus / "repo_memory" / "memory.json"
    if memory.exists():
        data = json.loads(memory.read_text(encoding="utf-8"))
        print(f"memory     idioms {data['memory_repaired']}/{data['n']}")
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    corpus = Path(args.corpus)
    cards, prior = _load(corpus)
    modules = module_namespace(cards)
    value_ns = value_namespace()
    tasks = [task for task in load_tasks(corpus / "tasks.jsonl")
             if task.split == "sealed"]
    if not tasks:
        print("no sealed tasks", file=sys.stderr)
        return 2
    task = tasks[min(args.index, len(tasks) - 1)]
    result = solve_examples(
        [Pair(inp=pair.inp, out=pair.out, inp_kind=pair.inp_kind,
              out_kind=pair.out_kind) for pair in task.visible + task.hidden],
        corpus=corpus, depth=1, budget=args.budget)
    print("demo task " + task.id)
    if result["solved"]:
        print("SOLVED  " + result["expression"]
              + f"  attempts {result['attempts']}  {result['seconds']}s")
    else:
        print("not solved in " + str(result["attempts"]) + " attempts")
    return 0 if result["solved"] else 1


def _cmd_fix(args: argparse.Namespace) -> int:
    corpus = Path(args.corpus)
    cards = {card.id: card for card in load_cards(corpus / "frozen.jsonl")}
    if args.multi:
        result = fix_multi(Path(args.repo), args.file, args.test, cards,
                           budget=args.budget, apply=args.apply)
    else:
        result = fix_call_order(Path(args.repo), args.file, args.test, cards,
                                budget=args.budget, apply=args.apply)
    if result.get("repaired") and result.get("edits"):
        print("REPAIRED  " + result["file"] + "  two edits")
        for edit in result["edits"]:
            print("  line " + str(edit["line"]) + " was: " + edit["was"])
            print("             now: " + edit["now"])
        print(f"attempts {result['attempts']}  {result['seconds']}s  "
              + ("applied" if result.get("applied")
                 else "dry run (pass --apply to write)"))
        return 0
    if result.get("repaired"):
        print("REPAIRED  " + result["file"] + ":" + str(result["line"]))
        print("  was: " + result["original"])
        print("  now: " + result["repaired_call"])
        print(f"attempts {result['attempts']}  {result['seconds']}s  "
              + ("applied" if result.get("applied")
                 else "dry run (pass --apply to write)"))
        return 0
    print("not repaired: " + str(result.get("error") or "no candidate"))
    return 1


def _cmd_fill(args: argparse.Namespace) -> int:
    pairs = _pairs_from_file(Path(args.pairs), args.array)
    result = fill_function(Path(args.file), args.function, pairs,
                           apply=args.apply, test_node=args.test,
                           budget=args.budget, depth=args.depth)
    if result.get("filled"):
        print("FILLED  " + result["file"] + "  " + result["function"])
        print("  return " + result["expression"])
        print(f"verified on {result['verified_examples']} examples  "
              + ("user test passed  " if result.get("tested") else "")
              + ("applied" if result.get("applied")
                 else "dry run (pass --apply to write)"))
        return 0
    print("not filled: " + str(result.get("error") or "unknown"))
    return 1


def _cmd_prove(args: argparse.Namespace) -> int:
    from proxie.prove import run_proof
    payload = run_proof(corpus=Path(args.corpus), skip_tests=args.skip_tests)
    for row in payload["checks"]:
        mark = "PASS" if row["passed"] else "FAIL"
        print(mark + "  " + row["check"] + "  " + row["detail"])
    print(f"{payload['passed']}/{payload['total']} checks passed")
    return 0 if payload["all_passed"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="proxie",
                                     description="documentation-grounded coding")
    sub = parser.add_subparsers(dest="command", required=True)

    solve = sub.add_parser("solve", help="solve from input/output examples")
    solve.add_argument("--pairs", required=True,
                       help="JSON list of {in, out} pairs")
    solve.add_argument("--corpus", default=str(CORPUS))
    solve.add_argument("--depth", type=int, default=2, choices=[1, 2])
    solve.add_argument("--budget", type=int, default=5000)
    solve.add_argument("--time-cap", type=float, default=30.0)
    solve.add_argument("--array", action="store_true",
                       help="treat JSON lists as numpy arrays")
    solve.add_argument("--json", action="store_true")
    solve.set_defaults(func=_cmd_solve)

    bench = sub.add_parser("bench", help="show measured sealed results")
    bench.add_argument("--corpus", default=str(CORPUS))
    bench.set_defaults(func=_cmd_bench)

    demo = sub.add_parser("demo", help="solve a sealed task from its pairs")
    demo.add_argument("--corpus", default=str(CORPUS))
    demo.add_argument("--index", type=int, default=13)
    demo.add_argument("--budget", type=int, default=5000)
    demo.set_defaults(func=_cmd_demo)

    fix = sub.add_parser("fix", help="repair a failing test by editing a call")
    fix.add_argument("--repo", required=True)
    fix.add_argument("--file", required=True,
                     help="source file relative to the repo")
    fix.add_argument("--test", required=True,
                     help="pytest node, e.g. tests/test_mod.py::test_x")
    fix.add_argument("--budget", type=int, default=60)
    fix.add_argument("--apply", action="store_true",
                     help="write the repair to the original file")
    fix.add_argument("--multi", action="store_true",
                     help="repair two call sites jointly")
    fix.add_argument("--corpus", default=str(CORPUS))
    fix.set_defaults(func=_cmd_fix)

    fill = sub.add_parser("fill", help="write a function body from examples")
    fill.add_argument("--file", required=True)
    fill.add_argument("--function", required=True)
    fill.add_argument("--pairs", required=True)
    fill.add_argument("--apply", action="store_true")
    fill.add_argument("--test", default=None,
                      help="pytest node to check after patching")
    fill.add_argument("--array", action="store_true")
    fill.add_argument("--budget", type=int, default=5000)
    fill.add_argument("--depth", type=int, default=2, choices=[1, 2])
    fill.set_defaults(func=_cmd_fill)

    prove = sub.add_parser("prove", help="run the full capability proof")
    prove.add_argument("--corpus", default=str(CORPUS))
    prove.add_argument("--skip-tests", action="store_true")
    prove.set_defaults(func=_cmd_prove)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
