"""Ambiguity policy: surface readings that change behaviour, never guess.

PLAN_ENGLISH section 4.6: a reading that changes the answer must be
surfaced; a reading that does not is not ambiguity. Candidate readings come
from (a) the parser, (b) disambiguated rewrites of the same sentence, and
(c) programmatically built alternatives for a small declared set of
underspecified constructions. Candidates are filtered by behaviour on
canonical probes; surviving ambiguity becomes one Clarify with named options.
"""
from __future__ import annotations

from dataclasses import dataclass

from praxis.interp import EvalError, run_program
from praxis.term import Var
from praxis.types import (
    BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, TFun,
)

from . import morph, parser as parser_mod, semantics as sem
from .types import Meaning, Reading

LI = LIST_INT
LS = LIST_STR


@dataclass(frozen=True)
class Option:
    label: str
    reply: str
    meaning: Meaning | None = None


@dataclass(frozen=True)
class Clarify:
    question: str
    options: tuple[Option, ...]
    reason: str


def _meaning(term, in_ty, out_ty, pattern) -> Meaning:
    return Meaning(term=term, in_ty=in_ty, out_ty=out_ty, pattern=pattern)


def _reading(meaning: Meaning, cost: int = 0) -> Reading:
    return Reading(meaning=meaning, derivation=(meaning.pattern,), cost=cost)


def _probes(in_ty) -> tuple:
    if in_ty == LI:
        return ([1, 2, 3], [3, 1, 2], [-1, 0, 2], [])
    if in_ty == LS:
        return (["b", "a", "c"], ["ab", "cd"], [])
    if in_ty == STR:
        return ("abc", "ab")
    if in_ty == INT:
        return (3, -2, 0)
    return ()


def _hashable(value):
    if isinstance(value, list):
        return tuple(_hashable(v) for v in value)
    if isinstance(value, tuple):
        return tuple(_hashable(v) for v in value)
    return value


def _behaviour(meaning: Meaning) -> tuple:
    out = []
    for value in _probes(meaning.in_ty):
        try:
            out.append(_hashable(run_program(meaning.term, value)))
        except (EvalError, RecursionError):
            out.append(("<error>",))
    return tuple(out)


def _behaviourally_distinct(meanings) -> bool:
    behaviours = {_behaviour(m) for m in meanings}
    return len(behaviours) > 1


def _map_term(fn_body, elem_ty, out_ty):
    """Build Lam(list(elem), map(lam(elem, body), input))."""
    inner = sem.lam(elem_ty, body=fn_body)
    return sem.lam(list_of(elem_ty),
                   body=sem.map_list(inner, sem.var(0), elem_ty, out_ty))


def list_of(elem_ty):
    return {INT: LI, STR: LS, BOOL: LIST_BOOL}[elem_ty]


def _sort_ambiguity(text: str, tokens: list[str]) -> Clarify | None:
    if not tokens or tokens[0] not in ("sort", "arrange"):
        return None
    markers = {"ascending", "descending", "increasing", "decreasing",
               "alphabetical", "smallest", "largest", "biggest", "highest",
               "lowest", "order", "then", "after", "and"}
    if set(tokens) & markers:
        return None
    variants = []
    for suffix, label, reply in ((" in ascending order", "ascending order",
                                  "ascending"),
                                 (" in descending order", "descending order",
                                  "descending")):
        reading = parser_mod.parse_best(text + suffix)
        if reading is not None:
            variants.append((reading.meaning, label, reply))
    if len(variants) < 2:
        return None
    if not _behaviourally_distinct([v[0] for v in variants]):
        return None
    options = tuple(Option(label=label, reply=reply, meaning=meaning)
                    for meaning, label, reply in variants)
    return Clarify(question="Do you mean ascending or descending order?",
                   options=options, reason="sort direction is unspecified")


def _reverse_ambiguity(text: str, tokens: list[str]) -> Clarify | None:
    if len(tokens) != 3 or tokens[0] != "reverse":
        return None
    if tokens[1] not in ("the", "these", "those"):
        return None
    if tokens[2] not in ("words", "strings", "names"):
        return None
    base = parser_mod.parse_best(text)
    if base is None:
        return None
    each = _meaning(
        _map_term(sem.app(sem.prim("srev"), Var(0)), STR, STR),
        LS, LS, "reverse-each")
    if not _behaviourally_distinct([base.meaning, each]):
        return None
    options = (
        Option(label="reverse the order of the words",
               reply="the order of the words", meaning=base.meaning),
        Option(label="reverse the letters in each word",
               reply="the letters in each word", meaning=each),
    )
    return Clarify(
        question=("Do you mean the order of the words, or the letters "
                  "inside each word?"),
        options=options, reason="reverse scope is unspecified")


