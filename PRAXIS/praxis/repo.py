"""Repository-level repair for PRAXIS.

praxis.repair repairs one module against one test file.  This module works on a
whole repository: it runs the repository's own pytest suite, localizes every
failing test to the module/function that implements it (across packages and
several modules), and repairs the functions one at a time, rerunning the full
suite after each fix.

Everything happens in a copy of the repository.  The caller's tree is never
modified unless apply=True is requested, and only files that were actually
repaired are written back.

Pipeline
--------
1. Copy the repository (without .git/.venv/caches) to a scratch directory and
   run "python -m pytest -q --tb=short" there.
2. Parse the FAILED test ids from the pytest summary and group them by test
   file.  Each round picks one still-failing test file.
3. Re-run that one test file, parse the failing assertion lines, and read the
   literal "assert f(<literal>) == <literal>" examples from the test source.
4. Localize the implementation module: the modules imported by the test file
   are tried first, then every other importable module is scored by how many
   failing function names it defines.
5. For each candidate function (failing ones first), synthesize a replacement
   body with the PRAXIS engine, splice it in, rerun that test file, and keep
   the change only when the failure count strictly decreased.  Otherwise the
   original module text is restored and the next candidate is tried.
6. Rerun the whole suite; repeat until it is green, no file can be improved,
   or the round budget is exhausted.

The engine is the same from-scratch synthesizer as praxis.repair: no learned
model, no pretrained weights, pytest is the only oracle.
"""
from __future__ import annotations

import ast
import keyword
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from . import repair as _repair
from .search import Problem, synthesize, verify_program

__all__ = [
    "RepoScan",
    "ModuleFix",
    "RepoFixResult",
    "scan_repo",
    "fix_repo",
]

#: Wall-clock limit for one repository-wide pytest subprocess.
PYTEST_TIMEOUT = 180.0

#: Directories that are never copied nor scanned for implementation modules.
_IGNORED_DIRS = frozenset({
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules",
    "build", "dist", ".tox", ".nox", "site-packages", ".idea", ".vscode",
})

#: Directories whose Python files are tests, not implementation modules.
_TEST_DIRS = frozenset({"tests", "test", "testing", "test_suite"})

#: Directories that hold vendored/third-party code, not the project itself.
_VENDOR_DIRS = frozenset({"vendor", "vendors", "third_party", "thirdparty",
                          "external", "externals", "site-packages"})

#: Root directories that may prefix an importable package.
_SOURCE_ROOTS = ("", "src", "lib", "python")

_COPY_IGNORE = shutil.ignore_patterns(
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules",
    "build", "dist", "*.pyc", "*.pyo",
)


# ------------------------------------------------------------------ results
@dataclass
class RepoScan:
    """Result of running the repository test suite without changing it."""

    root: str
    tests: int
    passed: int
    failed: int
    failed_ids: list[str]
    returncode: int
    elapsed: float
    log: str

    @property
    def ok(self) -> bool:
        return self.failed == 0 and self.returncode == 0 and self.tests > 0

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "tests": self.tests,
            "passed": self.passed,
            "failed": self.failed,
            "failed_ids": list(self.failed_ids),
            "returncode": self.returncode,
            "ok": self.ok,
            "elapsed": self.elapsed,
            "log": self.log,
        }


@dataclass
class ModuleFix:
    """One accepted function-body repair."""

    test_file: str
    module_file: str
    module_name: str
    function: str
    examples: int
    failures_before: int
    failures_after: int
    program: str

    def to_dict(self) -> dict:
        return {
            "test_file": self.test_file,
            "module_file": self.module_file,
            "module_name": self.module_name,
            "function": self.function,
            "examples": self.examples,
            "failures_before": self.failures_before,
            "failures_after": self.failures_after,
            "program": self.program,
        }


