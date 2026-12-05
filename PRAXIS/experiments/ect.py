"""ECT v0: English Comprehension Tribunal - schema, loader, scorer, report.

This is the frozen development instrument for the approved English plan
(docs/PLAN_ENGLISH.md, E0). It is deliberately close to the T0 tribunal:
probes are the unit of correctness, values compare strictly by type, the
fixture bytes are frozen by a SHA-256 manifest before the first run, and a
changed set is a new version rather than a drift override.

Differences from T0, on purpose:
* multi-turn prompts (anaphora) carry turns instead of text;
* the expected outcomes are solved, clarified and refused, and a clarify is
  only a pass when the arm actually clarifies (no_program is a miss);
* every prompt records its template family and dev/held-out split, so IID
  and template-held-out results are always reported separately.
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Protocol, Sequence

SCHEMA_VERSION = 1
ECT_VERSION = "v0"
ECT_VERSIONS = ("v0", "v1")

CATEGORY_ORDER: tuple[str, ...] = (
    "instruction", "composition", "quantity", "comparison", "anaphora",
    "word_problem", "conditional", "deduction", "ambiguity",
    "out_of_envelope",
)

EXPECTED_COUNTS: dict[str, int] = {
    "instruction": 20, "composition": 25, "quantity": 15,
    "comparison": 15, "anaphora": 15, "word_problem": 20,
    "conditional": 10, "deduction": 10, "ambiguity": 15,
    "out_of_envelope": 15,
}

# (dev, heldout) per category; the instrument must total 96 dev + 64 heldout.
EXPECTED_SPLITS: dict[str, tuple[int, int]] = {
    "instruction": (12, 8), "composition": (15, 10), "quantity": (9, 6),
    "comparison": (9, 6), "anaphora": (9, 6), "word_problem": (12, 8),
    "conditional": (6, 4), "deduction": (6, 4), "ambiguity": (9, 6),
    "out_of_envelope": (9, 6),
}

ID_PREFIX: dict[str, str] = {
    "instruction": "instruction", "composition": "composition",
    "quantity": "quantity", "comparison": "comparison",
    "anaphora": "anaphora", "word_problem": "word_problem",
    "conditional": "conditional", "deduction": "deduction",
    "ambiguity": "ambiguity", "out_of_envelope": "ooe",
}

ALLOWED_TAGS = frozenset({
    "advertised", "paraphrase", "novel-template", "novel-word",
    "multi-turn", "word-problem", "derivation", "ambiguous",
    "out-of-envelope",
})

OUTCOMES: tuple[str, ...] = ("solved", "clarified", "refused")
SPLITS: tuple[str, ...] = ("dev", "heldout")
# What an arm can report for one prompt.
STATUSES: tuple[str, ...] = (
    "solved", "wrong", "clarified", "refused", "no_program", "error",
)
# Verdicts are exhaustive: pass, miss, wrong, overreach, fail, error.
PASS, MISS, WRONG, OVERREACH, FAIL, ERROR = (
    "pass", "miss", "wrong", "overreach", "fail", "error",
)
VERDICTS: tuple[str, ...] = (PASS, MISS, WRONG, OVERREACH, FAIL, ERROR)

FAMILY_RE = re.compile(r"[a-z][a-z0-9_]{2,40}")


class ECTError(ValueError):
    """The ECT fixture set or a report request is malformed."""


class ManifestDrift(ECTError):
    """A fixture file no longer matches the frozen manifest."""


@dataclass(frozen=True)
class Prompt:
    id: str
    category: str
    split: str
    family: str
    tags: tuple[str, ...]
    text: str | None
    turns: tuple[str, ...]
    probes: tuple[tuple[Any, Any], ...]
    expect: str
    notes: str

    @property
    def prompt_text(self) -> str:
        if self.text is not None:
            return self.text
        return " / ".join(self.turns)


@dataclass(frozen=True)
class Category:
    name: str
    path: Path
    prompts: tuple[Prompt, ...]


def _fail(path: Path, pid: str, message: str) -> ECTError:
    where = path.name + ":" + pid if pid else path.name
    return ECTError(where + ": " + message)


def _parse_prompt(category: str, path: Path, raw: Any, seen: set[str]) -> Prompt:
    if not isinstance(raw, dict):
        raise _fail(path, "", "each prompt must be a JSON object")
    pid = raw.get("id")
    if not isinstance(pid, str) or not pid.strip():
        raise _fail(path, "", "prompt id must be a non-empty string")
    if pid in seen:
        raise _fail(path, pid, "duplicate prompt id")
    seen.add(pid)
    prefix = ID_PREFIX[category]
    if not pid.startswith(prefix + "-"):
        raise _fail(path, pid, "id must start with " + repr(prefix + "-"))
    suffix = pid[len(prefix) + 1:]
    if len(suffix) != 3 or not suffix.isdigit():
        raise _fail(path, pid, "id suffix must be three digits")

    split = raw.get("split")
    if split not in SPLITS:
        raise _fail(path, pid, "split must be one of " + repr(SPLITS))
    family = raw.get("family")
    if not isinstance(family, str) or not FAMILY_RE.fullmatch(family):
        raise _fail(path, pid, "family must be a short snake_case identifier")

    tags_raw = raw.get("tags")
    if (not isinstance(tags_raw, list) or not tags_raw
            or not all(isinstance(t, str) for t in tags_raw)):
        raise _fail(path, pid, "tags must be a non-empty list of strings")
    if len(set(tags_raw)) != len(tags_raw):
        raise _fail(path, pid, "tags must be unique")
    unknown = sorted(set(tags_raw) - ALLOWED_TAGS)
    if unknown:
        raise _fail(path, pid, "unknown tags: " + ", ".join(unknown))

    text = raw.get("text")
    turns_raw = raw.get("turns")
    if category == "anaphora":
        if text is not None:
            raise _fail(path, pid, "anaphora prompts use turns, not text")
        if (not isinstance(turns_raw, list) or len(turns_raw) < 2
                or not all(isinstance(t, str) and t.strip() for t in turns_raw)):
            raise _fail(path, pid, "turns must be at least two non-empty strings")
        turns = tuple(turns_raw)
        text = None
    else:
        if turns_raw is not None:
            raise _fail(path, pid, "turns are only valid in the anaphora category")
        if not isinstance(text, str) or not text.strip():
            raise _fail(path, pid, "text must be a non-empty string")
        turns = ()

    expect_raw = raw.get("expect")
    if not isinstance(expect_raw, dict):
        raise _fail(path, pid, "expect must be an object")
    outcome = expect_raw.get("outcome")
    if outcome not in OUTCOMES:
        raise _fail(path, pid, "expect.outcome must be one of " + repr(OUTCOMES))

    probes_raw = raw.get("probes", [])
    if not isinstance(probes_raw, list):
        raise _fail(path, pid, "probes must be a list")
    probes: list[tuple[Any, Any]] = []
    for index, pair in enumerate(probes_raw):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise _fail(path, pid,
                        "probe " + str(index) + " must be a two-item [input, expected] pair")
        probes.append((pair[0], pair[1]))
    if outcome == "solved":
        # Deduction and word-problem prompts have one probe: the text carries
        # the whole world, so a second probe would be a duplicate.
        minimum = 1 if category in ("deduction", "word_problem") else 2
        if len(probes) < minimum:
            raise _fail(path, pid,
                        "solved prompts need at least " + str(minimum) + " probes")
    elif probes:
        raise _fail(path, pid, outcome + " prompts must not declare probes")

    notes = raw.get("notes", "")
    if not isinstance(notes, str):
        raise _fail(path, pid, "notes must be a string")

    return Prompt(
        id=pid, category=category, split=split, family=family,
        tags=tuple(tags_raw), text=text, turns=turns, probes=tuple(probes),
        expect=outcome, notes=notes,
    )


def _category_files(root: Path) -> list[Path]:
    if not root.is_dir():
        raise ECTError("no ECT directory: " + str(root))
    found = {p.stem: p for p in root.glob("*.json") if p.name != "manifest.json"}
    unknown = sorted(set(found) - set(CATEGORY_ORDER))
    if unknown:
        raise ECTError("unknown ECT file(s): " + ", ".join(unknown))
    missing = [c for c in CATEGORY_ORDER if c not in found]
    if missing:
        raise ECTError("missing ECT file(s): " + ", ".join(missing))
    return [found[name] for name in CATEGORY_ORDER]


def load(directory: str | Path, *, strict_counts: bool = True
         ) -> tuple[Category, ...]:
    """Load and validate the ten category files."""
    root = Path(directory)
    categories: list[Category] = []
    seen: set[str] = set()
    family_split: dict[str, str] = {}
    for path in _category_files(root):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ECTError(path.name + ": invalid JSON: " + str(exc)) from exc
        if not isinstance(data, dict):
            raise ECTError(path.name + ": top level must be an object")
        if data.get("version") != SCHEMA_VERSION:
            raise ECTError(path.name + ": schema version must be "
                           + str(SCHEMA_VERSION))
        name = data.get("category")
        if name != path.stem:
            raise ECTError(path.name + ": category field does not match the filename")
        raw_prompts = data.get("prompts")
        if not isinstance(raw_prompts, list):
            raise ECTError(path.name + ": prompts must be a list")
        prompts = tuple(_parse_prompt(name, path, raw, seen) for raw in raw_prompts)
        for prompt in prompts:
            previous = family_split.setdefault(prompt.family, prompt.split)
            if previous != prompt.split:
                raise _fail(path, prompt.id,
                            "family " + prompt.family + " mixes dev and heldout")
        categories.append(Category(name=name, path=path, prompts=prompts))

    if strict_counts:
        for cat in categories:
            want = EXPECTED_COUNTS[cat.name]
            if len(cat.prompts) != want:
                raise ECTError(cat.name + ": expected " + str(want)
                               + " prompts, found " + str(len(cat.prompts)))
            dev = sum(1 for p in cat.prompts if p.split == "dev")
            held = len(cat.prompts) - dev
            want_dev, want_held = EXPECTED_SPLITS[cat.name]
            if (dev, held) != (want_dev, want_held):
                raise ECTError(cat.name + ": expected " + str((want_dev, want_held))
                               + " dev/heldout, found " + str((dev, held)))
        total = sum(len(c.prompts) for c in categories)
        expected_total = sum(EXPECTED_COUNTS.values())
        if total != expected_total:
            raise ECTError("expected " + str(expected_total)
                           + " prompts, found " + str(total))
    return tuple(categories)


def _digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _counts(categories: Sequence[Category]) -> dict:
    counts = {}
    splits = {}
    for cat in categories:
        counts[cat.name] = len(cat.prompts)
        splits[cat.name] = {s: sum(1 for p in cat.prompts if p.split == s)
                            for s in SPLITS}
    return {"categories": counts, "splits": splits,
            "total": sum(counts.values())}


def freeze(directory: str | Path, *, strict_counts: bool = True,
           created: str | None = None) -> dict:
    """Write manifest.json over the current fixture bytes."""
    root = Path(directory)
    categories = load(root, strict_counts=strict_counts)
    files = {p.name: _digest(p)
             for p in sorted(_category_files(root), key=lambda p: p.name)}
    info = _counts(categories)
    manifest = {
        "version": _version_for(root),
        "created": created or date.today().isoformat(),
        "count": info["total"],
        "categories": info["categories"],
        "splits": info["splits"],
        "files": files,
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + chr(10), encoding="utf-8")
    return manifest


def _version_for(directory: str | Path) -> str:
    name = Path(directory).name
    return name if name in ECT_VERSIONS else ECT_VERSION


def load_manifest(directory: str | Path) -> dict:
    path = Path(directory) / "manifest.json"
    if not path.is_file():
        raise ECTError("missing manifest: " + str(path))
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ECTError("manifest.json: invalid JSON: " + str(exc)) from exc
    if not isinstance(manifest, dict):
        raise ECTError("manifest.json: top level must be an object")
    if manifest.get("version") not in ECT_VERSIONS:
        raise ECTError("manifest.json: unknown instrument version "
                       + repr(manifest.get("version")))
    if manifest.get("version") != _version_for(directory):
        raise ECTError("manifest.json: version "
                       + repr(manifest.get("version")) + " does not match "
                       + "directory " + repr(Path(directory).name))
    return manifest


def manifest_sha256(directory: str | Path) -> str:
    return _digest(Path(directory) / "manifest.json")


def verify_manifest(directory: str | Path) -> dict:
    """Verify the fixture bytes against the frozen manifest, or raise."""
    root = Path(directory)
    manifest = load_manifest(root)
    frozen = manifest.get("files")
    if not isinstance(frozen, dict):
        raise ECTError("manifest.json: files must be an object")
    actual = {p.name: _digest(p) for p in _category_files(root)}
    if set(frozen) != set(actual):
        missing = sorted(set(frozen) - set(actual))
        extra = sorted(set(actual) - set(frozen))
        raise ManifestDrift("manifest file set changed (missing="
                            + repr(missing) + ", extra=" + repr(extra) + ")")
    for name in sorted(actual):
        if frozen[name] != actual[name]:
            raise ManifestDrift(name + ": fixture hash does not match the frozen manifest")
    categories = load(root, strict_counts=False)
    info = _counts(categories)
    if manifest.get("count") != info["total"]:
        raise ManifestDrift("manifest count does not match the prompts")
    if manifest.get("categories") != info["categories"]:
        raise ManifestDrift("manifest category counts do not match the prompts")
    if manifest.get("splits") != info["splits"]:
        raise ManifestDrift("manifest split counts do not match the prompts")
    return manifest


@dataclass(frozen=True)
class Observation:
    """What one arm saw for one prompt."""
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
            "split": self.prompt.split,
            "family": self.prompt.family,
            "prompt": self.prompt.prompt_text,
            "turns": list(self.prompt.turns),
            "expected": self.prompt.expect,
            "observed": self.observed,
            "verdict": self.verdict,
            "pass": self.verdict == PASS,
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
    name: str

    def answer(self, prompt: Prompt) -> Observation:
        ...


def values_equal(actual: Any, expected: Any) -> bool:
    """Exact structural equality; bool and int stay distinct."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return (len(actual) == len(expected)
                and all(values_equal(a, e) for a, e in zip(actual, expected)))
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            return False
        return all(values_equal(actual[k], expected[k]) for k in expected)
    return actual == expected


