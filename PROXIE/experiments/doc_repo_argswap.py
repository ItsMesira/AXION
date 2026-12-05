"""D4b - argument-order repair: the fault class where doc signatures help.

A documented call inside real numpy source has two arguments swapped.  The
repo's test node is the oracle.  Repair candidates are permutations of the
same argument expressions:

    doc     permutations ordered by the documented signature: how many
            argument names match the parameter names at each position
    random  the same permutations, shuffled per fault

This is the first D4 fault class where the documentation (the signature) has
information the test oracle does not: it tells you which order is expected.
"""
from __future__ import annotations

import argparse
import importlib
import itertools
import json
import os
import random
import sys
import time
from pathlib import Path

from proxie.docs.extract import Trace
from proxie.docs.repair_edit import find_call_sites, render_call, replace_span
from proxie.docs.solve import load_cards

NUMPY_ROOT = Path("/tmp/npd4")

TARGETS = [
    {
        "module": "numpy.lib._polynomial_impl",
        "source": NUMPY_ROOT / "numpy" / "lib" / "_polynomial_impl.py",
        "test": NUMPY_ROOT / "numpy" / "lib" / "tests" / "test_polynomial.py",
        "faults": [
            {"id": "polyfit.vander", "function": "polyfit",
             "callee": "vander", "swap": [0, 1], "site": 0},
        ],
    },
    {
        "module": "numpy.lib._shape_base_impl",
        "source": NUMPY_ROOT / "numpy" / "lib" / "_shape_base_impl.py",
        "test": NUMPY_ROOT / "numpy" / "lib" / "tests" / "test_shape_base.py",
        "faults": [
            {"id": "split.array_split", "function": "split",
             "callee": "array_split", "swap": [0, 1], "site": 0},
            {"id": "kron.reshape", "function": "kron",
             "callee": "reshape", "swap": [0, 1], "site": 0},
            {"id": "apply_over_axes.expand_dims",
             "function": "apply_over_axes", "callee": "expand_dims",
             "swap": [0, 1], "site": 0},
        ],
    },
]


def _run_node(test_file: Path, node: str, timeout: float = 120.0
              ) -> tuple[bool, float]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(NUMPY_ROOT) + os.pathsep + "/tmp/hyp"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    started = time.perf_counter()
    try:
        proc = subprocess_run(test_file, node, env, timeout)
    except Exception:
        return False, time.perf_counter() - started
    return proc, time.perf_counter() - started


def subprocess_run(test_file: Path, node: str, env: dict[str, str],
                   timeout: float) -> bool:
    import subprocess
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(test_file) + "::" + node,
             "-q", "-x", "-p", "no:cacheprovider"],
            cwd=str(NUMPY_ROOT), env=env, capture_output=True, text=True,
            timeout=timeout)
    except subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def _find_test_node(test_file: Path, function: str) -> str | None:
    import ast
    tree = ast.parse(test_file.read_text(encoding="utf-8"))

    def calls(node: ast.AST) -> bool:
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                name = getattr(child.func, "id", None) or getattr(
                    child.func, "attr", None)
                if name == function:
                    return True
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and \
                        method.name.startswith("test") and calls(method):
                    return node.name + "::" + method.name
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test") \
                and calls(node):
            return node.name
    return None


def _resolve_card(module_name: str, callee: str, cards: dict):
    module = importlib.import_module(module_name)
    obj = module.__dict__.get(callee)
    if obj is None:
        for attr in ("np", "_nx", "_from_nx"):
            base = module.__dict__.get(attr)
            if base is not None and hasattr(base, callee):
                obj = getattr(base, callee)
                break
    if obj is None:
        return None
    for key in (f"{getattr(obj, '__module__', '')}."
                f"{getattr(obj, '__name__', callee)}",
                "numpy." + getattr(obj, "__name__", callee)):
        if key in cards:
            return cards[key]
    return None