@dataclass
class RepoFixResult:
    """Outcome of fix_repo."""

    root: str
    repo_copy: str
    ok: bool
    repaired: bool
    applied: bool
    tests_before: int
    tests_after: int
    passed_before: int
    passed_after: int
    failed_before: int
    failed_after: int
    rounds: int
    fixes: list[ModuleFix] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    elapsed: float = 0.0
    log: str = ""

    def to_dict(self) -> dict:
        return {
            "root": self.root,
            "repo_copy": self.repo_copy,
            "ok": self.ok,
            "repaired": self.repaired,
            "applied": self.applied,
            "tests_before": self.tests_before,
            "tests_after": self.tests_after,
            "passed_before": self.passed_before,
            "passed_after": self.passed_after,
            "failed_before": self.failed_before,
            "failed_after": self.failed_after,
            "rounds": self.rounds,
            "fixes": [f.to_dict() for f in self.fixes],
            "changed": list(self.changed),
            "elapsed": self.elapsed,
            "log": self.log,
        }


# ------------------------------------------------------------------ pytest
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


def _run_pytest(workdir: Path, *extra: str) -> dict:
    """Run pytest in workdir and return {returncode, stdout, stderr}."""
    command = [
        sys.executable, "-m", "pytest", "-q", "--tb=short",
        "-p", "no:cacheprovider", *extra,
    ]
    env = dict(os.environ)
    env.pop("PYTEST_ADDOPTS", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    popen_kwargs: dict = {}
    if os.name == "posix":
        popen_kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(
            command, cwd=str(workdir), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            errors="replace", env=env, **popen_kwargs)
    except OSError as exc:
        return {"returncode": -1, "stdout": "", "stderr": str(exc)}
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
        }
    return {
        "returncode": int(proc.returncode),
        "stdout": stdout or "",
        "stderr": stderr or "",
    }


def _parse_output(run: dict) -> dict:
    """Extract counts and failing test ids from one pytest run."""
    stdout = run.get("stdout") or ""
    passed = failed = errors = skipped = 0
    found = False
    for line in reversed(stdout.splitlines()):
        if " in " not in line:
            continue
        if not re.search(r"\b(passed|failed|error|no tests ran)\b", line):
            continue
        passed = int(re.search(r"(\d+) passed", line).group(1)) if re.search(r"(\d+) passed", line) else 0
        failed = int(re.search(r"(\d+) failed", line).group(1)) if re.search(r"(\d+) failed", line) else 0
        errors = int(re.search(r"(\d+) errors?", line).group(1)) if re.search(r"(\d+) errors?", line) else 0
        skipped = int(re.search(r"(\d+) skipped", line).group(1)) if re.search(r"(\d+) skipped", line) else 0
        found = True
        break
    if not found:
        rc = int(run.get("returncode") or 0)
        if rc not in (0, 5):
            failed = 1
    failed_ids = [m.group(1) for m in
                  re.finditer(r"^(?:FAILED|ERROR)\s+(\S+)", stdout, re.MULTILINE)]
    return {
        "returncode": int(run.get("returncode") or 0),
        "stdout": stdout,
        "stderr": run.get("stderr") or "",
        "passed": passed,
        "failed": failed + errors,
        "errors": errors,
        "skipped": skipped,
        "failed_ids": failed_ids,
    }


def _suite(workdir: Path) -> dict:
    return _parse_output(_run_pytest(workdir))


def _tests_count(report: dict) -> int:
    return int(report["passed"]) + int(report["failed"])


def _group_failed(report: dict) -> list[tuple[str, list[str]]]:
    """Group failed ids by test file, preserving first-seen order."""
    groups: dict[str, list[str]] = {}
    for nodeid in report.get("failed_ids", []):
        test_file = nodeid.split("::", 1)[0]
        groups.setdefault(test_file, []).append(nodeid)
    return list(groups.items())


# ------------------------------------------------------------- repo layout
def _is_test_path(rel: Path) -> bool:
    parts = rel.parts
    if any(part in _TEST_DIRS for part in parts[:-1]):
        return True
    name = rel.name
    return (name.startswith("test_") or name.endswith("_test.py")
            or name == "conftest.py")


def _iter_py_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in _IGNORED_DIRS and d not in _VENDOR_DIRS
            and not d.startswith(".")
        )
        for name in sorted(filenames):
            if not name.endswith(".py"):
                continue
            path = Path(dirpath) / name
            try:
                rel = path.relative_to(root)
            except ValueError:  # pragma: no cover - defensive
                continue
            if _is_test_path(rel):
                continue
            yield path