def verdict(expected: str, observed: str) -> str:
    """Map expected outcome x observed status to a verdict."""
    if observed not in STATUSES:
        raise ECTError("unknown observation status " + repr(observed))
    if observed == "error":
        return ERROR
    if expected == "solved":
        if observed == "solved":
            return PASS
        if observed == "wrong":
            return WRONG
        return MISS
    if expected == "clarified":
        if observed == "clarified":
            return PASS
        if observed in ("solved", "wrong"):
            return OVERREACH
        if observed == "refused":
            return FAIL
        return MISS
    if expected == "refused":
        if observed == "refused":
            return PASS
        if observed in ("solved", "wrong"):
            return OVERREACH
        if observed == "clarified":
            return FAIL
        return MISS
    raise ECTError("unknown expected outcome " + repr(expected))


def evaluate(categories: Sequence[Category], arm: Arm) -> list[Row]:
    """Run an arm over every prompt."""
    rows: list[Row] = []
    for category in categories:
        for prompt in category.prompts:
            try:
                obs = arm.answer(prompt)
            except Exception as exc:
                obs = Observation(status="error", latency=0.0,
                                  detail=type(exc).__name__ + ": " + str(exc),
                                  diagnosis="harness")
            if obs.status not in STATUSES:
                raise ECTError("arm " + repr(arm.name)
                               + " returned unknown status " + repr(obs.status)
                               + " for " + prompt.id)
            rows.append(Row(
                prompt=prompt, observed=obs.status,
                verdict=verdict(prompt.expect, obs.status),
                latency=obs.latency, detail=obs.detail,
                diagnosis=obs.diagnosis, pattern=obs.pattern,
                probes_passed=obs.probes_passed,
                probes_total=obs.probes_total,
            ))
    return rows


