"""Tests for D0 documentation cards, extraction and execution validation."""
from __future__ import annotations

import json

from proxie.docs import Trace, extract_card, extract_module_cards, validate_cards
from proxie.docs.cards import Card, Example


def _fixture_add(a, b):
    """Add two things.

    >>> _fixture_add(1, 2)
    3
    >>> _fixture_add("a", "b")
    'ab'
    >>> x = 1
    """
    return a + b


def test_extract_card_parses_docstring() -> None:
    card = extract_card("tests.fixture", "_fixture_add", _fixture_add, "fixture")
    assert card is not None
    assert card.summary == "Add two things."
    assert card.id == "tests.fixture._fixture_add"
    assert card.module == "tests.fixture"
    assert len(card.examples) == 3
    assert card.examples[0].source.strip() == "_fixture_add(1, 2)"
    assert card.examples[0].want.strip() == "3"
    assert card.examples[2].want == ""
    assert card.examples[2].counted is False
    assert [param["name"] for param in card.params] == ["a", "b"]
    assert "a, b" in card.signature


def test_card_to_dict_roundtrip() -> None:
    card = Card(
        id="pkg.mod.fn",
        package="pkg",
        module="pkg.mod",
        qualname="fn",
        kind="function",
        signature="(x)",
        summary="A function.",
        examples=[Example(source="fn(1)", want="1", line=4, validated=True,
                          counted=True)],
    )
    restored = Card.from_dict(json.loads(json.dumps(card.to_dict())))
    assert restored.id == card.id
    assert restored.examples[0].validated is True
    assert restored.examples[0].counted is True
    assert restored.validated_count() == 1


def test_trace_writes_append_only_lines(tmp_path) -> None:
    trace = Trace(tmp_path / "trace.log", stream=False)
    trace.event("EXTRACT", "mod.name", "3 cards")
    trace.event("VALIDATE", "mod.name.fn", "2/3 verified", ok=False)
    text = (tmp_path / "trace.log").read_text(encoding="utf-8")
    assert "EXTRACT" in text
    assert "VALIDATE" in text
    assert len(text.strip().splitlines()) == 2


def test_validate_statistics_module_examples() -> None:
    import statistics

    cards = extract_module_cards(statistics, "stdlib")
    assert cards
    cards, stats = validate_cards(cards, timeout=15.0, jobs=4)
    assert stats["cards"] == len(cards)
    assert stats["examples"] >= stats["counted"] >= 0
    assert stats["validated"] >= 1
    kept = [card for card in cards if card.validated_examples()]
    assert kept
    for card in kept:
        for example in card.validated_examples():
            assert example.counted is True
            assert example.validated is True
            assert example.want.strip()
