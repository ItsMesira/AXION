"""Tests for E3 discourse: sequencing, anaphora, ellipsis, repair."""
from __future__ import annotations

import pytest

from praxis.lang.discourse import DiscourseSession, run_dialogue


@pytest.mark.parametrize("turns,base,expected", [
    (["Double the numbers.", "Now add them up."], [1, 2, 3], 12),
    (["Triple every number.", "Then add them together."], [2, 3], 15),
    (["Square each number.", "Now total them."], [2, 3], 13),
    (["Keep only the even numbers.", "Sort them in increasing order."],
     [4, 1, 6, 3], [4, 6]),
    (["Remove the negative numbers.", "Sort the rest in increasing order."],
     [3, -1, 2, -5], [2, 3]),
    (["Keep only the odd numbers.", "Sort them from largest to smallest."],
     [4, 7, 1, 9], [9, 7, 1]),
    (["Remove the odd numbers.", "Double the rest."], [1, 2, 3, 4], [4, 8]),
    (["Drop the negative numbers.", "Square the rest."], [2, -3, 4], [4, 16]),
    (["Remove the zeros.", "Reverse the rest."], [3, 0, 1, 2], [2, 1, 3]),
    (["Double the numbers.", "No, triple them instead."], [1, 2], [3, 6]),
    (["Sort the numbers in increasing order.",
      "Actually, sort them in decreasing order."], [2, 5, 1], [5, 2, 1]),
    (["Keep the even numbers.", "I meant the odd ones."], [1, 2, 3, 4], [1, 3]),
    (["Make the text uppercase.", "Now reverse it."], "abc", "CBA"),
    (["Lowercase the text.", "Then reverse it."], "Hi There", "ereht ih"),
    (["Reverse the text.", "Now make it uppercase."], "xyz", "ZYX"),
    (["Add up the numbers.", "Then double the total."], [1, 2, 3], 12),
    (["Keep the even numbers.", "Count them."], [1, 2, 3, 4], 2),
    (["Keep the numbers greater than two.", "Now sum them."], [1, 3, 4], 7),
])
def test_scripted_dialogues(turns, base, expected):
    value, results = run_dialogue(turns, base)
    assert all(r.outcome in ("solved", "repaired") for r in results), [
        (r.text, r.outcome, r.detail) for r in results]
    assert value == expected


def test_repair_is_marked_and_runs_on_the_base_input():
    session = DiscourseSession([1, 2])
    first = session.respond("Double the numbers.")
    second = session.respond("No, triple them instead.")
    assert first.outcome == "solved" and first.value == [2, 4]
    assert second.outcome == "repaired" and second.value == [3, 6]
    assert session.value == [3, 6]


def test_type_mismatch_clarifies_instead_of_guessing():
    session = DiscourseSession([1, 2])
    session.respond("Double the numbers.")
    result = session.respond("Uppercase the words.")
    assert result.outcome == "clarified"
    assert "input type" in result.detail
    assert session.value == [2, 4]


def test_ambiguous_turn_keeps_the_state_unchanged():
    session = DiscourseSession([3, 1, 2])
    session.respond("Sort the numbers in ascending order.")
    before = session.value
    result = session.respond("Sort the numbers.")
    assert result.outcome == "clarified"
    assert session.value == before


def test_ellipsis_uses_the_current_value():
    session = DiscourseSession([1, 2, 3, 4])
    session.respond("Keep the positive numbers.")
    result = session.respond("Now the odd ones.")
    assert result.outcome == "solved"
    assert session.value == [1, 3]


def test_history_is_recorded():
    session = DiscourseSession([1, 2])
    session.respond("Double the numbers.")
    session.respond("Now add them up.")
    assert len(session.state.turns) == 2
    assert [r.outcome for r in session.state.turns] == ["solved", "solved"]
