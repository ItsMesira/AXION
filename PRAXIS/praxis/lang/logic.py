"""Finite-domain deduction for the English fragment (E4).

Premises over named entities and unary classes build a finite model:
inclusion, exclusion, membership and negative membership. Entailment is
computed by closure over that model (supersets, contrapositive, disjointness
propagation). The answer is a Bool constant with a derivation. No
probabilities, no open classes, no guessing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ReasoningResult:
    answer: object
    steps: tuple
    pattern: str


@dataclass
class _Model:
    supersets: dict = field(default_factory=dict)
    disjoint: set = field(default_factory=set)
    positive: dict = field(default_factory=dict)
    negative: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)


_ALL = re.compile(r"^(?:all|every) ([a-z]+) (?:are|is) (?:a |an )?([a-z]+)$",
                    re.IGNORECASE)
_NO = re.compile(r"^no ([a-z]+) (?:are|is) (?:a |an )?([a-z]+)$",
                 re.IGNORECASE)
_NOT = re.compile(r"^([A-Z][a-z]*) is not (?:a |an )?([a-z]+)$")
_IS = re.compile(r"^([A-Z][a-z]*) is (?:a |an )?([a-z]+)$")
_QUERY = re.compile(r"^is ([A-Z][a-z]*) (?:a |an )?([a-z]+)\??$", re.IGNORECASE)


def _lemma(word: str) -> str:
    word = word.lower()
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _split(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", " ".join(str(text or "").split()))
    return [part.strip().rstrip(".") for part in parts if part.strip()]


def solve(text: str) -> ReasoningResult | None:
    sentences = _split(text)
    if not sentences:
        return None
    query_sentence = None
    premises = []
    for sentence in sentences:
        if sentence.endswith("?"):
            query_sentence = sentence
        else:
            premises.append(sentence)
    if query_sentence is None:
        return None
    match = _QUERY.match(query_sentence)
    if not match:
        return None
    entity, target = match.group(1), _lemma(match.group(2))

    model = _Model()
    for premise in premises:
        match = _ALL.match(premise)
        if match:
            sub, sup = _lemma(match.group(1)), _lemma(match.group(2))
            model.supersets.setdefault(sub, set()).add(sup)
            model.steps.append(sub + " is a subset of " + sup)
            continue
        match = _NO.match(premise)
        if match:
            first, second = _lemma(match.group(1)), _lemma(match.group(2))
            model.disjoint.add(frozenset((first, second)))
            model.steps.append(first + " is disjoint from " + second)
            continue
        match = _NOT.match(premise)
        if match:
            name, cls = match.group(1), _lemma(match.group(2))
            model.negative.setdefault(name, set()).add(cls)
            model.steps.append(name + " is not " + cls)
            continue
        match = _IS.match(premise)
        if match:
            name, cls = match.group(1), _lemma(match.group(2))
            model.positive.setdefault(name, set()).add(cls)
            model.steps.append(name + " is " + cls)
            continue
        return None

    if entity not in model.positive and entity not in model.negative:
        return None
    positive, negative = _close(model)
    answer = None
    if target in positive.get(entity, set()):
        answer = True
        model.steps.append(entity + " is " + target + " by inclusion closure")
    elif target in negative.get(entity, set()):
        answer = False
        model.steps.append(entity + " is not " + target
                           + " by exclusion/contrapositive closure")
    if answer is None:
        return None
    return ReasoningResult(answer=answer, steps=tuple(model.steps),
                           pattern="deduction")


def _supersets_of(cls: str, supersets: dict) -> set:
    seen = set()
    frontier = [cls]
    while frontier:
        current = frontier.pop()
        for parent in supersets.get(current, ()):
            if parent not in seen:
                seen.add(parent)
                frontier.append(parent)
    return seen


def _close(model: _Model) -> tuple[dict, dict]:
    positive = {name: set(classes) for name, classes in model.positive.items()}
    negative = {name: set(classes) for name, classes in model.negative.items()}
    # inclusion closure (both directions)
    for name in list(positive):
        for cls in list(positive[name]):
            positive[name] |= _supersets_of(cls, model.supersets)
    for name in list(negative):
        for cls in list(negative[name]):
            for sub, parents in model.supersets.items():
                if cls in _supersets_of(sub, model.supersets):
                    negative[name].add(sub)
    # disjointness: propagate to subclasses, then apply to memberships
    disjoint = set(model.disjoint)
    changed = True
    while changed:
        changed = False
        for pair in list(disjoint):
            first, second = tuple(pair)
            for sub in list(model.supersets):
                for parent in _supersets_of(sub, model.supersets):
                    if parent == first and frozenset((sub, second)) not in disjoint:
                        disjoint.add(frozenset((sub, second)))
                        changed = True
                    if parent == second and frozenset((first, sub)) not in disjoint:
                        disjoint.add(frozenset((first, sub)))
                        changed = True
    for name in list(positive):
        for cls in list(positive[name]):
            for pair in disjoint:
                first, second = tuple(pair)
                if cls == first:
                    negative.setdefault(name, set()).add(second)
                elif cls == second:
                    negative.setdefault(name, set()).add(first)
    return positive, negative
