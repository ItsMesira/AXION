"""Typed follow-up stage catalog for the English layer (E3).

A full sentence ("sort the words") is a fresh task.  A follow-up ("sort
them", "now sum them", "only the positives") is a stage applied to the
previous result.  This module owns the vocabulary; praxis.chat.context is a
compatibility shim over it.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from praxis.types import INT, LIST_BOOL, LIST_INT, LIST_STR, STR

_FILTER_WORDS = {"even": "filter_even", "odd": "filter_odd",
                 "positive": "filter_positive", "negative": "filter_negative"}

_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("filter", re.compile(
        r"^(?:keep|retain|only|filter|show)(?: only)?(?: the)? "
        r"(?P<pred>even|odd|positive|negative)s?(?: ones| numbers| values)?$")),
    ("filter", re.compile(
        r"^(?:what about |and )?(?:the )?(?P<pred>even|odd|positive|negative)"
        r"s?(?: ones| numbers)?(?: only)?$")),
    ("sum", re.compile(
        r"^(?:sum|total)(?: of)? the (?:list|result|numbers)$")),
    ("sum", re.compile(
        r"^(?:what is |whats )?the sum(?: of)?(?: them| those| it| these)?$")),
    ("sum", re.compile(
        r"^(?:sum|total|add up)(?: them| those| it| these| the result)?$")),
    ("sum", re.compile(r"^add (?:them|those|it) up$")),
    ("count", re.compile(r"^count(?: them| those| it| these| the result)?$")),
    ("count", re.compile(r"^count the (?:list|result|numbers|words)$")),
    ("count", re.compile(r"^how many (?:are left|remain|are there)$")),
    ("sort", re.compile(r"^(?:sort|order)(?: them| those| it| these| the result)?$")),
    ("sort", re.compile(r"^sort the (?:list|result|numbers|words)$")),
    ("reverse", re.compile(
        r"^(?:reverse|flip)(?: them| those| it| these| the result)?$")),
    ("reverse", re.compile(r"^reverse the (?:list|result|numbers|words|text|string)$")),
    ("double", re.compile(r"^double(?: them| those| it| these| the result)$")),
    ("double", re.compile(r"^double the (?:list|result|numbers)$")),
    ("inc", re.compile(
        r"^(?:add one|increment|increase)(?: to)?(?: them| those| it| these| each)?$")),
    ("square", re.compile(r"^square(?: them| those| it| these| the result)?$")),
    ("upper", re.compile(
        r"^(?:uppercase|capitalise|capitalize)(?: them| those| it| these| the words| the result)?$")),
    ("upper", re.compile(r"^uppercase the (?:list|result|words|text|string)$")),
    ("upper", re.compile(r"^make (?:them|those|it|these) uppercase$")),
    ("lower", re.compile(r"^(?:lowercase)(?: them| those| it| these)?$")),
    ("lower", re.compile(r"^lowercase the (?:list|result|words|text|string)$")),
    ("negate", re.compile(r"^negate(?: them| those| it| these)?$")),
    ("abs", re.compile(r"^absolute value(?: of)?(?: them| those| it| these)?$")),
    ("take", re.compile(r"^(?:take|keep)(?: the)? first (?P<n>\d+)$")),
    ("take", re.compile(r"^first (?P<n>\d+)$")),
    ("drop", re.compile(r"^(?:drop|skip)(?: the)? first (?P<n>\d+)$")),
)

_LABELS = {
    "sum": "sum", "count": "count", "sort": "sort", "reverse": "reverse",
    "double": "double", "inc": "increment", "square": "square",
    "upper": "uppercase", "lower": "lowercase", "negate": "negate",
    "abs": "absolute value", "filter_even": "keep even", "filter_odd": "keep odd",
    "filter_positive": "keep positive", "filter_negative": "keep negative",
    "take": "take first", "drop": "drop first",
}

# Canonical, already-verified phrases per stage and input type.  None means
# the stage is not defined for that type.
_CANONICAL: dict[str, dict[Any, str]] = {
    "sum": {LIST_INT: "sum of the numbers"},
    "count": {LIST_INT: "count the numbers", LIST_STR: "length of the words",
              STR: "length of the text"},
    "sort": {LIST_INT: "sort the numbers", LIST_STR: "sort the words"},
    "reverse": {LIST_INT: "reverse the list", LIST_STR: "reverse the word list",
                STR: "reverse the text"},
    "double": {LIST_INT: "double the numbers", INT: "double the number"},
    "inc": {LIST_INT: "increment every element", INT: "increment the number"},
    "square": {LIST_INT: "square the numbers", INT: "square the number"},
    "upper": {LIST_STR: "uppercase every word", STR: "uppercase the text"},
    "lower": {STR: "lowercase the text"},
    "negate": {LIST_INT: "negate every number", INT: "negate the number"},
    "abs": {LIST_INT: "absolute value of every number",
            INT: "absolute value of the number"},
    "filter_even": {LIST_INT: "keep the even numbers"},
    "filter_positive": {LIST_INT: "keep the positives"},
    "take": {LIST_INT: "first {n}"},
    "drop": {LIST_INT: "drop the first {n}"},
}


def normalize(text: str) -> str:
    s = str(text or "").lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = " ".join(s.split())
    s = re.sub(r"^(?:now|and|then|so|ok|okay)\s+", "", s)
    return s


def parse_stage(text: str) -> Optional[tuple[str, dict]]:
    """Return (stage_kind, slots) or None when this is not a follow-up."""
    norm = normalize(text)
    if not norm:
        return None
    for kind, pattern in _RULES:
        match = pattern.match(norm)
        if not match:
            continue
        groups = match.groupdict()
        if kind == "filter":
            pred = groups.get("pred", "")
            return _FILTER_WORDS.get(pred), {"pred": pred}
        if kind in ("take", "drop"):
            return kind, {"n": int(groups["n"])}
        return kind, {}
    return None


def label(kind: str, slots: dict) -> str:
    base = _LABELS.get(kind, kind)
    if kind in ("take", "drop"):
        return f"{base} {slots.get('n')}"
    return base


def canonical(kind: str, input_type: Any, slots: dict) -> Optional[str]:
    table = _CANONICAL.get(kind)
    if not table:
        return None
    phrase = table.get(input_type)
    if phrase is None:
        return None
    if "{n}" in phrase:
        return phrase.format(n=slots.get("n", 1))
    return phrase
