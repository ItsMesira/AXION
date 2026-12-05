"""Tests for E4 reasoning: arithmetic word problems and deduction."""
from __future__ import annotations

import json
from pathlib import Path

from praxis import lang
from praxis.interp import run_program

ROOT = Path(__file__).resolve().parents[1]


def _prompts(category):
    data = json.loads((ROOT / "tests" / "english" / "v0" /
                       (category + ".json")).read_text(encoding="utf-8"))
    return [p for p in data["prompts"] if p["expect"]["outcome"] == "solved"]


def test_all_word_problems_solve_with_a_derivation():
    for prompt in _prompts("word_problem"):
        text = prompt["text"]
        expected = prompt["probes"][0][1]
        understanding = lang.understand(text)
        assert understanding.outcome == "solved", text
        meaning = understanding.reading.meaning
        assert meaning.pattern == "word-problem", text
        assert understanding.reading.derivation, text
        assert run_program(meaning.term, None) == expected, text


def test_all_deductions_solve_with_a_derivation():
    for prompt in _prompts("deduction"):
        text = prompt["text"]
        expected = prompt["probes"][0][1]
        understanding = lang.understand(text)
        assert understanding.outcome == "solved", text
        meaning = understanding.reading.meaning
        assert meaning.pattern == "deduction", text
        assert understanding.reading.derivation, text
        assert run_program(meaning.term, None) is expected, text


def test_custom_word_problems():
    cases = [
        ("A crate holds 6 jars. There are 7 crates. How many jars are "
         "there in total?", 42),
        ("Mia has 20 tokens. Leo has 5 fewer tokens than Mia. How many "
         "tokens does Leo have?", 15),
        ("Nora has 12 plums. Otto has 3 times as many plums as Nora. "
         "How many plums does Otto have?", 36),
        ("A shop has 63 candles and puts them equally into 9 boxes. How "
         "many candles are in each box?", 7),
    ]
    for text, expected in cases:
        understanding = lang.understand(text)
        assert understanding.outcome == "solved", text
        assert run_program(understanding.reading.meaning.term, None) == expected


def test_custom_deductions():
    cases = [
        ("All cats are animals. All animals are beings. Tom is a cat. "
         "Is Tom a being?", True),
        ("No fish are birds. Tom is a fish. Is Tom a bird?", False),
        ("Every rose is a flower. Sunny is not a flower. Is Sunny a rose?",
         False),
    ]
    for text, expected in cases:
        understanding = lang.understand(text)
        assert understanding.outcome == "solved", text
        assert run_program(understanding.reading.meaning.term, None) is expected


def test_underdetermined_word_problem_is_not_guessed():
    understanding = lang.understand(
        "Maya has some shells. How many shells does Maya have?")
    assert understanding.outcome != "solved"


def test_derivation_mentions_the_answer_arithmetic():
    understanding = lang.understand(
        "Bea has 6 stickers. Ali has 4 times as many stickers as Bea. "
        "How many stickers does Ali have?")
    assert understanding.outcome == "solved"
    steps = understanding.reading.derivation
    assert any("6" in step and "4" not in step for step in steps)
    assert any("24" in step for step in steps)
