"""Tests for the English Comprehension Tribunal (ECT v0) and its runner."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from experiments import ect
from experiments import english_eval

ECT_DIR = Path(__file__).resolve().parent / "english" / "v0"


def _prompt(category: str, index: int, *, split: str = "dev",
            family: str | None = None, tags: tuple[str, ...] = ("paraphrase",),
            text: str = "reverse the list",
            probes=None, expect: str = "solved",
            turns=None, notes: str = "test") -> dict:
    pid = ect.ID_PREFIX[category] + "-" + format(index, "03d")
    if category == "anaphora":
        if probes is None:
            probes = [[[1, 2, 3], 12], [[2, 3], 10]]
    elif probes is None:
        probes = [[[1, 2], [2, 1]], [[2, 3], [3, 2]]]
    raw = {
        "id": pid, "category": category, "split": split,
        "family": family or "family_" + str(index),
        "tags": list(tags),
        "probes": probes,
        "expect": {"outcome": expect}, "notes": notes,
    }
    if category == "anaphora":
        raw["turns"] = turns or ["double the numbers", "now sum them"]
    else:
        raw["text"] = text
    return raw


def _write_set(root: Path, overrides: dict | None = None) -> Path:
    overrides = overrides or {}
    for name in ect.CATEGORY_ORDER:
        raw = overrides.get(name)
        if raw is None:
            raw = [_prompt(name, 1)]
        (root / (name + ".json")).write_text(
            json.dumps({"version": 1, "category": name, "prompts": raw}, indent=2),
            encoding="utf-8")
    return root


def test_load_accepts_a_minimal_set(tmp_path):
    _write_set(tmp_path)
    categories = ect.load(tmp_path, strict_counts=False)
    assert [c.name for c in categories] == list(ect.CATEGORY_ORDER)
    assert sum(len(c.prompts) for c in categories) == 10
    prompt = categories[0].prompts[0]
    assert prompt.expect == "solved"
    assert prompt.prompt_text == "reverse the list"


def test_duplicate_ids_are_rejected(tmp_path):
    raw = [_prompt("instruction", 1), _prompt("instruction", 1)]
    _write_set(tmp_path, {"instruction": raw})
    with pytest.raises(ect.ECTError, match="duplicate"):
        ect.load(tmp_path, strict_counts=False)


def test_bad_id_prefix_is_rejected(tmp_path):
    raw = [_prompt("out_of_envelope", 1)]
    raw[0]["id"] = "ooe-001"
    _write_set(tmp_path, {"out_of_envelope": raw})
    ect.load(tmp_path, strict_counts=False)
    raw[0]["id"] = "wrong-001"
    _write_set(tmp_path, {"out_of_envelope": raw})
    with pytest.raises(ect.ECTError, match="id must start"):
        ect.load(tmp_path, strict_counts=False)


def test_a_family_cannot_mix_splits(tmp_path):
    raw = [_prompt("instruction", 1, split="dev", family="same"),
           _prompt("instruction", 2, split="heldout", family="same")]
    _write_set(tmp_path, {"instruction": raw})
    with pytest.raises(ect.ECTError, match="mixes dev and heldout"):
        ect.load(tmp_path, strict_counts=False)


def test_solved_prompts_need_two_probes(tmp_path):
    raw = [_prompt("instruction", 1, probes=[[[1], [1]]])]
    _write_set(tmp_path, {"instruction": raw})
    with pytest.raises(ect.ECTError, match="at least 2 probes"):
        ect.load(tmp_path, strict_counts=False)


def test_deduction_and_word_problem_need_only_one_probe(tmp_path):
    raw = [_prompt("deduction", 1, probes=[[None, True]])]
    _write_set(tmp_path, {"deduction": raw})
    ect.load(tmp_path, strict_counts=False)
    raw = [_prompt("word_problem", 1, probes=[[None, 7]])]
    _write_set(tmp_path, {"word_problem": raw})
    ect.load(tmp_path, strict_counts=False)


def test_clarify_prompts_must_not_have_probes(tmp_path):
    raw = [_prompt("ambiguity", 1, probes=[[[1], [1]]], expect="clarified")]
    _write_set(tmp_path, {"ambiguity": raw})
    with pytest.raises(ect.ECTError, match="must not declare probes"):
        ect.load(tmp_path, strict_counts=False)


def test_anaphora_requires_turns(tmp_path):
    raw = [_prompt("anaphora", 1, turns=["double the numbers", "now sum them"],
                   probes=[[[1, 2, 3], 12], [[2, 3], 10]])]
    _write_set(tmp_path, {"anaphora": raw})
    categories = ect.load(tmp_path, strict_counts=False)
    assert categories[4].prompts[0].turns == ("double the numbers", "now sum them")

    bad = [{"id": "anaphora-001", "category": "anaphora",
            "split": "dev", "family": "bad_anaphora",
            "tags": ["multi-turn"], "text": "double the numbers",
            "probes": [], "expect": {"outcome": "clarified"},
            "notes": "missing turns"}]
    _write_set(tmp_path, {"anaphora": bad})
    with pytest.raises(ect.ECTError, match="turns"):
        ect.load(tmp_path, strict_counts=False)


def test_freeze_and_verify_roundtrip(tmp_path):
    _write_set(tmp_path)
    manifest = ect.freeze(tmp_path, strict_counts=False)
    assert manifest["count"] == 10
    assert manifest["version"] == ect.ECT_VERSION
    verified = ect.verify_manifest(tmp_path)
    assert verified["files"] == manifest["files"]
    assert ect.manifest_sha256(tmp_path).startswith("sha256:")


def test_manifest_drift_is_refused(tmp_path):
    _write_set(tmp_path)
    ect.freeze(tmp_path, strict_counts=False)
    path = tmp_path / "instruction.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["prompts"][0]["notes"] = "edited after freeze"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    with pytest.raises(ect.ManifestDrift):
        ect.verify_manifest(tmp_path)


@pytest.mark.parametrize("expected,observed,verdict", [
    ("solved", "solved", "pass"),
    ("solved", "wrong", "wrong"),
    ("solved", "no_program", "miss"),
    ("solved", "clarified", "miss"),
    ("clarified", "clarified", "pass"),
    ("clarified", "solved", "overreach"),
    ("clarified", "refused", "fail"),
    ("clarified", "no_program", "miss"),
    ("refused", "refused", "pass"),
    ("refused", "wrong", "overreach"),
    ("refused", "clarified", "fail"),
    ("refused", "error", "error"),
])
def test_verdict_mapping(expected, observed, verdict):
    assert ect.verdict(expected, observed) == verdict


def test_values_equal_is_strict_on_type():
    assert ect.values_equal([1, 2], [1, 2])
    assert not ect.values_equal([1, 2], (1, 2))
    assert not ect.values_equal(True, 1)
    assert not ect.values_equal(1, True)
    assert ect.values_equal({"a": [1]}, {"a": [1]})
    assert not ect.values_equal({"a": [1]}, {"a": [1, 2]})


def test_summary_false_answer_rate_uses_produced_answers():
    prompt = ect.Prompt(
        id="instruction-001", category="instruction", split="dev",
        family="f", tags=("paraphrase",), text="t", turns=(),
        probes=(([1], [2]),), expect="solved", notes="")
    rows = [
        ect.Row(prompt=prompt, observed="solved", verdict="pass", latency=0.1,
                probes_passed=1, probes_total=1),
        ect.Row(prompt=prompt, observed="wrong", verdict="wrong", latency=0.1,
                probes_passed=0, probes_total=1),
        ect.Row(prompt=prompt, observed="no_program", verdict="miss", latency=0.1),
    ]
    summary = ect.metrics(rows)
    assert summary["produced"] == 2
    assert summary["false_answer_rate"] == pytest.approx(0.5)
    assert summary["parse_coverage"] == pytest.approx(2 / 3)


def test_ask_arm_solves_a_known_prompt(tmp_path):
    _write_set(tmp_path)
    ect.freeze(tmp_path, strict_counts=False)
    arm = english_eval.AskArm(max_candidates=200000, budget=5.0)
    report = english_eval.run(tmp_path, arm, strict_counts=False,
                              command="test")
    assert report["arm"] == "ask"
    assert report["metrics"]["n"] == 10
    assert report["rows"][0]["observed"] in ect.STATUSES


def test_chat_arm_clarifies_and_refuses(tmp_path):
    _write_set(tmp_path, {
        "ambiguity": [_prompt("ambiguity", 1, expect="clarified",
                              probes=[], text="sort them",
                              tags=("ambiguous",))],
        "out_of_envelope": [_prompt("out_of_envelope", 1, expect="refused",
                                    probes=[], text="what is the weather",
                                    tags=("out-of-envelope",))],
    })
    ect.freeze(tmp_path, strict_counts=False)
    arm = english_eval.ChatArm(max_candidates=200000, budget=5.0)
    report = english_eval.run(tmp_path, arm, strict_counts=False,
                              command="test")
    by_id = {row["id"]: row for row in report["rows"]}
    assert by_id["ambiguity-001"]["observed"] == "clarified"
    assert by_id["ooe-001"]["observed"] == "refused"
    assert report["metrics"]["clarify_pass"] == 1
    assert report["metrics"]["refuse_pass"] == 1


def test_render_markdown_has_the_tables(tmp_path):
    _write_set(tmp_path)
    ect.freeze(tmp_path, strict_counts=False)
    arm = english_eval.AskArm(max_candidates=200000, budget=5.0)
    report = english_eval.run(tmp_path, arm, strict_counts=False,
                              command="test")
    text = ect.render_markdown(report, summary="a hand-written reading")
    assert text.startswith("# PRAXIS ect-v0")
    assert "## Results by category" in text
    assert "## Results by split" in text
    assert "a hand-written reading" in text


@pytest.mark.skipif(not (ECT_DIR / "manifest.json").is_file(),
                    reason="ECT v0 is not frozen yet")
def test_ect_v0_frozen_instrument_loads():
    manifest = ect.verify_manifest(ECT_DIR)
    categories = ect.load(ECT_DIR, strict_counts=True)
    assert sum(len(c.prompts) for c in categories) == 160
    dev = sum(1 for c in categories for p in c.prompts if p.split == "dev")
    held = sum(1 for c in categories for p in c.prompts if p.split == "heldout")
    assert (dev, held) == (96, 64)
    assert manifest["count"] == 160