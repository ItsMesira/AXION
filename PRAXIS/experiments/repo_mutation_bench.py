"""Mutation-repair benchmark on real Python functions.

The synthetic mini_ledger fixture shows what PRAXIS repair can do inside the
DSL.  This benchmark measures the same loop on *real* standard-library code:
take a real single-argument function from the Python standard library, replace
its body with an identity stub (the injected bug), derive literal
input/output tests from the original behaviour, and ask praxis.repair to
restore it.  Nothing is cherry-picked by hand: the manifest is fixed, the test
inputs are a fixed pool, and failures are reported.

The result is expected to be a small number: these functions use operations
that are outside the PRAXIS DSL (str.split/join, regex, path normalisation).
That is the honest point -- it quantifies the expressiveness gap between
"repairable by this engine" and "real code".

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.repo_mutation_bench --out docs/REAL_REPAIR.md
"""
from __future__ import annotations

import argparse
import ast
import importlib
import inspect
import json
import tempfile
import time
from pathlib import Path

from praxis import repair

#: (module, function) pairs.  Only single-file, import-safe stdlib modules.
MANIFEST = [
    ("shlex", "quote"),
    ("shlex", "split"),
    ("shlex", "join"),
    ("string", "capwords"),
    ("fnmatch", "translate"),
    ("glob", "escape"),
    ("textwrap", "dedent"),
]

STR_POOL = ["", "a", "abc", "Hello", "a b", "A-B_c", "x//y", "ab12",
            "  pad  ", "line\nbreak", "x.txt", "a/b/c", "*?[a]", "  x  ",
            "[abc]", "*x", "a?b", "a.b", "a+b", "$x^", "a|b", "  lead",
            "trail  ", "a\tb", "x\\y", "quote'", 'quote"']
LIST_STR_POOL = [["a"], ["a", "b"], ["", "x"], ["ab", "c d"],
                 ["x", "y", "z"], ["A", "b"], ["a b"], ["z", "a"]]
LIST_INT_POOL = [[1], [1, 2], [-1, 2, 3], [0, 0, 5], [3, 1, 2], [7, 7]]
INT_POOL = [-3, -1, 0, 1, 2, 3, 5, 7, 10, -2, 4, 6]


def _supported(value) -> bool:
    return isinstance(value, (int, str, list, bool))


def _detect_pool(fn):
    for label, pool in (("str", STR_POOL), ("list_str", LIST_STR_POOL),
                        ("list_int", LIST_INT_POOL), ("int", INT_POOL)):
        try:
            outs = [fn(x) for x in pool]
            outs2 = [fn(x) for x in pool]
        except Exception:
            continue
        if outs != outs2:
            continue
        if not all(_supported(o) for o in outs):
            continue
        kinds = {type(o).__name__ for o in outs}
        if len(kinds) != 1:
            continue
        pairs = list(zip(pool, outs))
        if len({repr(p) for p in pairs}) < 10:
            continue
        return label, pairs
    return None, []


def _mutate(source: str, func_name: str) -> str:
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            node.body = [ast.Return(value=ast.Name(id="xs", ctx=ast.Load()))]
            break
    else:
        raise ValueError(f"function {func_name!r} not found")
    return ast.unparse(tree)


def _test_source(module_name: str, func_name: str, pairs) -> str:
    lines = [
        f"from {module_name} import {func_name}",
        "",
        "",
        "def test_behaviour():",
    ]
    for x, y in pairs:
        lines.append(f"    assert {func_name}({x!r}) == {y!r}")
    return "\n".join(lines) + "\n"


