"""Tribunal v0: frozen prompt set, loader, validator, scorer and report.

T0 of the training protocol (see docs/TRIBUNAL_V0_PLAN.md).  The tribunal is
a human-written benchmark that answers one question: where does the system
actually stand?  It is frozen by a SHA-256 manifest *before* it is ever run,
so the set cannot drift and the baseline cannot be tuned on itself.

Design notes
------------
* Probes are the unit of correctness: a prompt counts as solved only when the
  synthesized program returns the expected value for every probe.  A matching
  plan name is not evidence.
* Probe comparison is strict: True never equals 1, and a list never equals a
  tuple.  A right-looking value of the wrong type is wrong.
* no_program is split into 'unparsed' (the grammar did not understand the
  text) and 'unsolvable' (the grammar understood it, search failed).  The
  plan's status vocabulary is unchanged; the diagnosis is extra, and it is
  what makes the baseline actionable.
* The runner refuses to run when any fixture hash differs from the manifest.
  There is no drift override on purpose: a changed set is v1, not v0.
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Protocol, Sequence

SCHEMA_VERSION = 1
TRIBUNAL_VERSION = "v0"

CATEGORY_ORDER: tuple[str, ...] = (
    "transform",
    "composition",
    "arithmetic",
    "ambiguity",
    "out_of_envelope",
    "knowledge",
    "repo_code",
    "conversation",
)

# The frozen plan's counts (docs/TRIBUNAL_V0_PLAN.md section 5).
EXPECTED_COUNTS: dict[str, int] = {
    "transform": 20,
    "composition": 15,
    "arithmetic": 10,
    "ambiguity": 10,
    "out_of_envelope": 10,
    "knowledge": 15,
    "repo_code": 10,
    "conversation": 10,
}

ID_PREFIX: dict[str, str] = {
    "transform": "transform",
    "composition": "composition",
    "arithmetic": "arithmetic",
    "ambiguity": "ambiguity",
    "out_of_envelope": "ooe",
    "knowledge": "knowledge",
    "repo_code": "repo",
    "conversation": "conversation",
}

DISPLAY: dict[str, str] = {
    "transform": "transform",
    "composition": "composition",
    "arithmetic": "arithmetic",
    "ambiguity": "ambiguity",
    "out_of_envelope": "out-of-envelope",
    "knowledge": "knowledge",
    "repo_code": "repo/code",
    "conversation": "conversation",
}

OUTCOMES: tuple[str, ...] = ("solved", "answered", "clarified", "taught", "refused")
RUNNERS: tuple[str, ...] = ("ask", "pending")

# Observation statuses an arm may return.  'pending' exists only in report
# rows for prompts whose runner is not built yet.
OBSERVED: tuple[str, ...] = ("solved", "wrong", "no_program", "error")
ARM_STATUSES: tuple[str, ...] = OBSERVED

# Verdicts.  pass/fail/miss/overreach/error are exhaustive for runnable rows.
PASS, FAIL, MISS, OVERREACH, ERROR = "pass", "fail", "miss", "overreach", "error"
VERDICTS: tuple[str, ...] = (PASS, FAIL, MISS, OVERREACH, ERROR)


class TribunalError(ValueError):
    """The tribunal or a report request is malformed."""


class ManifestDrift(TribunalError):
    """A fixture file no longer matches the frozen manifest."""


# ------------------------------------------------------------------- schema
@dataclass(frozen=True)
class Prompt:
    """One frozen prompt.

    text is the single-turn user text; turns is the multi-turn form and is
    valid only in the conversation category.  probes is the behavioural
    definition of a solved prompt: a tuple of (input, expected).
    """

    id: str
    category: str
    runner: str
    text: str | None
    turns: tuple[str, ...]
    probes: tuple[tuple[Any, Any], ...]
    expect: str
    citation: str | None
    tags: tuple[str, ...]
    notes: str

    @property
    def runnable(self) -> bool:
        return self.runner != "pending"

    @property
    def prompt_text(self) -> str:
        return self.text if self.text is not None else " / ".join(self.turns)


@dataclass(frozen=True)
class Category:
    name: str
    path: Path
    prompts: tuple[Prompt, ...]


def _fail(path: Path, pid: str, message: str) -> TribunalError:
    where = f"{path.name}:{pid}" if pid else path.name
    return TribunalError(f"{where}: {message}")


def _parse_prompt(category: str, path: Path, raw: Any,
                  seen: set[str]) -> Prompt:
    if not isinstance(raw, dict):
        raise _fail(path, "", "each prompt must be a JSON object")
    pid = raw.get("id")
    if not isinstance(pid, str) or not pid.strip():
        raise _fail(path, "", "prompt id must be a non-empty string")
    if pid in seen:
        raise _fail(path, pid, "duplicate prompt id")
    seen.add(pid)
    if not pid.startswith(ID_PREFIX[category] + "-"):
        raise _fail(path, pid,
                    f"id must start with {ID_PREFIX[category] + '-'!r}")

    runner = raw.get("runner")
    if runner not in RUNNERS:
        raise _fail(path, pid, f"runner must be one of {RUNNERS}, got {runner!r}")

    text = raw.get("text")
    turns_raw = raw.get("turns")
    if turns_raw is not None:
        if category != "conversation":
            raise _fail(path, pid, "turns are only valid in the conversation category")
        if text is not None:
            raise _fail(path, pid, "use either text or turns, not both")
        if (not isinstance(turns_raw, list) or len(turns_raw) < 2
                or not all(isinstance(t, str) and t.strip() for t in turns_raw)):
            raise _fail(path, pid, "turns must be a list of at least two non-empty strings")
        text = None
        turns = tuple(turns_raw)
    else:
        if not isinstance(text, str) or not text.strip():
            raise _fail(path, pid, "text must be a non-empty string")
        turns = ()

    expect_raw = raw.get("expect")
    if not isinstance(expect_raw, dict):
        raise _fail(path, pid, "expect must be an object")
    outcome = expect_raw.get("outcome")
    if outcome not in OUTCOMES:
        raise _fail(path, pid, f"expect.outcome must be one of {OUTCOMES}")
    citation = expect_raw.get("citation")
    if citation is not None and (not isinstance(citation, str) or not citation.strip()):
        raise _fail(path, pid, "expect.citation must be a non-empty string")
    if outcome == "answered" and not citation:
        raise _fail(path, pid, "answered prompts must cite a source")

    probes_raw = raw.get("probes", [])
    if not isinstance(probes_raw, list):
        raise _fail(path, pid, "probes must be a list")
    probes: list[tuple[Any, Any]] = []
    for index, pair in enumerate(probes_raw):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise _fail(path, pid, f"probe {index} must be a two-item [input, expected] pair")
        probes.append((pair[0], pair[1]))

    if runner == "pending":
        if probes:
            raise _fail(path, pid, "pending prompts must not declare probes")
        if outcome not in ("solved", "answered", "taught"):
            raise _fail(path, pid, f"pending prompt cannot expect {outcome!r}")
    else:
        if outcome not in ("solved", "clarified", "refused"):
            raise _fail(path, pid, f"the ask arm cannot be expected to {outcome!r}")
        if outcome == "solved":
            if len(probes) < 2:
                raise _fail(path, pid, "solved prompts need at least two probes")
        elif probes:
            raise _fail(path, pid, f"{outcome} prompts must not declare probes")

    tags_raw = raw.get("tags", [])
    if (not isinstance(tags_raw, list)
            or not all(isinstance(t, str) and t for t in tags_raw)):
        raise _fail(path, pid, "tags must be a list of non-empty strings")
    if len(set(tags_raw)) != len(tags_raw):
        raise _fail(path, pid, "tags must be unique")

    notes = raw.get("notes", "")
    if not isinstance(notes, str):
        raise _fail(path, pid, "notes must be a string")

    return Prompt(
        id=pid, category=category, runner=runner, text=text, turns=turns,
        probes=tuple(probes), expect=outcome, citation=citation,
        tags=tuple(tags_raw), notes=notes,
    )


def _category_files(root: Path) -> list[Path]:
    if not root.is_dir():
        raise TribunalError(f"no tribunal directory: {root}")
    found = {p.stem: p for p in root.glob("*.json") if p.name != "manifest.json"}
    unknown = sorted(set(found) - set(CATEGORY_ORDER))
    if unknown:
        raise TribunalError(f"unknown tribunal file(s): {', '.join(unknown)}")
    missing = [c for c in CATEGORY_ORDER if c not in found]
    if missing:
        raise TribunalError(f"missing tribunal file(s): {', '.join(missing)}")
    return [found[name] for name in CATEGORY_ORDER]


def load(directory: str | Path, *, strict_counts: bool = True) -> tuple[Category, ...]:
    """Load and validate the eight category files.

    strict_counts enforces the frozen plan's per-category counts.  Tests that
    build a miniature tribunal pass strict_counts=False; production runs and
    freezes always use the real counts.
    """
    root = Path(directory)
    categories: list[Category] = []
    seen: set[str] = set()
    for path in _category_files(root):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise TribunalError(f"{path.name}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise TribunalError(f"{path.name}: top level must be an object")
        if data.get("version") != SCHEMA_VERSION:
            raise TribunalError(
                f"{path.name}: schema version must be {SCHEMA_VERSION}, "
                f"got {data.get('version')!r}")
        name = data.get("category")
        if name != path.stem:
            raise TribunalError(
                f"{path.name}: category field {name!r} does not match the filename")
        raw_prompts = data.get("prompts")
        if not isinstance(raw_prompts, list):
            raise TribunalError(f"{path.name}: prompts must be a list")
        prompts = tuple(_parse_prompt(name, path, raw, seen) for raw in raw_prompts)
        categories.append(Category(name=name, path=path, prompts=prompts))

    if strict_counts:
        for cat in categories:
            want = EXPECTED_COUNTS[cat.name]
            if len(cat.prompts) != want:
                raise TribunalError(
                    f"{cat.name}: expected {want} prompts, found {len(cat.prompts)}")
        total = sum(len(c.prompts) for c in categories)
        if total != sum(EXPECTED_COUNTS.values()):
            raise TribunalError(f"expected 100 prompts, found {total}")
    return tuple(categories)


# ----------------------------------------------------------------- manifest
def _digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(directory: str | Path, *, strict_counts: bool = True,
           created: str | None = None) -> dict:
    """Write manifest.json over the current fixture bytes.

    Freezing is the only moment a prompt set may change.  Run it before the
    first measurement, never after seeing results.
    """
    root = Path(directory)
    categories = load(root, strict_counts=strict_counts)
    files = {p.name: _digest(p)
             for p in sorted(_category_files(root), key=lambda p: p.name)}
    manifest = {
        "version": TRIBUNAL_VERSION,
        "created": created or date.today().isoformat(),
        "count": sum(len(c.prompts) for c in categories),
        "files": files,
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_manifest(directory: str | Path) -> dict:
    path = Path(directory) / "manifest.json"
    if not path.is_file():
        raise TribunalError(f"missing manifest: {path}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise TribunalError(f"manifest.json: invalid JSON: {exc}") from exc
    if not isinstance(manifest, dict):
        raise TribunalError("manifest.json: top level must be an object")
    if manifest.get("version") != TRIBUNAL_VERSION:
        raise TribunalError(
            f"manifest.json: version must be {TRIBUNAL_VERSION!r}, "
            f"got {manifest.get('version')!r}")
    return manifest


def manifest_sha256(directory: str | Path) -> str:
    return _digest(Path(directory) / "manifest.json")


def verify_manifest(directory: str | Path) -> dict:
    """Verify the fixture bytes against the frozen manifest, or raise."""
    root = Path(directory)
    manifest = load_manifest(root)
    frozen = manifest.get("files")
    if not isinstance(frozen, dict):
        raise TribunalError("manifest.json: files must be an object")
    actual = {p.name: _digest(p) for p in _category_files(root)}
    if set(frozen) != set(actual):
        missing = sorted(set(frozen) - set(actual))
        extra = sorted(set(actual) - set(frozen))
        raise ManifestDrift(
            f"manifest file set changed (missing={missing}, extra={extra})")
    for name in sorted(actual):
        if frozen[name] != actual[name]:
            raise ManifestDrift(
                f"{name}: fixture hash {actual[name]} does not match frozen {frozen[name]}")
    categories = load(root, strict_counts=False)
    total = sum(len(c.prompts) for c in categories)
    if manifest.get("count") != total:
        raise ManifestDrift(
            f"manifest count {manifest.get('count')!r} does not match {total} prompts")
    return manifest


# ------------------------------------------------------------------ scoring
@dataclass(frozen=True)
class Observation:
    """What one arm saw for one prompt.

    diagnosis is extra detail for the report: program_found, unparsed,
    unsolvable, probe_mismatch, probe_error, time_cap or harness.
    """

    status: str
    latency: float = 0.0
    detail: str = ""
    diagnosis: str = ""
    pattern: str | None = None
    probes_passed: int = 0
    probes_total: int = 0


@dataclass(frozen=True)
class Row:
    prompt: Prompt
    observed: str
    verdict: str
    latency: float
    detail: str = ""
    diagnosis: str = ""
    pattern: str | None = None
    probes_passed: int = 0
    probes_total: int = 0

    def as_dict(self) -> dict:
        return {
            "id": self.prompt.id,
            "category": self.prompt.category,
            "prompt": self.prompt.prompt_text,
            "expected": self.prompt.expect,
            "observed": self.observed,
            "verdict": self.verdict,
            "pass": None if self.observed == "pending" else self.verdict == PASS,
            "latency_s": round(self.latency, 4),
            "pattern": self.pattern,
            "error": self.detail,
            "diagnosis": self.diagnosis,
            "probes_passed": self.probes_passed,
            "probes_total": self.probes_total,
            "tags": list(self.prompt.tags),
            "notes": self.prompt.notes,
        }


class Arm(Protocol):
    """One evaluated front end.  T0 ships only the ask arm."""

    name: str

    def answer(self, prompt: Prompt) -> Observation: ...


def values_equal(actual: Any, expected: Any) -> bool:
    """Exact structural equality, with bool and int kept distinct.

    Python's True == 1 would let a predicate pass a sum probe, so types are
    compared before values.  Lists are compared element-wise with the same
    rule.
    """
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return (len(actual) == len(expected)
                and all(values_equal(a, e) for a, e in zip(actual, expected)))
    return actual == expected


def verdict(expected: str, observed: str) -> str:
    """Map expected outcome x observed status to a verdict (plan section 7)."""
    if observed == "pending":
        return "pending"
    if observed not in OBSERVED:
        raise TribunalError(f"unknown observation status {observed!r}")
    if observed == "error":
        return ERROR
    if expected == "solved":
        if observed == "solved":
            return PASS
        return FAIL if observed == "wrong" else MISS
    if expected in ("clarified", "refused"):
        return OVERREACH if observed in ("solved", "wrong") else PASS
    raise TribunalError(
        f"prompt expected {expected!r} but runner is runnable; "
        "only solved, clarified and refused are runnable expectations")


def evaluate(categories: Sequence[Category], arm: Arm) -> list[Row]:
    """Run an arm over every prompt.  Pending prompts become pending rows."""
    rows: list[Row] = []
    for category in categories:
        for prompt in category.prompts:
            if not prompt.runnable:
                rows.append(Row(prompt=prompt, observed="pending",
                                verdict="pending", latency=0.0,
                                diagnosis="pending"))
                continue
            try:
                obs = arm.answer(prompt)
            except Exception as exc:  # a harness fault is never a pass
                obs = Observation(status="error", latency=0.0,
                                  detail=f"{type(exc).__name__}: {exc}",
                                  diagnosis="harness")
            if obs.status not in ARM_STATUSES:
                raise TribunalError(
                    f"arm {arm.name!r} returned unknown status {obs.status!r} "
                    f"for {prompt.id}")
            rows.append(Row(
                prompt=prompt,
                observed=obs.status,
                verdict=verdict(prompt.expect, obs.status),
                latency=obs.latency,
                detail=obs.detail,
                diagnosis=obs.diagnosis,
                pattern=obs.pattern,
                probes_passed=obs.probes_passed,
                probes_total=obs.probes_total,
            ))
    return rows


# ------------------------------------------------------------------ metrics
def _rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _percentile(values: Sequence[float], q: float) -> float:
    """Nearest-rank percentile on a sorted copy; no interpolation."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))
    return ordered[index]


