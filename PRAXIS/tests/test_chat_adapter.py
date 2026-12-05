"""Tests for the E3b chat adapter over praxis.lang (language fallback,
refusal, clarification, voice action/disclosure)."""
from __future__ import annotations

from praxis.chat import ChatSession
from praxis.chat import intent as intent_mod
from praxis.chat.voice import action_for

CAP = 200_000


def _session(tmp_path) -> ChatSession:
    return ChatSession.create(tmp_path / "chat", memory_path=None,
                              max_candidates=CAP, budget=2.0)


def test_language_fallback_solves_a_phrase_the_legacy_grammar_misses(tmp_path):
    session = _session(tmp_path)
    response = session.respond("remove every value that is not positive")
    assert response.kind == "solved"
    assert response.program is not None
    assert response.task is not None
    assert response.task.pattern.startswith("remove:")
    assert "filtered the list" in response.text


def test_language_fallback_keeps_the_requested_type(tmp_path):
    session = _session(tmp_path)
    response = session.respond("keep the numbers that are odd")
    assert response.kind == "solved"
    assert response.task.pattern.startswith("keep:")


def test_chat_refuses_with_the_language_boundary(tmp_path):
    session = _session(tmp_path)
    response = session.respond("what is the tallest mountain in the world?")
    assert response.kind == "refused"
    assert "world knowledge" in response.text
    assert response.program is None


def test_chat_asks_the_ambiguity_question(tmp_path):
    session = _session(tmp_path)
    response = session.respond("make the numbers negative")
    assert response.kind == "clarified"
    assert "negate every number" in response.text


def test_detailed_voice_discloses_the_language_parse(tmp_path):
    session = _session(tmp_path)
    session.command("style", "detailed")
    response = session.respond("remove every value that is not positive")
    assert response.kind == "solved"
    assert "I parsed it as remove:" in response.text


def test_intent_adapter_refuses_with_the_language_boundary():
    assert intent_mod.classify("double the numbers").name == "solve"
    assert intent_mod.classify(
        "what is the tallest mountain in the world?").name == "refuse"
    assert intent_mod.classify("write a poem about entropy").name == "refuse"


def test_action_for_translates_language_patterns():
    assert action_for("map:double") == "mapped every element"
    assert action_for("keep:Int") == "filtered the list"
    assert action_for("sort") == "sorted the values"
    assert action_for("sum") == "added the numbers up"
    assert action_for("never_seen") == "ran the transformation"
