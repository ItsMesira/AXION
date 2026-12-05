"""Watch the depth-2 composition solver work, one attempt at a time.

    python -m experiments.doc_compose_demo --corpus runs/docs --split sealed --arm c2
    python -m experiments.doc_compose_demo --index 2 --arm c2
"""
from __future__ import annotations

import argparse
import json
import random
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

_RESET = "\033[0m"
_DIM = "\033[2m"
_GREEN = "\033[32m"
_RED = "\033[31m"
_CYAN = "\033[36m"


def _paint(text: str, colour: str, enabled: bool) -> str:
    return colour + text + _RESET if enabled else text


def _short(text: str, limit: int = 100) -> str:
    text = text.replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 3] + "..."


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="watch composition search")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--split", default="sealed",
                        choices=["sealed", "dev", "all"])
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--random", action="store_true")
    parser.add_argument("--arm", default="c2", choices=["c1", "c2"])
    parser.add_argument("--cap", type=int, default=300)
    parser.add_argument("--time-cap", type=float, default=25.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    colour = sys.stdout.isatty()
    corpus = Path(args.corpus)
    cards = load_cards(corpus / "frozen.jsonl")
    tasks = load_compose_tasks(corpus / "tasks_compose.jsonl")
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    task = random.Random().choice(tasks) if args.random else tasks[args.index % len(tasks)]
    io_map = None
    io_path = corpus / "card_io.json"
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)
    pool = build_compose_pool(cards, prior)
    modules = module_namespace(cards)

    print(_paint("TASK", _CYAN, colour), task.id,
          _paint("[" + task.split + "]", _DIM, colour), "composition")
    print(_paint("PROMPT", _DIM, colour),
          "learn a chained call from 3 visible pairs; 3 hidden held out")
    for pair in task.visible:
        print("  " + pair.inp_kind.ljust(14) + _short(pair.inp, 70))
        print("  " + " " * 14 + _paint("->", _DIM, colour) + " "
              + pair.out_kind.ljust(14) + _short(pair.out, 70))
    print(_paint("SEARCH", _DIM, colour),
          f"arm {args.arm}, {len(pool.combos)} compositions, cap {args.cap}")
    print()

    value_ns = value_namespace()
    visible_values = [decode(pair.inp, value_ns) for pair in task.visible]
    hidden_values = [decode(pair.inp, value_ns) for pair in task.hidden]
    visible_expected = [decode(pair.out, value_ns) for pair in task.visible]
    hidden_expected = [decode(pair.out, value_ns) for pair in task.hidden]
    ordered = order_compositions(pool, task, args.arm, args.cap)
    started = time.perf_counter()
    attempts = 0
    for i, j in ordered:
        if attempts >= args.cap or time.perf_counter() - started > args.time_cap:
            break
        attempts += 1
        expression = compose_expression(pool.inner[i], pool.outer[j])
        visible_ok = 0
        for value, expected in zip(visible_values, visible_expected):
            result = evaluate_expression(expression, modules, value)
            if result is FAIL or not values_equal(result, expected):
                break
            visible_ok += 1
        if visible_ok != len(visible_values):
            if attempts <= 12 or attempts % 50 == 0:
                print(f"{attempts:>4}  " + _paint("fail", _RED, colour) + "  "
                      + _short(expression) + f"  {visible_ok}/3 visible")
            continue
        hidden_ok = 0
        for value, expected in zip(hidden_values, hidden_expected):
            result = evaluate_expression(expression, modules, value)
            if result is FAIL or not values_equal(result, expected):
                break
            hidden_ok += 1
        if hidden_ok == len(hidden_values):
            print(f"{attempts:>4}  " + _paint("PASS", _GREEN, colour) + "  "
                  + _short(expression) + "  3/3 visible -> hidden 3/3")
            print()
            print(_paint("SOLVED", _GREEN, colour), "in", attempts,
                  "attempts", f"({time.perf_counter()-started:.2f}s)")
            print(_paint("reference", _DIM, colour), task.reference)
            return 0
        print(f"{attempts:>4}  " + _paint("fail", _RED, colour) + "  "
              + _short(expression) + f"  3/3 visible -> hidden {hidden_ok}/3")
    print()
    print(_paint("NOT SOLVED", _RED, colour), "after", attempts, "attempts")
    print(_paint("reference", _DIM, colour), task.reference)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
