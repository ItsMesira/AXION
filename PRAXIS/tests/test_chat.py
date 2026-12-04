"""Tests for the PRAXIS chat shell (W1: session, intent, context, traces).

The gate counts are explicit: 10 dialogues, 20 compositions, 12 slot variants.
Every expectation runs the real engine; nothing is mocked.
"""
from __future__ import annotations

import json

import pytest

from praxis.chat import ChatSession
from praxis.chat import context as ctx
from praxis.chat import intent as intent_mod
from praxis.chat.store import atomic_write, read_json
from praxis.types import INT, LIST_INT, LIST_STR, STR

MEMORY = None
CAP = 200_000


def _session(tmp_path) -> ChatSession:
    return ChatSession.create(tmp_path / "chat", memory_path=MEMORY,
                              max_candidates=CAP, budget=2.0)


def _labels(response):
    return [step.label for step in response.pipeline]


# ------------------------------------------------------------------- intent
@pytest.mark.parametrize("text,name", [
    ("status", "meta"),
    ("help", "capabilities"),
    ("what can you do", "capabilities"),
    ("hello", "greeting"),
    ("thanks", "thanks"),
    ("why", "explain"),
    ("show me the steps", "explain"),
    ("teach flip the list", "teach"),
    ("write a poem about entropy", "refuse"),
    ("what is the capital of Mongolia", "refuse"),
    ("no, sum the squares instead", "correct"),
    ("double the numbers", "solve"),
    ("", "unknown"),
])
def test_intent_classification(text, name):
    assert intent_mod.classify(text).name == name


def test_correction_strips_no_and_instead():
    intent = intent_mod.classify("no, sum the squares instead")
    assert intent.name == "correct"
    assert intent.slots["text"] == "sum the squares"


# ------------------------------------------------------------------ context
def test_normalize_strips_lead_ins_and_punctuation():
    assert ctx.normalize("Now sum them!") == "sum them"
    assert ctx.normalize("and sort those?") == "sort those"


@pytest.mark.parametrize("text,kind", [
    ("now sum them", "sum"),
    ("add them up", "sum"),
    ("the sum of those", "sum"),
    ("count them", "count"),
    ("how many are left?", "count"),
    ("sort them", "sort"),
    ("order those", "sort"),
    ("reverse it", "reverse"),
    ("double them", "double"),
    ("now add one", "inc"),
    ("make them uppercase", "upper"),
    ("keep the even ones", "filter_even"),
    ("only the positives", "filter_positive"),
    ("what about the even numbers only?", "filter_even"),
    ("first 2", "take"),
    ("drop the first 1", "drop"),
])
def test_parse_stage(text, kind):
    parsed = ctx.parse_stage(text)
    assert parsed is not None
    assert parsed[0] == kind


def test_canonical_is_type_aware():
    assert ctx.canonical("sum", LIST_INT, {}) == "sum of the numbers"
    assert ctx.canonical("sum", INT, {}) is None
    assert ctx.canonical("reverse", STR, {}) == "reverse the text"
    assert ctx.canonical("upper", LIST_STR, {}) == "uppercase every word"
    assert ctx.canonical("take", LIST_INT, {"n": 2}) == "first 2"


# ---------------------------------------------------------------- dialogues
DIALOGUES = [
    (["double the numbers", "now sum them"], "sum"),
    (["keep the even numbers", "sort them"], "sort"),
    (["uppercase the words", "reverse the list"], "reverse"),
    (["square every number", "now add one"], "increment"),
    (["sort the words", "now make them uppercase"], "uppercase"),
    (["reverse the text", "uppercase it"], "uppercase"),
    (["sum the numbers", "no, sum the squares instead"], "sum_of_map_square"),
    (["double the numbers", "count them"], "count"),
    (["keep the even numbers", "sum them"], "sum"),
    (["sort the numbers", "take the first 2"], "take first 2"),
]


@pytest.mark.parametrize("turns,last_label", DIALOGUES)
def test_dialogue_scripts(tmp_path, turns, last_label):
    session = _session(tmp_path)
    for text in turns[:-1]:
        response = session.respond(text)
        assert response.kind == "solved", (text, response.text)
    final = session.respond(turns[-1])
    assert final.kind == "solved", (turns[-1], final.text)
    assert _labels(final)[-1] == last_label


def test_dialogue_explain_meta_refuse_clarify(tmp_path):
    session = _session(tmp_path)
    assert session.respond("double the numbers").kind == "solved"
    explained = session.respond("why")
    assert explained.kind == "explained"
    assert "parsed" in explained.text
    assert session.respond("status").kind == "meta"
    assert session.respond("write a poem").kind == "refused"
    unknown = session.respond("flibbertigibbet")
    assert unknown.kind == "clarified"
    assert unknown.program is None


