"""proxie fix: repair a documented call's argument order against a real test.

This is the first user-facing repair verb.  Given a repo, the source file to
edit, and a failing pytest node, it:

1. copies the repo to a scratch directory and confirms the test fails;
2. scans the chosen file for calls whose callee resolves to a documented card
   and whose arguments are simple expressions;
3. tries permutations of those argument expressions, running the real test
   after each edit, and keeps the first permutation that passes;
4. with --apply, writes the same edit to the original file (dry run otherwise).

It is deliberately narrow: argument-order bugs at documented call sites.  It
does not rewrite arbitrary code.
"""
from __future__ import annotations

import ast
import itertools
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from proxie.docs.solve import load_cards
from proxie.docs.values import LITERALS


@dataclass
class Site:
    lineno: int
    start: int
    end: int
    callee_text: str
    args: list[str]
    key: str


def _offset(text: str, lineno: int, column: int) -> int:
    lines = text.splitlines(keepends=True)
    return sum(len(line) for line in lines[: lineno - 1]) + column


def _imports(tree: ast.AST) -> tuple[dict[str, str], dict[str, str]]:
    """(module aliases, from-import names) -> dotted module strings."""
    modules: dict[str, str] = {}
    names: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    modules[alias.asname] = alias.name
                else:
                    modules[alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for alias in node.names:
                names[alias.asname or alias.name] = node.module + "." + alias.name
    return modules, names


def _resolve(func: ast.AST, modules: dict[str, str],
             names: dict[str, str]) -> tuple[str, str] | None:
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        base = func.value.id
        if base in modules:
            return modules[base] + "." + func.attr, func.attr
        return None
    if isinstance(func, ast.Name) and func.id in names:
        dotted = names[func.id]
        return dotted, dotted.split(".")[-1]
    return None


def _card_arity(card) -> tuple[int, int]:
    positional = [p for p in card.params
                  if p.get("kind") in ("POSITIONAL_ONLY",
                                       "POSITIONAL_OR_KEYWORD")]
    required = sum(1 for p in positional if p.get("required"))
    return required, len(positional)


def _sites(path: Path, cards: dict[str, Any]) -> list[Site]:
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    modules, names = _imports(tree)
    sites: list[Site] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or node.keywords:
            continue
        if len(node.args) < 2:
            continue
        if any(isinstance(arg, ast.Starred) for arg in node.args):
            continue
        args = [ast.get_source_segment(text, arg) for arg in node.args]
        if any(arg is None for arg in args):
            continue
        if not all(isinstance(arg, (ast.Name, ast.Constant, ast.Attribute,
                                    ast.Subscript)) for arg in node.args):
            continue
        resolved = _resolve(node.func, modules, names)
        if resolved is None:
            continue
        key, _name = resolved
        card = cards.get(key)
        if card is None:
            continue
        required, maximum = _card_arity(card)
        if not (required <= len(args) <= maximum):
            continue
        func_text = ast.get_source_segment(text, node.func)
        if func_text is None:
            continue
        sites.append(Site(lineno=node.lineno,
                          start=_offset(text, node.lineno, node.col_offset),
                          end=_offset(text, node.end_lineno,
                                      node.end_col_offset),
                          callee_text=func_text, args=[arg for arg in args
                                                       if arg is not None],
                          key=key))
    sites.sort(key=lambda site: site.start)
    return sites


def _render_callee(card, modules: dict[str, str],
                   from_names: dict[str, str]) -> str | None:
    for local, dotted in from_names.items():
        if dotted == card.id:
            return local
    top = card.module.split(".")[0]
    for alias, module in modules.items():
        if module == top:
            relative = (card.id[len(top) + 1:]
                        if card.id.startswith(top + ".") else card.qualname)
            return alias + "." + relative
    return None


def _candidate_calls(site: Site, cards: dict[str, Any],
                     modules: dict[str, str], from_names: dict[str, str]
                     ) -> list[tuple[list[str], str]]:
    """Ordered candidate calls: arg permutations, literals, callee swaps."""
    seen: set[str] = set()
    out: list[tuple[list[str], str]] = []

    def add(args: list[str], callee: str | None = None) -> None:
        text = (callee or site.callee_text) + "(" + ", ".join(args) + ")"
        if text in seen:
            return
        seen.add(text)
        out.append((args, callee or site.callee_text))

    for perm in itertools.permutations(range(len(site.args))):
        add([site.args[i] for i in perm])
    for index, argument in enumerate(site.args):
        if not (argument[:1].isdigit() or argument[:1] in "'\""):
            continue
        for literal in LITERALS:
            replacement = repr(literal)
            if replacement == argument:
                continue
            args = list(site.args)
            args[index] = replacement
            add(args)
    original_top = cards[site.key].module.split(".")[0]
    replacements: list[tuple[int, str, list[str]]] = []
    for key, card in cards.items():
        if key == site.key:
            continue
        required, maximum = _card_arity(card)
        if not (required <= len(site.args) <= maximum):
            continue
        text = _render_callee(card, modules, from_names)
        if text is None:
            continue
        same_top = 0 if card.module.split(".")[0] == original_top else 1
        replacements.append((same_top, text, list(site.args)))
    replacements.sort(key=lambda row: (row[0], row[1]))
    for _same, text, args in replacements:
        add(args, text)
    return out


def _run_test(cwd: Path, test_node: str, timeout: float) -> bool:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cwd) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", test_node, "-q", "-x",
             "-p", "no:cacheprovider"],
            cwd=str(cwd), env=env, capture_output=True, text=True,
            timeout=timeout)
    except subprocess.TimeoutExpired:
        return False
    return proc.returncode == 0


