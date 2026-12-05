"""PRAXIS English parser package (E1/E2).

See docs/PLAN_ENGLISH.md and docs/LANGUAGE.md. The package is pure: it does
not import praxis.chat, does no I/O and never executes a term for truth.
"""
from __future__ import annotations

from .types import Meaning, Reading, Understanding

__all__ = ["Meaning", "Reading", "Understanding", "parse", "parse_best",
           "understand"]


def parse(text: str):
    from .parser import parse as _parse
    return _parse(text)


def parse_best(text: str):
    from .parser import parse_best as _parse_best
    return _parse_best(text)


def understand(text: str, state=None) -> Understanding:
    """One public decision: solved, clarified, refused or unsolved."""
    from . import ambiguity, parser, refuse
    readings = parser.parse(text)
    clarify = ambiguity.detect(text, readings)
    if clarify is not None:
        return Understanding(
            outcome="clarified",
            reading=readings[0] if readings else None,
            readings=tuple(readings),
            reason=clarify.reason,
            clarify=clarify,
        )
    if readings:
        return Understanding(outcome="solved", reading=readings[0],
                             readings=tuple(readings), reason="parsed")
    reasoning = _try_reasoning(text)
    if reasoning is not None:
        return reasoning
    reason = refuse.reason_for(text)
    if reason is not None:
        return Understanding(outcome="refused", reason=reason)
    return Understanding(outcome="unsolved", reason="no reading in the fragment")


def _try_reasoning(text: str) -> Understanding | None:
    """Word problems and finite-domain deduction are closed-world reasoning."""
    from praxis.term import Lam
    from praxis.types import BOOL, INT

    from . import logic, word_problem

    for module in (word_problem, logic):
        try:
            result = module.solve(text)
        except (ValueError, TypeError):
            result = None
        if result is None:
            continue
        out_ty = INT if result.pattern == "word-problem" else BOOL
        term = Lam((INT,), __import__("praxis.term", fromlist=["Const"]).Const(result.answer))
        meaning = Meaning(term=term, in_ty=INT, out_ty=out_ty,
                          pattern=result.pattern,
                          derivation=tuple(result.steps))
        reading = Reading(meaning=meaning, derivation=tuple(result.steps), cost=1)
        return Understanding(outcome="solved", reading=reading,
                             readings=(reading,), reason="reasoning")
    return None