def _summary(rows: Sequence[Row]) -> dict:
    runnable = [r for r in rows if r.prompt.runnable]
    n = len(runnable)
    counts = {v: sum(1 for r in runnable if r.verdict == v) for v in VERDICTS}
    observed = {s: sum(1 for r in runnable if r.observed == s) for s in OBSERVED}
    expected_solved = sum(1 for r in runnable if r.prompt.expect == "solved")
    clarify_refuse = sum(1 for r in runnable
                         if r.prompt.expect in ("clarified", "refused"))
    produced = observed["solved"] + observed["wrong"]
    latencies = [r.latency for r in runnable]
    return {
        "n": n,
        "pending": sum(1 for r in rows if not r.prompt.runnable),
        "pass": counts[PASS],
        "fail": counts[FAIL],
        "miss": counts[MISS],
        "overreach": counts[OVERREACH],
        "error": counts[ERROR],
        "solved": observed["solved"],
        "wrong": observed["wrong"],
        "no_program": observed["no_program"],
        "pass_rate": _rate(counts[PASS], n),
        "miss_rate": _rate(counts[MISS], expected_solved),
        "overreach_rate": _rate(counts[OVERREACH], clarify_refuse),
        "wrong_rate_of_answers": _rate(observed["wrong"], produced),
        "answers_produced": produced,
        "expected_solved_n": expected_solved,
        "clarify_refuse_n": clarify_refuse,
        "p50_latency": _percentile(latencies, 0.50),
        "p95_latency": _percentile(latencies, 0.95),
        "total_latency": sum(latencies),
    }


