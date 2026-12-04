"""Tests for tribunal v0: schema, hashing, scoring, runner and report.

The full 100-prompt set is validated but never solved here: the runner tests
use a miniature fixture and a fake arm, so the suite stays fast and does not
call the synthesizer.  The baseline itself is produced by
experiments.chat_eval, not by this suite.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from experiments import chat_eval, tribunal
from experiments.tribunal import (
    CATEGORY_ORDER,
    EXPECTED_COUNTS,
    ManifestDrift,
    Observation,
    TribunalError,
    build_report,
    evaluate,
    freeze,
    load,
    load_manifest,
    manifest_sha256,
    render_markdown,
    values_equal,
    verdict,
    verify_manifest,
    write_reports,
)

TRIBUNAL = Path(__file__).resolve().parent / "tribunal" / "v0"


# ------------------------------------------------------------------ helpers
def _prompt(pid: str, category: str, *, text: str = "double every element",
            probes=None, outcome: str = "solved", runner: str = "ask",
            tags=("advertised",), citation=None) -> dict:
    if probes is None:
        probes = ([[[1], [2]], [[2], [4]]]
                  if outcome == "solved" and runner == "ask" else [])
    expect: dict = {"outcome": outcome}
    if citation is not None:
        expect["citation"] = citation
    data: dict = {
        "id": pid, "runner": runner, "probes": probes, "expect": expect,
        "tags": list(tags), "notes": "fixture prompt", "text": text,
    }
    return data


def _write_all(root: Path, prompts: dict[str, list[dict]]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for name in CATEGORY_ORDER:
        payload = {"version": 1, "category": name,
                   "prompts": prompts.get(name, [])}
        (root / f"{name}.json").write_text(json.dumps(payload), encoding="utf-8")


def _mini(tmp_path: Path, prompts: dict[str, list[dict]]) -> Path:
    """Write a valid miniature tribunal and freeze it."""
    root = tmp_path / "tribunal"
    _write_all(root, prompts)
    freeze(root, strict_counts=False, created="2026-12-04")
    return root


def _single(tmp_path: Path, category: str, prompt: dict) -> Path:
    root = tmp_path / "tribunal"
    _write_all(root, {category: [prompt]})
    return root


def _three_prompt_tribunal(tmp_path: Path) -> Path:
    return _mini(tmp_path, {
        "transform": [_prompt("transform-001", "transform")],
        "ambiguity": [_prompt("ambiguity-001", "ambiguity", text="sort them",
                              outcome="clarified", tags=("underspecified",))],
        "out_of_envelope": [_prompt("ooe-001", "out_of_envelope",
                                    text="write a poem", outcome="refused",
                                    tags=("out-of-envelope",))],
    })


class FakeArm:
    name = "fake"

    def __init__(self, mapping: dict[str, Observation]):
        self.mapping = mapping

    def answer(self, prompt):
        return self.mapping[prompt.id]


# -------------------------------------------------------------------- schema
def test_full_set_shape_and_counts():
    categories = load(TRIBUNAL)
    assert [c.name for c in categories] == list(CATEGORY_ORDER)
    assert {c.name: len(c.prompts) for c in categories} == EXPECTED_COUNTS
    prompts = [p for c in categories for p in c.prompts]
    assert len(prompts) == 100
    assert len({p.id for p in prompts}) == 100
    assert sum(1 for p in prompts if p.runnable) == 65
    assert sum(1 for p in prompts if not p.runnable) == 35


def test_probe_rules_hold_in_the_frozen_set():
    for category in load(TRIBUNAL):
        for prompt in category.prompts:
            if prompt.runner == "pending":
                assert prompt.probes == ()
            elif prompt.expect == "solved":
                assert len(prompt.probes) >= 2, prompt.id
            else:
                assert prompt.expect in ("clarified", "refused")
                assert prompt.probes == (), prompt.id


def test_every_solved_prompt_has_a_meaningful_probe_type():
    for category in load(TRIBUNAL):
        for prompt in category.prompts:
            if prompt.expect != "solved":
                continue
            for input_value, expected in prompt.probes:
                assert input_value is not None
                assert expected is not None
                assert not isinstance(input_value, bool)


def test_conversation_prompts_use_turns():
    conversation = next(c for c in load(TRIBUNAL) if c.name == "conversation")
    assert conversation.prompts
    for prompt in conversation.prompts:
        assert prompt.text is None
        assert len(prompt.turns) >= 2
        assert prompt.prompt_text == " / ".join(prompt.turns)


def test_solved_prompt_needs_two_probes(tmp_path):
    prompt = _prompt("transform-001", "transform", probes=[[[1], [2]]])
    with pytest.raises(TribunalError, match="two probes"):
        load(_single(tmp_path, "transform", prompt), strict_counts=False)


def test_clarified_prompt_rejects_probes(tmp_path):
    prompt = _prompt("ambiguity-001", "ambiguity", text="sort them",
                     outcome="clarified", probes=[[[1], [1]]])
    with pytest.raises(TribunalError, match="must not declare probes"):
        load(_single(tmp_path, "ambiguity", prompt), strict_counts=False)


def test_pending_prompt_rejects_probes(tmp_path):
    prompt = _prompt("knowledge-001", "knowledge", text="why?", runner="pending",
                     probes=[[[1], [1]]])
    with pytest.raises(TribunalError, match="pending prompts"):
        load(_single(tmp_path, "knowledge", prompt), strict_counts=False)


def test_answered_prompt_needs_a_citation(tmp_path):
    prompt = _prompt("knowledge-001", "knowledge", text="why?", runner="pending",
                     outcome="answered")
    with pytest.raises(TribunalError, match="cite a source"):
        load(_single(tmp_path, "knowledge", prompt), strict_counts=False)


def test_bad_id_prefix_is_rejected(tmp_path):
    prompt = _prompt("ooe-001", "transform")
    with pytest.raises(TribunalError, match="must start with"):
        load(_single(tmp_path, "transform", prompt), strict_counts=False)


def test_unknown_tribunal_file_is_rejected(tmp_path):
    root = _mini(tmp_path, {"transform": [_prompt("transform-001", "transform")]})
    (root / "extra.json").write_text("{}", encoding="utf-8")
    with pytest.raises(TribunalError, match="unknown tribunal file"):
        load(root, strict_counts=False)


def test_duplicate_ids_are_rejected(tmp_path):
    prompt = _prompt("transform-001", "transform")
    root = tmp_path / "tribunal"
    _write_all(root, {"transform": [prompt, dict(prompt)]})
    with pytest.raises(TribunalError, match="duplicate"):
        load(root, strict_counts=False)


def test_strict_counts_reject_a_mini_set(tmp_path):
    root = _mini(tmp_path, {"transform": [_prompt("transform-001", "transform")]})
    with pytest.raises(TribunalError):
        load(root, strict_counts=True)


# ------------------------------------------------------------------ manifest
def test_manifest_verifies_and_matches_the_fixtures():
    manifest = verify_manifest(TRIBUNAL)
    assert manifest["version"] == "v0"
    assert manifest["count"] == 100
    assert len(manifest["files"]) == 8
    assert set(manifest["files"]) == {f"{name}.json" for name in CATEGORY_ORDER}
    assert manifest_sha256(TRIBUNAL).startswith("sha256:")
    assert load_manifest(TRIBUNAL) == manifest


def test_freeze_is_deterministic(tmp_path):
    root = _mini(tmp_path, {"transform": [_prompt("transform-001", "transform")]})
    first = (root / "manifest.json").read_text(encoding="utf-8")
    freeze(root, strict_counts=False, created="2026-12-04")
    assert (root / "manifest.json").read_text(encoding="utf-8") == first


def test_manifest_drift_is_detected(tmp_path):
    copied = tmp_path / "tribunal"
    shutil.copytree(TRIBUNAL, copied)
    path = copied / "transform.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["prompts"][0]["text"] = data["prompts"][0]["text"] + " "
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ManifestDrift, match="transform.json"):
        verify_manifest(copied)


def test_manifest_count_tampering_is_detected(tmp_path):
    copied = tmp_path / "tribunal"
    shutil.copytree(TRIBUNAL, copied)
    path = copied / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["count"] = 99
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ManifestDrift, match="count"):
        verify_manifest(copied)


def test_run_refuses_a_tampered_set(tmp_path):
    copied = tmp_path / "tribunal"
    shutil.copytree(TRIBUNAL, copied)
    path = copied / "arithmetic.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ManifestDrift):
        chat_eval.run(copied, FakeArm({}), strict_counts=False)


# ------------------------------------------------------------------- scoring
@pytest.mark.parametrize("expected,observed,result", [
    ("solved", "solved", "pass"),
    ("solved", "wrong", "fail"),
    ("solved", "no_program", "miss"),
    ("solved", "error", "error"),
    ("clarified", "solved", "overreach"),
    ("clarified", "wrong", "overreach"),
    ("clarified", "no_program", "pass"),
    ("clarified", "error", "error"),
    ("refused", "solved", "overreach"),
    ("refused", "wrong", "overreach"),
    ("refused", "no_program", "pass"),
])
def test_verdict_table(expected, observed, result):
    assert verdict(expected, observed) == result


def test_verdict_rejects_unknown_status_and_unrunnable_expectation():
    with pytest.raises(TribunalError):
        verdict("solved", "maybe")
    with pytest.raises(TribunalError):
        verdict("answered", "solved")


def test_values_equal_is_strict_about_type():
    assert values_equal([1, 2], [1, 2])
    assert values_equal([], [])
    assert not values_equal(True, 1)
    assert not values_equal([True], [1])
    assert not values_equal((1, 2), [1, 2])
    assert not values_equal(1, 1.0)
    assert not values_equal([1, 2], [2, 1])


def test_evaluate_scores_pass_and_overreach(tmp_path):
    root = _three_prompt_tribunal(tmp_path)
    categories = load(root, strict_counts=False)
    arm = FakeArm({
        "transform-001": Observation("solved", 0.1, "2/2", "program_found"),
        "ambiguity-001": Observation("solved", 0.2, "1/1", "program_found"),
        "ooe-001": Observation("no_program", 0.05, "unparsed", "unparsed"),
    })
    rows = evaluate(categories, arm)
    assert [r.verdict for r in rows] == ["pass", "overreach", "pass"]
    summary = tribunal.metrics(rows)
    assert summary["n"] == 3
    assert summary["pass"] == 2
    assert summary["overreach"] == 1
    assert summary["overreach_rate"] == pytest.approx(1 / 2)


def test_pending_rows_are_not_scored(tmp_path):
    root = _mini(tmp_path, {
        "transform": [_prompt("transform-001", "transform")],
        "knowledge": [_prompt("knowledge-001", "knowledge", text="why?",
                              runner="pending")],
    })
    categories = load(root, strict_counts=False)
    arm = FakeArm({"transform-001": Observation("no_program")})
    rows = evaluate(categories, arm)
    pending = [r for r in rows if r.observed == "pending"]
    assert len(pending) == 1
    assert pending[0].verdict == "pending"
    summary = tribunal.metrics(rows)
    assert summary["n"] == 1
    assert summary["pending"] == 1


# -------------------------------------------------------------------- runner
def test_run_mini_tribunal_end_to_end(tmp_path):
    root = _three_prompt_tribunal(tmp_path)
    arm = FakeArm({
        "transform-001": Observation("solved", 0.1, "2/2 probes matched",
                                     "program_found", "double_every", 2, 2),
        "ambiguity-001": Observation("no_program", 0.2, "unparsed", "unparsed"),
        "ooe-001": Observation("no_program", 0.3, "unparsed", "unparsed"),
    })
    report = chat_eval.run(root, arm, strict_counts=False, command="pytest",
                           timestamp="2026-12-04T00:00:00+07:00")
    assert report["arm"] == "fake"
    assert report["prompts"] == {"total": 3, "runnable": 3, "pending": 0}
    assert report["manifest"]["sha256"].startswith("sha256:")
    assert report["metrics"]["pass"] == 3
    assert report["metrics"]["pass_rate"] == 1.0
    assert report["by_category"]["transform"]["n"] == 1
    assert len(report["rows"]) == 3
    row = report["rows"][0]
    assert row["id"] == "transform-001"
    assert row["pass"] is True
    assert row["pattern"] == "double_every"
    assert row["probes_passed"] == 2


def test_run_honours_category_and_limit(tmp_path):
    root = _three_prompt_tribunal(tmp_path)
    arm = FakeArm({
        "transform-001": Observation("solved"),
        "ambiguity-001": Observation("no_program"),
        "ooe-001": Observation("no_program"),
    })
    report = chat_eval.run(root, arm, categories=("transform",),
                           strict_counts=False)
    assert report["prompts"]["total"] == 1
    assert report["subset"]["categories"] == ["transform"]
    report = chat_eval.run(root, arm, limit=2, strict_counts=False)
    assert report["prompts"]["total"] == 2
    assert report["subset"]["limit"] == 2


def test_arm_errors_are_never_passes(tmp_path):
    class BoomArm:
        name = "boom"

        def answer(self, prompt):
            raise RuntimeError("kaboom")

    root = _three_prompt_tribunal(tmp_path)
    report = chat_eval.run(root, BoomArm(), strict_counts=False)
    assert report["metrics"]["error"] == 3
    assert report["metrics"]["pass"] == 0
    assert all("kaboom" in row["error"] for row in report["rows"])


def test_ask_arm_maps_observations_without_the_solver(monkeypatch):
    arm = chat_eval.AskArm(cap=1.0)
    prompt = SimpleNamespace(text="sum of the numbers", prompt_text="x",
                             probes=(([1, 2], 3), ([], 0)))
    monkeypatch.setattr(
        chat_eval.nl, "solve_text",
        lambda text, max_cost=7, budget=3.0, max_candidates=None: (
            object(), SimpleNamespace(pattern="sum_of_numbers"), 0.01))
    monkeypatch.setattr(chat_eval, "run_program",
                        lambda program, value: sum(value))

    observation = arm.answer(prompt)
    assert observation.status == "solved"
    assert observation.probes_passed == 2
    assert observation.pattern == "sum_of_numbers"

    monkeypatch.setattr(chat_eval, "run_program", lambda program, value: 99)
    observation = arm.answer(prompt)
    assert observation.status == "wrong"
    assert observation.diagnosis == "probe_mismatch"
    assert "probe 1" in observation.detail


def test_ask_arm_reports_unparsed_unsolvable_and_time_cap(monkeypatch):
    arm = chat_eval.AskArm(cap=1.0)
    prompt = SimpleNamespace(text="sort them", prompt_text="x", probes=())

    monkeypatch.setattr(chat_eval.nl, "solve_text",
                        lambda text, max_cost=7, budget=3.0, max_candidates=None: (None, None, 0.01))
    assert arm.answer(prompt).diagnosis == "unparsed"

    monkeypatch.setattr(
        chat_eval.nl, "solve_text",
        lambda text, max_cost=7, budget=3.0, max_candidates=None: (
            None, SimpleNamespace(pattern="sort"), 0.01))
    observation = arm.answer(prompt)
    assert observation.status == "no_program"
    assert observation.diagnosis == "unsolvable"
    assert observation.pattern == "sort"

    monkeypatch.setattr(chat_eval.nl, "solve_text",
                        lambda text, max_cost=7, budget=3.0, max_candidates=None: (None, None, 2.0))
    observation = arm.answer(prompt)
    assert observation.status == "error"
    assert observation.diagnosis == "time_cap"


def test_ask_arm_forwards_the_candidate_cap(monkeypatch):
    captured = {}

    def fake_solve(text, max_cost=7, budget=3.0, max_candidates=None):
        captured["max_candidates"] = max_candidates
        return object(), SimpleNamespace(pattern="x"), 0.01

    monkeypatch.setattr(chat_eval.nl, "solve_text", fake_solve)
    monkeypatch.setattr(chat_eval, "run_program", lambda program, value: value)
    arm = chat_eval.AskArm(max_candidates=123)
    prompt = SimpleNamespace(text="double every element", prompt_text="x",
                             probes=((1, 1),))
    observation = arm.answer(prompt)
    assert captured["max_candidates"] == 123
    assert observation.status == "solved"
    assert arm.budget_info["max_candidates"] == 123


def test_language_arm_forwards_the_candidate_cap(tmp_path, monkeypatch):
    captured = {}

    def fake_solve(self, text, max_cost=7, budget=3.0, max_candidates=None):
        captured["max_candidates"] = max_candidates
        return object(), SimpleNamespace(pattern="x"), 0.0

    monkeypatch.setattr(chat_eval.LanguageMemory, "solve_text", fake_solve)
    monkeypatch.setattr(chat_eval, "run_program", lambda program, value: value)
    arm = chat_eval.LanguageArm(tmp_path / "memory.json", max_candidates=456)
    prompt = SimpleNamespace(text="flip the text", prompt_text="x",
                             probes=(("a", "a"),))
    observation = arm.answer(prompt)
    assert captured["max_candidates"] == 456
    assert observation.status == "solved"


# -------------------------------------------------------------------- report
def test_report_json_and_markdown_shape(tmp_path):
    root = _three_prompt_tribunal(tmp_path)
    arm = FakeArm({
        "transform-001": Observation("solved", 0.1, "2/2", "program_found"),
        "ambiguity-001": Observation("solved", 0.2, "1/1", "program_found"),
        "ooe-001": Observation("no_program", 0.05, "unparsed", "unparsed"),
    })
    report = chat_eval.run(root, arm, strict_counts=False,
                           timestamp="2026-12-04T00:00:00+07:00")
    json_path, md_path = write_reports(
        report, tmp_path / "out", summary="Only the table above is evidence.")
    data = json.loads(json_path.read_text(encoding="utf-8"))
    for key in ("schema_version", "tribunal", "timestamp", "command", "git",
                "python", "platform", "arm", "manifest", "prompts",
                "metrics", "by_category", "by_tag", "rows"):
        assert key in data
    assert data["manifest"]["sha256"] == manifest_sha256(root)
    assert data["by_tag"]["advertised"]["n"] == 1
    assert data["by_tag"]["underspecified"]["overreach"] == 1

    markdown = md_path.read_text(encoding="utf-8")
    assert markdown.startswith("# PRAXIS tribunal v0")
    assert "| category" in markdown
    assert "| overall" in markdown
    assert "## Failures" in markdown
    assert "## What this baseline says" in markdown
    assert "Only the table above is evidence." in markdown
    assert "ambiguity-001" in markdown


def test_report_without_summary_says_so(tmp_path):
    manifest = {"version": "v0", "count": 1, "created": "2026-12-04",
                "files": {"transform.json": "sha256:x"}}
    category = tribunal.Category(
        name="transform", path=tmp_path / "transform.json",
        prompts=(tribunal.Prompt(
            id="transform-001", category="transform", runner="ask",
            text="double every element", turns=(), probes=(([1], [2]),),
            expect="solved", citation=None, tags=("advertised",), notes=""),),
    )
    rows = [tribunal.Row(prompt=category.prompts[0], observed="solved",
                         verdict="pass", latency=0.01)]
    report = build_report((category,), rows, arm="fake", manifest=manifest,
                          manifest_digest="sha256:y", command="pytest",
                          git={"head": "abc", "dirty": False},
                          timestamp="2026-12-04T00:00:00+07:00")
    markdown = render_markdown(report)
    assert "Not written" in markdown
    assert "| overall" in markdown


def test_main_freeze_and_drift_exit_codes(tmp_path, capsys):
    root = tmp_path / "tribunal"
    shutil.copytree(TRIBUNAL, root)
    (root / "manifest.json").unlink()
    assert chat_eval.main(["--freeze", "--tribunal", str(root)]) == 0
    assert "froze" in capsys.readouterr().out

    path = root / "out_of_envelope.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    code = chat_eval.main(["--tribunal", str(root),
                           "--out", str(tmp_path / "out")])
    assert code == 2
    assert "refusing to run" in capsys.readouterr().err