def _make_negative(tokens: list[str]) -> Clarify | None:
    if len(tokens) != 4 or tokens[0] != "make" or tokens[2] != "numbers":
        return None
    if tokens[3] != "negative":
        return None
    negate = _meaning(
        _map_term(sem.app(sem.prim("neg"), Var(0)), INT, INT),
        LI, LI, "negate")
    magnitude = _meaning(
        _map_term(sem.app(sem.prim("neg"), sem.app(sem.prim("abs_"), Var(0))),
                  INT, INT),
        LI, LI, "negative-magnitude")
    if not _behaviourally_distinct([negate, magnitude]):
        return None
    options = (Option(label="negate every number", reply="negate every number",
                      meaning=negate),
               Option(label="make every magnitude negative",
                      reply="make every magnitude negative",
                      meaning=magnitude))
    return Clarify(
        question="Do you mean negate every number, or make every magnitude negative?",
        options=options, reason="two readings differ on negative inputs")


def _make_parity(tokens: list[str]) -> Clarify | None:
    if len(tokens) != 4 or tokens[0] != "make" or tokens[2] != "numbers":
        return None
    if tokens[3] not in ("even", "odd"):
        return None
    parity = tokens[3]
    if parity == "even":
        is_parity = sem.app(sem.prim("eq_int"),
                            sem.app(sem.prim("mod"), Var(0), sem.const(2)),
                            sem.const(0))
        down = sem.app(sem.prim("sub"), Var(0), sem.const(1))
        up = sem.app(sem.prim("add"), Var(0), sem.const(1))
        label = "round odd numbers down"
    else:
        is_parity = sem.app(sem.prim("not_"),
                            sem.app(sem.prim("eq_int"),
                                    sem.app(sem.prim("mod"), Var(0), sem.const(2)),
                                    sem.const(0)))
        down = sem.app(sem.prim("sub"), Var(0), sem.const(1))
        up = sem.app(sem.prim("add"), Var(0), sem.const(1))
        label = "round even numbers down"
    down_term = _map_term(sem.app(sem.prim("if_Int"), is_parity, Var(0), down),
                          INT, INT)
    up_term = _map_term(sem.app(sem.prim("if_Int"), is_parity, Var(0), up),
                        INT, INT)
    down_m = _meaning(down_term, LI, LI, "parity-down")
    up_m = _meaning(up_term, LI, LI, "parity-up")
    if not _behaviourally_distinct([down_m, up_m]):
        return None
    other = "odd" if parity == "even" else "even"
    options = (Option(label=label, reply=label, meaning=down_m),
               Option(label="round " + other + " numbers up",
                      reply="round " + other + " numbers up", meaning=up_m))
    return Clarify(
        question=("Should " + other + " numbers round down or up to become "
                  + parity + "?"),
        options=options, reason="parity fixing is unspecified")


def _referent_ambiguity(tokens: list[str]) -> Clarify | None:
    if len(tokens) < 4 or tokens[0] not in ("take", "give", "return"):
        return None
    if tokens[1] != "the" or tokens[2] not in ("first", "last", "middle"):
        return None
    if tokens[3] != "one":
        return None
    options = (
        Option(label="the " + tokens[2] + " element",
               reply="the " + tokens[2] + " element"),
        Option(label="a one-element list", reply="a one-element list"),
    )
    return Clarify(
        question=("Do you mean the " + tokens[2] + " element, or a "
                  "one-element list?"),
        options=options, reason="result shape and referent are unspecified")


def _every_other(tokens: list[str]) -> Clarify | None:
    if len(tokens) < 3 or tokens[0] not in ("keep", "retain", "take"):
        return None
    if tokens[1] != "every" or tokens[2] != "other":
        return None
    options = (
        Option(label="start at the first element", reply="start at the first"),
        Option(label="start at the second element", reply="start at the second"),
    )
    return Clarify(
        question="Should the pattern start at the first element or the second?",
        options=options, reason="alternating selection is unspecified")


def detect(text: str, readings=()) -> Clarify | None:
    """Return a Clarify when the request has behaviourally distinct readings."""
    tokens = morph.tokenize(text)
    for detector in (_sort_ambiguity, _reverse_ambiguity):
        clarify = detector(text, tokens)
        if clarify is not None:
            return clarify
    for detector in (_make_negative, _make_parity, _referent_ambiguity,
                     _every_other):
        clarify = detector(tokens)
        if clarify is not None:
            return clarify
    return None


def resolve(clarify: Clarify, reply: str, text: str = ""):
    """Resolve a reply to a clarification; returns (Meaning | None, label)."""
    norm = " ".join(str(reply or "").lower().split())
    for option in clarify.options:
        if option.meaning is None:
            continue
        if option.reply.lower() in norm or set(option.reply.lower().split()) <= set(norm.split()):
            return option.meaning, option.label
    if text and norm:
        reading = parser_mod.parse_best(text + " " + norm)
        if reading is None:
            reading = parser_mod.parse_best(norm)
        if reading is not None:
            return reading.meaning, "parsed reply"
    return None, ""
