"""Tokenisation and lexical normalisation for the English parser.

Small and deterministic: lowercase, punctuation stripped, number words kept
as words, gerunds lemmatised to their verb ("sorting" -> "sort"), and a few
irregular comparatives canonicalised. No stemming beyond a fixed table.
"""
from __future__ import annotations

import re

NUMBER_WORDS: dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}

TENS: dict[str, int] = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}

GERUNDS: dict[str, str] = {
    "sorting": "sort", "doubling": "double", "squaring": "square",
    "reversing": "reverse", "keeping": "keep", "dropping": "drop",
    "adding": "add", "tripling": "triple", "negating": "negate",
    "uppercasing": "uppercase", "lowercasing": "lowercase",
    "incrementing": "increment", "decrementing": "decrement",
    "counting": "count", "summing": "sum", "totalling": "total",
    "returning": "return", "removing": "remove", "arranging": "arrange",
    "putting": "put", "reading": "read", "writing": "write",
    "multiplying": "multiply", "replacing": "replace",
    "halving": "halve", "leaving": "leave",
}

COMPARATIVES: dict[str, str] = {
    "bigger": "greater", "larger": "greater", "higher": "greater",
    "smaller": "less", "lower": "less",
    "biggest": "largest", "greatest": "largest", "highest": "largest",
    "smallest": "smallest", "lowest": "smallest",
}

FILLERS = {"please", "just", "only", "now", "then?"}


def _words(text: str) -> list[str]:
    s = str(text or "").strip().lower()
    s = s.replace("\u2019", "'")
    s = re.sub(r"[^a-z0-9']+", " ", s)
    return [w for w in s.split() if w]


def tokenize(text: str) -> list[str]:
    """Tokens for the parser; punctuation and filler words are removed."""
    out: list[str] = []
    for word in _words(text):
        word = word.strip("'")
        if not word:
            continue
        if word in FILLERS:
            continue
        word = GERUNDS.get(word, word)
        word = COMPARATIVES.get(word, word)
        out.append(word)
    return out


def number_value(tokens: list[str], pos: int) -> tuple[int, int] | None:
    """Parse a number starting at pos; returns (value, next_pos)."""
    if pos >= len(tokens):
        return None
    word = tokens[pos]
    if word.isdigit():
        return int(word), pos + 1
    if word in TENS and pos + 1 < len(tokens) and tokens[pos + 1] in NUMBER_WORDS:
        nxt = NUMBER_WORDS[tokens[pos + 1]]
        if 1 <= nxt <= 9:
            return TENS[word] + nxt, pos + 2
    if word in NUMBER_WORDS:
        return NUMBER_WORDS[word], pos + 1
    return None


def is_plural_noun(word: str) -> bool:
    return word.endswith("s") and not word.endswith("ss")