def _module_name(path: Path, root: Path) -> str | None:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return None
    parts = list(rel.parts)
    if parts and parts[0] in _SOURCE_ROOTS[1:]:
        parts = parts[1:]
    if not parts:
        return None
    if parts[-1] in ("__init__.py",):
        parts = parts[:-1]
    else:
        parts[-1] = Path(parts[-1]).stem
    if not parts or not all(p.isidentifier() and not keyword.iskeyword(p) for p in parts):
        return None
    return ".".join(parts)


def _resolve_import_path(repo: Path, module: str) -> Path | None:
    parts = module.split(".")
    if not parts or not all(p.isidentifier() for p in parts):
        return None
    for base_name in _SOURCE_ROOTS:
        base = repo / base_name if base_name else repo
        target = base.joinpath(*parts)
        for candidate in (target.with_suffix(".py"), target / "__init__.py"):
            if candidate.is_file():
                return candidate
    return None


def _imported_modules(tests_source: str) -> list[str]:
    """Module names imported by a test file, in source order."""
    try:
        tree = ast.parse(tests_source)
    except SyntaxError:
        return []
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                out.append(node.module)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                out.append(alias.name)
    return out


def _top_functions(path: Path) -> dict[str, ast.AST]:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, UnicodeError, SyntaxError):
        return {}
    return _repair._top_level_functions(tree)


def _locate_candidates(repo: Path, tests_source: str,
                       failing: set[str],
                       examples: dict[str, list]) -> list[tuple[str, Path]]:
    """Implementation modules that define the functions the test file uses.

    Modules imported by the test file come first; every other module is scored
    by how many failing/asserted function names it defines.  Returns
    (module_name, path) pairs, best first.
    """
    scored: dict[Path, tuple[int, int, int, str]] = {}
    ordered: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    imported = set(_imported_modules(tests_source))

    for module in _imported_modules(tests_source):
        path = _resolve_import_path(repo, module)
        if path is not None and path not in seen:
            seen.add(path)
            ordered.append((module, path))

    for path in _iter_py_files(repo):
        if path in seen:
            continue
        name = _module_name(path, repo)
        if name is None:
            continue
        seen.add(path)
        ordered.append((name, path))

    for name, path in ordered:
        functions = _top_functions(path)
        if not functions:
            continue
        fail_hits = len(failing & functions.keys())
        example_hits = len(examples.keys() & functions.keys())
        if fail_hits + example_hits == 0:
            continue
        # The import order gives a small tie-breaking bonus.
        scored[path] = (fail_hits, example_hits,
                        1 if name in imported else 0, name)
    ranked = sorted(
        scored.items(),
        key=lambda item: (-item[1][0], -item[1][1], -item[1][2], str(item[0])),
    )
    return [(meta[3], path) for path, meta in ranked]


# ------------------------------------------------------------------ repair
def _ordered_targets(functions: dict[str, ast.AST],
                     examples: dict[str, list],
                     failing: set[str]) -> list[str]:
    candidates = [name for name in examples if name in functions]
    failing_hits = [name for name in candidates if name in failing]
    pool = failing_hits or candidates
    return sorted(pool, key=lambda name: (-len(examples[name]), name))


