"""D4 - real-repo call repair: inject faults in numpy source, repair by edit.

The target is the installed numpy source (real code, its own pytest tests are
the oracle).  One documented call inside a function is corrupted; repair
replaces it with a documented numpy call using the same argument list.  Arms
differ only in candidate order:

    doc     cards whose docs demonstrate variable calls, by corpus order
    random  the same candidate set, shuffled per fault

Budget is identical; a repair counts only when the real test passes.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

from proxie.docs.extract import Trace
from proxie.docs.repair_edit import find_call_sites, render_call, replace_span
from proxie.docs.solve import card_prior, load_cards

NUMPY_ROOT = Path("/tmp/npd4")
SHAPE_SRC = NUMPY_ROOT / "numpy" / "_core" / "shape_base.py"
SHAPE_TEST = NUMPY_ROOT / "numpy" / "_core" / "tests" / "test_shape_base.py"
FUNC_SRC = NUMPY_ROOT / "numpy" / "lib" / "_function_base_impl.py"
FUNC_TEST = NUMPY_ROOT / "numpy" / "lib" / "tests" / "test_function_base.py"

TARGETS = [
    {
        "source": SHAPE_SRC, "test": SHAPE_TEST,
        "module": "numpy._core.shape_base",
        "faults": [
            {"id": "shape.atleast_1d", "function": "atleast_1d",
             "callee": "asanyarray", "fault": "atleast_2d", "site": 0},
            {"id": "shape.atleast_2d", "function": "atleast_2d",
             "callee": "asanyarray", "fault": "atleast_3d", "site": 0},
        ],
    },
    {
        "source": FUNC_SRC, "test": FUNC_TEST,
        "module": "numpy.lib._function_base_impl",
        "faults": [
            {"id": "func.diff", "function": "diff", "callee": "asanyarray",
             "fault": "np.atleast_2d", "site": 0},
            {"id": "func.trapezoid", "function": "trapezoid",
             "callee": "asanyarray", "fault": "np.atleast_2d", "site": 0},
            {"id": "func.angle", "function": "angle", "callee": "asanyarray",
             "fault": "np.atleast_2d", "site": 0},
            {"id": "func.rot90", "function": "rot90", "callee": "asanyarray",
             "fault": "np.atleast_2d", "site": 0},
        ],
    },
]


def _run_node(test_file: Path, node: str, timeout: float = 120.0
              ) -> tuple[bool, float]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(NUMPY_ROOT) + os.pathsep + "/tmp/hyp"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    started = time.perf_counter()
    target = str(test_file) + "::" + node
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", target, "-q", "-x",
             "-p", "no:cacheprovider"],
            cwd=str(NUMPY_ROOT), env=env, capture_output=True, text=True,
            timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, time.perf_counter() - started
    return proc.returncode == 0, time.perf_counter() - started


def _find_test_node(test_file: Path, function: str) -> str | None:
    text = test_file.read_text(encoding="utf-8")
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for method in node.body:
            if not isinstance(method, ast.FunctionDef):
                continue
            if not method.name.startswith("test"):
                continue
            if _calls(method, function):
                return node.name + "::" + method.name
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
            if _calls(node, function):
                return node.name
    return None


def _calls(node: ast.AST, function: str) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            name = None
            if isinstance(child.func, ast.Name):
                name = child.func.id
            elif isinstance(child.func, ast.Attribute):
                name = child.func.attr
            if name == function:
                return True
    return False


def _positional_bounds(card) -> tuple[int, int]:
    positional = [p for p in card.params
                  if p.get("kind") in ("POSITIONAL_ONLY",
                                       "POSITIONAL_OR_KEYWORD")]
    required = sum(1 for p in positional if p.get("required"))
    return required, len(positional)


def _candidates(cards, prior, module_name: str, arity: int) -> list[dict]:
    module = importlib.import_module(module_name)
    module_vars = vars(module)
    np_module = module_vars.get("np")
    seen: set[str] = set()
    out: list[dict] = []
    for card in cards:
        if not card.id.startswith("numpy."):
            continue
        required, maximum = _positional_bounds(card)
        if maximum < arity or required > arity:
            continue
        name = card.qualname
        text = None
        if name in module_vars and callable(module_vars[name]):
            text = name
        elif np_module is not None and hasattr(np_module, name):
            text = "np." + name
        elif hasattr(module_vars.get("_nx"), name):
            text = "_nx." + name
        elif hasattr(module_vars.get("_from_nx"), name):
            text = "_from_nx." + name
        if text is None or text in seen:
            continue
        seen.add(text)
        out.append({"card_id": card.id, "text": text,
                    "var": bool(prior.get(card.id, (set(), set(), False))[2])})
    return out


def _order(candidates: list[dict], arm: str, seed: int) -> list[dict]:
    if arm == "random":
        shuffled = list(candidates)
        random.Random(seed).shuffle(shuffled)
        return shuffled
    return sorted(candidates, key=lambda item: (not item["var"], item["text"]))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D4 real-repo call repair")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--out", default=None)
    parser.add_argument("--budget", type=int, default=30)
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--setup", action="store_true",
                        help="copy numpy and install hypothesis to /tmp/hyp")
    args = parser.parse_args(argv)
    if args.setup:
        return _prepare()
    if not SHAPE_SRC.exists():
        print("missing numpy copy at " + str(NUMPY_ROOT), file=sys.stderr)
        return 2
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "repo"
    out.mkdir(parents=True, exist_ok=True)
    trace = Trace(out / "repo.trace.log", stream=not args.quiet)
    cards = load_cards(corpus / "frozen.jsonl")
    prior = card_prior(cards)
    trace.event("START", "doc-repo", f"budget {args.budget}")

    results = []
    for target in TARGETS:
        source: Path = target["source"]
        test_file: Path = target["test"]
        pristine = source.read_bytes()
        orig = pristine.decode("utf-8")
        try:
            for fault in target["faults"]:
                nodes = find_call_sites(source, fault["callee"],
                                        fault["function"])
                index = int(fault.get("site", 0))
                if not nodes:
                    trace.event("SKIP", fault["id"], "no call site", ok=False)
                    continue
                site = nodes[index] if index < len(nodes) else nodes[0]
                test_node = _find_test_node(test_file, fault["function"])
                if test_node is None:
                    trace.event("SKIP", fault["id"], "no test node", ok=False)
                    continue
                clean, clean_s = _run_node(test_file, test_node)
                if not clean:
                    trace.event("SKIP", fault["id"], "clean test fails",
                                ok=False)
                    continue
                faulted_text = replace_span(
                    orig, site.start, site.end,
                    render_call(fault["fault"], site.args))
                source.write_text(faulted_text, encoding="utf-8")
                broken, faulted_s = _run_node(test_file, test_node)
                source.write_bytes(pristine)
                if broken:
                    trace.event("SKIP", fault["id"],
                                "fault does not break test", ok=False)
                    continue
                candidates = _candidates(cards, prior, target["module"],
                                         len(site.args))
                trace.event("FAULT", fault["id"],
                            f"{len(candidates)} candidates, clean "
                            f"{clean_s:.2f}s, fault {faulted_s:.2f}s")
                arms = {}
                for arm in ("doc", "random"):
                    ordered = _order(candidates, arm,
                                     int(hash(fault["id"])) & 0xFFFF)
                    repaired = False
                    attempts = 0
                    found = ""
                    started = time.perf_counter()
                    for candidate in ordered[: args.budget]:
                        attempts += 1
                        patched = replace_span(
                            orig, site.start, site.end,
                            render_call(candidate["text"], site.args))
                        source.write_text(patched, encoding="utf-8")
                        passed, _ = _run_node(test_file, test_node)
                        if passed:
                            repaired = True
                            found = candidate["text"]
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
                    "fault": fault["fault"], "test": test_node,
                    "candidates": len(candidates),
                    "budget": args.budget, "arms": arms,
                })
        finally:
            source.write_bytes(pristine)

    n = len(results)
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_repo " + " ".join(sys.argv[1:]),
        "target": {"numpy_root": str(NUMPY_ROOT),
                   "numpy": _numpy_version()},
        "budget": args.budget,
        "faults": results,
        "doc_repaired": sum(1 for row in results
                            if row["arms"]["doc"]["repaired"]),
        "random_repaired": sum(1 for row in results
                               if row["arms"]["random"]["repaired"]),
        "n": n,
    }
    (out / "repo.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    lines = ["# Real-repo call repair (D4) - MEASURED", ""]
    lines.append("Injected call faults in installed numpy source; the repo's "
                 "own pytest nodes are the oracle. Repair replaces the call "
                 "with a documented numpy call using the same argument list.")
    lines.append("")
    lines.append("    " + summary["command"])
    lines.append("")
    lines.append("| fault | test node | candidates | doc arm | random arm |")
    lines.append("|---|---|---|---|---|")
    for row in results:
        doc = row["arms"]["doc"]
        rnd = row["arms"]["random"]
        lines.append("| " + row["id"] + " | " + row["test"] + " | "
                     + str(row["candidates"]) + " | "
                     + ("repair in " + str(doc["attempts"])
                        if doc["repaired"] else "fail") + " | "
                     + ("repair in " + str(rnd["attempts"])
                        if rnd["repaired"] else "fail") + " |")
    lines.append("")
    lines.append("## Result")
    lines.append("")
    lines.append("doc " + str(summary["doc_repaired"]) + "/" + str(n)
                 + "; random " + str(summary["random_repaired"]) + "/"
                 + str(n) + "; budget " + str(args.budget) + " attempts.")
    for arm in ("doc", "random"):
        attempts = [row["arms"][arm]["attempts"] for row in results
                    if row["arms"][arm]["repaired"]]
        if attempts:
            lines.append("")
            lines.append(arm + " mean attempts-to-repair: "
                         + f"{sum(attempts)/len(attempts):.1f} "
                         + "(over " + str(len(attempts)) + " repairs).")
    lines.append("")
    lines.append("## Reading and limits")
    lines.append("")
    lines.append("- This repairs a corrupted *call* in code whose interface "
                 "the repo's tests already pin down; it is not general program "
                 "repair.")
    lines.append("- The doc corpus supplies the candidate call set and "
                 "signature arity; it does not know local variable types, so "
                 "the tests carry most of the signal.")
    lines.append("- Faults are injected by this harness, not taken from real "
                 "bug reports; only faults that actually break a test are "
                 "counted.")
    lines.append("")
    (out / "repo.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"faults tested {n}  candidates per fault varies")
    print(f"doc {summary['doc_repaired']}/{n}  "
          f"random {summary['random_repaired']}/{n}")
    print(f"wrote {out / 'repo.md'}")
    return 0


def _prepare() -> int:
    import shutil
    import numpy
    if not SHAPE_SRC.exists():
        os.makedirs(NUMPY_ROOT, exist_ok=True)
        shutil.copytree(
            os.path.dirname(numpy.__file__),
            NUMPY_ROOT / "numpy",
            ignore=shutil.ignore_patterns("__pycache__"))
        print("copied numpy to " + str(NUMPY_ROOT))
    if not Path("/tmp/hyp/hypothesis").exists():
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "--target",
             "/tmp/hyp", "hypothesis"], capture_output=True, text=True)
        print("hypothesis install rc", proc.returncode)
    return 0


def _numpy_version() -> str:
    try:
        import numpy
        return numpy.__version__
    except Exception:
        return ""


if __name__ == "__main__":
    raise SystemExit(main())
