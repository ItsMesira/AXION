"""Tests for the generated language card and its freshness check."""
from __future__ import annotations

import json
from pathlib import Path

from experiments import language_report


def _report():
    return {
        "arm": "parse2",
        "timestamp": "2026-12-04T21:00:00+07:00",
        "command": "python -m experiments.english_eval --arm parse2",
        "budget": {"max_candidates": 500000},
        "manifest": {
            "version": "v1",
            "count": 160,
            "sha256": "sha256:abc",
        },
        "metrics": {
            "n": 160, "pass": 100, "pass_rate": 0.625,
            "produced": 120, "answers_wrong": 0, "false_answer_rate": 0.0,
            "clarify_pass": 10, "clarify_n": 15,
            "refuse_pass": 15, "refuse_n": 15, "overreach": 3,
        },
        "by_split": {
            "dev": {"n": 96, "pass": 60},
            "heldout": {"n": 64, "pass": 40},
        },
        "by_category": {
            "instruction": {"n": 20, "pass": 20, "pass_rate": 1.0,
                            "wrong": 0, "miss": 0, "overreach": 0},
            "ambiguity": {"n": 15, "pass": 10, "pass_rate": 0.667,
                          "wrong": 0, "miss": 0, "overreach": 5},
        },
    }


def test_card_is_generated_from_the_report(tmp_path):
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(_report()), encoding="utf-8")
    card = language_report.build_card(_report(), report_path)
    assert "# PRAXIS language card" in card
    assert "100/160" in card
    assert "0.625" in card
    assert "false-answer rate" in card
    assert "non-independent" in card
    assert "instruction" in card and "ambiguity" in card
    assert "sha256" in card


def test_card_check_accepts_a_fresh_card(tmp_path):
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(_report()), encoding="utf-8")
    card_path = tmp_path / "LANGUAGE_CARD.md"
    card_path.write_text(language_report.build_card(_report(), report_path),
                         encoding="utf-8")
    ok, message = language_report.check_card(card_path, report_path)
    assert ok, message


def test_card_check_rejects_drift(tmp_path):
    report_path = tmp_path / "report.json"
    report_path.write_text(json.dumps(_report()), encoding="utf-8")
    card_path = tmp_path / "LANGUAGE_CARD.md"
    card_path.write_text("# stale card", encoding="utf-8")
    ok, message = language_report.check_card(card_path, report_path)
    assert not ok and "stale" in message


def test_card_check_rejects_missing_report(tmp_path):
    card_path = tmp_path / "LANGUAGE_CARD.md"
    card_path.write_text("card", encoding="utf-8")
    ok, message = language_report.check_card(card_path, tmp_path / "missing.json")
    assert not ok and "missing" in message
