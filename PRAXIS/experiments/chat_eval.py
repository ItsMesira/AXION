"""Chat evaluation harness: run one arm over the frozen tribunal.

T0 of the training protocol (docs/TRIBUNAL_V0_PLAN.md).  The runner is
single-process and deterministic: it verifies the frozen manifest, loads the
prompts, asks one arm for one observation per prompt, and writes
report.json + report.md.  Results go to runs/tribunal/<version>-<arm>/.

Usage:
    python -m experiments.chat_eval --freeze
    python -m experiments.chat_eval --tribunal tests/tribunal/v0 --out runs/tribunal/v0-ask --arm ask
    python -m experiments.chat_eval --category transform --limit 5

A failing prompt is a measurement, not a process failure: the exit code is 0
when the run completed, 2 when the tribunal or manifest is invalid.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from praxis import nl
from praxis.interp import EvalError, run_program
from praxis.paraphrase import LanguageMemory

from .tribunal import (
    CATEGORY_ORDER,
    Arm,
    Category,
    ManifestDrift,
    Observation,
    Prompt,
    TribunalError,
    build_report,
    evaluate,
    freeze,
    load,
    load_manifest,
    manifest_sha256,
    values_equal,
    verify_manifest,
    write_reports,
)

__all__ = ["AskArm", "Arm", "LanguageArm", "main", "run"]

DEFAULT_TRIBUNAL = "tests/tribunal/v0"
DEFAULT_MAX_COST = 7
DEFAULT_BUDGET = 3.0
DEFAULT_CAP = 5.0


class AskArm:
    """The current natural-language front end, with no learned state.

    It calls nl.solve_text directly (grammar -> generated examples ->
    synthesis).  The generated examples are the arm's own training signal;
    the tribunal probes are held out and are never shown to it.
    """

    name = "ask"

    def __init__(self, max_cost: int = DEFAULT_MAX_COST,
                 budget: float = DEFAULT_BUDGET,
                 cap: float = DEFAULT_CAP,
                 max_candidates: int | None = None) -> None:
        self.max_cost = max_cost
        self.budget = budget
        self.cap = cap
        self.max_candidates = max_candidates

    @property
    def budget_info(self) -> dict:
        return {"max_cost": self.max_cost, "solve_budget_s": self.budget,
                "per_prompt_cap_s": self.cap,
                "max_candidates": self.max_candidates}

    def _solve(self, text: str):
        """One solve; subclasses may consult learned language first."""
        return nl.solve_text(text, max_cost=self.max_cost, budget=self.budget,
                             max_candidates=self.max_candidates)

    def answer(self, prompt: Prompt) -> Observation:
        started = time.perf_counter()
        total = len(prompt.probes)
        program, task, solve_elapsed = self._solve(
            prompt.text or prompt.prompt_text)
        latency = time.perf_counter() - started
        pattern = task.pattern if task is not None else None
        if solve_elapsed > self.cap:
            return Observation(
                status="error", latency=latency,
                detail=(f"search took {solve_elapsed:.2f}s, over the "
                        f"{self.cap:.1f}s per-prompt cap"),
                diagnosis="time_cap", pattern=pattern, probes_total=total)
        if program is None:
            diagnosis = "unparsed" if task is None else "unsolvable"
            return Observation(
                status="no_program", latency=latency,
                detail=("grammar did not recognise the text"
                        if task is None else
                        f"grammar parsed {pattern} but search found no program"),
                diagnosis=diagnosis, pattern=pattern, probes_total=total)

        passed = 0
        for index, (input_value, expected) in enumerate(prompt.probes, start=1):
            try:
                got = run_program(program, input_value)
            except (EvalError, RecursionError) as exc:
                return Observation(
                    status="wrong", latency=latency,
                    detail=f"probe {index} raised {type(exc).__name__}: {exc}",
                    diagnosis="probe_error", pattern=pattern,
                    probes_passed=passed, probes_total=total)
            if not values_equal(got, expected):
                return Observation(
                    status="wrong", latency=latency,
                    detail=(f"probe {index}: expected {expected!r}, "
                            f"got {got!r}"),
                    diagnosis="probe_mismatch", pattern=pattern,
                    probes_passed=passed, probes_total=total)
            passed += 1
        return Observation(
            status="solved", latency=latency,
            detail=f"{passed}/{total} probes matched",
            diagnosis="program_found", pattern=pattern,
            probes_passed=passed, probes_total=total)


class LanguageArm(AskArm):
    """The ask arm with a learned language memory (the T1 +language arm).

    The built-in grammar always wins: LanguageMemory only rewrites text the
    grammar could not parse.  That is what keeps learned rules from
    shadowing known behaviour.
    """

    name = "language"

    def __init__(self, memory_path: str | Path, *,
                 max_cost: int = DEFAULT_MAX_COST,
                 budget: float = DEFAULT_BUDGET,
                 cap: float = DEFAULT_CAP,
                 max_candidates: int | None = None) -> None:
        super().__init__(max_cost=max_cost, budget=budget, cap=cap,
                         max_candidates=max_candidates)
        self.memory_path = Path(memory_path)
        self.memory = LanguageMemory(self.memory_path)

    def _solve(self, text: str):
        return self.memory.solve_text(
            text, max_cost=self.max_cost, budget=self.budget,
            max_candidates=self.max_candidates)


def _trim(categories: tuple[Category, ...], limit: int) -> tuple[Category, ...]:
    """Keep the first limit prompts in category order."""
    if limit <= 0:
        return categories
    remaining = limit
    kept: list[Category] = []
    for category in categories:
        if remaining <= 0:
            break
        prompts = category.prompts[:remaining]
        remaining -= len(prompts)
        kept.append(Category(category.name, category.path, tuple(prompts)))
    return tuple(kept)


def run(tribunal_dir: str | Path, arm: Arm, *,
        categories: tuple[str, ...] = (), limit: int = 0,
        strict_counts: bool = True, command: str = "",
        timestamp: str | None = None) -> dict:
    """Verify, load, evaluate and report.  Does not write any file."""
    manifest = verify_manifest(tribunal_dir)
    loaded = load(tribunal_dir, strict_counts=strict_counts)
    selected = tuple(c for c in loaded
                     if not categories or c.name in categories)
    if categories and not selected:
        raise TribunalError(f"no category matched {sorted(categories)}")
    selected = _trim(selected, limit)
    rows = evaluate(selected, arm)
    report = build_report(
        selected, rows, arm=arm.name, manifest=manifest,
        manifest_digest=manifest_sha256(tribunal_dir),
        command=command, budget=getattr(arm, "budget_info", {}),
        timestamp=timestamp)
    if categories or limit:
        report["subset"] = {
            "categories": sorted(categories) if categories else [],
            "limit": limit,
            "n_runnable": report["metrics"]["n"],
        }
    return report


def _default_out(tribunal_dir: str | Path, arm: str, subset: bool) -> str:
    version = load_manifest(tribunal_dir).get("version", "v0")
    suffix = "-subset" if subset else ""
    return f"runs/tribunal/{version}-{arm}{suffix}"


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="python -m experiments.chat_eval",
        description="Run one arm over the frozen PRAXIS tribunal.")
    parser.add_argument("--tribunal", default=DEFAULT_TRIBUNAL,
                        help="tribunal directory (default: tests/tribunal/v0)")
    parser.add_argument("--out", default="",
                        help="output directory (default: runs/tribunal/<v>-<arm>)")
    parser.add_argument("--arm", default="ask", choices=["ask", "language"])
    parser.add_argument("--memory", default="",
                        help="language-memory JSON for --arm language")
    parser.add_argument("--category", action="append", default=[],
                        choices=list(CATEGORY_ORDER),
                        help="limit the run to a category (repeatable)")
    parser.add_argument("--limit", type=int, default=0,
                        help="limit the total number of prompts")
    parser.add_argument("--max-cost", type=int, default=DEFAULT_MAX_COST)
    parser.add_argument("--budget", type=float, default=DEFAULT_BUDGET,
                        help="per-prompt synthesis budget in seconds")
    parser.add_argument("--max-candidates", type=int, default=0,
                        help="bound the search by candidate count (0 = none)")
    parser.add_argument("--time-cap", type=float, default=DEFAULT_CAP,
                        help="per-prompt wall-clock cap in seconds")
    parser.add_argument("--summary", default="",
                        help="markdown file embedded under 'What this baseline says'")
    parser.add_argument("--json", action="store_true",
                        help="print the report JSON instead of the table")
    parser.add_argument("--freeze", action="store_true",
                        help="write manifest.json over the current fixtures")
    args = parser.parse_args(argv)

    if args.freeze:
        try:
            manifest = freeze(args.tribunal)
        except TribunalError as exc:
            print(f"tribunal error: {exc}", file=sys.stderr)
            return 2
        print(f"froze {args.tribunal}: {manifest['count']} prompts")
        for name, digest in manifest["files"].items():
            print(f"  {name}  {digest}")
        return 0

    summary = None
    if args.summary:
        try:
            summary = Path(args.summary).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"cannot read summary: {exc}", file=sys.stderr)
            return 2

    if args.arm == "language":
        if not args.memory:
            print("--arm language needs --memory PATH", file=sys.stderr)
            return 2
        try:
            arm = LanguageArm(args.memory, max_cost=args.max_cost,
                              budget=args.budget, cap=args.time_cap,
                              max_candidates=args.max_candidates or None)
        except ValueError as exc:
            print(f"cannot open language memory: {exc}", file=sys.stderr)
            return 2
    else:
        arm = AskArm(max_cost=args.max_cost, budget=args.budget,
                     cap=args.time_cap,
                     max_candidates=args.max_candidates or None)
    try:
        report = run(
            args.tribunal, arm, categories=tuple(args.category),
            limit=args.limit,
            command="python -m experiments.chat_eval " + " ".join(argv))
    except ManifestDrift as exc:
        print(f"refusing to run: {exc}", file=sys.stderr)
        print("a changed prompt set is a new version, not a drift override",
              file=sys.stderr)
        return 2
    except TribunalError as exc:
        print(f"tribunal error: {exc}", file=sys.stderr)
        return 2

    out = args.out or _default_out(
        args.tribunal, args.arm, bool(args.category or args.limit))
    json_path, md_path = write_reports(report, out, summary=summary)
    if args.json:
        import json
        print(json.dumps(report, indent=2))
    else:
        print(md_path.read_text(encoding="utf-8"))
    print(f"wrote {json_path} and {md_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