def _render(site: Site, args: list[str]) -> str:
    return site.callee_text + "(" + ", ".join(args) + ")"


def fix_multi(repo: Path, file: str, test_node: str,
              cards: dict | None, budget: int = 80,
              timeout: float = 90.0, apply: bool = False,
              max_candidates: int = 6) -> dict[str, Any]:
    """Repair two documented call sites jointly; the test must pass after both."""
    repo = Path(repo)
    source = repo / file
    if not source.exists():
        return {"repaired": False, "error": "missing file " + str(source)}
    if cards is None:
        cards = {card.id: card for card in load_cards(
            Path(__file__).resolve().parents[1] / "runs" / "docs" / "frozen.jsonl")}
    workdir = Path(tempfile.mkdtemp(prefix="proxie-multifix-"))
    scratch = workdir / "repo"
    try:
        shutil.copytree(repo, scratch,
                        ignore=shutil.ignore_patterns(
                            ".git", ".venv", "__pycache__", ".pytest_cache",
                            "runs", "node_modules"))
        if _run_test(scratch, test_node, timeout):
            return {"repaired": False, "error": "test already passes"}
        scratch_source = scratch / file
        original = scratch_source.read_text(encoding="utf-8")
        sites = _sites(scratch_source, cards)
        if len(sites) < 2:
            return {"repaired": False, "error": "need at least two call sites"}
        modules, from_names = _imports(ast.parse(original))
        edits_per_site = []
        for site in sites[:2]:
            edits = []
            for args, callee in _candidate_calls(site, cards, modules,
                                                 from_names):
                text = callee + "(" + ", ".join(args) + ")"
                if text == _render(site, site.args):
                    continue
                edits.append((site, args, callee, text))
                if len(edits) >= max_candidates:
                    break
            edits_per_site.append(edits)
        started = time.perf_counter()
        attempts = 0
        for combo in itertools.product(*edits_per_site):
            if attempts >= budget or time.perf_counter() - started > timeout:
                break
            attempts += 1
            replacements = sorted(
                [(edit[0].start, edit[0].end, edit[3]) for edit in combo],
                reverse=True)
            patched = original
            for start, end, text in replacements:
                patched = patched[:start] + text + patched[end:]
            scratch_source.write_text(patched, encoding="utf-8")
            if _run_test(scratch, test_node, timeout):
                result = {"repaired": True, "file": file,
                          "edits": [{"line": edit[0].lineno,
                                     "was": _render(edit[0], edit[0].args),
                                     "now": edit[3]} for edit in combo],
                          "attempts": attempts,
                          "seconds": round(time.perf_counter() - started, 2),
                          "applied": False}
                if apply:
                    live = source.read_text(encoding="utf-8")
                    for start, end, text in replacements:
                        live = live[:start] + text + live[end:]
                    source.write_text(live, encoding="utf-8")
                    result["applied"] = True
                return result
        return {"repaired": False, "attempts": attempts,
                "seconds": round(time.perf_counter() - started, 2),
                "error": "no passing two-site combination found"}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def fix_call_order(repo: Path, file: str, test_node: str, cards: dict | None,
                   budget: int = 60, timeout: float = 60.0,
                   apply: bool = False) -> dict[str, Any]:
    repo = Path(repo)
    source = repo / file
    if not source.exists():
        return {"repaired": False, "error": "missing file " + str(source)}
    if cards is None:
        cards = {card.id: card for card in load_cards(
            Path(__file__).resolve().parents[1] / "runs" / "docs" / "frozen.jsonl")}
    workdir = Path(tempfile.mkdtemp(prefix="proxie-fix-"))
    scratch = workdir / "repo"
    try:
        shutil.copytree(repo, scratch,
                        ignore=shutil.ignore_patterns(
                            ".git", ".venv", "__pycache__", ".pytest_cache",
                            "runs", "node_modules"))
        if not _run_test(scratch, test_node, timeout):
            pass
        else:
            return {"repaired": False, "error": "test already passes"}
        scratch_source = scratch / file
        original = scratch_source.read_text(encoding="utf-8")
        sites = _sites(scratch_source, cards)
        started = time.perf_counter()
        attempts = 0
        tree = ast.parse(original)
        modules, from_names = _imports(tree)
        for site in sites:
            candidates = _candidate_calls(site, cards, modules, from_names)
            for edited_args, callee in candidates:
                if attempts >= budget or time.perf_counter() - started > timeout:
                    break
                attempts += 1
                edited = (original[: site.start]
                          + callee + "(" + ", ".join(edited_args) + ")"
                          + original[site.end:])
                scratch_source.write_text(edited, encoding="utf-8")
                if _run_test(scratch, test_node, timeout):
                    repaired_call = callee + "(" + ", ".join(edited_args) + ")"
                    result = {"repaired": True, "file": file,
                              "line": site.lineno,
                              "original": _render(site, site.args),
                              "repaired_call": repaired_call,
                              "attempts": attempts,
                              "seconds": round(
                                  time.perf_counter() - started, 2),
                              "applied": False}
                    if apply:
                        live = source.read_text(encoding="utf-8")
                        candidate = (live[: site.start]
                                     + callee + "(" + ", ".join(edited_args) + ")"
                                     + live[site.end:])
                        source.write_text(candidate, encoding="utf-8")
                        result["applied"] = True
                    return result
                scratch_source.write_text(original, encoding="utf-8")
            scratch_source.write_text(original, encoding="utf-8")
        return {"repaired": False, "attempts": attempts,
                "seconds": round(time.perf_counter() - started, 2),
                "error": "no passing permutation found"}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
