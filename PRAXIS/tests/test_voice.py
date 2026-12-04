"""Tests for the conversational voice.

The voice is the LLM-shaped surface: grounded, varied prose over verified
facts. These tests enforce the contract in docs/VOICE.md, not a vibe.
"""
from __future__ import annotations

import pytest

from praxis.chat import ChatSession
from praxis.chat.voice import (
    Voice,
    VoicePlan,
    action_for,
    next_steps,
    stage_clause,
)
from praxis.types import INT, LIST_BOOL, LIST_INT, STR


def _solved(**overrides) -> VoicePlan:
    base = dict(kind="solved", action="doubled every number",
                pattern="map_double", sample_in=[1, 2, 3],
                sample_out=[2, 4, 6], verification=4,
                next_steps=("sum them", "sort them"), seed="t1")
    base.update(overrides)
    return VoicePlan(**base)


# ------------------------------------------------------------------ grounded
def test_solved_text_contains_only_the_planned_facts():
    plan = _solved(sample_in=[4, 5], sample_out=[8, 10], verification=3)
    text = Voice().render(plan)
    assert "doubled every number" in text
    assert "[8, 10]" in text
    assert "3 hidden checks" in text
    assert '"sum them"' in text
    assert "  " not in text
    assert "map_double" not in text


def test_balanced_voice_offers_a_next_step():
    text = Voice().render(_solved())
    assert "If you want" in text
    assert "sum them" in text


def test_terse_is_shorter_than_detailed_and_still_grounded():
    terse = Voice("terse").render(_solved())
    detailed = Voice("detailed").render(_solved())
    assert "[2, 4, 6]" in terse and "[2, 4, 6]" in detailed
    assert "verified on 4" in terse
    assert len(terse) < len(detailed)
    assert "synthesized a program" in detailed


def test_memory_method_is_disclosed():
    text = Voice().render(_solved(method="memory"))
    assert "learned vocabulary" in text


def test_followup_shows_the_chain():
    text = Voice().render(VoicePlan(
        kind="solved", action="summed it", followup=True,
        sample_in=[1, 2, 3], sample_mid=[2, 4, 6], sample_out=12,
        next_steps=("double it",), seed="t2"))
    assert "12" in text
    assert "[1, 2, 3] → [2, 4, 6] → 12" in text
    assert "verified the new step" in text


# ------------------------------------------------------------------ clarify
def test_clarify_asks_one_question_and_offers_examples():
    text = Voice().render(VoicePlan(
        kind="clarified", suggestions=("sort the numbers", "keep the evens")))
    assert "?" in text
    assert "sort the numbers" in text
    assert "verified" not in text


def test_clarify_explains_an_understood_but_unsolved_request():
    text = Voice().render(VoicePlan(
        kind="clarified", understood="sum_of_filter_odd"))
    assert "understood that as sum_of_filter_odd" in text
    assert "search budget" in text


# ------------------------------------------------------------------- refuse
def test_refusal_states_the_boundary_and_offers_scope():
    text = Voice().render(VoicePlan(kind="refused"))
    assert "outside what I do" in text
    assert "transformation" in text
    assert "poem" not in text


# ------------------------------------------------------------------ explain
def test_explanation_narrates_the_trace():
    text = Voice().render(VoicePlan(kind="explained", steps=(
        ("parse", "map_double"),
        ("search", "0.04"),
        ("execute", "[1, 2, 3] → [2, 4, 6]"),
        ("verify", "4"),
    )))
    assert text.startswith("Here is how I got there.")
    assert "parsed your request as map_double" in text
    assert "0.04s" in text
    assert "returned [2, 4, 6]" in text
    assert "4 hidden examples" in text


def test_explanation_of_a_followup_names_the_chain():
    text = Voice().render(VoicePlan(kind="explained", steps=(
        ("context", "sum"),
        ("stage", "sum of the numbers"),
        ("execute", "[1, 2, 3] → [2, 4, 6] → 12"),
    )))
    assert "For the follow-up I applied sum" in text
    assert "chain ran [1, 2, 3] → [2, 4, 6] → 12" in text


# --------------------------------------------------------------- small talk
@pytest.mark.parametrize("kind,needle", [
    ("greeting", "Hey."),
    ("thanks", "Anytime."),
    ("capabilities", "follow up"),
    ("teach", "praxis teach"),
    ("error", "Something went wrong"),
])
def test_small_talk_and_fallbacks(kind, needle):
    assert needle in Voice().render(VoicePlan(kind=kind, detail="boom"))


# ------------------------------------------------------------------- helpers
def test_action_and_stage_tables_fall_back():
    assert action_for("map_double") == "doubled every number"
    assert action_for("never_seen") == "ran the transformation"
    assert stage_clause("sum") == "summed it"
    assert stage_clause("unknown") == "applied the next step"


def test_next_steps_are_type_aware_and_skip_used_labels():
    assert next_steps(LIST_INT) == ("sum them", "sort them")
    assert next_steps(INT)[0] == "double it"
    assert next_steps(STR) == ("uppercase it", "reverse it")
    assert next_steps(LIST_BOOL) == ()
    assert "sort them" not in next_steps(LIST_INT, used_labels=("sort",))


# ---------------------------------------------------------------- in session
def test_session_greeting_is_meta(tmp_path):
    session = ChatSession.create(tmp_path / "chat", max_candidates=50_000,
                                 budget=1.0)
    response = session.respond("hello")
    assert response.kind == "meta"
    assert "Tell me what to do with the data" in response.text


def test_session_solved_text_is_natural(tmp_path):
    session = ChatSession.create(tmp_path / "chat", max_candidates=100_000,
                                 budget=2.0)
    text = session.respond("double the numbers").text
    assert "doubled every number" in text
    assert "hidden checks" in text
    assert "map_double" not in text


def test_style_command_changes_the_voice(tmp_path):
    session = ChatSession.create(tmp_path / "chat", style="terse",
                                 max_candidates=100_000, budget=2.0)
    terse = session.respond("double the numbers").text
    assert "verified on" in terse
    session.command("style", "detailed")
    session.command("reset")
    detailed = session.respond("double the numbers").text
    assert "synthesized a program" in detailed
    assert session.voice.style == "detailed"
