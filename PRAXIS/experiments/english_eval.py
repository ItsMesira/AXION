"""English evaluation harness: run one arm over the frozen ECT v0.

E0 of the approved English plan (docs/PLAN_ENGLISH.md). The runner verifies
the frozen manifest, loads the prompts, asks one arm for one observation per
prompt, and writes report.json + report.md under runs/english/.

Usage:
    python -m experiments.english_eval --freeze
    python -m experiments.english_eval --validate
    python -m experiments.english_eval --ect tests/english/v0 --arm ask --out runs/english/v0-ask
    python -m experiments.english_eval --ect tests/english/v0 --arm chat --out runs/english/v0-chat

The baseline arms are deliberately modest:
  ask  - the plain natural-language front end (nl.solve_text), last turn only;
  chat - the same engine plus the current typed follow-up catalog and the
         rule-based intent classifier (the W1 conversational surface).
A failing prompt is a measurement, not a process failure; the exit code is 0
when the run completed and 2 when the instrument is invalid.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from praxis import lang, nl, nl2
from praxis.chat import context as ctx
from praxis.chat import intent as intent_mod
from praxis.chat.reasoner import Reasoner
from praxis.interp import EvalError, run_program

from .ect import (
    CATEGORY_ORDER, ECTError, Arm, Category, ManifestDrift, Observation,
    Prompt, build_report, evaluate, freeze, load, load_manifest,
    manifest_sha256, values_equal, verify_manifest, write_reports,
)

__all__ = ["AskArm", "ChatArm", "main", "run"]

DEFAULT_ECT = "tests/english/v0"
DEFAULT_MAX_COST = 7
DEFAULT_BUDGET = 8.0
DEFAULT_CAP = 10.0
DEFAULT_CANDIDATES = 500_000


class AskArm:
    """The plain natural-language front end, with no discourse state."""

    name = "ask"

    def __init__(self, max_cost: int = DEFAULT_MAX_COST,
                 budget: float = DEFAULT_BUDGET, cap: float = DEFAULT_CAP,
                 max_candidates: int | None = DEFAULT_CANDIDATES) -> None:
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
        return nl.solve_text(text, max_cost=self.max_cost,
                             budget=self.budget,
                             max_candidates=self.max_candidates)

    def _check(self, program, prompt: Prompt, latency: float,
               pattern: str | None, derivation=()) -> Observation:
        total = len(prompt.probes)
        if not total:
            return Observation(status="solved", latency=latency,
                               detail="program found; prompt has no probes",
                               diagnosis="no_probes", pattern=pattern)
        passed = 0
        for index, (input_value, expected) in enumerate(prompt.probes, start=1):
            try:
                got = run_program(program, input_value)
            except (EvalError, RecursionError) as exc:
                return Observation(
                    status="wrong", latency=latency,
                    detail="probe " + str(index) + " raised "
                           + type(exc).__name__ + ": " + str(exc),
                    diagnosis="probe_error", pattern=pattern,
                    probes_passed=passed, probes_total=total)
            if not values_equal(got, expected):
                return Observation(
                    status="wrong", latency=latency,
                    detail=("probe " + str(index) + ": expected "
                            + repr(expected) + ", got " + repr(got)),
                    diagnosis="probe_mismatch", pattern=pattern,
                    probes_passed=passed, probes_total=total)
            passed += 1
        detail = str(passed) + "/" + str(total) + " probes matched"
        if derivation:
            detail += "; steps: " + " | ".join(derivation[:6])
        return Observation(status="solved", latency=latency,
                           detail=detail,
                           diagnosis="program_found", pattern=pattern,
                           probes_passed=passed, probes_total=total)

    def answer(self, prompt: Prompt) -> Observation:
        started = time.perf_counter()
        text = prompt.turns[-1] if prompt.turns else (prompt.text or "")
        program, task, elapsed = self._solve(text)
        latency = time.perf_counter() - started
        pattern = task.pattern if task is not None else None
        if elapsed > self.cap:
            return Observation(
                status="error", latency=latency,
                detail="search took " + format(elapsed, ".2f") + "s, over the "
                       + format(self.cap, ".1f") + "s cap",
                diagnosis="time_cap", pattern=pattern)
        if program is None:
            diagnosis = "unparsed" if task is None else "unsolvable"
            if self.name == "parse2":
                return self._decline(text, latency)
            return Observation(status="no_program", latency=latency,
                               detail="no program", diagnosis=diagnosis,
                               pattern=pattern)
        return self._check(program, prompt, latency, pattern)


class ChatArm(AskArm):
    """The W1 conversational surface: typed follow-ups + intent rules.

    For anaphora prompts it executes the turn script on each probe input:
