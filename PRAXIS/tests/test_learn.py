"""Tests for E5: learned vocabulary, verification, persistence, retention."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from praxis import lang
from praxis.interp import run_program
from praxis.lang import learn

ROOT = Path(__file__).resolve().parents[1]
VOCAB = ROOT / "tests" / "english" / "learning" / "v0" / "vocab.json"


def _vocab():
    return json.loads(VOCAB.read_text(encoding="utf-8"))


def _memory(tmp_path):
    return learn.LanguageMemory(tmp_path / "aliases.json")


def _evaluate(memory, heldout):
    passed = wrong = miss = 0
    for text, probes in heldout:
        reading = memory.solve_text(text)
        if reading is None:
            miss += 1
            continue
        try:
            good = all(run_program(reading.meaning.term, value) == expected
                       for value, expected in probes)
        except Exception:
            good = False
        if good:
            passed += 1
        else:
            wrong += 1
    return passed, wrong, miss


def test_heldout_is_unknown_before_teaching(tmp_path):
    memory = _memory(tmp_path)
    passed, wrong, miss = _evaluate(memory, _vocab()["heldout"])
    assert passed == 0 and wrong == 0 and miss == len(_vocab()["heldout"])


def test_three_corrections_admit_and_generalize(tmp_path):
    vocab = _vocab()
    memory = _memory(tmp_path)
    for correction in vocab["corrections"]:
        memory.teach_alias(correction["word"], correction["target"],
                           correction["examples"])
    passed, wrong, _miss = _evaluate(memory, vocab["heldout"])
    assert passed >= 10          # gate: >= 0.80 of 12
    assert passed == 12
    assert wrong == 0            # no false accepts on held-out


def test_invalid_corrections_are_rejected(tmp_path):
    vocab = _vocab()
    memory = _memory(tmp_path)
    for correction in vocab["corrections"]:
        memory.teach_alias(correction["word"], correction["target"],
                           correction["examples"])
    before = dict(memory.aliases)
    for bad in vocab["rejections"]:
        with pytest.raises(learn.LearningError):
            memory.teach_alias(bad["word"], bad["target"], bad["examples"])
    assert memory.aliases == before


def test_known_word_cannot_be_taught(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(learn.LearningError):
        memory.teach_alias("reverse", "double",
                           [("reverse the numbers", [[[1, 2], [2, 4]]])])


def test_unparseable_target_is_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(learn.LearningError):
        memory.teach_alias("frob", "zzz",
                           [("frob the numbers", [[[1, 2], [2, 1]]])])


def test_wrong_evidence_is_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(learn.LearningError):
        memory.teach_alias("floop", "double",
                           [("floop the numbers", [[[1, 2], [2, 1]]])])


def test_learning_persists_across_reload(tmp_path):
    vocab = _vocab()
    memory = _memory(tmp_path)
    for correction in vocab["corrections"]:
        memory.teach_alias(correction["word"], correction["target"],
                           correction["examples"])
    reloaded = learn.LanguageMemory(tmp_path / "aliases.json")
    passed, wrong, _miss = _evaluate(reloaded, vocab["heldout"])
    assert passed == 12 and wrong == 0
    assert reloaded.lookup("flip")["target"] == "reverse"


def test_learned_memory_does_not_change_the_parser_by_default(tmp_path):
    vocab = _vocab()
    memory = _memory(tmp_path)
    memory.teach_alias(vocab["corrections"][0]["word"],
                       vocab["corrections"][0]["target"],
                       vocab["corrections"][0]["examples"])
    assert memory.solve_text("flip the numbers") is not None
    assert lang.parse_best("double the numbers") is not None
    assert lang.parse_best("flip the numbers") is None


def test_expansion_terminates_and_composes(tmp_path):
    vocab = _vocab()
    memory = _memory(tmp_path)
    for correction in vocab["corrections"]:
        memory.teach_alias(correction["word"], correction["target"],
                           correction["examples"])
    assert memory.expand("flip the numbers") == "reverse the numbers"
    assert memory.expand("hoist the numbers") == "double the numbers"
    assert memory.expand("cram the words") == "sort the words"


def test_self_play_records_counts(tmp_path):
    from experiments import closure_sampler
    report = closure_sampler.run_selfplay(tmp_path / "selfplay.json")
    counts = report["counts"]
    assert counts["attempted"] == 3
    assert counts["admitted"] + counts["rejected"] + counts["already_parsed"] == 3
    assert counts["admitted"] == 3
    assert counts["heldout"] == 3
    assert counts["heldout_ok"] == 3
    assert (tmp_path / "selfplay.json").is_file()
