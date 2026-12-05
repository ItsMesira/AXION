"""Discourse state for the English fragment (E3).

Typed entities, the current value, the base value and repair. Turns are
executed sequentially: the first turn runs on the base input, later turns run
on the current value, and a repair turn ("no", "actually", "I meant",
"instead") replaces the last action and re-executes it on the base input.
Pronouns and "the rest" are the implicit input in the parser, so they resolve
to the current value by construction; a type mismatch clarifies instead of
guessing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from praxis.interp import EvalError, run_program
from praxis.types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type

from . import ambiguity, morph, parser as parser_mod, refuse, semantics as sem
from .types import Meaning, Sentence


@dataclass(frozen=True)
class TurnResult:
    text: str
    outcome: str                 # solved | repaired | clarified | refused | unsolved
    value: Any = None
    detail: str = ""
    meaning: Meaning | None = None
    clarify: Any = None


@dataclass
class DiscourseState:
    base_value: Any
    base_ty: Type | None = None
    current_value: Any = None
    current_ty: Type | None = None
    last_meaning: Meaning | None = None
    pending: Any = None
    turns: list[TurnResult] = field(default_factory=list)


REPAIR_PREFIXES: tuple[tuple[str, ...], ...] = (
    ("no",), ("nope",), ("actually",), ("i", "meant"), ("instead",),
    ("rather",), ("on", "second", "thought"),
)

LEADING = ("then", "so", "and", "next", "also", "ok", "okay")
TRAILING = ("instead", "together", "now", "then")


def _value_type(value: Any) -> Type | None:
    if isinstance(value, bool):
        return BOOL
    if isinstance(value, int):
        return INT
    if isinstance(value, str):
        return STR
    if isinstance(value, list):
        if not value:
            return None
        if all(isinstance(v, bool) for v in value):
            return LIST_BOOL
        if all(isinstance(v, int) for v in value):
            return LIST_INT
        if all(isinstance(v, str) for v in value):
            return LIST_STR
    return None


def _list_of(elem: Type) -> Type:
    return {INT: LIST_INT, STR: LIST_STR, BOOL: LIST_BOOL}[elem]


def _tokens(text: str) -> list[str]:
    tokens = morph.tokenize(text)
    while tokens and tokens[0] in LEADING:
        tokens.pop(0)
    while tokens and tokens[-1] in TRAILING:
        tokens.pop()
    return tokens


def _strip_repair(tokens: list[str]) -> tuple[bool, list[str]]:
    for prefix in REPAIR_PREFIXES:
        if tuple(tokens[:len(prefix)]) == prefix:
            rest = tokens[len(prefix):]
            while rest and rest[0] in ("then", "and", "so"):
                rest = rest[1:]
            while rest and rest[-1] in ("instead", "then"):
                rest = rest[:-1]
            return True, rest
    return False, tokens


def _choose_reading(readings, expected):
    if expected is not None:
        for reading in readings:
            if reading.meaning.in_ty == expected:
                return reading
    return readings[0]


def _ellipsis_meaning(text: str) -> Meaning | None:
    """A bare description ("the odd ones") filters the current value."""
    parser = parser_mod.Parser(text)
    results = parser.parse("NPp", 0)
    if not results or results[0].end != len(parser.tokens):
        return None
    np_pred = results[0].sem
    elem = np_pred.ty.arg
    body = sem.filter_list(np_pred.term, sem.inp(), elem)
    sent = Sentence(body=body, in_ty=_list_of(elem), out_ty=_list_of(elem),
                    pattern="ellipsis")
    return Meaning(term=sem.compile_sentence(sent), in_ty=sent.in_ty,
                   out_ty=sent.out_ty, pattern=sent.pattern)


def _understand(text: str):
    readings = parser_mod.parse(text)
    clarify = ambiguity.detect(text, readings)
    if clarify is not None:
        return "clarified", None, readings, clarify
    if readings:
        return "solved", readings[0], readings, None
    reason = refuse.reason_for(text)
    if reason is not None:
        return "refused", reason, readings, None
    return "unsolved", "no reading in the fragment", readings, None


class DiscourseSession:
    """One conversation over a sequence of typed values."""

    def __init__(self, base_value: Any) -> None:
        self.state = DiscourseState(base_value=base_value,
                                    current_value=base_value)

    @property
    def value(self):
        return self.state.current_value

    @property
    def value_type(self):
        return self.state.current_ty

    def respond(self, text: str) -> TurnResult:
        tokens = _tokens(text)
        if not tokens:
            return self._record(TurnResult(text, "unsolved",
                                           detail="empty turn"))
        repair, payload = _strip_repair(tokens)
        if repair:
            return self._respond_repair(text, payload)
        return self._respond_action(text, " ".join(tokens), repair=False)

    def _respond_repair(self, text: str, payload: list[str]) -> TurnResult:
        if not payload:
            return self._record(TurnResult(text, "clarified",
                                           detail="repair with no content"))
        # "I meant the odd ones": an adjective description replaces the filter.
        if payload[0] == "the":
            parser = parser_mod.Parser(" ".join(payload))
            results = parser.parse("NPp", 0)
            if results and results[0].end == len(parser.tokens):
                np_pred = results[0].sem
                elem = np_pred.ty.arg
                body = sem.filter_list(np_pred.term, sem.inp(), elem)
                sent = Sentence(body=body, in_ty=_list_of(elem),
                                out_ty=_list_of(elem), pattern="repair-filter")
                meaning = Meaning(term=sem.compile_sentence(sent),
                                  in_ty=sent.in_ty, out_ty=sent.out_ty,
                                  pattern=sent.pattern)
                return self._apply(text, meaning, repair=True)
        outcome, reading, readings, clarify = _understand(" ".join(payload))
        if outcome != "solved":
            return self._record(TurnResult(text, outcome, detail=str(reading),
                                           clarify=clarify))
        expected = self.state.base_ty or _value_type(self.state.base_value)
        reading = _choose_reading(readings, expected)
        return self._apply(text, reading.meaning, repair=True)

    def _respond_action(self, text: str, cleaned: str,
                        repair: bool) -> TurnResult:
        outcome, reading, readings, clarify = _understand(cleaned)
        if outcome == "unsolved":
            # ellipsis: "now the odd ones" filters the current value
            ellipsis = _ellipsis_meaning(cleaned)
            if ellipsis is not None:
                return self._apply(text, ellipsis, repair=False)
        if outcome != "solved":
            return self._record(TurnResult(text, outcome, detail=str(reading),
                                           clarify=clarify))
        expected = (self.state.current_ty or self.state.base_ty
                    or _value_type(self.state.current_value))
        reading = _choose_reading(readings, expected)
        return self._apply(text, reading.meaning, repair=False)

    def _apply(self, text: str, meaning: Meaning, repair: bool) -> TurnResult:
        state = self.state
        if repair:
            target = state.base_value
            expected = state.base_ty or _value_type(target)
        else:
            target = state.current_value
            expected = state.current_ty or state.base_ty or _value_type(target)
        if expected is not None and meaning.in_ty != expected:
            return self._record(TurnResult(
                text, "clarified",
                detail=("input type is " + str(expected) + ", request expects "
                        + str(meaning.in_ty))))
        try:
            value = run_program(meaning.term, target)
        except (EvalError, RecursionError) as exc:
            return self._record(TurnResult(text, "unsolved",
                                           detail=type(exc).__name__ + ": "
                                                  + str(exc)))
        if repair:
            state.base_ty = state.base_ty or meaning.in_ty
            state.current_ty = meaning.out_ty
        else:
            if state.base_ty is None:
                state.base_ty = meaning.in_ty
            state.current_ty = meaning.out_ty
        state.current_value = value
        state.last_meaning = meaning
        return self._record(TurnResult(text, "repaired" if repair else "solved",
                                       value=value, meaning=meaning))

    def _record(self, result: TurnResult) -> TurnResult:
        self.state.turns.append(result)
        return result


def run_dialogue(turns: list[str], base_value: Any) -> tuple[Any, list[TurnResult]]:
    session = DiscourseSession(base_value)
    results = [session.respond(turn) for turn in turns]
    return session.value, results
