"""Repair a buggy Python module against its pytest test file.

The repair is *not* a language model and contains no learned component.  It
runs the real test suite in a subprocess, reads the failing assertions, turns
them into input/output examples, synthesizes a replacement function body with
the PRAXIS search engine (see praxis.search), splices the rendered Python
expression back into the module, and reruns pytest to check the fix.

Pipeline
--------
1. Copy the module and the test file into a scratch directory and run
   "python -m pytest -q --tb=short" to count the failing tests.
2. Parse the test file with ast and collect "assert f(<literal>) == <literal>"
   comparisons.  Module-qualified calls (mod.f(...)) and reversed operands
   (<literal> == mod.f(...)) are supported.  The failing functions reported by
   pytest localize which function to repair.
3. Infer a PRAXIS type for the inputs and outputs from the example values
   (Int/Bool/Str/List[Int]/List[Bool]/List[Str]).
4. Split the examples into visible (first 8) and held-out examples and run
   praxis.search.synthesize.  A program must fit the visible examples *and*
   the held-out ones.
5. Render the program with praxis.codegen.program_to_source, splice its body
   into the original function (line-based AST offsets, signature, decorators,
   imports and all code outside the function are preserved), write the file
   and rerun pytest.

Limitations
-----------
* PRAXIS programs are unary, so only unary top-level functions can be
  repaired.  Methods, *args/**kwargs and keyword-only parameters are skipped.
* Examples must be expressible as "assert <call>(<literal>) == <literal>".
  Tests that derive the expected value from another function call, a variable
  or a string expression yield no examples.
* Tests that need a local conftest.py or import sibling helper modules are
  copied without those files.
* Tuple/float/dict literals are not part of the PRAXIS type universe.
"""
from __future__ import annotations

import ast
import keyword
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from .codegen import program_to_source
from .search import Problem, synthesize, verify_program
from .term import Lam
from .types import BOOL, INT, STR, TList, Type

__all__ = ["RepairResult", "repair_file", "repair_source", "extract_examples"]

#: Minimum number of literal examples required before attempting synthesis.
MIN_EXAMPLES = 4

#: At most this many examples are shown to the synthesizer; the rest are held
#: out and used to reject programs that merely fit the visible assertions.
MAX_VISIBLE = 8

#: Wall-clock limit for one pytest subprocess.
PYTEST_TIMEOUT = 60.0

#: Docstring inserted into the repaired function.
_REPAIR_DOCSTRING = (
    "Repaired by PRAXIS: body re-synthesized from the failing pytest assertions."
)

#: Name of the free variable in sources rendered by praxis.codegen.
_RENDERED_INPUT = "xs"

#: Modules never treated as the module under test.
_IGNORED_MODULES = frozenset({"pytest", "praxis", "conftest", "__future__"})

#: Marker used by the literal evaluator for "not a literal".
_NOT_LITERAL = object()


@dataclass
class RepairResult:
    """Outcome of one repair_file / repair_source call."""

    repaired: bool
    path: str
    function: str
    failures_before: int
    failures_after: int
    examples: int
    program: str
    elapsed: float
    log: str


class _RepairError(Exception):
    """Internal failure that aborts one repair attempt with a log message."""


class _Unsupported(Exception):
    """The examples use values outside the PRAXIS type universe."""


# --------------------------------------------------------------- extraction
def _call_target(node: ast.AST) -> str | None:
    """Name of a unary call target (direct f(x) or mod.f(x))."""
    if not isinstance(node, ast.Call):
        return None
    if node.keywords or len(node.args) != 1 or isinstance(node.args[0], ast.Starred):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _literal(node: ast.AST) -> Any:
    """Evaluate a literal expression, returning _NOT_LITERAL when impossible."""
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return _NOT_LITERAL


