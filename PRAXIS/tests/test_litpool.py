"""Tests for the opt-in extended string literal pool."""

from praxis import prims
from praxis.litpool import (
    BASE_STR_LITERALS,
    EXTENDED_STR_LITERALS,
    extended_string_literals,
)


def test_import_leaves_pool_untouched():
    assert prims.STR_CONSTANTS == ("", "a", "!", "z")
    assert BASE_STR_LITERALS == prims.STR_CONSTANTS


def test_context_swaps_and_restores():
    with extended_string_literals():
        assert prims.STR_CONSTANTS == EXTENDED_STR_LITERALS
    assert prims.STR_CONSTANTS == BASE_STR_LITERALS


def test_context_restores_after_exception():
    try:
        with extended_string_literals():
            raise RuntimeError("boom")
    except RuntimeError:
        pass
    assert prims.STR_CONSTANTS == BASE_STR_LITERALS


def test_extended_pool_covers_target_punctuation():
    for ch in ("[", "*", "?", "'", '"', "\\", ".", "$", "^", "|"):
        assert ch in EXTENDED_STR_LITERALS
    assert len(EXTENDED_STR_LITERALS) == len(set(EXTENDED_STR_LITERALS))
