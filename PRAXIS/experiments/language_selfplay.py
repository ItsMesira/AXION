"""T1 language self-play: paraphrase variants with verified admission.

Protocol: docs/TRAINING_PROTOCOL.md sections 4.3 and 13 (stage T1); plan:
docs/MASTER_PLAN.md.  The loop takes a hand-written synonym table, generates
one paraphrase variant per training phrase, and admits a rule only when

1. the built-in grammar does not already understand the variant;
2. teaching it induces a rewrite that reparses to the same plan;
3. the learned program matches the canonical program on an independent
   edge-case probe battery (not the generator's random examples);
4. no source word maps to two different destinations.

A frozen, human-written held-out set of paraphrases then measures coverage
before and after learning.  The built-in grammar always wins: LanguageMemory
only rewrites text nl.parse rejects, so a learned rule can never shadow known
behaviour.

Vocabulary is hand-written on purpose: there is no pretrained model here.
T1 therefore measures rule admission and slot generalisation, not vocabulary
discovery.  That limit is stated in the report rather than hidden.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Sequence

from praxis import nl, paraphrase
from praxis.interp import ERROR, EvalError, run_program
from praxis.stats import paired_bootstrap_diff
from praxis.types import INT, LIST_BOOL, LIST_INT, LIST_STR, STR

from . import chat_eval
from .tribunal import (
    PASS,
    Category,
    ManifestDrift,
    Prompt,
    TribunalError,
    evaluate,
    git_info,
    metrics as tribunal_metrics,
    values_equal,
)

DEFAULT_HELDOUT_DIR = "tests/language/v0"
DEFAULT_TRIBUNAL = "tests/tribunal/v0"
DEFAULT_OUT = "runs/language/v0-selfplay"
MANIFEST_FILES = ("heldout.json", "synonyms.json")
MAX_COST = 7
SOLVE_BUDGET = 3.0

# Edge-case batteries used by admission.  These are independent of the
# generator's random examples and include the boundary values that expose
# most semantic slips (zero, empty, singleton, negatives).
BATTERY_INT_LIST: tuple[Any, ...] = (
    [], [0], [1], [2, 2], [1, 2, 3], [-1, 2, -3], [5, 3, 1], [0, -1],
    [1, 1, 1], [10, -10],
)
BATTERY_STR_LIST: tuple[Any, ...] = (
    [], [""], ["a"], ["b", "a"], ["ab", "cd"], ["z", "y", "x"],
)
BATTERY_BOOL_LIST: tuple[Any, ...] = (
    [], [True], [True, False], [False, False],
)
BATTERY_STR: tuple[Any, ...] = ("", "a", "ab", "abc", "Hello")
BATTERY_INT: tuple[Any, ...] = (0, 1, -1, 2, 7, -3)


@dataclass(frozen=True)
class Admission:
    src: str
    dst: str
    canonical: str
    variant: str
    status: str  # admitted | rejected
    reason: str = ""
    pattern: str | None = None
    probes: int = 0

    def as_dict(self) -> dict:
        return {
            "src": self.src, "dst": self.dst, "canonical": self.canonical,
            "variant": self.variant, "status": self.status,
            "reason": self.reason, "pattern": self.pattern,
            "probes": self.probes,
        }


# ------------------------------------------------------------------- inputs
def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def load_synonyms(path: str | Path) -> tuple[dict, ...]:
    """Load and validate the generator's synonym table."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("version") != 1:
        raise TribunalError(f"{path}: synonym table version must be 1")
    pairs = raw.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        raise TribunalError(f"{path}: pairs must be a non-empty list")
    known = paraphrase.reserved_words()
    seen: set[str] = set()
    out: list[dict] = []
    for item in pairs:
        if not isinstance(item, dict):
            raise TribunalError(f"{path}: each pair must be an object")
        src = item.get("src")
        dst = item.get("dst")
        train = item.get("train")
        if not isinstance(src, str) or not src.isalpha() or len(src) < 2:
            raise TribunalError(f"{path}: src must be a word, got {src!r}")
        if src in seen:
            raise TribunalError(f"{path}: duplicate src {src!r}")
        seen.add(src)
        if not paraphrase._learnable(src):
            raise TribunalError(
                f"{path}: {src!r} is reserved by the built-in grammar and "
                "cannot be a learned source word")
        if not isinstance(dst, str) or dst not in known:
            raise TribunalError(
                f"{path}: dst {dst!r} is not a word the grammar understands")
        if (not isinstance(train, list) or not train
                or not all(isinstance(t, str) and t.strip() for t in train)):
            raise TribunalError(
                f"{path}: {src!r} needs a non-empty train phrase list")
        for phrase in train:
            if dst not in str(phrase).lower().split():
                raise TribunalError(
                    f"{path}: training phrase {phrase!r} does not contain "
                    f"the destination word {dst!r}")
        out.append({"src": src, "dst": dst, "train": list(train),
                    "notes": str(item.get("notes", ""))})
    return tuple(out)