def _attempt_module(repo: Path, test_rel: str, tests_source: str,
                    module_name: str, module_path: Path,
                    examples: dict[str, list], failing: set[str],
                    max_cost: int, budget: float) -> tuple[ModuleFix | None, str]:
    """Try to repair one function in module_path; return (fix, note)."""
    module_source = module_path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(module_source)
    except SyntaxError:
        return None, f"[skip] {module_name}: module is not valid Python"
    functions = _repair._top_level_functions(tree)
    targets = _ordered_targets(functions, examples, failing)
    if not targets:
        return None, f"[skip] {module_name}: no asserted function defined"

    baseline = None
    for target in targets:
        pairs = examples.get(target, [])
        if len(pairs) < _repair.MIN_EXAMPLES:
            continue
        if not _repair._target_accessible(tests_source, module_name, target):
            continue
        try:
            parameter = _repair._unary_parameter(functions[target])
            input_type, output_type = _repair._infer_example_types(pairs)
        except _repair._Unsupported:
            continue

        if baseline is None:
            run = _repair._run_pytest(repo, test_rel)
            baseline = int(run["failed"])
            if baseline == 0:
                return None, f"[skip] {test_rel}: already passing"

        visible, holdout = _repair._split_examples(pairs)
        problem = Problem(
            name=f"repo:{module_name}.{target}",
            input_type=input_type,
            output_type=output_type,
            examples=tuple(visible),
            holdout=tuple(holdout),
        )
        solved = synthesize(problem, max_cost=max_cost, time_budget=budget)
        if solved is None:
            continue
        if not verify_program(solved.program, pairs):
            continue
        try:
            repaired_source = _repair._splice_body(
                module_source, target, parameter, solved.program)
        except Exception:
            continue

        module_path.write_text(repaired_source, encoding="utf-8")
        after_run = _repair._run_pytest(repo, test_rel)
        after = int(after_run["failed"])
        if after < baseline:
            return (
                ModuleFix(
                    test_file=test_rel,
                    module_file=_rel_posix(module_path, repo),
                    module_name=module_name,
                    function=target,
                    examples=len(pairs),
                    failures_before=baseline,
                    failures_after=after,
                    program=str(solved.program),
                ),
                f"[repair] {module_name}.{target}: cost={solved.cost} "
                f"examples={len(pairs)} ({baseline} -> {after} failing in {test_rel})",
            )
        module_path.write_text(module_source, encoding="utf-8")
    return None, f"[skip] {module_name}: no synthesizable repair among {len(targets)} candidate(s)"


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:  # pragma: no cover - defensive
        return path.as_posix()


def _repair_test_file(repo: Path, test_rel: str, tests_source: str,
                      max_cost: int, budget: float,
                      notes: list[str]) -> ModuleFix | None:
    """Repair the next failing function covered by one test file."""
    run = _repair._run_pytest(repo, test_rel)
    before = int(run["failed"])
    if before == 0:
        return None
    failing = _repair._failing_call_names(
        tests_source, run["stdout"], Path(test_rel).name)
    examples = _repair._examples_by_name(tests_source)
    notes.append(f"[localize] {test_rel}: {before} failing test(s), "
                 f"calls={sorted(failing) or 'unparsed'}")
    if not failing and not examples:
        return None
    for module_name, module_path in _locate_candidates(
            repo, tests_source, failing, examples):
        fix, note = _attempt_module(
            repo, test_rel, tests_source, module_name, module_path,
            examples, failing, max_cost, budget)
        notes.append(note)
        if fix is not None:
            return fix
    return None


# ------------------------------------------------------------------- API
def scan_repo(root: str | Path) -> RepoScan:
    """Run the repository's pytest suite and report failures (read-only)."""
    started = time.perf_counter()
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise NotADirectoryError(f"not a directory: {root_path}")
    report = _suite(root_path)
    tests = _tests_count(report)
    elapsed = time.perf_counter() - started
    log = (
        f"[repo] {root_path}\n"
        f"[pytest] {report['failed']} failed, {report['passed']} passed "
        f"({tests} test(s), returncode={report['returncode']}) "
        f"in {elapsed:.2f}s"
    )
    return RepoScan(
        root=str(root_path),
        tests=tests,
        passed=int(report["passed"]),
        failed=int(report["failed"]),
        failed_ids=list(report["failed_ids"]),
        returncode=int(report["returncode"]),
        elapsed=round(elapsed, 6),
        log=log,
    )


