"""Data contracts for the PRAXIS English parser (E1).

A category is a plain string atom ("S", "NPv", "AP", ...). The grammar is a
typed CFG with semantic actions (the E1 fallback in PLAN_ENGLISH section 11
D3): each category parser returns meanings; rules compose them. There is no
need for slash categories because the rules are explicit and typed.

Semantic carriers:
  Value    - a term plus its concrete type; in_ty names the type of the
             implicit input when the term refers to it.
  Sentence - a term body with a free input sentinel, plus input/output types.
  Frame    - a verb frame: argument categories and a builder.
  PPVal    - a sentence post-modifier ("in descending order").
  Det/Conj/Quant/Num - small marker carriers.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Union

from praxis.term import Term
from praxis.types import Type


@dataclass(frozen=True)
class Value:
    term: Term
    ty: Type
    in_ty: Type | None = None
    label: str = ""


@dataclass(frozen=True)
class Sentence:
    body: Term
    in_ty: Type
    out_ty: Type
    pattern: str = ""


@dataclass(frozen=True)
class Frame:
    arg_cats: tuple[str, ...]
    build: Callable[[list[Any]], Sentence]
    label: str = ""


@dataclass(frozen=True)
class PPVal:
    apply: Callable[[Sentence], Sentence]
    label: str = ""


@dataclass(frozen=True)
class Det:
    word: str = "the"


@dataclass(frozen=True)
class Conj:
    kind: str = "and"


@dataclass(frozen=True)
class Quant:
    kind: str = "all"
    n: int | None = None


@dataclass(frozen=True)
class LexEntry:
    words: tuple[str, ...]
    cat: str
    sem: Any
    cost: int = 1


@dataclass(frozen=True)
class Result:
    sem: Any
    end: int
    cost: int
    label: str = ""


@dataclass(frozen=True)
class Meaning:
    term: Term
    in_ty: Type
    out_ty: Type
    pattern: str
    cost: int = 0
    derivation: tuple[str, ...] = ()


@dataclass(frozen=True)
class Reading:
    meaning: Meaning
    derivation: tuple[str, ...]
    cost: int


@dataclass(frozen=True)
class Understanding:
    outcome: str                 # solved | clarified | refused | unsolved
    reading: Reading | None = None
    readings: tuple[Reading, ...] = ()
    reason: str = ""
    clarify: Any = None          # Clarify from lang.ambiguity when clarified


def value(term: Term, ty: Type, in_ty: Type | None = None,
          label: str = "") -> Value:
    return Value(term=term, ty=ty, in_ty=in_ty, label=label)


def sentence(body: Term, in_ty: Type, out_ty: Type,
             pattern: str = "") -> Sentence:
    return Sentence(body=body, in_ty=in_ty, out_ty=out_ty, pattern=pattern)