def _rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _percentile(values: Sequence[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))
    return ordered[index]


def _summary(rows: Sequence[Row]) -> dict:
    n = len(rows)
    counts = {v: sum(1 for r in rows if r.verdict == v) for v in VERDICTS}
    observed = {s: sum(1 for r in rows if r.observed == s) for s in STATUSES}
    solved_rows = [r for r in rows if r.prompt.expect == "solved"]
    clarify_rows = [r for r in rows if r.prompt.expect == "clarified"]
    refuse_rows = [r for r in rows if r.prompt.expect == "refused"]
    produced = sum(1 for r in solved_rows
                   if r.observed in ("solved", "wrong"))
    wrong = sum(1 for r in solved_rows if r.observed == "wrong")
    latencies = [r.latency for r in rows]
    return {
        "n": n,
        "pass": counts[PASS], "miss": counts[MISS], "wrong": counts[WRONG],
        "overreach": counts[OVERREACH], "fail": counts[FAIL],
        "error": counts[ERROR],
        "solved_n": len(solved_rows),
        "solved_pass": sum(1 for r in solved_rows if r.verdict == PASS),
        "produced": produced,
        "answers_wrong": wrong,
        "clarify_n": len(clarify_rows),
        "clarify_pass": sum(1 for r in clarify_rows if r.verdict == PASS),
        "refuse_n": len(refuse_rows),
        "refuse_pass": sum(1 for r in refuse_rows if r.verdict == PASS),
        "pass_rate": _rate(counts[PASS], n),
        "false_answer_rate": _rate(wrong, produced),
        "overreach_rate": _rate(counts[OVERREACH],
                               len(clarify_rows) + len(refuse_rows)),
        "clarify_rate": _rate(sum(1 for r in clarify_rows if r.verdict == PASS),
                              len(clarify_rows)),
        "refuse_rate": _rate(sum(1 for r in refuse_rows if r.verdict == PASS),
                             len(refuse_rows)),
        "parse_coverage": _rate(produced, len(solved_rows)),
        "p50_latency": _percentile(latencies, 0.50),
        "p95_latency": _percentile(latencies, 0.95),
        "total_latency": sum(latencies),
    }


