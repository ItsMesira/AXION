"""proxie fill: write a function body from examples.

Given a Python file, a function name, and input/output examples, solve for a
documented expression (single call or two-call composition), rewrite the
function body to return it, verify the patched function by executing every
example, and optionally run a user-supplied pytest node before applying.

This is the first code-generation verb: it does not just edit an existing call,
it writes the return expression.  It is still restricted to documented calls
and functions with one positional argument.
"""
from __future__ import annotations

import ast
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from proxie.docs.solve import value_namespace
from proxie.docs.values import decode, values_equal


def _load_module(path: Path):
    spec = importlib.util.spec_from_file_location("_proxie_fill_mod", path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load " + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _find_function(tree: ast.AST, name: str) -> ast.FunctionDef | None:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _import_maps(tree: ast.AST):
    aliases: dict[str, str] = {}
    imported_modules: set[str] = set()
    from_names: dict[str, str] = {}
    last_import_line = 0
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                imported_modules.add(top)
                if alias.asname:
                    aliases[top] = alias.asname
                else:
                    aliases[top] = top
                last_import_line = max(last_import_line, node.end_lineno or 0)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            top = node.module.split(".")[0]
            imported_modules.add(top)
            for alias in node.names:
                from_names[alias.asname or alias.name] = node.module + "." + alias.name
            last_import_line = max(last_import_line, node.end_lineno or 0)
    return aliases, imported_modules, from_names, last_import_line


def _adapt_expression(expression: str, tree: ast.AST
                      ) -> tuple[str, list[str], int]:
    """Rewrite module roots to the file's aliases; return missing imports."""
    aliases, imported, from_names, last_line = _import_maps(tree)
    parsed = ast.parse(expression, mode="eval")

    class Rewriter(ast.NodeTransformer):
        def __init__(self) -> None:
            self.missing: set[str] = set()

        def visit_Attribute(self, node: ast.Attribute):
            root = node
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name):
                top = root.id
                if top in aliases:
                    if aliases[top] != top:
                        root.id = aliases[top]
                elif top not in imported:
                    import importlib.util
                    if importlib.util.find_spec(top) is not None:
                        self.missing.add(top)
                    else:
                        return node
            return self.generic_visit(node)

    rewriter = Rewriter()
    rewritten = rewriter.visit(parsed)
    ast.fix_missing_locations(rewritten)
    return (ast.unparse(rewritten), sorted(rewriter.missing), last_line)


def _insert_imports(text: str, missing: list[str], last_import_line: int) -> str:
    if not missing:
        return text
    lines = text.splitlines()
    insert_at = last_import_line if last_import_line else 0
    additions = ["import " + module for module in missing]
    return "\n".join(lines[:insert_at] + additions + lines[insert_at:]) + "\n"


def _patch_source(source: Path, function: str, expression: str
                  ) -> tuple[str, str]:
    text = source.read_text(encoding="utf-8")
    tree = ast.parse(text)
    node = _find_function(tree, function)
    if node is None:
        raise ValueError("function not found: " + function)
    expression, missing, last_import_line = _adapt_expression(expression, tree)
    text = _insert_imports(text, missing, last_import_line)
    tree = ast.parse(text)
    node = _find_function(tree, function)
    assert node is not None
    body = node.body
    start = body[0].lineno - 1
    indent = " " * body[0].col_offset
    if (isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        start = body[0].end_lineno
    end = body[-1].end_lineno
    lines = text.splitlines()
    new_lines = lines[:start] + [indent + "return " + expression] + lines[end:]
    return "\n".join(new_lines) + "\n", expression


def _verify(patched: Path, function: str, examples: list) -> bool:
    try:
        module = _load_module(patched)
        func = getattr(module, function)
    except Exception:
        return False
    namespace = value_namespace()
    for pair in examples:
        try:
            value = decode(pair.inp, namespace)
            expected = decode(pair.out, namespace)
            received = func(value)
        except Exception:
            return False
        if not values_equal(received, expected):
            return False
    return True


def _run_test(root: Path, test_node: str, timeout: float) -> bool:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", test_node, "-q", "-x",
             "-p", "no:cacheprovider"],
            cwd=str(root), env=env, capture_output=True, text=True,
            timeout=timeout)
    except subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def fill_function(source: Path, function: str, pairs: list, apply: bool = False,
                  test_node: str | None = None, budget: int = 5000,
                  depth: int = 2, timeout: float = 60.0) -> dict[str, Any]:
    from proxie.cli import solve_examples
    source = Path(source)
    if not source.exists():
        return {"filled": False, "error": "missing file " + str(source)}
    result = solve_examples(pairs, depth=depth, budget=budget,
                            time_cap=timeout)
    if not result.get("solved"):
        return {"filled": False, "error": "no expression matched the examples",
                "attempts": result.get("attempts")}
    expression = result["expression"]
    try:
        patched_text, adapted = _patch_source(source, function, expression)
    except Exception as exc:
        return {"filled": False, "error": "patch failed: " + str(exc)}
    workdir = Path(tempfile.mkdtemp(prefix="proxie-fill-"))
    try:
        target = workdir / source.name
        target.write_text(patched_text, encoding="utf-8")
        if not _verify(target, function, pairs):
            return {"filled": False,
                    "error": "patched function failed the examples",
                    "expression": expression}
        tested = False
        if test_node:
            scratch = workdir / "repo"
            shutil.copytree(source.parent, scratch,
                            ignore=shutil.ignore_patterns(
                                ".git", ".venv", "__pycache__",
                                ".pytest_cache"))
            (scratch / source.name).write_text(patched_text,
                                               encoding="utf-8")
            tested = _run_test(scratch, test_node, timeout)
            if not tested:
                return {"filled": False,
                        "error": "user test did not pass after patch",
                        "expression": expression}
        if apply:
            source.write_text(patched_text, encoding="utf-8")
        return {"filled": True, "expression": adapted,
                "file": str(source), "function": function,
                "verified_examples": len(pairs), "tested": tested,
                "applied": bool(apply)}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
