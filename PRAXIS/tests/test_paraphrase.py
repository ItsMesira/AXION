"""Tests for praxis.paraphrase: learning English paraphrases from corrections.

The contract under test:

* a correction is aligned against a supported canonical phrase, and only
  unknown-word substitutions are learned;
* every learned rule is verified by the full execution loop before it is
  stored, and generalises to unseen sentences that use the same vocabulary;
* the memory persists, rejects bad corrections, and never changes the
  behaviour of the built-in parser when it is not passed explicitly.
"""
from __future__ import annotations

import json

import pytest

from praxis import nl
from praxis.paraphrase import LanguageMemory, TeachError, reserved_words
from praxis.search import verify_program


def _memory(tmp_path) -> LanguageMemory:
    return LanguageMemory(tmp_path / "language_memory.json")


def test_teach_learns_unknown_word_and_generalises(tmp_path):
    memory = _memory(tmp_path)
    result = memory.teach("flip the list", "reverse the list")

    learned = {(sub.src, sub.dst) for sub in result.learned}
    assert (("flip",), ("reverse",)) in learned
    assert result.rewritten == "reverse the list"

    # One taught sentence generalises to unseen slots and input types.
    for phrase, canonical in (
        ("flip the numbers", "reverse the numbers"),
        ("flip the text", "reverse the text"),
        ("flip the string", "reverse the string"),
    ):
        task = memory.parse(phrase)
        assert task is not None, phrase
        assert task.text == phrase
        expected = nl.parse(canonical)
        assert expected is not None
        assert task.pattern == expected.pattern, phrase


def test_taught_paraphrase_is_execution_verified(tmp_path):
    memory = _memory(tmp_path)
    memory.teach("flip the list", "reverse the list")
    program, task, elapsed = memory.solve_text("flip the numbers")
    assert program is not None and task is not None
    assert task.text == "flip the numbers"
    assert verify_program(program, task.holdout)
    assert elapsed >= 0.0


def test_memory_persists_across_instances(tmp_path):
    path = tmp_path / "language_memory.json"
    first = LanguageMemory(path)
    first.teach("flip the list", "reverse the list")

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert payload["substitutions"][0]["src"] == ["flip"]

    second = LanguageMemory(path)
    task = second.parse("flip the text")
    assert task is not None and task.pattern == "reverse"


def test_article_swaps_are_allowed(tmp_path):
    memory = _memory(tmp_path)
    result = memory.teach("reverse a list", "reverse the list")
    assert (("a",), ("the",)) in {(s.src, s.dst) for s in result.learned}
    assert memory.parse("reverse a list") is not None


def test_already_supported_phrase_is_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="already supported"):
        memory.teach("double every element", "reverse the list")


def test_unsupported_canonical_is_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="canonical"):
        memory.teach("flip the list", "make me a sandwich")


def test_known_grammar_words_cannot_be_redefined(tmp_path):
    memory = _memory(tmp_path)
    assert "keep" in reserved_words()
    assert "flip" not in reserved_words()
    with pytest.raises(TeachError, match="refusing to redefine"):
        memory.teach("keep the odd numberz", "keep the even numbers")


def test_word_order_changes_are_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="adds words|drops words"):
        memory.teach("the list reversed", "reverse the list")


def test_corrupt_memory_raises(tmp_path):
    path = tmp_path / "language_memory.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        LanguageMemory(path)


def test_builtin_parser_is_not_affected(tmp_path):
    memory = _memory(tmp_path)
    memory.teach("flip the list", "reverse the list")
    # The learned rule lives in the explicit memory layer only.
    assert nl.parse("flip the list") is None
    assert memory.parse("flip the list") is not None


def test_repeated_teaching_increments_the_count(tmp_path):
    memory = _memory(tmp_path)
    memory.teach("flip the list", "reverse the list")
    memory.teach("flip the words", "reverse the words")
    subs = memory.substitutions()
    assert len(subs) == 1
    assert subs[0].count == 2
    assert len(subs[0].examples) == 2


def test_memory_without_path_stays_in_ram(tmp_path):
    memory = LanguageMemory()
    memory.teach("flip the list", "reverse the list")
    assert memory.path is None
    assert len(memory) == 1

# ------------------------------------------------------- learning by example
_REVERSE_EXAMPLES = (
    ([1, 2, 3, 4], [4, 3, 2, 1]),
    ([2, 1, 3], [3, 1, 2]),
    ([5], [5]),
    ([], []),
)


def test_teach_examples_grounds_a_plan(tmp_path):
    memory = _memory(tmp_path)
    result = memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    assert result.alias is not None
    assert result.alias.canonical == "reverse the list"
    assert (("flip",), ("reverse",)) in {(s.src, s.dst) for s in result.learned}
    assert memory.parse("flip the list").pattern == "reverse"
    # The derived substitution still generalizes across slots and types.
    assert memory.parse("flip the numbers").pattern == "reverse"
    assert memory.parse("flip the text").pattern == "reverse"