def _iter_compares(node: ast.AST) -> Iterator[ast.Compare]:
    """Yield Compare nodes inside an assertion expression, in source order."""
    if isinstance(node, ast.Compare):
        yield node
        yield from _iter_compares(node.left)
        for comparator in node.comparators:
            yield from _iter_compares(comparator)
    elif isinstance(node, ast.BoolOp):
        for value in node.values:
            yield from _iter_compares(value)
    elif isinstance(node, ast.UnaryOp):
        yield from _iter_compares(node.operand)
    elif isinstance(node, ast.IfExp):
        yield from _iter_compares(node.test)
        yield from _iter_compares(node.body)
        yield from _iter_compares(node.orelse)


class _ExampleScanner(ast.NodeVisitor):
    """Collect "assert call(<literal>) == <literal>" pairs from test code."""

    def __init__(self) -> None:
        self.by_name: dict[str, list[tuple[Any, Any]]] = {}
        self._seen: dict[str, set[tuple[str, str]]] = {}

    def visit_Assert(self, node: ast.Assert) -> None:
        for compare in _iter_compares(node.test):
            if len(compare.ops) != 1 or not isinstance(compare.ops[0], ast.Eq):
                continue
            sides = ((compare.left, compare.comparators[0]),
                     (compare.comparators[0], compare.left))
            for call, expected_node in sides:
                name = _call_target(call)
                if name is None:
                    continue
                argument = _literal(call.args[0])
                expected = _literal(expected_node)
                if argument is _NOT_LITERAL or expected is _NOT_LITERAL:
                    continue
                self._add(name, argument, expected)
        self.generic_visit(node)

    def _add(self, name: str, argument: Any, expected: Any) -> None:
        seen = self._seen.setdefault(name, set())
        key = (repr(argument), repr(expected))
        if key in seen:
            return
        seen.add(key)
        self.by_name.setdefault(name, []).append((argument, expected))


def _examples_by_name(tests_source: str) -> dict[str, list[tuple[Any, Any]]]:
    """Map every called function name to its literal assertion examples."""
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return {}
    scanner = _ExampleScanner()
    scanner.visit(tree)
    return scanner.by_name


def extract_examples(tests_source: str, func_name: str) -> list[tuple[Any, Any]]:
    """Extract (input, expected) pairs for func_name from pytest asserts.

    Understands "assert f(x) == y", "assert mod.f(x) == y",
    "assert y == f(x)" and comparisons nested in and/or expressions.  Both
    operands must be Python literals (ast.literal_eval); everything else is
    skipped.  Duplicate pairs are returned once, in source order.  A dotted
    func_name is accepted (only its final component is used).  An unparseable
    test file yields an empty list.
    """
    name = func_name.rsplit(".", 1)[-1]
    return list(_examples_by_name(tests_source).get(name, []))


def _call_names_in_assert(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for compare in _iter_compares(node):
        if len(compare.ops) == 1 and isinstance(compare.ops[0], ast.Eq):
            for side in (compare.left, compare.comparators[0]):
                name = _call_target(side)
                if name is not None:
                    names.add(name)
    return names


def _failing_call_names(tests_source: str, stdout: str,
                        tests_filename: str) -> set[str]:
    """Function names called by the assertions pytest flagged as failing."""
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return set()
    failing_lines: set[int] = set()
    for match in re.finditer(r"^([^\s:]+\.py):(\d+):", stdout, re.MULTILINE):
        if Path(match.group(1)).name == tests_filename:
            failing_lines.add(int(match.group(2)))
    if not failing_lines:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assert):
            continue
        end = node.end_lineno or node.lineno
        if any(node.lineno <= line <= end for line in failing_lines):
            names.update(_call_names_in_assert(node.test))
    return names


def _select_target(
    functions: dict[str, ast.AST],
    examples_by_name: dict[str, list[tuple[Any, Any]]],
    failing_names: set[str],
) -> str | None:
    """Pick the tested module function to repair (failing ones first)."""
    candidates = [name for name in examples_by_name if name in functions]
    if not candidates:
        return None
    failing = [name for name in candidates if name in failing_names]
    pool = failing or candidates
    return max(pool, key=lambda name: len(examples_by_name[name]))


