"""Watch the documentation-grounded solver work, one attempt at a time.

    python -m experiments.doc_demo --corpus runs/docs --split sealed --arm b2
    python -m experiments.doc_demo --index 3 --arm b2
    python -m experiments.doc_demo --random --arm b1

The demo prints every executed candidate, its visible-pair score, and the
hidden-pair verdict.  It is deliberately not a leaderboard: it exists so the
search can be watched and debugged by eye.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

from proxie.docs.solve import (
    FAIL,
    build_candidates,
    card_prior,
    evaluate_expression,
    load_cards,
    module_namespace,
    order_candidates,
)
from proxie.docs.tasks import load_tasks
from proxie.docs.values import decode, value_key, value_key_text

_RESET = "\033[0m"
_DIM = "\033[2m"
_GREEN = "\033[32m"
_RED = "\033[31m"
_CYAN = "\033[36m"


def _paint(text: str, colour: str, enabled: bool) -> str:
    return colour + text + _RESET if enabled else text


def _short(text: str, limit: int = 96) -> str:
    text = text.replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 3] + "..."


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="watch the doc solver")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--tasks", default=None)
    parser.add_argument("--split", default="sealed",
                        choices=["sealed", "dev", "all"])
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--random", action="store_true")
    parser.add_argument("--arm", default="b2", choices=["b0", "b1", "b2"])
    parser.add_argument("--cap", type=int, default=120)
    parser.add_argument("--time-cap", type=float, default=15.0)
    parser.add_argument("--list", action="store_true",
                        help="list selectable tasks and exit")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    colour = sys.stdout.isatty()
    corpus = Path(args.corpus)
    tasks_path = Path(args.tasks) if args.tasks else corpus / "tasks.jsonl"
    cards = load_cards(corpus / "frozen.jsonl")
    tasks = load_tasks(tasks_path)
    if args.split != "all":
        tasks = [task for task in tasks if task.split == args.split]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2
    if args.list:
        for index, task in enumerate(tasks):
            print(index, task.id, task.module, task.reference)
        return 0
    if args.random:
        task = random.Random().choice(tasks)
    else:
        task = tasks[args.index % len(tasks)]

    candidates = build_candidates(cards)
    modules = module_namespace(cards)
    io_path = corpus / "card_io.json"
    io_map = None
    if io_path.exists():
        io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
    prior = card_prior(cards, io_map)

    print(_paint("TASK", _CYAN, colour), task.id,
          _paint("[" + task.split + "]", _DIM, colour), task.module)
    print(_paint("PROMPT", _DIM, colour),
          "learn one call from 3 visible pairs; 3 hidden pairs held out")
    for pair in task.visible:
        print("  " + pair.inp_kind.ljust(12) + _short(pair.inp, 74))
        print("  " + " " * 12 + _paint("->", _DIM, colour) + " "
              + pair.out_kind.ljust(12) + _short(pair.out, 74))
    print(_paint("SEARCH", _DIM, colour),
          f"arm {args.arm}, {len(candidates)} candidates, cap {args.cap}")
    print()

    import numpy as np
    value_ns = {"np": np, "array": np.array, "matrix": np.matrix}
    visible_values = [decode(pair.inp, value_ns) for pair in task.visible]
    hidden_values = [decode(pair.inp, value_ns) for pair in task.hidden]
    visible_keys = [value_key_text(pair.out) for pair in task.visible]
    hidden_keys = [value_key_text(pair.out) for pair in task.hidden]

    if args.arm == "b0":
        ordered = []
    else:
        ordered = order_candidates(candidates, args.arm, task, prior)
    started = time.perf_counter()
    attempts = 0
    solved = False
    for candidate in ordered:
        if attempts >= args.cap or time.perf_counter() - started > args.time_cap:
            break
        attempts += 1
        visible_ok = 0
        for value, key in zip(visible_values, visible_keys):
            result = evaluate_expression(candidate.expression, modules, value)
            if result is FAIL or value_key(result) != key:
                break
            visible_ok += 1
        verdict = (str(visible_ok) + "/" + str(len(visible_keys)) + " visible")
        if visible_ok != len(visible_keys):
            print(f"{attempts:>4}  " + _paint("fail", _RED, colour)
                  + "  " + _short(candidate.expression) + "  " + verdict)
            continue
        hidden_ok = 0
        for value, key in zip(hidden_values, hidden_keys):
            result = evaluate_expression(candidate.expression, modules, value)
            if result is FAIL or value_key(result) != key:
                break
            hidden_ok += 1
        if hidden_ok == len(hidden_keys):
            print(f"{attempts:>4}  " + _paint("PASS", _GREEN, colour)
                  + "  " + _short(candidate.expression) + "  "
                  + verdict + " -> hidden "
                  + str(hidden_ok) + "/" + str(len(hidden_keys)))
            solved = True
            break
        print(f"{attempts:>4}  " + _paint("fail", _RED, colour) + "  "
              + _short(candidate.expression) + "  " + verdict + " -> hidden "
              + str(hidden_ok) + "/" + str(len(hidden_keys)))

    elapsed = time.perf_counter() - started
    print()
    if solved:
        print(_paint("SOLVED", _GREEN, colour), "in", attempts, "attempts",
              f"({elapsed:.2f}s)")
    else:
        print(_paint("NOT SOLVED", _RED, colour), "after", attempts,
              "attempts", f"({elapsed:.2f}s)")
    print(_paint("reference", _DIM, colour), task.reference)
    return 0 if solved else 1


if __name__ == "__main__":
    raise SystemExit(main())