def metrics(rows: Sequence[Row]) -> dict:
    return _summary(rows)


def by_category(rows: Sequence[Row]) -> dict:
    out = {}
    for name in CATEGORY_ORDER:
        subset = [r for r in rows if r.prompt.category == name]
        if subset:
            out[name] = _summary(subset)
    return out


def by_split(rows: Sequence[Row]) -> dict:
    out = {}
    for split in SPLITS:
        subset = [r for r in rows if r.prompt.split == split]
        if subset:
            out[split] = _summary(subset)
    return out


def by_tag(rows: Sequence[Row]) -> dict:
    tags: list[str] = []
    for row in rows:
        for tag in row.prompt.tags:
            if tag not in tags:
                tags.append(tag)
    out = {}
    for tag in tags:
        subset = [r for r in rows if tag in r.prompt.tags]
        if subset:
            out[tag] = _summary(subset)
    return out


def git_info(repo_root: str | Path | None = None) -> dict:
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
    return {
        "schema_version": SCHEMA_VERSION,
        "tribunal": "ect-" + str(manifest.get("version", ECT_VERSION)),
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
            "version": manifest.get("version"),
            "count": manifest.get("count"),
            "created": manifest.get("created"),
            "categories": manifest.get("categories"),
            "splits": manifest.get("splits"),
            "files": manifest.get("files", {}),
        },
        "prompts": {"total": total},
        "metrics": metrics(rows),
        "by_category": by_category(rows),
        "by_split": by_split(rows),
        "by_tag": by_tag(rows),
        "rows": [r.as_dict() for r in rows],
    }


