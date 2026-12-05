"""Opt-in extended string literal pool (experimental).

The base language can spell four string constants: "", "a", "!", "z".
Real-code repair fails on targets that need to *mention* punctuation
(glob.escape needs "[", "*", "?"; shlex.quote needs "'" and a backslash;
fnmatch.translate needs regex punctuation).  Search cannot write a program
containing a literal the language cannot spell, so the gap is expressiveness,
not budget (docs/DSL_EXTENSION.md).

This module supplies a wider pool behind an explicit context manager.  It is
**not** enabled at import: every literal is a cost-0 leaf, so widening the pool
enlarges the candidate space and must be measured, never assumed.

    from praxis.litpool import extended_string_literals
    with extended_string_literals():
        ...  # synthesize/repair calls see the wider pool

praxis.search.synthesize reads the pool dynamically from
praxis.prims.STR_CONSTANTS, so no other plumbing is needed.
"""
from __future__ import annotations

from contextlib import contextmanager

from . import prims

__all__ = ["BASE_STR_LITERALS", "EXTENDED_STR_LITERALS",
           "extended_string_literals"]

BASE_STR_LITERALS = prims.STR_CONSTANTS

#: Chosen from the punctuation the real-code targets actually need, kept
#: deliberately small: 25 entries, not "all ASCII".
EXTENDED_STR_LITERALS = (
    "", "a", "z", "A", "0", "1", "2",
    " ", "\t", "\n", "-", "_", "/", ".",
    "*", "?", "[", "]", "'", '"', "\\",
    "+", "$", "^", "|", "!",
)


@contextmanager
def extended_string_literals():
    """Swap in the wider literal pool for the duration of a block."""
    previous = prims.STR_CONSTANTS
    prims.STR_CONSTANTS = EXTENDED_STR_LITERALS
    try:
        yield EXTENDED_STR_LITERALS
    finally:
        prims.STR_CONSTANTS = previous