def metrics(rows: Sequence[Row]) -> dict:
    """Overall metrics over runnable rows; pending rows are only counted."""
    return _summary(rows)


def by_category(rows: Sequence[Row]) -> dict:
    out: dict[str, dict] = {}
    for name in CATEGORY_ORDER:
        subset = [r for r in rows if r.prompt.category == name]
        if subset:
            out[name] = _summary(subset)
    return out


def by_tag(rows: Sequence[Row]) -> dict:
    """Pass rate per tag over runnable rows.

    Tags are the honest way to read a baseline written by someone who knows
    the grammar: advertised phrasing and novel phrasing are different
    populations and must not be averaged silently.
    """
    tags: list[str] = []
    for row in rows:
        for tag in row.prompt.tags:
            if tag not in tags:
                tags.append(tag)
    out: dict[str, dict] = {}
    for tag in tags:
        subset = [r for r in rows if r.prompt.runnable and tag in r.prompt.tags]
        if subset:
            out[tag] = _summary(subset)
    return out


# ------------------------------------------------------------------- report
def git_info(repo_root: str | Path | None = None) -> dict:
    """Best-effort HEAD and dirty flag; nulls when git is unavailable."""
    root = (str(repo_root) if repo_root is not None
            else str(Path(__file__).resolve().parent.parent))
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                              capture_output=True, text=True, check=True)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=root,
                                capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return {"head": None, "dirty": None}
    return {"head": head.stdout.strip() or None,
            "dirty": bool(status.stdout.strip())}


