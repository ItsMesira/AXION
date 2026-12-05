"""Refusal policy for requests outside the declared English fragment.

A refusal names the boundary and the nearest capability. It is only used
when no in-fragment reading exists, so it can never shadow a real task.
The rules are deliberately specific: broad "question" matching would turn
ordinary fragment questions into refusals.
"""
from __future__ import annotations

import re

RULES: tuple[tuple[str, str], ...] = (
    (r"\btranslate\b|\btranslation\b", "translation is outside the fragment"),
    (r"\b(write|compose|tell me|make up)\b.*\b(poem|story|essay|song|letter)\b",
     "open prose generation is outside the fragment"),
    (r"\bwhat\b.*\b(tallest|longest|deepest|highest|oldest|largest|smallest)\b.*"
     r"\b(world|earth|africa|asia|europe|country|city|ocean|river|mountain)\b",
     "world knowledge is outside the fragment"),
    (r"\b(capital|population|president|currency)\s+of\b",
     "world knowledge is outside the fragment"),
    (r"\b(who|when|where)\s+(is|was|did|does)\b",
     "world knowledge is outside the fragment"),
    (r"\bshould\s+i\b|\bwhat should\b|\bdo you think\b|\badvice\b",
     "advice and opinion are outside the fragment"),
    (r"\bexplain\s+(why|how|what causes)\b",
     "explanations that need world knowledge are outside the fragment"),
    (r"\b(define|definition of|meaning of)\b",
     "dictionary knowledge is outside the fragment"),
)

COMPILED = tuple((re.compile(pattern), reason) for pattern, reason in RULES)


def reason_for(text: str) -> str | None:
    """Return a boundary reason if the text asks for something out of fragment."""
    norm = " ".join(str(text or "").lower().split())
    for pattern, reason in COMPILED:
        if pattern.search(norm):
            return reason
    return None


def is_out_of_fragment(text: str) -> bool:
    return reason_for(text) is not None