the first turn is solved as a fresh task, each later turn is resolved
through the typed follow-up catalog, and the final value is compared.
For a single turn with no reading it reports what the chat layer would do
(refuse on a refusal intent, otherwise clarify), which is what makes the
clarify/refuse categories measurable rather than trivially passed.
    """

    name = "chat"

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.reasoner = Reasoner(memory_path=None,
                                 max_candidates=self.max_candidates or 0,
                                 budget=self.budget)

    def _decline(self, text: str, latency: float) -> Observation:
        classification = intent_mod.classify(text)
        if classification.name == "refuse":
            return Observation(status="refused", latency=latency,
                               detail="refusal intent",
                               diagnosis="refuse_intent")
        return Observation(status="clarified", latency=latency,
                           detail="no reading; one question would be asked",
                           diagnosis="no_reading")

    def answer(self, prompt: Prompt) -> Observation:
        if prompt.turns:
            return self._answer_turns(prompt)
        started = time.perf_counter()
        text = prompt.text or ""
        program, task, elapsed = self._solve(text)
        latency = time.perf_counter() - started
        pattern = task.pattern if task is not None else None
        if elapsed > self.cap:
            return Observation(status="error", latency=latency,
                               detail="search over the time cap",
                               diagnosis="time_cap", pattern=pattern)
        if program is None:
            return self._decline(text, latency)
        return self._check(program, prompt, latency, pattern)

    def _answer_turns(self, prompt: Prompt) -> Observation:
        started = time.perf_counter()
        total = len(prompt.probes)
        if not prompt.turns:
            raise ECTError("anaphora prompt without turns: " + prompt.id)
        passed = 0
        for index, (input_value, expected) in enumerate(prompt.probes, start=1):
            value = input_value
            program, task, elapsed = self._solve(prompt.turns[0])
            if program is None or task is None:
                return self._decline(prompt.turns[0],
                                     time.perf_counter() - started)
            try:
                value = run_program(program, value)
            except (EvalError, RecursionError) as exc:
                return Observation(
                    status="wrong", latency=time.perf_counter() - started,
                    detail="turn 1 raised " + type(exc).__name__,
                    diagnosis="probe_error", pattern=task.pattern,
                    probes_passed=passed, probes_total=total)
            current_type = task.output_type
            failed = None
            for turn in prompt.turns[1:]:
                parsed = ctx.parse_stage(turn)
                if parsed is None:
                    failed = ("no_stage", "follow-up not in the typed catalog")
                    break
                kind, slots = parsed
                canonical = ctx.canonical(kind, current_type, slots)
                if canonical is None:
                    failed = ("stage_type", "stage does not fit the current type")
                    break
                step = self.reasoner.build_stage(kind, slots, canonical)
                if step is None:
                    failed = ("stage_unsolvable", "stage phrase did not solve")
                    break
                try:
                    value = run_program(step.program, value)
                except (EvalError, RecursionError) as exc:
                    failed = ("probe_error", "stage raised "
                              + type(exc).__name__)
                    break
                current_type = step.output_type
            if failed is not None:
                return Observation(status="no_program",
                                   latency=time.perf_counter() - started,
                                   detail=failed[1], diagnosis=failed[0],
                                   probes_passed=passed, probes_total=total)
            if not values_equal(value, expected):
                return Observation(
                    status="wrong", latency=time.perf_counter() - started,
                    detail=("probe " + str(index) + ": expected "
                            + repr(expected) + ", got " + repr(value)),
                    diagnosis="probe_mismatch",
                    probes_passed=passed, probes_total=total)
            passed += 1
        return Observation(status="solved",
                           latency=time.perf_counter() - started,
                           detail=str(passed) + "/" + str(total) + " probes matched",
                           diagnosis="pipeline_found",
                           probes_passed=passed, probes_total=total)


class Parse2Arm(AskArm):
    """The E1 compositional parser (praxis.lang via nl2).

    Single-turn requests are parsed and executed. Multi-turn prompts are not
    handled by E1 discourse (that is E3), so they report a clarification
    instead of guessing; no-discourse prompts must not produce wrong values.
    """

    name = "parse2"

    def _solve(self, text: str):
        return nl2.solve_text(text)

    def answer(self, prompt: Prompt) -> Observation:
        if prompt.turns:
            return self._answer_turns(prompt)
        started = time.perf_counter()
        text = prompt.text or ""
        understanding = lang.understand(text)
        latency = time.perf_counter() - started
        if understanding.outcome == "solved":
            reading = understanding.reading
            return self._check(reading.meaning.term, prompt, latency,
                               reading.meaning.pattern,
                               reading.derivation or reading.meaning.derivation)
        if understanding.outcome == "refused":
            return Observation(status="refused", latency=latency,
                               detail=understanding.reason,
                               diagnosis="refuse_policy")
        if understanding.outcome == "clarified":
            return Observation(status="clarified", latency=latency,
                               detail=understanding.reason,
                               diagnosis="ambiguity")
        return self._decline(text, latency)

    def _answer_turns(self, prompt: Prompt) -> Observation:
        from praxis.lang.discourse import DiscourseSession

        started = time.perf_counter()
        total = len(prompt.probes)
        passed = 0
        for index, (input_value, expected) in enumerate(prompt.probes, start=1):
            session = DiscourseSession(input_value)
            failure = None
            for turn in prompt.turns:
                result = session.respond(turn)
                if result.outcome not in ("solved", "repaired"):
                    failure = result
                    break
            if failure is not None:
                status = ("clarified" if failure.outcome == "clarified"
                          else "refused" if failure.outcome == "refused"
                          else "no_program")
                return Observation(
                    status=status, latency=time.perf_counter() - started,
                    detail=failure.detail,
                    diagnosis="discourse_" + failure.outcome,
                    probes_passed=passed, probes_total=total)
            if not values_equal(session.value, expected):
                return Observation(
                    status="wrong", latency=time.perf_counter() - started,
                    detail=("probe " + str(index) + ": expected "
                            + repr(expected) + ", got " + repr(session.value)),
                    diagnosis="probe_mismatch",
                    probes_passed=passed, probes_total=total)
            passed += 1
        return Observation(
            status="solved", latency=time.perf_counter() - started,
            detail=str(passed) + "/" + str(total) + " probes matched",
            diagnosis="discourse_found", probes_passed=passed,
            probes_total=total)

    def _decline(self, text: str, latency: float) -> Observation:
        return ChatArm._decline(self, text, latency)


ARMS = {"ask": AskArm, "chat": ChatArm, "parse2": Parse2Arm}


def _select(categories, names: tuple[str, ...], split: str,
            limit: int) -> tuple[Category, ...]:
    selected = tuple(c for c in categories if not names or c.name in names)
    if not selected:
        raise ECTError("no category matched " + repr(sorted(names)))
    if split:
        filtered = []
        for category in selected:
            prompts = tuple(p for p in category.prompts if p.split == split)
            if prompts:
                filtered.append(Category(category.name, category.path, prompts))
        selected = tuple(filtered)
        if not selected:
            raise ECTError("no prompts in split " + repr(split))
    if limit > 0:
        trimmed = []
        remaining = limit
        for category in selected:
            prompts = category.prompts[:remaining]
            remaining -= len(prompts)
            trimmed.append(Category(category.name, category.path, prompts))
            if remaining <= 0:
                break
        selected = tuple(trimmed)
    return selected


def _default_out(ect_dir: str | Path, arm: str, subset: bool) -> str:
    version = load_manifest(ect_dir).get("version", "v0")
    suffix = "-subset" if subset else ""
    return "runs/english/" + version + "-" + arm + suffix


def run(ect_dir: str | Path, arm: Arm, *, categories: tuple[str, ...] = (),
        split: str = "", limit: int = 0, strict_counts: bool = True,
        command: str = "", timestamp: str | None = None) -> dict:
    """Verify, load, evaluate and report. Does not write any file."""
    manifest = verify_manifest(ect_dir)
    loaded = load(ect_dir, strict_counts=strict_counts)
    selected = _select(loaded, categories, split, limit)
    rows = evaluate(selected, arm)
    report = build_report(
        selected, rows, arm=arm.name, manifest=manifest,
        manifest_digest=manifest_sha256(ect_dir),
        command=command, budget=getattr(arm, "budget_info", {}),
        timestamp=timestamp)
    if categories or split or limit:
        report["subset"] = {
            "categories": list(categories), "split": split, "limit": limit,
            "n": report["metrics"]["n"],
        }
    return report


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="python -m experiments.english_eval",
        description="Run one arm over the frozen English Comprehension Tribunal.")
    parser.add_argument("--ect", default=DEFAULT_ECT,
                        help="ECT directory (default: tests/english/v0)")
    parser.add_argument("--out", default="", help="output directory")
    parser.add_argument("--arm", default="ask", choices=sorted(ARMS))
    parser.add_argument("--category", action="append", default=[],
                        choices=list(CATEGORY_ORDER))
    parser.add_argument("--split", default="", choices=["", "dev", "heldout"])
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-cost", type=int, default=DEFAULT_MAX_COST)
    parser.add_argument("--budget", type=float, default=DEFAULT_BUDGET)
    parser.add_argument("--max-candidates", type=int,
                        default=DEFAULT_CANDIDATES)
    parser.add_argument("--time-cap", type=float, default=DEFAULT_CAP)
    parser.add_argument("--summary", default="",
                        help="markdown file embedded under the interpretation section")
    parser.add_argument("--json", action="store_true",
                        help="print report JSON instead of the table")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--no-strict", action="store_true",
                        help="skip the frozen per-category counts (tests only)")
    args = parser.parse_args(argv)

    if args.freeze:
        try:
            manifest = freeze(args.ect, strict_counts=not args.no_strict)
        except ECTError as exc:
            print("ECT error: " + str(exc), file=sys.stderr)
            return 2
        print("froze " + args.ect + ": " + str(manifest["count"]) + " prompts")
        for name, count in manifest["categories"].items():
            splits = manifest["splits"][name]
            print("  " + name.ljust(18) + str(count).rjust(3)
                  + "  (dev " + str(splits["dev"]) + ", heldout "
                  + str(splits["heldout"]) + ")")
        return 0

    try:
        if args.validate:
            categories = load(args.ect, strict_counts=not args.no_strict)
            total = sum(len(c.prompts) for c in categories)
            print("valid ECT " + args.ect + ": " + str(total) + " prompts in "
                  + str(len(categories)) + " categories")
            return 0
    except ECTError as exc:
        print("ECT error: " + str(exc), file=sys.stderr)
        return 2

    summary = None
    if args.summary:
        try:
            summary = Path(args.summary).read_text(encoding="utf-8")
        except OSError as exc:
            print("cannot read summary: " + str(exc), file=sys.stderr)
            return 2

    arm_class = ARMS[args.arm]
    arm = arm_class(max_cost=args.max_cost, budget=args.budget,
                    cap=args.time_cap,
                    max_candidates=args.max_candidates or None)
    command = "python -m experiments.english_eval " + " ".join(argv)
    try:
        report = run(args.ect, arm, categories=tuple(args.category),
                     split=args.split, limit=args.limit,
                     strict_counts=not args.no_strict, command=command)
    except ManifestDrift as exc:
        print("refusing to run: " + str(exc), file=sys.stderr)
        print("a changed prompt set is a new version, not a drift override",
              file=sys.stderr)
        return 2
    except ECTError as exc:
        print("ECT error: " + str(exc), file=sys.stderr)
        return 2

    out = args.out or _default_out(
        args.ect, args.arm, bool(args.category or args.split or args.limit))
    json_path, md_path = write_reports(report, out, summary=summary)
    if args.json:
        import json
        print(json.dumps(report, indent=2))
    else:
        print(md_path.read_text(encoding="utf-8"))
    print("wrote " + str(json_path) + " and " + str(md_path), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())