# --------------------------------------------------------------- type guess
def _infer_value_type(value: Any) -> Type | None:
    if isinstance(value, bool):
        return BOOL
    if isinstance(value, int):
        return INT
    if isinstance(value, str):
        return STR
    if isinstance(value, (list, tuple)):
        element_types: set[Type] = set()
        for item in value:
            if isinstance(item, (list, tuple)):
                raise _Unsupported("nested lists are not supported")
            inferred = _infer_value_type(item)
            if inferred is not None:
                element_types.add(inferred)
        if not element_types:
            return None
        if len(element_types) > 1:
            raise _Unsupported(
                "mixed list element types: "
                + ", ".join(sorted(str(t) for t in element_types)))
        return TList(next(iter(element_types)))
    raise _Unsupported(f"unsupported literal of type {type(value).__name__}")


def _infer_values_type(values: list[Any], *, allow_tuples: bool,
                       role: str) -> Type:
    types: set[Type] = set()
    for value in values:
        if isinstance(value, tuple) and not allow_tuples:
            raise _Unsupported(
                f"tuple {role} values cannot be repaired into a PRAXIS list")
        if isinstance(value, float):
            raise _Unsupported(f"float {role} values are not supported")
        inferred = _infer_value_type(value)
        if inferred is None:
            continue
        types.add(inferred)
    if not types:
        raise _Unsupported(
            f"cannot infer the {role} type from empty containers only")
    if len(types) > 1:
        raise _Unsupported(
            f"examples mix {role} types: "
            + ", ".join(sorted(str(t) for t in types)))
    return next(iter(types))


def _infer_example_types(pairs: list[tuple[Any, Any]]) -> tuple[Type, Type]:
    input_type = _infer_values_type([x for x, _ in pairs],
                                    allow_tuples=True, role="input")
    output_type = _infer_values_type([y for _, y in pairs],
                                     allow_tuples=False, role="output")
    return input_type, output_type


# ------------------------------------------------------------------ helpers
def _top_level_functions(tree: ast.Module) -> dict[str, ast.AST]:
    """Map module-level function names to their (last) definition node."""
    functions: dict[str, ast.AST] = {}
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions[statement.name] = statement
    return functions


def _unary_parameter(node: ast.AST) -> str:
    """Name of the single required positional parameter of node, or raise.

    Optional trailing parameters are allowed when every repaired call passes
    one argument (the example extractor only builds one-argument calls); the
    synthesized body then uses the first parameter only.  This lets a function
    such as 'def capwords(s, sep=None)' be repaired from one-argument tests.
    """
    args = node.args
    if args.vararg is not None or args.kwarg is not None or args.kwonlyargs:
        raise _Unsupported("uses *args/**kwargs/keyword-only parameters")
    positional = list(args.posonlyargs) + list(args.args)
    if len(positional) == 1:
        return positional[0].arg
    if positional and len(args.defaults) >= len(positional) - 1:
        return positional[0].arg
    raise _Unsupported(
        f"takes {len(positional)} positional parameters; PRAXIS repairs "
        "unary functions (optional trailing parameters must have defaults)")


def _valid_module_name(name: str) -> bool:
    if not name:
        return False
    return all(part.isidentifier() and not keyword.iskeyword(part)
               for part in name.split("."))


def _module_relpath(module_name: str) -> Path:
    parts = module_name.split(".")
    return Path(*parts[:-1], parts[-1] + ".py")


def _module_is_ignored(module_name: str) -> bool:
    if module_name in _IGNORED_MODULES:
        return True
    return module_name.split(".")[0] in getattr(sys, "stdlib_module_names", ())


def _detect_module_name(tests_source: str) -> str | None:
    """Best-effort guess of the imported module under test from test imports."""
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return None
    imports: list[tuple[str, str]] = []
    imports_from: list[tuple[str, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append((alias.name, alias.asname or alias.name.split(".")[0]))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imports_from.append((node.module, [alias.name for alias in node.names]))
    direct_calls: set[str] = set()
    attribute_calls: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            direct_calls.add(func.id)
        elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            attribute_calls.setdefault(func.value.id, set()).add(func.attr)
    for full, alias in imports:
        if not _valid_module_name(full) or _module_is_ignored(full):
            continue
        if attribute_calls.get(alias):
            return full
    for module, names in imports_from:
        if not _valid_module_name(module) or _module_is_ignored(module):
            continue
        if "*" in names or any(name in direct_calls for name in names):
            return module
    return None


def _attribute_calls(tree: ast.Module) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)):
            out.setdefault(node.func.value.id, set()).add(node.func.attr)
    return out