def _doc_order(card, args: list[str]) -> list[tuple[int, ...]]:
    params = [p["name"] for p in card.params]

    def score(perm: tuple[int, ...]) -> int:
        return sum(1 for i, index in enumerate(perm)
                   if i < len(params) and args[index] == params[i])

    perms = list(itertools.permutations(range(len(args))))
    return sorted(perms, key=lambda perm: (-score(perm), perm))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D4b argument-order repair")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "repo_argswap"
    out.mkdir(parents=True, exist_ok=True)
    trace = Trace(out / "argswap.trace.log", stream=not args.quiet)
    cards = {card.id: card for card in load_cards(corpus / "frozen.jsonl")}
    trace.event("START", "argswap", str(len(cards)) + " cards")

    results = []
    for target in TARGETS:
        source: Path = target["source"]
        test_file: Path = target["test"]
        if not source.exists():
            continue
        pristine = source.read_bytes()
        original = pristine.decode("utf-8")
        try:
            for fault in target["faults"]:
                sites = find_call_sites(source, fault["callee"],
                                        fault["function"])
                index = int(fault.get("site", 0))
                if not sites:
                    trace.event("SKIP", fault["id"], "no site", ok=False)
                    continue
                site = sites[index] if index < len(sites) else sites[0]
                card = _resolve_card(target["module"], fault["callee"], cards)
                test_node = _find_test_node(test_file, fault["function"])
                if card is None or test_node is None:
                    trace.event("SKIP", fault["id"], "no card or test",
                                ok=False)
                    continue
                clean, clean_s = _run_node(test_file, test_node)
                if not clean:
                    trace.event("SKIP", fault["id"], "clean fails", ok=False)
                    continue
                swapped = list(site.args)
                a, b = int(fault["swap"][0]), int(fault["swap"][1])
                swapped[a], swapped[b] = swapped[b], swapped[a]
                source.write_text(
                    replace_span(original, site.start, site.end,
                                 render_call(fault["callee"], swapped)),
                    encoding="utf-8")
                broken, broken_s = _run_node(test_file, test_node)
                source.write_bytes(pristine)
                if broken:
                    trace.event("SKIP", fault["id"],
                                "swap does not break test", ok=False)
                    continue
                perms = list(itertools.permutations(range(len(site.args))))
                identity = tuple(range(len(site.args)))
                trace.event("FAULT", fault["id"],
                            f"{len(perms)} permutations, clean "
                            f"{clean_s:.2f}s, fault {broken_s:.2f}s")
                arms = {}
                for arm in ("doc", "random"):
                    if arm == "doc":
                        ordered = _doc_order(card, site.args)
                    else:
                        ordered = list(perms)
                        random.Random(int(hash(fault["id"])) & 0xFFFF).shuffle(
                            ordered)
                    repaired = False
                    attempts = 0
                    found = ""
                    started = time.perf_counter()
                    for perm in ordered:
                        attempts += 1
                        candidate_args = [site.args[i] for i in perm]
                        if tuple(perm) == identity:
                            source.write_bytes(pristine)
                        else:
                            source.write_text(
                                replace_span(original, site.start, site.end,
                                             render_call(fault["callee"],
                                                         candidate_args)),
                                encoding="utf-8")
                        passed, _ = _run_node(test_file, test_node)
                        if passed:
                            repaired = True
                            found = "(" + ", ".join(candidate_args) + ")"
                            break
                    source.write_bytes(pristine)
                    arms[arm] = {"repaired": repaired, "attempts": attempts,
                                 "found": found,
                                 "seconds": round(
                                     time.perf_counter() - started, 2)}
                    trace.event("REPAIR", fault["id"],
                                f"{arm}: "
                                + ("repaired in " + str(attempts)
                                   if repaired else "failed"),
                                ok=repaired)
                results.append({
                    "id": fault["id"], "function": fault["function"],
                    "callee": fault["callee"], "args": site.args,
                    "params": [p["name"] for p in card.params],
                    "permutations": len(perms), "test": test_node,
                    "arms": arms,
                })
        finally:
            source.write_bytes(pristine)

    n = len(results)
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_repo_argswap "
                   + " ".join(sys.argv[1:]),
        "faults": results,
        "doc_repaired": sum(1 for row in results
                            if row["arms"]["doc"]["repaired"]),
        "random_repaired": sum(1 for row in results
                               if row["arms"]["random"]["repaired"]),
        "n": n,
    }
    (out / "argswap.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Argument-order repair (D4b) - MEASURED", ""]
    lines.append("Injected argument swaps in real numpy calls; the repo's own "
                 "test node is the oracle. Repair = permutation of the same "
                 "argument expressions.")
    lines.append("")
    lines.append("    " + summary["command"])
    lines.append("")
    lines.append("| fault | args | documented params | doc arm | random arm |")
    lines.append("|---|---|---|---|---|")
    for row in results:
        doc = row["arms"]["doc"]
        rnd = row["arms"]["random"]
        lines.append("| " + row["id"] + " | (" + ", ".join(row["args"])
                     + ") | (" + ", ".join(row["params"][:len(row["args"])])
                     + ") | "
                     + ("repair in " + str(doc["attempts"])
                        if doc["repaired"] else "fail") + " | "
                     + ("repair in " + str(rnd["attempts"])
                        if rnd["repaired"] else "fail") + " |")
    lines.append("")
    lines.append("## Result")
    lines.append("")
    lines.append("doc " + str(summary["doc_repaired"]) + "/" + str(n)
                 + "; random " + str(summary["random_repaired"]) + "/"
                 + str(n) + ".")
    for arm in ("doc", "random"):
        attempts = [row["arms"][arm]["attempts"] for row in results
                    if row["arms"][arm]["repaired"]]
        if attempts:
            lines.append("")
            lines.append(arm + " mean attempts-to-repair: "
                         + f"{sum(attempts) / len(attempts):.2f}")
    lines.append("")
    lines.append("## Reading")
    lines.append("")
    lines.append("- This is the D4 fault class where documentation carries "
                 "information the tests do not: the signature order. The doc "
                 "arm ranks the correct permutation by parameter-name match; "
                 "the random arm does not.")
    lines.append("- Faults are injected argument swaps, not real bug reports; "
                 "only swaps that break the test are counted.")
    lines.append("")
    (out / "argswap.md").write_text("\n".join(lines) + "\n",
                                    encoding="utf-8")
    print(f"faults {n}  doc {summary['doc_repaired']}/{n}  "
          f"random {summary['random_repaired']}/{n}")
    for row in results:
        print(row["id"], row["arms"])
    print(f"wrote {out / 'argswap.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