def test_example_learning_is_execution_verified(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    program, task, elapsed = memory.solve_text("flip the string")
    assert program is not None and task is not None
    assert task.text == "flip the string"
    assert verify_program(program, task.holdout)
    assert elapsed >= 0.0


def test_ambiguous_examples_are_rejected(tmp_path):
    memory = _memory(tmp_path)
    # Sorted inputs fit both reverse and sort-and-reverse.
    with pytest.raises(TeachError, match="ambiguous"):
        memory.teach_examples(
            "flip the list",
            [([1, 2, 3], [3, 2, 1]), ([2, 3], [3, 2])],
        )


def test_examples_without_a_matching_plan_are_rejected(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="no built-in plan"):
        memory.teach_examples(
            "flip the list", [([1, 2, 3], [9, 9]), ([4], [8])]
        )


def test_examples_need_a_non_empty_typed_input(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="share one type"):
        memory.teach_examples("flip the list", [([], []), ([], [])])


def test_examples_require_two_pairs(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="at least two"):
        memory.teach_examples("flip the list", [([1, 2, 3], [3, 2, 1])])


def test_aliases_persist_across_instances(tmp_path):
    path = tmp_path / "language_memory.json"
    first = LanguageMemory(path)
    first.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["aliases"][0]["canonical"] == "reverse the list"

    second = LanguageMemory(path)
    assert second.parse("flip the list").pattern == "reverse"
    assert len(second.aliases()) == 1


def test_reordered_phrase_can_be_learned_as_an_alias(tmp_path):
    memory = _memory(tmp_path)
    result = memory.teach_examples("the list reversed", list(_REVERSE_EXAMPLES))
    assert result.alias is not None
    assert result.learned == ()
    assert memory.parse("the list reversed") is not None
    assert memory.parse("flip the list") is None


def test_repeated_example_teaching_increments_alias_count(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    assert len(memory.aliases()) == 1
    assert memory.aliases()[0].count == 2


def test_alias_cannot_be_regrounded_to_a_different_plan(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    with pytest.raises(TeachError, match="already grounded"):
        memory.teach_examples(
            "flip the list", [([5], [-5]), ([2], [-2]), ([0], [0])]
        )


def test_example_mode_does_not_leak_into_builtin_parser(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("flip the list", list(_REVERSE_EXAMPLES))
    assert nl.parse("flip the list") is None


def test_teach_cli_accepts_examples(tmp_path):
    from types import SimpleNamespace

    from praxis.cli import cmd_teach

    args = SimpleNamespace(
        text=["flip the list"],
        canonical=None,
        example=[
            ("[1, 2, 3, 4]", "[4, 3, 2, 1]"),
            ("[2, 1, 3]", "[3, 1, 2]"),
            ("[]", "[]"),
        ],
        memory=str(tmp_path / "language_memory.json"),
    )
    assert cmd_teach(args) == 0
    assert LanguageMemory(args.memory).parse("flip the list") is not None

# --------------------------------------------------- open-ended demonstration
_ADD_TWO_EXAMPLES = (
    ([1, 2, 3], [3, 4, 5]),
    ([0], [2]),
    ([-1, 1], [1, 3]),
    ([5, 5], [7, 7]),
    ([2], [4]),
    ([10], [12]),
)


def test_open_ended_learning_synthesizes_a_new_program(tmp_path):
    memory = _memory(tmp_path)
    result = memory.teach_examples(
        "add two to every number", list(_ADD_TWO_EXAMPLES)
    )
    assert result.program_rule is not None
    assert result.alias is None
    assert result.program_rule.pattern.startswith("learned_")

    task = memory.parse("add two to every number")
    assert task is not None
    assert task.pattern == result.program_rule.pattern

    learned = memory.program_for("add two to every number")
    assert learned is not None
    program, learned_task = learned
    assert verify_program(program, learned_task.holdout)
    assert memory.solve_text("add two to every number")[0] is not None


def test_open_ended_program_persists(tmp_path):
    path = tmp_path / "language_memory.json"
    first = LanguageMemory(path)
    first.teach_examples("add two to every number", list(_ADD_TWO_EXAMPLES))

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["programs"][0]["pattern"].startswith("learned_")

    second = LanguageMemory(path)
    learned = second.program_for("add two to every number")
    assert learned is not None
    program, task = learned
    assert verify_program(program, task.holdout)


def test_open_ended_needs_six_examples(tmp_path):
    memory = _memory(tmp_path)
    with pytest.raises(TeachError, match="at least 6"):
        memory.teach_examples(
            "add two to every number", list(_ADD_TWO_EXAMPLES)[:5]
        )


def test_open_ended_program_is_exact_only(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("add two to every number", list(_ADD_TWO_EXAMPLES))
    assert memory.parse("add three to every number") is None


def test_open_ended_program_does_not_leak_into_builtin(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("add two to every number", list(_ADD_TWO_EXAMPLES))
    assert nl.parse("add two to every number") is None


def test_repeated_open_ended_teaching_increments_count(tmp_path):
    memory = _memory(tmp_path)
    memory.teach_examples("add two to every number", list(_ADD_TWO_EXAMPLES))
    memory.teach_examples("add two to every number", list(_ADD_TWO_EXAMPLES))
    assert len(memory.programs()) == 1
    assert memory.programs()[0].count == 2