def _target_accessible(tests_source: str, module_name: str,
                       func_name: str) -> bool:
    """True when the test module already has func_name in scope."""
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return False
    attribute_calls = _attribute_calls(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 0:
            if node.module == module_name and any(
                    alias.name in ("*", func_name) for alias in node.names):
                return True
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name != module_name:
                    continue
                base = alias.asname or alias.name.split(".")[0]
                if func_name in attribute_calls.get(base, set()):
                    return True
    return False


def _inject_import(tests_source: str, module_name: str, func_name: str) -> str:
    """Return test source with "from module import func" prepended safely."""
    line = f"from {module_name} import {func_name}  # injected by PRAXIS repair"
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return line + "\n" + tests_source
    insert = 0  # number of leading lines to keep before the injected import
    index = 0
    body = tree.body
    if (body and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)):
        insert = body[0].end_lineno or body[0].lineno
        index = 1
    while (index < len(body) and isinstance(body[index], ast.ImportFrom)
           and body[index].module == "__future__"):
        insert = body[index].end_lineno or body[index].lineno
        index += 1
    lines = tests_source.splitlines(keepends=True)
    return "".join(lines[:insert] + [line + "\n"] + lines[insert:])


# -------------------------------------------------------------- rendering
def _render_body_lines(program: Lam, func_name: str) -> list[str]:
    """Body lines (4-space indented) of the rendered replacement function."""
    rendered = program_to_source(program, func_name=func_name,
                                 docstring=_REPAIR_DOCSTRING)
    lines = rendered.splitlines()
    start = next((i for i, text in enumerate(lines)
                  if text.startswith("def ")), None)
    if start is None:
        raise _RepairError("program renderer produced no def line")
    body = lines[start + 1:]
    while body and not body[-1].strip():
        body.pop()
    if not body:
        raise _RepairError("program rendered an empty body")
    return body


def _rebind_input(line: str, param_name: str) -> str:
    if param_name == _RENDERED_INPUT:
        return line
    return re.sub(r"\bxs\b", lambda _match: param_name, line)


def _splice_body(module_source: str, func_name: str, param_name: str,
                 program: Lam) -> str:
    """Replace the body of func_name with the rendered program body."""
    tree = ast.parse(module_source)
    node = None
    for statement in tree.body:
        if (isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
                and statement.name == func_name):
            node = statement
    if node is None:
        raise _RepairError(
            f"cannot find top-level function {func_name!r} in the module")
    if not node.body:
        raise _RepairError(f"function {func_name!r} has an empty body")

    body_lines = _render_body_lines(program, func_name)
    lines = module_source.splitlines()
    had_newline = module_source.endswith("\n")
    first = node.body[0]

    if first.lineno > node.lineno:
        # Normal multi-line function: replace the indented body lines.
        anchor = lines[first.lineno - 1]
        body_indent = anchor[:len(anchor) - len(anchor.lstrip())]
        prefix: list[str] = []
        start = first.lineno - 1
        end = (node.end_lineno or node.lineno) - 1
    else:
        # One-line function: rebuild the "def" header and append a body.
        definition = lines[node.lineno - 1]
        cut = min(first.col_offset, len(definition))
        prefix = [definition[:cut].rstrip()]
        body_indent = " " * (node.col_offset + 4)
        start = node.lineno - 1
        end = (node.end_lineno or node.lineno) - 1

    replacement = list(prefix)
    for line in body_lines:
        token = line[4:] if line.startswith("    ") else line
        token = _rebind_input(token, param_name)
        replacement.append(body_indent + token if token.strip() else "")

    spliced = "\n".join(lines[:start] + replacement + lines[end + 1:])
    if had_newline:
        spliced += "\n"
    try:
        compile(spliced, f"<repaired:{func_name}>", "exec")
    except SyntaxError as exc:
        raise _RepairError(
            f"repaired source does not compile: {exc.msg}") from exc
    return spliced


