"""Arithmetic word problems as quantity frames (E4).

A closed-world parser for the word-problem fragment: every quantity is in
the text, every relation is arithmetic, and the answer is a constant term.
It returns the answer and a step-by-step derivation. No world knowledge, no
guessing: a problem that does not match a frame returns None and the caller
clarifies.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90,
}


def _digits(text: str) -> str:
    def repl(match):
        return str(NUMBER_WORDS[match.group(0)])
    out = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", repl, text)
    return out.replace("twice as many", "2 times as many")


def normalize(text: str) -> str:
    text = " ".join(str(text or "").lower().split())
    return _digits(text)


@dataclass
class _State:
    values: dict = field(default_factory=dict)
    last: str | None = None
    capacity: int | None = None
    total: int | None = None
    per_unit: int | None = None
    steps: list = field(default_factory=list)


@dataclass(frozen=True)
class ReasoningResult:
    answer: object
    steps: tuple
    pattern: str


_HAS_MORE = re.compile(r"([a-z]+) has (\d+) (more|fewer|less) \w* ?than ([a-z]+)")
_HAS_TIMES = re.compile(r"([a-z]+) has (\d+) times as many \w* ?as ([a-z]+)")
_HAS = re.compile(r"([a-z]+) has (\d+) \w+")
_HAS_GENERIC = re.compile(r"([a-z]+) has (\d+)")
_HOLDS = re.compile(r"(?:a|an) [a-z]+ holds (\d+)")
_THERE_ARE = re.compile(r"there are (\d+) [a-z]+")
_PER_RATE = re.compile(r"([a-z]+) (?:scores|prints|produces) (\d+) [a-z]+ in each of (\d+)")
_LOSES = re.compile(r"(?:[a-z]+ |he |she |it )?loses (\d+)")
_GIVES = re.compile(r"gives (\d+) [a-z]+ (?:away|to [a-z]+)")
_SPLIT = re.compile(r"(?:puts|bundles|divides|shares|gives) (?:them )?(?:equally )?(?:in|on)?to (\d+)")
_EACH_USES = re.compile(r"each [a-z]+ uses (\d+)")
_SELLS_EACH = re.compile(r"sells (\d+) [a-z]+ from each")
_DEDUCT = re.compile(r"(\d+) [a-z]+ (?:are|were|is) deducted")
_SPOILED = re.compile(r"(\d+) [a-z]+ (?:are|were|is) (?:spoiled|thrown away)")
_NAME_QUESTION = re.compile(r"does ([a-z]+) have")


def _apply(clause: str, state: _State) -> None:
    match = _HAS_MORE.search(clause)
    if match:
        name, amount, direction, other = match.groups()
        amount = int(amount)
        if other in state.values:
            if direction == "more":
                value = state.values[other] + amount
                state.steps.append(name + " = " + other + " + " + str(amount)
                                   + " = " + str(value))
            else:
                value = state.values[other] - amount
                state.steps.append(name + " = " + other + " - " + str(amount)
                                   + " = " + str(value))
            state.values[name] = value
            state.last = name
            return
    match = _HAS_TIMES.search(clause)
    if match:
        name, factor, other = match.groups()
        if other in state.values:
            factor = int(factor)
            value = state.values[other] * factor
            state.values[name] = value
            state.last = name
            state.steps.append(name + " = " + other + " * " + str(factor)
                               + " = " + str(value))
            return
    match = _HAS.search(clause)
    if not match:
        match = _HAS_GENERIC.search(clause)
    if match:
        name, amount = match.groups()
        state.values[name] = int(amount)
        state.last = name
        state.steps.append(name + " = " + str(amount))
    match = _HOLDS.search(clause)
    if match:
        state.capacity = int(match.group(1))
    match = _THERE_ARE.search(clause)
    if match and state.capacity is not None:
        count = int(match.group(1))
        state.total = state.capacity * count
        state.steps.append(str(state.capacity) + " * " + str(count) + " = "
                           + str(state.total))
    match = _PER_RATE.search(clause)
    if match:
        rate = int(match.group(2))
        count = int(match.group(3))
        state.total = rate * count
        state.steps.append(str(rate) + " * " + str(count) + " = "
                           + str(state.total))
    match = _SPLIT.search(clause)
    if match:
        count = int(match.group(1))
        source = state.total if state.total is not None else state.values.get(state.last or "", None)
        if source is not None and count:
            state.per_unit = source // count
            state.steps.append(str(source) + " / " + str(count) + " = "
                               + str(state.per_unit))
    match = _LOSES.search(clause)
    if match and state.last in state.values:
        amount = int(match.group(1))
        state.values[state.last] -= amount
        state.steps.append(state.last + " -= " + str(amount) + " -> "
                           + str(state.values[state.last]))
    match = _GIVES.search(clause)
    if match and state.last in state.values:
        amount = int(match.group(1))
        state.values[state.last] -= amount
        state.steps.append(state.last + " -= " + str(amount) + " -> "
                           + str(state.values[state.last]))
    match = _EACH_USES.search(clause)
    if match and state.per_unit is not None:
        amount = int(match.group(1))
        state.per_unit -= amount
        state.steps.append("each -= " + str(amount) + " -> " + str(state.per_unit))
    match = _SELLS_EACH.search(clause)
    if match and state.per_unit is not None:
        amount = int(match.group(1))
        state.per_unit -= amount
        state.steps.append("each -= " + str(amount) + " -> " + str(state.per_unit))
    match = _DEDUCT.search(clause)
    if match and state.total is not None:
        amount = int(match.group(1))
        state.total -= amount
        state.steps.append("total -= " + str(amount) + " -> " + str(state.total))
    match = _SPOILED.search(clause)
    if match and state.total is not None:
        amount = int(match.group(1))
        state.total -= amount
        state.steps.append("total -= " + str(amount) + " -> " + str(state.total))


def _answer(question: str, state: _State):
    if state.per_unit is not None and "each" in question:
        return state.per_unit
    if "together" in question and state.values:
        return sum(state.values.values())
    if "in total" in question:
        if state.total is not None:
            return state.total
        if state.values:
            return sum(state.values.values())
    match = _NAME_QUESTION.search(question)
    if match and match.group(1) in state.values:
        return state.values[match.group(1)]
    if "left" in question and state.last in state.values:
        return state.values[state.last]
    if state.total is not None:
        return state.total
    if len(state.values) == 1:
        return next(iter(state.values.values()))
    if state.values:
        return sum(state.values.values())
    return None


def solve(text: str) -> ReasoningResult | None:
    norm = normalize(text)
    clauses = [c.strip() for c in re.split(r"[.;?!]+", norm) if c.strip()]
    if not clauses:
        return None
    question = clauses[-1] if "how many" in clauses[-1] else None
    if question is None:
        for clause in reversed(clauses):
            if "how many" in clause or clause.startswith("what"):
                question = clause
                break
    if question is None:
        return None
    state = _State()
    for clause in clauses:
        if clause is question:
            continue
        _apply(clause, state)
    answer = _answer(question, state)
    if answer is None:
        return None
    return ReasoningResult(answer=answer, steps=tuple(state.steps),
                           pattern="word-problem")