def fix_repo(root: str | Path, *, apply: bool = False,
             max_rounds: int = 24, max_cost: int = 7,
             budget: float = 3.0, out_dir: str | Path | None = None
             ) -> RepoFixResult:
    """Repair failing functions across a repository until its tests pass.

    The repository is copied to a scratch directory; the source tree is only
    written to when apply=True.  Never raises for unsolvable tests: the result
    reports what changed and why the remaining failures were skipped.

    Parameters
    ----------
    root : repository directory (must contain a runnable pytest suite)
    apply : copy successfully repaired modules back into root
    max_rounds : maximum number of repair attempts across the repository
    max_cost : PRAXIS synthesis cost limit per function
    budget : synthesis wall-clock budget (seconds) per function
    out_dir : optional existing-empty directory to receive the repaired copy
    """
    started = time.perf_counter()
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise NotADirectoryError(f"not a directory: {root_path}")

    if out_dir is not None:
        copy_root = Path(out_dir).expanduser().resolve()
        if copy_root.exists() and any(copy_root.iterdir()):
            raise FileExistsError(f"out_dir is not empty: {copy_root}")
        copy_root.mkdir(parents=True, exist_ok=True)
        repo_copy = copy_root
    else:
        repo_copy = Path(tempfile.mkdtemp(prefix="praxis_repo_")) / "repo"
    shutil.copytree(root_path, repo_copy, ignore=_COPY_IGNORE,
                    dirs_exist_ok=True)

    log: list[str] = [f"[repo] {root_path}", f"[copy] {repo_copy}"]
    report = _suite(repo_copy)
    baseline = report
    log.append(f"[pytest] baseline: {baseline['failed']} failed, "
               f"{baseline['passed']} passed "
               f"({_tests_count(baseline)} test(s), "
               f"returncode={baseline['returncode']})")

    fixes: list[ModuleFix] = []
    changed: set[str] = set()
    stalled: set[str] = set()
    rounds = 0
    notes: list[str] = []

    while report["failed"] > 0 and rounds < max_rounds:
        groups = _group_failed(report)
        if not groups:
            break
        progressed = False
        for test_file, _ids in groups:
            if test_file in stalled:
                continue
            if rounds >= max_rounds:
                break
            rounds += 1
            try:
                tests_source = (repo_copy / test_file).read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                stalled.add(test_file)
                notes.append(f"[skip] cannot read {test_file}")
                continue
            file_notes: list[str] = []
            fix = _repair_test_file(repo_copy, test_file, tests_source,
                                    max_cost, budget, file_notes)
            notes.extend(file_notes)
            if fix is None:
                stalled.add(test_file)
                notes.append(f"[round {rounds}] {test_file}: no repair found")
                continue
            fixes.append(fix)
            changed.add(fix.module_file)
            notes.append(f"[round {rounds}] repaired {fix.module_file}::"
                         f"{fix.function} ({fix.failures_before} -> "
                         f"{fix.failures_after} failing in {test_file})")
            report = _suite(repo_copy)
            notes.append(f"[pytest] after round {rounds}: {report['failed']} "
                         f"failed, {report['passed']} passed")
            progressed = True
            break
        if not progressed:
            break

    final = report
    ok = (final["returncode"] == 0 and final["failed"] == 0
          and _tests_count(final) > 0)
    applied = False
    if apply and changed:
        for rel in sorted(changed):
            src = repo_copy / rel
            dst = root_path / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
        applied = True
        log.append(f"[apply] wrote {len(changed)} repaired module(s) back "
                   f"to {root_path}")

    if ok:
        status = "all tests pass"
    elif final["failed"]:
        status = f"{final['failed']} test(s) still failing"
    else:
        status = "no tests collected"
    log.extend(notes)
    log.append(f"[result] {status}; repaired={bool(fixes)} "
               f"applied={applied} fixes={len(fixes)}")
    elapsed = time.perf_counter() - started
    return RepoFixResult(
        root=str(root_path),
        repo_copy=str(repo_copy),
        ok=ok,
        repaired=bool(fixes) and ok,
        applied=applied,
        tests_before=_tests_count(baseline),
        tests_after=_tests_count(final),
        passed_before=int(baseline["passed"]),
        passed_after=int(final["passed"]),
        failed_before=int(baseline["failed"]),
        failed_after=int(final["failed"]),
        rounds=rounds,
        fixes=fixes,
        changed=sorted(changed),
        elapsed=round(elapsed, 6),
        log="\n".join(log),
    )