def run_target(module_name: str, func_name: str) -> dict:
    started = time.perf_counter()
    entry = {"module": module_name, "function": func_name,
             "source": "stdlib"}
    try:
        mod = importlib.import_module(module_name)
        fn = getattr(mod, func_name)
        src_path = inspect.getsourcefile(fn)
        if not src_path or not src_path.endswith(".py"):
            entry.update(ok=False, error="no python source file")
            return entry
        source = Path(src_path).read_text(encoding="utf-8")
    except Exception as exc:
        entry.update(ok=False, error=f"import failed: {exc!r}")
        return entry
    label, pairs = _detect_pool(fn)
    if len(pairs) < 12:
        entry.update(ok=False, error="no supported deterministic input pool")
        return entry
    entry["input_kind"] = label
    entry["examples"] = len(pairs)

    with tempfile.TemporaryDirectory(prefix="praxis_mutation_") as tmp:
        work = Path(tmp)
        target = work / f"{module_name.replace('.', '_')}.py"
        try:
            mutated = _mutate(source, func_name)
            target.write_text(mutated, encoding="utf-8")
        except Exception as exc:
            entry.update(ok=False, error=f"mutation failed: {exc!r}")
            return entry
        # Order the examples so that the visible (8) and holdout (4)
        # assertions genuinely distinguish the identity program from the
        # target behaviour; otherwise "repair to identity" would be trivially
        # correct because repair only sees the visible examples.
        discriminating = [p for p in pairs if p[0] != p[1]]
        same = [p for p in pairs if p[0] == p[1]]
        entry["discriminating"] = len(discriminating)
        if len(discriminating) < 4:
            entry.update(ok=False,
                         error="examples do not discriminate identity")
            return entry
        ordered = (discriminating[:2] + same[:6] + discriminating[2:4]
                   + discriminating[4:] + same[6:])
        ordered = ordered[:12]
        visible = ordered[:8]
        holdout = ordered[8:]
        tests = work / "test_target.py"
        tests.write_text(
            _test_source(target.stem, func_name, visible + holdout),
            encoding="utf-8")
        res = repair.repair_file(target, tests, max_cost=7, budget=5.0)
        entry.update(
            ok=bool(res.repaired),
            repaired=bool(res.repaired),
            function_found=res.function,
            candidates=res.examples,
            program=res.program,
            elapsed=round(time.perf_counter() - started, 2),
        )
        if res.repaired and holdout:
            try:
                namespace = {}
                exec(compile(target.read_text(encoding="utf-8"),
                             str(target), "exec"), namespace)
                repaired_fn = namespace[func_name]
                entry["holdout_ok"] = all(
                    repaired_fn(x) == y for x, y in holdout)
            except Exception:
                entry["holdout_ok"] = False
    return entry


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/REAL_REPAIR.md")
    ap.add_argument("--json-out", default="runs/real_repair.json")
    ap.add_argument("--with-strprims", action="store_true",
                    help="register the experimental string primitives "
                         "(praxis/strprims.py) for this run; off by default")
    args = ap.parse_args(argv)
    started = time.perf_counter()
    if args.with_strprims:
        from praxis.strprims import string_prims_enabled
        with string_prims_enabled():
            results = [run_target(m, f) for m, f in MANIFEST]
    else:
        results = [run_target(m, f) for m, f in MANIFEST]
    ok = sum(1 for r in results if r.get("ok"))
    total = len(results)
    testable = sum(1 for r in results if r.get("input_kind"))
    summary = {
        "targets": total,
        "repaired": ok,
        "rate": ok / total if total else 0.0,
        "manifest": [f"{m}.{f}" for m, f in MANIFEST],
        "with_strprims": bool(args.with_strprims),
        "wall": round(time.perf_counter() - started, 1),
        "results": results,
    }
    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(summary, indent=1),
                                   encoding="utf-8")

    lines = [
        "# Real-code repair benchmark",
        "",
        "Generated by NaNexperiments.repo_mutation_benchNaN: real",
        "standard-library functions with their body replaced by an identity",
        "stub; literal tests derive from the original behaviour;",
        "NaNpraxis.repairNaN must restore it.",
        "",
        "| target | input | repaired | candidates | program |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        name = f"{r['module']}.{r['function']}"
        program = (r.get("program") or "").replace("|", "\\|")
        lines.append(
            f"| {name} | {r.get('input_kind', '-')} | "
            f"{'yes' if r.get('ok') else 'no'} | "
            f"{r.get('candidates', '-')} | {program[:80]} |")
    lines += [
        "",
        f"**Repaired {ok}/{testable} testable real functions "
        f"({summary['rate']:.0%}) in {summary['wall']:.1f}s "
        f"({total - testable} excluded: no discriminating examples or no "
        f"supported input pool).**",
        "",
        "## Interpretation",
        "",
        "This is a deliberately hard benchmark. Standard-library functions use",
        "operations that are outside the PRAXIS DSL (string split/join, regex",
        "translation, quoting rules, path normalisation), so the engine cannot",
        "reconstruct them from literal examples. The synthetic mini_ledger",
        "fixture (10/10) is the complementary bound: when a bug is inside the",
        "DSL's vocabulary, repository repair works; real code mostly is not.",
        "",
        "Next step if this benchmark is to move: extend the primitive/dsl",
        "layer or restrict the claim to DSL-shaped code.",
        "",
    ]
    Path(args.out).write_text("\n".join(lines), encoding="utf-8")
    print(f"real repair: {ok}/{total} -> {args.out}")
    for r in results:
        print(f"  {r['module']}.{r['function']}: "
              f"{'ok' if r.get('ok') else 'fail'} "
              f"({r.get('error', r.get('program', ''))})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