def build_report(categories: Sequence[Category], rows: Sequence[Row], *,
                 arm: str, manifest: dict, manifest_digest: str,
                 command: str, budget: dict | None = None,
                 git: dict | None = None,
                 timestamp: str | None = None) -> dict:
    total = sum(len(c.prompts) for c in categories)
    runnable = sum(1 for c in categories for p in c.prompts if p.runnable)
    return {
        "schema_version": SCHEMA_VERSION,
        "tribunal": manifest.get("version", TRIBUNAL_VERSION),
        "timestamp": (timestamp
                      or datetime.now().astimezone().isoformat(timespec="seconds")),
        "command": command,
        "git": git if git is not None else git_info(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "arm": arm,
        "budget": budget or {},
        "manifest": {
            "sha256": manifest_digest,
            "count": manifest.get("count"),
            "created": manifest.get("created"),
            "files": manifest.get("files", {}),
        },
        "prompts": {
            "total": total,
            "runnable": runnable,
            "pending": total - runnable,
        },
        "metrics": metrics(rows),
        "by_category": by_category(rows),
        "by_tag": by_tag(rows),
        "rows": [r.as_dict() for r in rows],
    }


def _cell(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    if value is None:
        return "-"
    return str(value)


def _table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[str]:
    body = [[_cell(v) for v in row] for row in rows]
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


def _summary_row(label: str, s: dict) -> list[Any]:
    return [label, s["n"], s["pass"], _cell(s["pass_rate"]), s["solved"],
            s["wrong"], s["no_program"], s["miss"], s["overreach"],
            s["error"], f"{s['p95_latency'] * 1000:.0f}", s["pending"]]


SUMMARY_HEADER = ["category", "n", "pass", "pass%", "solved", "wrong",
                  "no_prog", "miss", "over", "error", "p95 ms", "pending"]


def render_markdown(report: dict, summary: str | None = None) -> str:
    """Human table plus provenance and every non-pass row.

    The table is the whole claim.  Anything beyond it is a hand-written
    interpretation supplied as summary; it must not assert a number the table
    does not contain.
    """
    lines: list[str] = [
        f"# PRAXIS tribunal {report['tribunal']} - arm {report['arm']}",
        "",
        f"- Run at: {report['timestamp']}",
        f"- Tribunal: {report['prompts']['total']} prompts "
        f"({report['prompts']['runnable']} runnable, {report['prompts']['pending']} pending)",
        f"- Manifest: {report['manifest']['sha256']} (verified before the run)",
        f"- Git: {report['git'].get('head')} "
        f"({'dirty' if report['git'].get('dirty') else 'clean'})",
        f"- Python: {report['python']} on {report['platform']}",
    ]
    if report.get("budget"):
        budget = report["budget"]
        lines.append(
            f"- Budget: max_cost={budget.get('max_cost')}, "
            f"solve budget {budget.get('solve_budget_s')} s, "
            f"per-prompt cap {budget.get('per_prompt_cap_s')} s")
    if report.get("command"):
        lines.append(f"- Command: {report['command']}")
    lines += [
        "",
        "Column meanings: solved, wrong and no_prog are observed outcomes; "
        "pass, miss, over (overreach) and error are verdicts against the "
        "expected outcome. pending prompts are excluded from n.",
        "",
        "## Results",
        "",
    ]
    rows = [_summary_row(DISPLAY.get(name, name), s)
            for name, s in report["by_category"].items()]
    rows.append(_summary_row("overall", report["metrics"]))
    lines += _table(SUMMARY_HEADER, rows)
    lines += [
        "",
        "## By phrasing exposure",
        "",
        "Tags are author labels, not measurements. Advertised phrasing is in "
        "the product's own example list; paraphrase is not.",
        "",
    ]
    tag_rows = [[tag, s["n"], s["pass"], _cell(s["pass_rate"]), s["solved"],
                 s["wrong"], s["miss"], s["overreach"], s["error"],
                 f"{s['p50_latency'] * 1000:.0f}", f"{s['p95_latency'] * 1000:.0f}"]
                for tag, s in report["by_tag"].items()]
    lines += _table(["tag", "n", "pass", "pass%", "solved", "wrong", "miss",
                     "over", "error", "p50 ms", "p95 ms"], tag_rows)

    lines += ["", "## Failures (every row that is not a pass)", ""]
    failures = [r for r in report["rows"] if r["pass"] is False]
    if not failures:
        lines.append("None: every runnable prompt passed.")
    else:
        current = None
        for row in failures:
            if row["category"] != current:
                current = row["category"]
                lines.append(f"### {DISPLAY.get(current, current)}")
                lines.append("")
            line = (f"- **{row['id']}** \"{row['prompt']}\" - expected "
                    f"{row['expected']}, observed {row['observed']} "
                    f"({row['diagnosis']})")
            if row["error"]:
                line += f": {row['error']}"
            if row["pattern"]:
                line += f" [pattern {row['pattern']}]"
            if row.get("notes"):
                line += f" - _{row['notes']}_"
            lines.append(line)
        lines.append("")

    lines += [
        "## Provenance and limits",
        "",
        "- One arm (ask), one deterministic run, no network, no learned "
        "language memory: the arm calls nl.solve_text directly.",
        "- Every produced answer is treated as confident. There is no "
        "confidence field in T0; overreach is therefore a proxy, not a "
        "calibrated false-confidence rate.",
        "- Probe equality is strict on type: True does not equal 1, and a "
        "list does not equal a tuple.",
        "- Latency is wall-clock on this machine and is not a portable "
        "performance claim.",
        "",
        "## What this baseline says",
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
