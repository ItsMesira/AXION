"""D4b-scan - discover argument-order repair sites across numpy modules.

Scans numpy source/test pairs for documented calls where the documented
signature uniquely identifies the argument order (the original order is the
only permutation with the maximum parameter-name match).  Each discovered
site is faulted by swapping arguments until the repo test node breaks, then
repaired by the doc-order arm vs a random arm over the same permutations.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import itertools
import json
import random
import sys
import time
from pathlib import Path

from experiments.doc_repo_argswap import (
    NUMPY_ROOT,
    _doc_order,
    _find_test_node,
    _resolve_card,
    _run_node,
)
from proxie.docs.extract import Trace
from proxie.docs.repair_edit import find_call_sites, render_call, replace_span
from proxie.docs.solve import load_cards


def _module_pairs() -> list[tuple[Path, Path, str]]:
    pairs: list[tuple[Path, Path, str]] = []
    for source in sorted((NUMPY_ROOT / "numpy" / "lib").glob("*.py")):
        stem = source.stem.replace("_impl", "")
        test = NUMPY_ROOT / "numpy" / "lib" / "tests" / ("test_" + stem + ".py")
        if test.exists():
            pairs.append((source, test, "numpy.lib." + source.stem))
    for source in sorted((NUMPY_ROOT / "numpy" / "_core").glob("*.py")):
        test = (NUMPY_ROOT / "numpy" / "_core" / "tests"
                / ("test_" + source.stem + ".py"))
        if test.exists():
            pairs.append((source, test, "numpy._core." + source.stem))
    return pairs


def _discover(cards: dict, limit: int) -> list[dict]:
    found: list[dict] = []
    for source, test, module_name in _module_pairs():
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        text = source.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        parents: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node

        def enclosing(node: ast.AST) -> str:
            current = node
            while current in parents:
                current = parents[current]
                if isinstance(current, ast.FunctionDef):
                    return current.name
            return ""

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or node.keywords:
                continue
            if len(node.args) < 2 or len(node.args) > 3:
                continue
            func = node.func
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            else:
                continue
            card = _resolve_card(module_name, name, cards)
            if card is None:
                continue
            args = [ast.get_source_segment(text, arg) for arg in node.args]
            if any(arg is None for arg in args):
                continue
            if not all(arg.isidentifier() for arg in args):
                continue
            if len(set(args)) != len(args):
                continue
            params = [p["name"] for p in card.params]
            if len(params) < len(args):
                continue

            def score(perm: tuple[int, ...]) -> int:
                return sum(1 for i, index in enumerate(perm)
                           if args[index] == params[i])

            permutations = list(itertools.permutations(range(len(args))))
            identity = tuple(range(len(args)))
            best = score(identity)
            if best < 1 or best != max(score(p) for p in permutations):
                continue
            if sum(1 for p in permutations if score(p) == best) != 1:
                continue
            function = enclosing(node)
            if not function or function.startswith("_"):
                continue
            test_node = _find_test_node(test, function)
            if test_node is None:
                continue
            found.append({
                "source": source, "test": test, "module": module_name,
                "function": function, "callee": name,
                "lineno": node.lineno, "args": args,
                "params": [p["name"] for p in card.params],
                "card_id": card.id, "test_node": test_node,
            })
            if len(found) >= limit:
                return found
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D4b site scan")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "repo_argswap_scan"
    out.mkdir(parents=True, exist_ok=True)
    trace = Trace(out / "scan.trace.log", stream=not args.quiet)
    cards = {card.id: card for card in load_cards(corpus / "frozen.jsonl")}
    trace.event("START", "argswap-scan", str(len(cards)) + " cards")
    candidates = _discover(cards, args.limit)
    results = []
    for candidate in candidates:
        source: Path = candidate["source"]
        pristine = source.read_bytes()
        original = pristine.decode("utf-8")
        try:
            sites = find_call_sites(source, candidate["callee"],
                                    candidate["function"])
            if not sites:
                continue
            site = next((candidate_site for candidate_site in sites
                         if candidate_site.lineno == candidate["lineno"]),
                        sites[0])
            clean, _ = _run_node(candidate["test"], candidate["test_node"])
            if not clean:
                trace.event("SKIP", candidate["card_id"],
                            "clean fails", ok=False)
                continue
            fault_swap = None
            for first, second in itertools.combinations(
                    range(len(site.args)), 2):
                swapped = list(site.args)
                swapped[first], swapped[second] = (swapped[second],
                                                   swapped[first])
                source.write_text(
                    replace_span(original, site.start, site.end,
                                 render_call(candidate["callee"], swapped)),
                    encoding="utf-8")
                broken, _ = _run_node(candidate["test"],
                                      candidate["test_node"])
                source.write_bytes(pristine)
                if not broken:
                    fault_swap = (first, second)
                    break
            if fault_swap is None:
                trace.event("SKIP", candidate["card_id"],
                            "no breaking swap", ok=False)
                continue
            card = cards[candidate["card_id"]]
            permutations = list(itertools.permutations(range(len(site.args))))
            identity = tuple(range(len(site.args)))
            arms = {}
            for arm in ("doc", "random"):
                if arm == "doc":
                    ordered = _doc_order(card, site.args)
                else:
                    ordered = list(permutations)
                    random.Random(int(hash(candidate["card_id"])) & 0xFFFF
                                  ).shuffle(ordered)
                repaired = False
                attempts = 0
                for perm in ordered:
                    attempts += 1
                    candidate_args = [site.args[i] for i in perm]
                    if perm == identity:
                        source.write_bytes(pristine)
                    else:
                        source.write_text(
                            replace_span(original, site.start, site.end,
                                         render_call(candidate["callee"],
                                                     candidate_args)),
                            encoding="utf-8")
                    passed, _ = _run_node(candidate["test"],
                                          candidate["test_node"])
                    if passed:
                        repaired = True
                        break
                source.write_bytes(pristine)
                arms[arm] = {"repaired": repaired, "attempts": attempts}
                trace.event("REPAIR", candidate["card_id"],
                            f"{arm}: "
                            + ("repaired in " + str(attempts)
                               if repaired else "failed"),
                            ok=repaired)
            results.append({
                "id": candidate["function"] + "." + candidate["callee"],
                "module": candidate["module"],
                "args": site.args, "params": candidate["params"],
                "swap": list(fault_swap),
                "permutations": len(permutations),
                "test": candidate["test_node"],
                "arms": arms,
            })
        finally:
            source.write_bytes(pristine)

    n = len(results)
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_repo_argswap_scan "
                   + " ".join(sys.argv[1:]),
        "discovered": len(candidates),
        "faults": results,
        "n": n,
        "doc_repaired": sum(1 for row in results
                            if row["arms"]["doc"]["repaired"]),
        "random_repaired": sum(1 for row in results
                                if row["arms"]["random"]["repaired"]),
    }
    (out / "scan.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Argument-order repair - scanned sites (D4b) - MEASURED", ""]
    lines.append("    " + summary["command"])
    lines.append("")
    lines.append("| fault | args | documented params | perms | doc | random |")
    lines.append("|---|---|---|---|---|---|")
    for row in results:
        doc = row["arms"]["doc"]
        rnd = row["arms"]["random"]
        lines.append("| " + row["id"] + " | (" + ", ".join(row["args"])
                     + ") | (" + ", ".join(row["params"][:len(row["args"])])
                     + ") | " + str(row["permutations"]) + " | "
                     + ("1" if doc["repaired"] else "fail") + " | "
                     + ("repair in " + str(rnd["attempts"])
                        if rnd["repaired"] else "fail") + " |")
    lines.append("")
    lines.append("## Result")
    lines.append("")
    lines.append("doc " + str(summary["doc_repaired"]) + "/" + str(n)
                 + "; random " + str(summary["random_repaired"]) + "/"
                 + str(n) + ".")
    lines.append("")
    lines.append("Sites are auto-discovered where the documented signature "
                 "uniquely identifies the argument order; a fault counts only "
                 "if a swap breaks the repo's test node.")
    lines.append("")
    (out / "scan.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"discovered {len(candidates)}  faults {n}  "
          f"doc {summary['doc_repaired']}/{n}  "
          f"random {summary['random_repaired']}/{n}")
    for row in results:
        print(row["id"], row["args"], row["arms"])
    print(f"wrote {out / 'scan.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