# --------------------------------------------------------------- pytest run
def _kill_process(proc: subprocess.Popen) -> None:
    if os.name == "posix":
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            return
        except (ProcessLookupError, PermissionError, OSError):
            pass
    try:
        proc.kill()
    except ProcessLookupError:
        pass


def _count_failures(stdout: str, returncode: int) -> int:
    """Parse pytest's final summary line for failed tests plus errors."""
    for line in reversed(stdout.splitlines()):
        if not re.search(r"\bin \d+(?:\.\d+)?s\b", line):
            continue
        if not re.search(r"failed|error|passed|no tests ran", line):
            continue
        failed = re.search(r"(\d+) failed", line)
        errors = re.search(r"(\d+) errors?", line)
        return (int(failed.group(1)) if failed else 0) + (
            int(errors.group(1)) if errors else 0)
    return 1 if returncode != 0 else 0


def _run_pytest(workdir: Path, tests_filename: str) -> dict[str, Any]:
    command = [
        sys.executable, "-m", "pytest", "-q", "--tb=short",
        "-p", "no:cacheprovider", tests_filename,
    ]
    env = dict(os.environ)
    env.pop("PYTEST_ADDOPTS", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    popen_kwargs: dict[str, Any] = {}
    if os.name == "posix":
        popen_kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(
            command, cwd=str(workdir), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            errors="replace", env=env, **popen_kwargs)
    except OSError as exc:
        return {"returncode": -1, "stdout": "",
                "stderr": f"cannot start pytest: {exc}", "failed": 1}
    try:
        stdout, stderr = proc.communicate(timeout=PYTEST_TIMEOUT)
    except subprocess.TimeoutExpired:
        _kill_process(proc)
        try:
            stdout, stderr = proc.communicate(timeout=5.0)
        except subprocess.TimeoutExpired:  # pragma: no cover - defensive
            stdout, stderr = "", ""
        return {
            "returncode": -1,
            "stdout": stdout or "",
            "stderr": (f"pytest timed out after {PYTEST_TIMEOUT:g}s\n"
                       + (stderr or "")),
            "failed": 1,
        }
    stdout = stdout or ""
    return {
        "returncode": int(proc.returncode),
        "stdout": stdout,
        "stderr": stderr or "",
        "failed": _count_failures(stdout, int(proc.returncode)),
    }


def _failure_hint(stdout: str) -> str:
    for line in stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("E ") and stripped != "E":
            return stripped[:300]
    for line in stdout.splitlines():
        if "Error" in line:
            return line.strip()[:300]
    return ""


# ----------------------------------------------------------------- workdir
def _write_module(workdir: Path, module_name: str, source: str) -> Path:
    """Write source as module_name in workdir (package __init__ files too)."""
    parts = module_name.split(".")
    for depth in range(1, len(parts)):
        init = workdir.joinpath(*parts[:depth]) / "__init__.py"
        init.parent.mkdir(parents=True, exist_ok=True)
        if not init.exists():
            init.write_text("", encoding="utf-8")
    target = workdir / _module_relpath(module_name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source, encoding="utf-8")
    return target


def _split_examples(pairs: list[tuple[Any, Any]]):
    return list(pairs[:MAX_VISIBLE]), list(pairs[MAX_VISIBLE:])


def _make_result(*, repaired: bool, path: Any, function: str,
                 failures_before: int, failures_after: int, examples: int,
                 program: str, started: float, log: list[str]) -> RepairResult:
    return RepairResult(
        repaired=bool(repaired),
        path=str(path),
        function=str(function),
        failures_before=int(failures_before),
        failures_after=int(failures_after),
        examples=int(examples),
        program=str(program),
        elapsed=round(time.perf_counter() - started, 6),
        log="\n".join(log),
    )


# ------------------------------------------------------------ main pipeline
def _run_repair(*, module_source: str, tests_source: str, module_name: str,
                tests_filename: str, dest: Path, max_cost: int, budget: float,
                started: float) -> RepairResult:
    log: list[str] = []
    with tempfile.TemporaryDirectory(prefix="praxis_repair_work_") as scratch:
        workdir = Path(scratch)
        module_path = _write_module(workdir, module_name, module_source)
        if _module_relpath(module_name).name == tests_filename:
            tests_filename = "test_" + tests_filename
        test_path = workdir / tests_filename
        test_path.write_text(tests_source, encoding="utf-8")

        run = _run_pytest(workdir, tests_filename)
        before = int(run["failed"])
        log.append(f"[pytest] baseline: {before} failing test(s) "
                   f"(returncode={run['returncode']})")
        if run["returncode"] == 0 and before == 0:
            log.append("[result] tests already pass; nothing to repair")
            return _make_result(
                repaired=False, path=dest, function="", failures_before=0,
                failures_after=0, examples=0, program="", started=started,
                log=log)

        try:
            module_tree = ast.parse(module_source)
        except SyntaxError as exc:
            log.append("[module] source is not valid Python: "
                       f"{exc.msg} (line {exc.lineno})")
            return _make_result(
                repaired=False, path=dest, function="", failures_before=before,
                failures_after=before, examples=0, program="",
                started=started, log=log)

        functions = _top_level_functions(module_tree)
        examples_by_name = _examples_by_name(tests_source)
        failing_names = _failing_call_names(
            tests_source, run["stdout"], tests_filename)
        target = _select_target(functions, examples_by_name, failing_names)
        if target is None:
            log.append("[localize] no module-level function called by literal "
                       "assertions could be identified; nothing to repair")
            return _make_result(
                repaired=False, path=dest, function="", failures_before=before,
                failures_after=before, examples=0, program="",
                started=started, log=log)
        pairs = examples_by_name[target]
        log.append(f"[localize] target function '{target}' "
                   f"({len(pairs)} literal assertion example(s))")
        if len(pairs) < MIN_EXAMPLES:
            log.append(f"[examples] need at least {MIN_EXAMPLES} literal "
                       f"examples, found {len(pairs)}")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program="", started=started, log=log)

        try:
            parameter = _unary_parameter(functions[target])
        except _Unsupported as exc:
            log.append(f"[localize] cannot repair '{target}': {exc}")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program="", started=started, log=log)

        if not _target_accessible(tests_source, module_name, target):
            test_path.write_text(
                _inject_import(tests_source, module_name, target),
                encoding="utf-8")
            run = _run_pytest(workdir, tests_filename)
            before = int(run["failed"])
            log.append(f"[tests] injected 'from {module_name} import "
                       f"{target}' (not imported by the tests); baseline now "
                       f"{before} failing test(s)")

        try:
            input_type, output_type = _infer_example_types(pairs)
        except _Unsupported as exc:
            log.append(f"[types] cannot type the examples: {exc}")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program="", started=started, log=log)

        visible, holdout = _split_examples(pairs)
        log.append(f"[types] input {input_type} -> output {output_type}; "
                   f"visible={len(visible)} holdout={len(holdout)}")
        problem = Problem(
            name=f"repair:{target}",
            input_type=input_type,
            output_type=output_type,
            examples=tuple(visible),
            holdout=tuple(holdout),
        )
        solved = synthesize(problem, max_cost=max_cost, time_budget=budget)
        if solved is None:
            log.append(f"[search] no program found within max_cost={max_cost} "
                       f"and budget={budget:g}s")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program="", started=started, log=log)
        program = solved.program
        if not verify_program(program, pairs):
            log.append("[search] internal mismatch between examples and the "
                       "synthesized program")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program="", started=started, log=log)
        log.append(f"[search] solved cost={solved.cost} "
                   f"candidates={solved.candidates} "
                   f"in {solved.elapsed:.3f}s: {program}")

        try:
            repaired_source = _splice_body(
                module_source, target, parameter, program)
        except _RepairError as exc:
            log.append(f"[splice] cannot rebuild the function: {exc}")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program=str(program),
                started=started, log=log)

        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(repaired_source, encoding="utf-8")
        except OSError as exc:
            log.append(f"[write] cannot write {dest}: {exc}")
            return _make_result(
                repaired=False, path=dest, function=target,
                failures_before=before, failures_after=before,
                examples=len(pairs), program=str(program),
                started=started, log=log)
        log.append(f"[write] {dest}")

        module_path.write_text(repaired_source, encoding="utf-8")
        after_run = _run_pytest(workdir, tests_filename)
        after = int(after_run["failed"])
        repaired = after_run["returncode"] == 0 and after == 0
        log.append(f"[pytest] after: {after} failing test(s) "
                   f"(returncode={after_run['returncode']})")
        if not repaired:
            hint = _failure_hint(after_run["stdout"])
            if hint:
                log.append(f"[pytest] first failure: {hint}")
        log.append(f"[result] repaired={repaired}")
        return _make_result(
            repaired=repaired, path=dest, function=target,
            failures_before=before, failures_after=after,
            examples=len(pairs), program=str(program), started=started,
            log=log)