# ------------------------------------------------------------- compositions
COMPOSITIONS = [
    ("double the numbers", "now sum them", "sum"),
    ("double the numbers", "sort them", "sort"),
    ("double the numbers", "keep the even ones", "keep even"),
    ("double the numbers", "count them", "count"),
    ("double the numbers", "reverse them", "reverse"),
    ("double the numbers", "first 2", "take first 2"),
    ("double the numbers", "negate them", "negate"),
    ("double the numbers", "absolute value", "absolute value"),
    ("keep the even numbers", "sort them", "sort"),
    ("keep the even numbers", "sum them", "sum"),
    ("keep the even numbers", "count them", "count"),
    ("uppercase the words", "sort them", "sort"),
    ("uppercase the words", "reverse the list", "reverse"),
    ("uppercase the words", "count them", "count"),
    ("sort the words", "uppercase them", "uppercase"),
    ("reverse the text", "uppercase it", "uppercase"),
    ("uppercase the text", "reverse it", "reverse"),
    ("reverse the text", "count it", "count"),
    ("square every number", "now add one", "increment"),
    ("increment every element", "square them", "square"),
]


@pytest.mark.parametrize("first,follow,last_label", COMPOSITIONS)
def test_composition_pairs(tmp_path, first, follow, last_label):
    session = _session(tmp_path)
    assert session.respond(first).kind == "solved"
    response = session.respond(follow)
    assert response.kind == "solved", (first, follow, response.text)
    assert _labels(response)[-1] == last_label


# ------------------------------------------------------------ slot variants
SLOTS = [
    ("now sum them", "sum"),
    ("sum them", "sum"),
    ("add them up", "sum"),
    ("what is the sum", "sum"),
    ("total them", "sum"),
    ("count them", "count"),
    ("how many are left", "count"),
    ("sort them", "sort"),
    ("order them", "sort"),
    ("reverse them", "reverse"),
    ("double them", "double"),
    ("now add one", "increment"),
]


@pytest.mark.parametrize("follow,last_label", SLOTS)
def test_slot_variants(tmp_path, follow, last_label):
    session = _session(tmp_path)
    assert session.respond("double the numbers").kind == "solved"
    response = session.respond(follow)
    assert response.kind == "solved", (follow, response.text)
    assert _labels(response)[-1] == last_label


# ---------------------------------------------------------------- behaviour
def test_stage_with_wrong_type_falls_back_to_a_fresh_task(tmp_path):
    session = _session(tmp_path)
    assert session.respond("sum the numbers").kind == "solved"
    # "keep the even numbers" cannot filter an int; it must be a new task.
    response = session.respond("keep the even numbers")
    assert response.kind == "solved"
    assert _labels(response) == ["filter_even"]


def test_stage_without_context_is_clarified(tmp_path):
    session = _session(tmp_path)
    response = session.respond("sum them")
    assert response.kind == "clarified"
    assert response.program is None


def test_wrong_type_stage_after_string_is_clarified(tmp_path):
    session = _session(tmp_path)
    assert session.respond("uppercase the text").kind == "solved"
    response = session.respond("sum them")
    assert response.kind == "clarified"


def test_correction_replaces_the_pipeline(tmp_path):
    session = _session(tmp_path)
    session.respond("sum the numbers")
    response = session.respond("no, sum the squares instead")
    assert response.kind == "solved"
    assert _labels(response) == ["sum_of_map_square"]


def test_session_persists_and_loads(tmp_path):
    session = _session(tmp_path)
    session.respond("double the numbers")
    session.respond("why")
    path = (tmp_path / "chat" / "sessions" / f"{session.session_id}.json")
    assert path.is_file()
    payload = read_json(path)
    assert payload["version"] == 1
    assert len(payload["turns"]) == 4
    loaded = ChatSession.load(path, root=tmp_path / "chat")
    assert [turn.text for turn in loaded.turns] == [
        turn.text for turn in session.turns]
    assert loaded.session_id == session.session_id


def test_store_rejects_unknown_version(tmp_path):
    path = tmp_path / "bad.json"
    atomic_write(path, {"version": 99, "turns": []})
    with pytest.raises(ValueError):
        ChatSession.load(path, root=tmp_path)


def test_chat_worker_runs_a_turn(tmp_path):
    from gui.workers import ChatWorker

    session = _session(tmp_path)
    worker = ChatWorker(session, "double the numbers")
    worker.start()
    worker.join(30)
    assert worker.result is not None
    assert worker.result["kind"] == "solved"
    assert "doubled" in worker.result["text"]
    assert "def solve(" in worker.result["source"]


def test_transcript_and_reset(tmp_path):
    session = _session(tmp_path)
    session.respond("double the numbers")
    assert "you: double the numbers" in session.transcript()
    reset = session.command("reset")
    assert reset.kind == "meta"
    assert session.turns == ()
