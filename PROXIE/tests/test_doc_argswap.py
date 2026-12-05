"""Tests for the argument-order repair ordering (D4b)."""
from __future__ import annotations

from experiments.doc_repo_argswap import _doc_order
from proxie.docs.cards import Card


def test_doc_order_puts_signature_order_first() -> None:
    card = Card(
        id="numpy.expand_dims", package="numpy", module="numpy",
        qualname="expand_dims", kind="function", signature="(a, axis)",
        summary="", params=[
            {"name": "a", "kind": "POSITIONAL_OR_KEYWORD", "required": True},
            {"name": "axis", "kind": "POSITIONAL_OR_KEYWORD", "required": True},
        ],
    )
    ordered = _doc_order(card, ["res", "axis"])
    assert ordered[0] == (0, 1)


def test_doc_order_three_args() -> None:
    card = Card(
        id="numpy.array_split", package="numpy", module="numpy",
        qualname="array_split", kind="function",
        signature="(ary, indices_or_sections, axis)",
        summary="", params=[
            {"name": "ary", "kind": "POSITIONAL_OR_KEYWORD", "required": True},
            {"name": "indices_or_sections", "kind": "POSITIONAL_OR_KEYWORD",
             "required": True},
            {"name": "axis", "kind": "POSITIONAL_OR_KEYWORD",
             "required": False},
        ],
    )
    ordered = _doc_order(card, ["indices_or_sections", "ary", "axis"])
    assert ordered[0] == (1, 0, 2)