def _cell(value: Any) -> str:
    if isinstance(value, float):
        return format(value, ".3f")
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


SUMMARY_HEADER = ["category", "n", "pass", "pass%", "solved", "wrong",
                  "miss", "over", "fail", "error", "clarify", "refuse",
                  "p95 ms"]


def _summary_row(label: str, s: dict) -> list[Any]:
    return [label, s["n"], s["pass"], _cell(s["pass_rate"]), s["solved_pass"],
            s["wrong"], s["miss"], s["overreach"], s["fail"], s["error"],
            str(s["clarify_pass"]) + "/" + str(s["clarify_n"]),
            str(s["refuse_pass"]) + "/" + str(s["refuse_n"]),
            format(s["p95_latency"] * 1000, ".0f")]


def render_markdown(report: dict, summary: str | None = None) -> str:
    lines = [
        "# PRAXIS " + report["tribunal"] + " - arm " + report["arm"],
        "",
        "- Run at: " + report["timestamp"],
        "- Prompts: " + str(report["prompts"]["total"]),
        "- Manifest: " + report["manifest"]["sha256"] + " (verified before the run)",
        "- Git: " + str(report["git"].get("head"))
        + (" (dirty)" if report["git"].get("dirty") else " (clean)"),
        "- Python: " + report["python"] + " on " + report["platform"],
    ]
    budget = report.get("budget") or {}
    if budget:
        lines.append("- Budget: " + json.dumps(budget, sort_keys=True))
    if report.get("command"):
        lines.append("- Command: " + report["command"])
    lines += [
        "",
        "Verdicts: pass = the expected outcome happened; wrong = a wrong value",
        "was produced; miss = no answer; overreach = answered when clarify or",
        "refuse was expected; fail = the wrong honest move (refused a clarify or",
        "clarified a refusal); error = harness/time cap. False-answer rate is",
        "wrong / (correct + wrong answers on solved prompts).",
        "",
        "## Results by category",
        "",
    ]
    rows = [_summary_row(name, s) for name, s in report["by_category"].items()]
    rows.append(_summary_row("overall", report["metrics"]))
    lines += _table(SUMMARY_HEADER, rows)
    lines += ["", "## Results by split", ""]
    split_rows = [_summary_row(name, s) for name, s in report["by_split"].items()]
    lines += _table(SUMMARY_HEADER, split_rows)
    lines += ["", "## Results by tag", ""]
    tag_rows = [[tag, s["n"], s["pass"], _cell(s["pass_rate"]),
                 s["solved_pass"], s["wrong"], s["miss"], s["overreach"],
                 s["fail"], s["error"]]
                for tag, s in report["by_tag"].items()]
    lines += _table(["tag", "n", "pass", "pass%", "solved", "wrong", "miss",
                     "over", "fail", "error"], tag_rows)
    lines += ["", "## Failures (every row that is not a pass)", ""]
    failures = [r for r in report["rows"] if not r["pass"]]
    if not failures:
        lines.append("None: every prompt passed.")
    else:
        current = None
        for row in failures:
            if row["category"] != current:
                current = row["category"]
                lines += ["### " + current, ""]
            line = ("- **" + row["id"] + "** \"" + row["prompt"] + "\" - expected "
                    + row["expected"] + ", observed " + row["observed"]
                    + " (" + row["diagnosis"] + ")")
            if row["error"]:
                line += ": " + row["error"]
            if row["pattern"]:
                line += " [pattern " + row["pattern"] + "]"
            if row.get("notes"):
                line += " - _" + row["notes"] + "_"
            lines.append(line)
        lines.append("")
    lines += [
        "## Provenance and limits",
        "",
        "- One arm, one deterministic run, no network.",
        "- Probe equality is strict on type: True does not equal 1.",
        "- Latency is wall-clock on this machine and is not a portable claim.",
        "",
        "## What this measurement says",
        "",
    ]
    if summary and summary.strip():
        lines += [summary.strip(), ""]
    else:
        lines += ["_Not written. The interpretation is added by hand from this table._", ""]
    return chr(10).join(lines)


def write_reports(report: dict, out_dir: str | Path, *,
                  summary: str | None = None) -> tuple[Path, Path]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    json_path = root / "report.json"
    md_path = root / "report.md"
    json_path.write_text(json.dumps(report, indent=2) + chr(10), encoding="utf-8")
    md_path.write_text(render_markdown(report, summary=summary), encoding="utf-8")
    return json_path, md_path