def repair_file(path: str | Path, tests_path: str | Path, max_cost: int = 7,
                budget: float = 5.0,
                out_path: str | Path | None = None) -> RepairResult:
    """Repair the buggy function in path until tests_path passes.

    The module and tests are copied to a scratch directory, pytest is run,
    literal assertion examples are extracted, a replacement body is
    synthesized and spliced into the module, and pytest is rerun.  The repaired
    module is written to out_path when given, otherwise back to path.

    Never raises for unparseable/unsolvable input: the returned RepairResult
    has repaired=False and a human-readable log.
    """
    started = time.perf_counter()
    source_path = Path(path)
    tests_source_path = Path(tests_path)
    destination = Path(out_path) if out_path is not None else source_path
    try:
        module_source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return _make_result(
            repaired=False, path=destination, function="",
            failures_before=0, failures_after=0, examples=0, program="",
            started=started, log=[f"[error] cannot read {source_path}: {exc}"])
    try:
        tests_source = tests_source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return _make_result(
            repaired=False, path=destination, function="",
            failures_before=0, failures_after=0, examples=0, program="",
            started=started,
            log=[f"[error] cannot read {tests_source_path}: {exc}"])

    stem = source_path.stem
    if not _valid_module_name(stem):
        return _make_result(
            repaired=False, path=destination, function="",
            failures_before=0, failures_after=0, examples=0, program="",
            started=started,
            log=[f"[error] module file name {source_path.name!r} is not a "
                 "valid Python module name"])
    module_name = stem
    detected = _detect_module_name(tests_source)
    if (detected and _valid_module_name(detected)
            and detected.split(".")[-1] == stem):
        module_name = detected

    tests_filename = tests_source_path.name
    if not tests_filename.endswith(".py"):
        tests_filename += ".py"
    if not (tests_filename.startswith("test_")
            or tests_filename.endswith("_test.py")):
        tests_filename = "test_" + tests_filename

    return _run_repair(
        module_source=module_source, tests_source=tests_source,
        module_name=module_name, tests_filename=tests_filename,
        dest=destination, max_cost=max_cost, budget=budget, started=started)


def repair_source(source: str, tests_source: str, max_cost: int = 7,
                  budget: float = 5.0) -> RepairResult:
    """Repair source in memory against tests_source (no files required).

    A scratch directory is created to run the real pytest oracle; the repaired
    module is kept on disk and its path is reported in RepairResult.path.
    """
    started = time.perf_counter()
    module_name = _detect_module_name(tests_source) or "candidate"
    if not _valid_module_name(module_name):
        module_name = "candidate"
    keep_dir = Path(tempfile.mkdtemp(prefix="praxis_repair_"))
    destination = keep_dir / _module_relpath(module_name)
    return _run_repair(
        module_source=str(source), tests_source=str(tests_source),
        module_name=module_name, tests_filename="test_candidate.py",
        dest=destination, max_cost=max_cost, budget=budget, started=started)