def load_heldout(path: str | Path) -> tuple[Category, dict[str, dict]]:
    """Load the frozen held-out paraphrase set as tribunal Prompts."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("version") != 1:
        raise TribunalError(f"{path}: held-out version must be 1")
    if raw.get("category") != "paraphrase":
        raise TribunalError(f"{path}: category must be 'paraphrase'")
    items = raw.get("prompts")
    if not isinstance(items, list) or len(items) < 20:
        raise TribunalError(f"{path}: expected at least 20 prompts")
    prompts: list[Prompt] = []
    meta: dict[str, dict] = {}
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise TribunalError(f"{path}: each prompt must be an object")
        pid = item.get("id")
        if not isinstance(pid, str) or not re.fullmatch(r"heldout-[0-9]{3}", pid):
            raise TribunalError(f"{path}: bad id {pid!r}")
        if pid in seen:
            raise TribunalError(f"{path}: duplicate id {pid!r}")
        seen.add(pid)
        text = item.get("text")
        canonical = item.get("canonical")
        kind = item.get("kind")
        if not isinstance(text, str) or not text.strip():
            raise TribunalError(f"{path}:{pid}: text must be non-empty")
        if not isinstance(canonical, str) or not canonical.strip():
            raise TribunalError(f"{path}:{pid}: canonical must be non-empty")
        if kind not in ("novel", "control"):
            raise TribunalError(f"{path}:{pid}: kind must be novel or control")
        if kind == "novel" and text.strip() == canonical.strip():
            raise TribunalError(
                f"{path}:{pid}: a novel item must differ from its canonical")
        probes_raw = item.get("probes")
        if not isinstance(probes_raw, list) or len(probes_raw) < 2:
            raise TribunalError(f"{path}:{pid}: need at least two probes")
        probes: list[tuple[Any, Any]] = []
        for probe in probes_raw:
            if not isinstance(probe, (list, tuple)) or len(probe) != 2:
                raise TribunalError(f"{path}:{pid}: bad probe {probe!r}")
            probes.append((probe[0], probe[1]))
        if (item.get("expect") or {}).get("outcome") != "solved":
            raise TribunalError(f"{path}:{pid}: expect.outcome must be solved")
        tags = item.get("tags", [])
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            raise TribunalError(f"{path}:{pid}: tags must be strings")
        prompts.append(Prompt(
            id=pid, category="paraphrase", runner="ask", text=text, turns=(),
            probes=tuple(probes), expect="solved", citation=None,
            tags=tuple(tags), notes=str(item.get("notes", ""))))
        meta[pid] = {"canonical": canonical, "kind": kind}
    return Category("paraphrase", Path(path), tuple(prompts)), meta


def freeze(directory: str | Path, *, created: str | None = None) -> dict:
    """Write manifest.json over the held-out set and synonym table."""
    root = Path(directory)
    _, meta = load_heldout(root / "heldout.json")
    load_synonyms(root / "synonyms.json")
    files = {name: _sha256(root / name) for name in MANIFEST_FILES}
    manifest = {
        "version": root.name,
        "created": created or date.today().isoformat(),
        "count": len(meta),
        "files": files,
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_manifest(directory: str | Path) -> dict:
    root = Path(directory)
    path = root / "manifest.json"
    if not path.is_file():
        raise TribunalError(f"missing manifest: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("version") != root.name:
        raise TribunalError(
            f"{path}: version must match the directory name {root.name!r}")
    frozen = manifest.get("files")
    if not isinstance(frozen, dict):
        raise TribunalError(f"{path}: files must be an object")
    actual = {name: _sha256(root / name) for name in MANIFEST_FILES}
    if set(frozen) != set(actual):
        raise ManifestDrift(
            f"manifest file set changed: {sorted(set(frozen) ^ set(actual))}")
    for name in MANIFEST_FILES:
        if frozen[name] != actual[name]:
            raise ManifestDrift(
                f"{name}: hash {actual[name]} does not match frozen {frozen[name]}")
    category, meta = load_heldout(root / "heldout.json")
    load_synonyms(root / "synonyms.json")
    if manifest.get("count") != len(category.prompts):
        raise ManifestDrift(
            f"manifest count {manifest.get('count')!r} != {len(category.prompts)}")
    return manifest


# --------------------------------------------------------------- admission
def mutate(canonical: str, src: str, dst: str) -> str | None:
    """Replace the first token equal to dst with src; None if absent."""
    tokens = str(canonical).split()
    out: list[str] = []
    replaced = False
    for token in tokens:
        if not replaced and token.lower() == dst:
            out.append(src)
            replaced = True
        else:
            out.append(token)
    return " ".join(out) if replaced else None


def battery(task) -> tuple[Any, ...]:
    if task.input_type == LIST_INT:
        return BATTERY_INT_LIST
    if task.input_type == LIST_STR:
        return BATTERY_STR_LIST
    if task.input_type == LIST_BOOL:
        return BATTERY_BOOL_LIST
    if task.input_type == STR:
        return BATTERY_STR
    if task.input_type == INT:
        return BATTERY_INT
    return ()


def _safe(program, value) -> Any:
    try:
        return run_program(program, value)
    except (EvalError, RecursionError):
        return ERROR


def _trial_memory(accepted: Sequence[tuple[str, str]]) -> paraphrase.LanguageMemory:
    memory = paraphrase.LanguageMemory(None)
    for variant, canonical in accepted:
        memory.teach(variant, canonical)
    return memory


def _check_rule(trial: paraphrase.LanguageMemory, variant: str,
                canonical_task, canonical_program) -> str:
    """Return a rejection reason, or '' when the rule is admissible."""
    seen: dict[str, tuple[str, ...]] = {}
    for sub in trial.substitutions():
        if len(sub.src) == 1:
            key = sub.src[0]
            if key in seen and seen[key] != sub.dst:
                return f"ambiguous: {key!r} maps to two destinations"
            seen[key] = sub.dst
    task, rewritten = trial.resolve(variant)
    if task is None:
        return "the taught variant does not resolve"
    if task.pattern != canonical_task.pattern:
        return f"plan changed: {task.pattern} != {canonical_task.pattern}"
    program, solved_task, _ = trial.solve_text(
        variant, max_cost=MAX_COST, budget=SOLVE_BUDGET)
    if program is None or solved_task is None:
        return "no program for the taught variant"
    probes = battery(canonical_task)
    if not probes:
        return f"no probe battery for input type {canonical_task.input_type}"
    for value in probes:
        want = _safe(canonical_program, value)
        got = _safe(program, value)
        if not values_equal(got, want):
            return (f"behaviour differs on {value!r}: "
                    f"canonical {want!r}, learned {got!r}")
    return ""


def self_play(pairs: Sequence[dict], memory_path: str | Path
              ) -> tuple[list[Admission], paraphrase.LanguageMemory]:
    """Generate, admit and persist language rules.  Deterministic."""
    accepted: list[tuple[str, str]] = []
    attempts: list[Admission] = []
    for pair in pairs:
        src, dst = pair["src"], pair["dst"]
        for canonical in pair["train"]:
            variant = mutate(canonical, src, dst)
            if variant is None:
                attempts.append(Admission(
                    src, dst, canonical, canonical, "rejected",
                    f"training phrase does not contain {dst!r}"))
                continue
            canonical_task = nl.parse(canonical)
            canonical_program = nl.solve_text(
                canonical, max_cost=MAX_COST, budget=SOLVE_BUDGET)[0]
            if canonical_task is None or canonical_program is None:
                attempts.append(Admission(
                    src, dst, canonical, variant, "rejected",
                    "the canonical phrase is not solved by the grammar"))
                continue
            try:
                trial = _trial_memory(accepted)
                trial.teach(variant, canonical)
            except (paraphrase.TeachError, ValueError) as exc:
                attempts.append(Admission(
                    src, dst, canonical, variant, "rejected", str(exc)))
                continue
            reason = _check_rule(trial, variant, canonical_task,
                                 canonical_program)
            if reason:
                attempts.append(Admission(
                    src, dst, canonical, variant, "rejected", reason))
                continue
            accepted.append((variant, canonical))
            attempts.append(Admission(
                src, dst, canonical, variant, "admitted", "",
                pattern=canonical_task.pattern,
                probes=len(battery(canonical_task))))

    path = Path(memory_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    memory = paraphrase.LanguageMemory(path)
    for variant, canonical in accepted:
        memory.teach(variant, canonical)
    memory.save()
    return attempts, memory


# -------------------------------------------------------------- evaluation
def _heldout_rows(rows, meta) -> list[dict]:
    out = []
    for row in rows:
        info = meta[row.prompt.id]
        out.append({
            "id": row.prompt.id,
            "kind": info["kind"],
            "text": row.prompt.prompt_text,
            "canonical": info["canonical"],
            "observed": row.observed,
            "pass": row.verdict == PASS,
            "pattern": row.pattern,
        })
    return out


def _tribunal_brief(report: dict) -> dict:
    m = report["metrics"]
    return {key: m[key] for key in (
        "n", "pass", "pass_rate", "wrong", "miss", "overreach", "error",
        "solved", "no_program")}


def run(heldout_dir: str | Path, tribunal_dir: str | Path, out_dir: str | Path,
        *, command: str = "", timestamp: str | None = None,
        max_candidates: int | None = None,
        arm_budget: float = SOLVE_BUDGET,
        time_cap: float = 5.0) -> dict:
    root = Path(heldout_dir)
    manifest = verify_manifest(root)  # refuse drift before learning
    pairs = load_synonyms(root / "synonyms.json")
    category, meta = load_heldout(root / "heldout.json")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    attempts, memory = self_play(pairs, out / "memory.json")
    admitted = [a for a in attempts if a.status == "admitted"]
    rejected = [a for a in attempts if a.status == "rejected"]

    frozen_arm = chat_eval.AskArm(
        budget=arm_budget, cap=time_cap, max_candidates=max_candidates)
    language_arm = chat_eval.LanguageArm(
        out / "memory.json", budget=arm_budget, cap=time_cap,
        max_candidates=max_candidates)

    frozen_rows = evaluate((category,), frozen_arm)
    language_rows = evaluate((category,), language_arm)
    frozen_m = tribunal_metrics(frozen_rows)
    language_m = tribunal_metrics(language_rows)

    frozen_vec = [1.0 if row.verdict == PASS else 0.0 for row in frozen_rows]
    language_vec = [1.0 if row.verdict == PASS else 0.0 for row in language_rows]
    delta = paired_bootstrap_diff(language_vec, frozen_vec)
    false_accepts = [row for row in language_rows if row.observed == "wrong"]

    frozen_tribunal = chat_eval.run(tribunal_dir, frozen_arm)
    language_tribunal = chat_eval.run(tribunal_dir, language_arm)
    frozen_t = _tribunal_brief(frozen_tribunal)
    language_t = _tribunal_brief(language_tribunal)

    gate = {
        "coverage_up": language_m["pass"] > frozen_m["pass"],
        "false_accepts_zero": len(false_accepts) == 0,
        "tribunal_no_regression": language_t["pass"] >= frozen_t["pass"],
    }
    gate["pass"] = all(gate.values())

    report = {
        "schema_version": 1,
        "stage": "T1",
        "version": root.name,
        "timestamp": (timestamp
                      or datetime.now().astimezone().isoformat(timespec="seconds")),
        "command": command,
        "git": git_info(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "budget": {"max_cost": MAX_COST, "solve_budget_s": SOLVE_BUDGET},
        "evaluation": {"solve_budget_s": arm_budget,
                       "per_prompt_cap_s": time_cap,
                       "max_candidates": max_candidates},
        "inputs": {
            "heldout_dir": str(root),
            "heldout_manifest": manifest,
            "heldout_manifest_sha256": _sha256(root / "manifest.json"),
            "synonyms_sha256": _sha256(root / "synonyms.json"),
            "prompts": len(category.prompts),
            "novel": sum(1 for p in category.prompts
                         if meta[p.id]["kind"] == "novel"),
            "control": sum(1 for p in category.prompts
                           if meta[p.id]["kind"] == "control"),
        },
        "selfplay": {
            "attempted": len(attempts),
            "admitted": len(admitted),
            "rejected": len(rejected),
            "admissions": [a.as_dict() for a in attempts],
            "memory": str(out / "memory.json"),
            "memory_sha256": _sha256(out / "memory.json"),
            "rules": len(memory.substitutions()),
        },
        "heldout": {
            "frozen": frozen_m,
            "language": language_m,
            "delta": delta,
            "false_accepts": [
                {"id": row.prompt.id, "detail": row.detail}
                for row in false_accepts
            ],
            "rows": _heldout_rows(frozen_rows, meta),
            "language_rows": _heldout_rows(language_rows, meta),
        },
        "tribunal": {
            "frozen": frozen_t,
            "language": language_t,
            "delta_pass": language_t["pass"] - frozen_t["pass"],
        },
        "gate": gate,
    }
    return report


# ------------------------------------------------------------------- report
def _table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[str]:
    body = [[str(value) for value in row] for row in rows]
    widths = [len(h) for h in header]
    for row in body:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(value))
    lines = [
        "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(header)) + " |",
        "|" + "|".join("-" * (widths[i] + 2) for i in range(len(header))) + "|",
    ]
    for row in body:
        cells = [row[0].ljust(widths[0])]
        cells += [row[i].rjust(widths[i]) for i in range(1, len(row))]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _pct(value: float) -> str:
    return f"{value:.3f}"


def render_markdown(report: dict, summary: str | None = None) -> str:
    inputs = report["inputs"]
    sp = report["selfplay"]
    held = report["heldout"]
    tri = report["tribunal"]
    delta = held["delta"]
    lines = [
        f"# PRAXIS T1 language self-play - {report.get('version', 'v0')}",
        "",
        f"- Run at: {report['timestamp']}",
        f"- Held-out set: {inputs['prompts']} prompts "
        f"({inputs['novel']} novel, {inputs['control']} control), "
        f"manifest {inputs['heldout_manifest_sha256']}",
        f"- Synonym table: {sp['attempted']} candidates, "
        f"{sp['admitted']} admitted, {sp['rejected']} rejected",
        f"- Learned memory: {sp['memory_sha256']} ({sp['rules']} substitutions)",
        f"- Git: {report['git'].get('head')} "
        f"({'dirty' if report['git'].get('dirty') else 'clean'})",
        f"- Python: {report['python']} on {report['platform']}",
        f"- Budget: max_cost={report['budget']['max_cost']}, "
        f"solve budget {report['budget']['solve_budget_s']} s",
        f"- Command: {report['command']}",
        "",
        "## Self-play",
        "",
    ]
    evaluation = report.get("evaluation")
    if evaluation:
        lines.insert(-4, (
            f"- Evaluation: solve budget {evaluation.get('solve_budget_s')} s, "
            f"per-prompt cap {evaluation.get('per_prompt_cap_s')} s, "
            f"max_candidates {evaluation.get('max_candidates')}"))
    rows = [[a["src"], a["dst"], a["canonical"], a["variant"], a["status"],
             a["reason"] or "-"] for a in sp["admissions"]]
    lines += _table(["src", "dst", "canonical", "variant", "status", "reason"],
                    rows)
    lines += [
        "",
        "Admission requires: not already grammatical, plan preserved, and"
        " equal behaviour on the edge-case battery.",
        "",
        "## Held-out (frozen before learning)",
        "",
    ]
    rows = [[row["id"], row["kind"], row["text"], row["canonical"],
             "pass" if row["pass"] else row["observed"],
             "pass" if lang["pass"] else lang["observed"],
             lang["pattern"] or "-"]
            for row, lang in zip(held["rows"], held["language_rows"])]
    lines += _table(["id", "kind", "text", "canonical", "frozen", "language",
                     "language pattern"], rows)
    lines += [
        "",
        "| arm | n | pass | pass% | wrong | no_prog |",
        "|---|---|---|---|---|---|",
    ]
    for name, m in (("frozen", held["frozen"]), ("language", held["language"])):
        lines.append(f"| {name} | {m['n']} | {m['pass']} | {_pct(m['pass_rate'])} "
                     f"| {m['wrong']} | {m['no_program']} |")
    lines += [
        "",
        f"Paired delta: **{delta['diff']:+.3f} "
        f"[{delta['low']:+.3f}, {delta['high']:+.3f}]**, "
        f"bootstrap p={delta['p']:.4f} over {delta['n']} prompts.",
        f"False accepts (produced but wrong): **{len(held['false_accepts'])}**.",
        "",
        "## Tribunal regression (frozen v0, 65 runnable)",
        "",
        "| arm | n | pass | pass% | overreach | wrong | miss |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, m in (("ask", tri["frozen"]), ("language", tri["language"])):
        lines.append(f"| {name} | {m['n']} | {m['pass']} | {_pct(m['pass_rate'])} "
                     f"| {m['overreach']} | {m['wrong']} | {m['miss']} |")
    gate = report["gate"]
    lines += [
        "",
        "## T1 gate",
        "",
        f"- coverage up: {'yes' if gate['coverage_up'] else 'no'} "
        f"({held['frozen']['pass']}/{held['frozen']['n']} -> "
        f"{held['language']['pass']}/{held['language']['n']})",
        f"- false accepts zero: {'yes' if gate['false_accepts_zero'] else 'no'}",
        f"- tribunal no regression: "
        f"{'yes' if gate['tribunal_no_regression'] else 'no'} "
        f"({tri['frozen']['pass']} -> {tri['language']['pass']} of 65)",
        f"- **T1 gate: {'PASS' if gate['pass'] else 'FAIL'}**",
        "",
        "## Limits",
        "",
        "- The synonym vocabulary is hand-written (six src/dst pairs). T1 "
        "measures admission and slot generalisation, not vocabulary "
        "discovery.",
        "- One deterministic run: the loop draws no random samples, so seeds "
        "do not apply. The interval is a bootstrap over prompts, not runs.",
        "- The held-out set is small (24 items), so the interval is wide.",
        "",
        "## What this says",
        "",
    ]
    if summary and summary.strip():
        lines += [summary.strip(), ""]
    else:
        lines += ["_Not written. The interpretation is added after the run, "
                  "by hand, from this table only._", ""]
    return "\n".join(lines)


def write_reports(report: dict, out_dir: str | Path, *,
                  summary: str | None = None) -> tuple[Path, Path]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    json_path = root / "report.json"
    md_path = root / "report.md"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(report, summary=summary), encoding="utf-8")
    return json_path, md_path


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(
        prog="python -m experiments.language_selfplay",
        description="Run T1 language self-play against the frozen held-out set.")
    parser.add_argument("--heldout-dir", default=DEFAULT_HELDOUT_DIR)
    parser.add_argument("--tribunal", default=DEFAULT_TRIBUNAL)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--max-candidates", type=int, default=0,
                        help="bound the evaluation search by candidate count")
    parser.add_argument("--arm-budget", type=float, default=SOLVE_BUDGET,
                        help="evaluation solve budget in seconds")
    parser.add_argument("--time-cap", type=float, default=5.0,
                        help="evaluation per-prompt wall-clock cap")
    parser.add_argument("--summary", default="")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args(argv)

    if args.freeze:
        try:
            manifest = freeze(args.heldout_dir)
        except TribunalError as exc:
            print(f"language set error: {exc}", file=sys.stderr)
            return 2
        print(f"froze {args.heldout_dir}: {manifest['count']} prompts")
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

    try:
        report = run(args.heldout_dir, args.tribunal, args.out,
                     command="python -m experiments.language_selfplay "
                             + " ".join(argv),
                     max_candidates=args.max_candidates or None,
                     arm_budget=args.arm_budget, time_cap=args.time_cap)
    except ManifestDrift as exc:
        print(f"refusing to run: {exc}", file=sys.stderr)
        return 2
    except TribunalError as exc:
        print(f"language set error: {exc}", file=sys.stderr)
        return 2

    json_path, md_path = write_reports(report, args.out, summary=summary)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(md_path.read_text(encoding="utf-8"))
    print(f"wrote {json_path} and {md_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
