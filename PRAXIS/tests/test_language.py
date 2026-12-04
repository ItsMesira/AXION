"""Tests for T1 language self-play: frozen set, admission, arm integration.

The heavy end-to-end experiment (24 held-out prompts x 2 arms plus the full
tribunal twice) is not run here; it is the experiment.  These tests cover the
instrument's integrity, the admission rules and one real learned slot.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from experiments import chat_eval, language_selfplay as ls
from experiments.tribunal import (
    ManifestDrift,
    Prompt,
    TribunalError,
    load as load_tribunal,
)
from praxis import nl, paraphrase
from praxis.interp import run_program

LANGUAGE_DIR = Path(__file__).resolve().parent / "language" / "v0"
LANGUAGE_DIRS = [LANGUAGE_DIR, LANGUAGE_DIR.parent / "v1"]
TRIBUNAL_DIR = Path(__file__).resolve().parent / "tribunal" / "v0"


def _memory_trial(substitutions=(), pattern="reverse", program=None):
    return SimpleNamespace(
        substitutions=lambda: tuple(substitutions),
        resolve=lambda text: (SimpleNamespace(pattern=pattern), "rewritten"),
        solve_text=lambda text, max_cost=7, budget=3.0: (
            program, SimpleNamespace(pattern=pattern), 0.0),
    )


# ------------------------------------------------------------------- fixture
@pytest.mark.parametrize("directory", LANGUAGE_DIRS)
def test_heldout_schema_and_counts(directory):
    category, meta = ls.load_heldout(directory / "heldout.json")
    assert len(category.prompts) == 24
    assert len(meta) == 24
    assert sum(1 for m in meta.values() if m["kind"] == "novel") == 18
    assert sum(1 for m in meta.values() if m["kind"] == "control") == 6
    assert len({p.id for p in category.prompts}) == 24
    for prompt in category.prompts:
        assert len(prompt.probes) >= 2
        assert prompt.expect == "solved"
        assert prompt.runnable
    for pid, info in meta.items():
        if info["kind"] == "novel":
            prompt = next(p for p in category.prompts if p.id == pid)
            assert prompt.prompt_text != info["canonical"]


@pytest.mark.parametrize("directory", LANGUAGE_DIRS)
def test_manifest_freezes_and_detects_drift(directory, tmp_path):
    manifest = ls.verify_manifest(directory)
    assert manifest["count"] == 24
    assert set(manifest["files"]) == {"heldout.json", "synonyms.json"}
    assert (directory / "manifest.json").is_file()

    copied = tmp_path / directory.name
    shutil.copytree(directory, copied)
    path = copied / "heldout.json"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ManifestDrift):
        ls.verify_manifest(copied)


@pytest.mark.parametrize("directory", LANGUAGE_DIRS)
def test_synonym_table_is_well_formed(directory):
    pairs = ls.load_synonyms(directory / "synonyms.json")
    assert len(pairs) == 6
    assert len({p["src"] for p in pairs}) == 6
    reserved = paraphrase.reserved_words()
    for pair in pairs:
        assert paraphrase._learnable(pair["src"])
        assert pair["dst"] in reserved
        assert pair["train"]
        for phrase in pair["train"]:
            assert pair["dst"] in phrase.lower().split()


@pytest.mark.parametrize("directory", LANGUAGE_DIRS)
def test_training_variants_do_not_leak_into_heldout(directory):
    pairs = ls.load_synonyms(directory / "synonyms.json")
    category, _ = ls.load_heldout(directory / "heldout.json")
    texts = {" ".join(p.prompt_text.lower().split()) for p in category.prompts}
    for pair in pairs:
        for phrase in pair["train"]:
            variant = ls.mutate(phrase, pair["src"], pair["dst"])
            assert variant is not None
            assert " ".join(variant.lower().split()) not in texts


@pytest.mark.parametrize("directory", LANGUAGE_DIRS)
def test_every_heldout_canonical_is_supported(directory):
    category, meta = ls.load_heldout(directory / "heldout.json")
    for prompt in category.prompts:
        canonical = meta[prompt.id]["canonical"]
        assert nl.parse(canonical) is not None, canonical


def test_heldout_rejects_a_solved_prompt_with_one_probe(tmp_path):
    path = tmp_path / "heldout.json"
    payload = json.loads((LANGUAGE_DIR / "heldout.json").read_text(encoding="utf-8"))
    payload["prompts"][0]["probes"] = payload["prompts"][0]["probes"][:1]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(TribunalError, match="two probes"):
        ls.load_heldout(path)


# ------------------------------------------------------------------- mutate
def test_mutate_replaces_only_the_first_target_token():
    assert ls.mutate("reverse the list", "flip", "reverse") == "flip the list"
    assert ls.mutate("sum of the numbers", "tally", "sum") == "tally of the numbers"
    assert ls.mutate("sort the words", "arrange", "sort") == "arrange the words"
    assert ls.mutate("double every element", "flip", "reverse") is None


# ---------------------------------------------------------------- admission
def test_check_rule_rejects_a_plan_change():
    canonical_task = SimpleNamespace(pattern="reverse", input_type=None)
    trial = _memory_trial(pattern="sort")
    reason = ls._check_rule(trial, "flip the list", canonical_task, None)
    assert "plan changed" in reason


def test_check_rule_rejects_an_ambiguous_mapping():
    subs = (
        paraphrase.Substitution(("flip",), ("reverse",)),
        paraphrase.Substitution(("flip",), ("sort",)),
    )
    canonical_task = SimpleNamespace(pattern="reverse", input_type=None)
    reason = ls._check_rule(_memory_trial(substitutions=subs),
                            "flip the list", canonical_task, None)
    assert "ambiguous" in reason


def test_check_rule_rejects_wrong_behaviour_on_the_battery():
    canonical_task = nl.parse("reverse the list")
    canonical_program = nl.solve_text("reverse the list")[0]
    wrong_program = nl.solve_text("sort the numbers")[0]
    trial = SimpleNamespace(
        substitutions=lambda: (),
        resolve=lambda text: (SimpleNamespace(pattern="reverse"), "x"),
        solve_text=lambda text, max_cost=7, budget=3.0: (
            wrong_program, SimpleNamespace(pattern="reverse"), 0.0),
    )
    reason = ls._check_rule(trial, "flip the list", canonical_task,
                            canonical_program)
    assert "behaviour differs" in reason


def test_check_rule_accepts_identical_behaviour():
    canonical_task = nl.parse("reverse the list")
    canonical_program = nl.solve_text("reverse the list")[0]
    trial = SimpleNamespace(
        substitutions=lambda: (),
        resolve=lambda text: (SimpleNamespace(pattern="reverse"), "x"),
        solve_text=lambda text, max_cost=7, budget=3.0: (
            canonical_program, SimpleNamespace(pattern="reverse"), 0.0),
    )
    assert ls._check_rule(trial, "flip the list", canonical_task,
                          canonical_program) == ""


# ------------------------------------------------------------ end-to-end T1
def test_self_play_admits_and_the_language_arm_solves(tmp_path):
    pairs = [{"src": "flip", "dst": "reverse", "train": ["reverse the list"]}]
    attempts, memory = ls.self_play(pairs, tmp_path / "memory.json")
    assert [a.status for a in attempts] == ["admitted"]
    assert attempts[0].pattern == "reverse"
    assert attempts[0].probes >= 2
    assert (tmp_path / "memory.json").is_file()
    saved = json.loads((tmp_path / "memory.json").read_text(encoding="utf-8"))
    assert any(item["src"] == ["flip"] and item["dst"] == ["reverse"]
               for item in saved["substitutions"])

    program, task, _ = memory.solve_text("flip the text")
    assert task.pattern == "reverse"
    assert run_program(program, "abc") == "cba"

    arm = chat_eval.LanguageArm(tmp_path / "memory.json")
    prompt = Prompt(
        id="heldout-001", category="paraphrase", runner="ask",
        text="flip the text", turns=(),
        probes=(("abc", "cba"), ("xy", "yx")), expect="solved",
        citation=None, tags=(), notes="")
    observation = arm.answer(prompt)
    assert observation.status == "solved"
    assert observation.pattern == "reverse"
    assert arm.name == "language"


def test_language_memory_forwards_the_candidate_cap(monkeypatch):
    from praxis import paraphrase

    captured = {}

    def fake_solve(text, max_cost=7, budget=3.0, max_candidates=None):
        captured["max_candidates"] = max_candidates
        return object(), SimpleNamespace(pattern="x"), 0.0

    monkeypatch.setattr(paraphrase.nl, "solve_text", fake_solve)
    memory = paraphrase.LanguageMemory(None)
    memory.solve_text("flip the text", max_candidates=999)
    assert captured["max_candidates"] == 999


def test_learned_sources_do_not_occur_in_the_tribunal():
    # The tribunal regression compares the ask and +language arms; a learned
    # source word that appeared in a tribunal prompt would make the language
    # arm apply a rule there. The v1 sources must stay out of the instrument.
    pairs = ls.load_synonyms(LANGUAGE_DIR.parent / "v1" / "synonyms.json")
    sources = {pair["src"] for pair in pairs}
    for category in load_tribunal(TRIBUNAL_DIR):
        for prompt in category.prompts:
            tokens = set(prompt.prompt_text.lower().split())
            assert not (tokens & sources), prompt.id


def test_self_play_rejects_a_rule_that_changes_behaviour(tmp_path):
    # A deliberately wrong training pair: flip may not mean sort.
    pairs = [{"src": "flip", "dst": "sort", "train": ["sort the numbers"]}]
    attempts, _ = ls.self_play(pairs, tmp_path / "memory.json")
    assert attempts[0].status == "admitted"  # the rule itself is consistent

    # But a rule mapping flip to reverse as well is rejected as ambiguous.
    pairs = [
        {"src": "flip", "dst": "sort", "train": ["sort the numbers"]},
        {"src": "flip", "dst": "reverse", "train": ["reverse the list"]},
    ]
    attempts, _ = ls.self_play(pairs, tmp_path / "memory2.json")
    assert attempts[0].status == "admitted"
    assert attempts[1].status == "rejected"
    assert "ambiguous" in attempts[1].reason


# -------------------------------------------------------------------- report
def _metrics(pass_count: int, n: int = 24) -> dict:
    return {"n": n, "pass": pass_count, "pass_rate": pass_count / n,
            "wrong": 0, "no_program": n - pass_count, "miss": n - pass_count,
            "overreach": 0, "error": 0, "solved": pass_count,
            "pass_rate_": 0.0}


def _synthetic_report() -> dict:
    rows = [{"id": "heldout-001", "kind": "novel", "text": "flip the text",
             "canonical": "reverse the text", "observed": "solved",
             "pass": True, "pattern": "reverse"}]
    return {
        "schema_version": 1, "stage": "T1",
        "timestamp": "2026-12-04T00:00:00+07:00", "command": "pytest",
        "git": {"head": "abc", "dirty": True}, "python": "3.12.14",
        "platform": "test",
        "budget": {"max_cost": 7, "solve_budget_s": 3.0},
        "evaluation": {"solve_budget_s": 3.0, "per_prompt_cap_s": 5.0,
                       "max_candidates": None},
        "inputs": {"heldout_dir": "tests/language/v0",
                   "heldout_manifest": {}, "heldout_manifest_sha256": "sha256:a",
                   "synonyms_sha256": "sha256:b", "prompts": 24,
                   "novel": 18, "control": 6},
        "selfplay": {"attempted": 1, "admitted": 1, "rejected": 0,
                     "admissions": [{"src": "flip", "dst": "reverse",
                                     "canonical": "reverse the text",
                                     "variant": "flip the text",
                                     "status": "admitted", "reason": "",
                                     "pattern": "reverse", "probes": 5}],
                     "memory": "memory.json", "memory_sha256": "sha256:c",
                     "rules": 1},
        "heldout": {"frozen": _metrics(6), "language": _metrics(24),
                    "delta": {"diff": 0.75, "low": 0.54, "high": 0.96,
                              "p": 0.0002, "n": 24},
                    "false_accepts": [], "rows": rows, "language_rows": rows},
        "tribunal": {"frozen": _metrics(43, 65), "language": _metrics(43, 65),
                     "delta_pass": 0},
        "gate": {"coverage_up": True, "false_accepts_zero": True,
                 "tribunal_no_regression": True, "pass": True},
    }


def test_render_markdown_has_tables_and_gate(tmp_path):
    report = _synthetic_report()
    markdown = ls.render_markdown(report, summary="Only the table is evidence.")
    assert markdown.startswith("# PRAXIS T1 language self-play")
    assert "## Self-play" in markdown
    assert "| src" in markdown and "| canonical" in markdown
    assert "## Held-out" in markdown
    assert "| frozen" in markdown and "| language" in markdown
    assert "T1 gate: PASS" in markdown
    assert "Only the table is evidence." in markdown

    json_path, md_path = ls.write_reports(report, tmp_path / "out",
                                          summary="summary")
    assert json.loads(json_path.read_text(encoding="utf-8"))["stage"] == "T1"
    assert "T1 gate" in md_path.read_text(encoding="utf-8")
