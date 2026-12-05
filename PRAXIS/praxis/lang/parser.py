"""Typed chart parser for the E1 English fragment.

A memoized, category-at-a-time chart parser: each category has lexical
entries and a few semantic rules. Meanings are built compositionally; the
parser never executes a program and never looks at probes. It is the
typed-CFG fallback allowed by PLAN_ENGLISH section 11 D3.
"""
from __future__ import annotations

from typing import Any, Iterator

from praxis.term import Var
from praxis.types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, TFun, type_tag

from . import lexicon, morph, semantics as sem
from .types import (
    Conj, Det, Frame, LexEntry, PPVal, Quant, Reading, Result, Sentence,
    Value,
)

LI = LIST_INT
LS = LIST_STR
CAP = 10
UNITS = ("letters", "letter", "characters", "character")


def list_of(elem):
    return {INT: LI, STR: LS, BOOL: LIST_BOOL}[elem]


def _key(sem_value: Any) -> tuple:
    if isinstance(sem_value, Value):
        return ("V", sem_value.term, sem_value.ty)
    if isinstance(sem_value, Sentence):
        return ("S", sem_value.body, sem_value.in_ty, sem_value.out_ty)
    return ("X", type(sem_value).__name__, id(sem_value))


class Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.tokens = morph.tokenize(text)
        self.entries = lexicon.entries()
        self.index = lexicon.by_word(self.entries)
        self.memo: dict[tuple[str, int], list[Result]] = {}

    # ------------------------------------------------------------- plumbing
    def parse(self, cat: str, pos: int) -> list[Result]:
        key = (cat, pos)
        if key in self.memo:
            return self.memo[key]
        self.memo[key] = []          # cycle guard
        results: list[Result] = []
        results += self._lexical(cat, pos)
        rule = getattr(self, "_" + cat, None)
        if rule is not None:
            try:
                results += list(rule(pos))
            except (TypeError, ValueError, RecursionError):
                pass
        trimmed = self._trim(results)
        self.memo[key] = trimmed
        return trimmed

    def _lexical(self, cat: str, pos: int) -> list[Result]:
        out: list[Result] = []
        if pos >= len(self.tokens):
            return out
        for entry in self.index.get(self.tokens[pos], ()):
            if entry.cat != cat:
                continue
            end = pos + len(entry.words)
            if end <= len(self.tokens) and self.tokens[pos:end] == list(entry.words):
                out.append(Result(sem=entry.sem, end=end, cost=entry.cost,
                                  label=entry.words[0]))
        return out

    def _trim(self, results: list[Result]) -> list[Result]:
        best: dict[tuple, Result] = {}
        for result in results:
            key = (result.end, _key(result.sem))
            old = best.get(key)
            if old is None or result.cost < old.cost:
                best[key] = result
        ordered = sorted(best.values(), key=lambda r: (r.end, r.cost))
        return ordered[:CAP]

    def _word(self, pos: int) -> str:
        return self.tokens[pos] if pos < len(self.tokens) else ""

    def _matches(self, pos: int, words: tuple[str, ...]) -> bool:
        end = pos + len(words)
        return end <= len(self.tokens) and tuple(self.tokens[pos:end]) == words

    def _seq(self, pos: int, cats: tuple[str, ...]) -> Iterator[tuple[list, int]]:
        if not cats:
            yield [], pos
            return
        for result in self.parse(cats[0], pos):
            for rest, end2 in self._seq(result.end, cats[1:]):
                yield [result.sem] + rest, end2

    def _value(self, pos: int, cat: str) -> Iterator[tuple[Value, int]]:
        for result in self.parse(cat, pos):
            if isinstance(result.sem, Value):
                yield result.sem, result.end

    def _sent(self, pos: int, cat: str = "S") -> Iterator[tuple[Sentence, int, int]]:
        for result in self.parse(cat, pos):
            if isinstance(result.sem, Sentence):
                yield result.sem, result.end, result.cost

    # ------------------------------------------------------------------- S
    def _S_base(self, pos: int) -> Iterator[Result]:
        # imperative verb frames
        for entry, end in self._verb_entries(pos):
            frame: Frame = entry.sem
            for args, end2 in self._seq(end, frame.arg_cats):
                try:
                    sent = frame.build(args)
                except (TypeError, ValueError):
                    continue
                yield Result(sent, end2, 1 + entry.cost, frame.label)
        # take / drop with an ordinal phrase
        yield from self._take_drop(pos)
        # question frames
        yield from self._questions(pos)
        # conditional
        yield from self._conditional(pos)

    def _S(self, pos: int) -> Iterator[Result]:
        base = list(self._S_base(pos))
        yield from base
        # "make it uppercase" / "make the text uppercase"
        yield from self._make(pos)
        # "add them up" / "sum them up" / "total them up"
        yield from self._add_particle(pos)
        # clause composition: (S then|and S) and (S after S)
        for first in base:
            sent1 = first.sem
            end1 = first.end
            if end1 >= len(self.tokens):
                continue
            word = self.tokens[end1]
            if word in ("then", "and"):
                for result2 in self.parse("S", end1 + 1):
                    sent2 = result2.sem
                    try:
                        combined = sem.compose_sentences(sent1, sent2)
                    except TypeError:
                        continue
                    yield Result(combined, result2.end, first.cost + result2.cost + 1,
                                 "then")
            elif word == "after":
                for result2 in self.parse("S", end1 + 1):
                    sent2 = result2.sem
                    try:
                        combined = sem.compose_sentences(sent2, sent1)
                    except TypeError:
                        continue
                    yield Result(combined, result2.end, first.cost + result2.cost + 1,
                                 "after")

    def _make(self, pos: int) -> Iterator[Result]:
        if self._word(pos) != "make":
            return
        for npv, end in self._value(pos + 1, "NPv"):
            suffix = self._word(end)
            if suffix in ("uppercase", "lowercase") and npv.ty == STR:
                prim = "upper" if suffix == "uppercase" else "lower"
                body = sem.app(sem.prim(prim), npv.term)
                yield Result(Sentence(body, npv.in_ty or STR, STR,
                                      "make-" + suffix), end + 1, 2, suffix)
            elif suffix == "positive" and npv.ty == INT:
                body = sem.app(sem.prim("abs_"), npv.term)
                yield Result(Sentence(body, npv.in_ty or INT, INT,
                                      "make-positive"), end + 1, 2, suffix)

    def _add_particle(self, pos: int) -> Iterator[Result]:
        if self._word(pos) not in ("add", "sum", "total"):
            return
        for npv, end in self._value(pos + 1, "NPv"):
            if self._word(end) != "up":
                continue
            if npv.ty != LI:
                continue
            body = sem.aggregate("sum", npv.term)
            yield Result(Sentence(body, npv.in_ty or LI, INT, "sum"),
                         end + 1, 2, "sum")

    def _verb_entries(self, pos: int) -> Iterator[tuple[LexEntry, int]]:
        if pos >= len(self.tokens):
            return
        for entry in self.index.get(self.tokens[pos], ()):
            if entry.cat != "Verb":
                continue
            end = pos + len(entry.words)
            if end <= len(self.tokens) and self.tokens[pos:end] == list(entry.words):
                yield entry, end

    def _take_drop(self, pos: int) -> Iterator[Result]:
        word = self._word(pos)
        if word not in ("take", "drop"):
            return
        if not (self._word(pos + 1) == "the"
                and self._word(pos + 2) in ("first", "last")):
            return
        number = morph.number_value(self.tokens, pos + 3)
        if number is None:
            return
        n, after_num = number
        for nbar, end in self._value(after_num, "N"):
            elem = nbar.ty.arg
            source = sem.filter_list(nbar.term, sem.inp(), elem)
            if self._word(pos + 2) == "first":
                body = sem.take(n, source) if word == "take" else sem.drop(n, source)
            else:
                body = sem.take_last(n, source) if word == "take" else sem.drop_last(n, source)
            sent = Sentence(body=body, in_ty=list_of(elem),
                            out_ty=list_of(elem), pattern=word)
            yield Result(sent, end, 2, word)

    def _conditional(self, pos: int) -> Iterator[Result]:
        if self._word(pos) != "if":
            return
        for np_pred, end1 in self._value(pos + 1, "NPp"):
            if self._word(end1) not in ("is", "are"):
                continue
            for ap, end2 in self._value(end1 + 1, "AP"):
                if ap.ty.arg != np_pred.ty.arg:
                    continue
                for fvpe, end3 in self._value(end2, "VPe"):
                    if self._word(end3) != "otherwise":
                        continue
                    for g, end5 in self._value(end3 + 1, "VPe"):
                        sent = _conditional_sentence(np_pred, ap, fvpe, g)
                        yield Result(sent, end5, 2, "if")

    def _questions(self, pos: int) -> Iterator[Result]:
        word = self._word(pos)
        # how many ...
        if self._matches(pos, ("how", "many")):
            yield from self._how_many(pos + 2)
        # copula + quantifier + of + NPv + AP
        if word in ("is", "are"):
            yield from self._quant_question(pos + 1)
        # what do the numbers add up to
        if self._matches(pos, ("what", "do")):
            for npv, end in self._value(pos + 2, "NPv"):
                if self._matches(end, ("add", "up", "to")):
                    body = sem.aggregate("sum", npv.term)
                    yield Result(Sentence(body, npv.in_ty or LI, INT, "sum-question"),
                                 end + 3, 2, "sum-question")

    def _how_many(self, pos: int) -> Iterator[Result]:
        if self._word(pos) == "of":
            for npv, end in self._value(pos + 1, "NPv"):
                if self._word(end) not in ("is", "are"):
                    continue
                for ap, end2 in self._value(end + 1, "AP"):
                    elem = ap.ty.arg
                    if npv.ty != list_of(elem):
                        continue
                    body = sem.app(sem.prim("len_" + ("LInt" if elem is INT else "LStr")),
                                   sem.filter_list(ap.term, npv.term, elem))
                    sent = Sentence(body, npv.in_ty or npv.ty, INT, "how-many")
                    yield Result(sent, end2, 2, "how-many")
            return
        for nbar, end in self._value(pos, "N"):
            if self._word(end) not in ("is", "are"):
                continue
            for ap, end2 in self._value(end + 1, "AP"):
                elem = nbar.ty.arg
                if ap.ty.arg != elem:
                    continue
                source = sem.filter_list(nbar.term, sem.inp(), elem)
                body = sem.app(sem.prim("len_" + ("LInt" if elem is INT else "LStr")),
                               sem.filter_list(ap.term, source, elem))
                sent = Sentence(body, list_of(elem), INT, "how-many")
                yield Result(sent, end2, 2, "how-many")

    def _quant_question(self, pos: int) -> Iterator[Result]:
        for quant in self.parse("Q", pos):
            if self._word(quant.end) != "of":
                continue
            for npv, end2 in self._value(quant.end + 1, "NPv"):
                for ap, end3 in self._value(end2, "AP"):
                    if npv.ty != list_of(ap.ty.arg):
                        continue
                    sent = _quant_sentence(quant.sem, npv, ap)
                    yield Result(sent, end3, 2, "quant")

    # ----------------------------------------------------------------- NPv
    def _NPv(self, pos: int) -> Iterator[Result]:
        # NPp -> NPv coercion (the described list)
        for np_pred, end in self._value(pos, "NPp"):
            elem = np_pred.ty.arg
            body = sem.filter_list(np_pred.term, sem.inp(), elem)
            yield Result(Value(body, list_of(elem), in_ty=list_of(elem),
                               label="coerced"), end, 1, "coerce")
        # NPNP + NPv
        for head in self.parse("NPNP", pos):
            for npv, end2 in self._value(head.end, "NPv"):
                try:
                    built = head.sem(npv)
                except (TypeError, ValueError):
                    continue
                yield Result(built, end2, 1 + head.cost, "np-head")
        # the largest / smallest [noun]
        if self._word(pos) == "the" and self._word(pos + 1) in ("largest", "smallest"):
            for nbar, end in self._value(pos + 2, "N"):
                name = self._word(pos + 1)
                body = sem.aggregate(name, sem.inp())
                yield Result(Value(body, INT, in_ty=LI, label=name), end, 2, name)
        # the second/third largest / smallest [noun]
        if self._word(pos) == "the":
            ord_results = self.parse("Ord", pos + 1)
            if ord_results:
                ord_result = ord_results[0]
                k = ord_result.sem
                if self._word(ord_result.end) in ("largest", "smallest"):
                    for nbar, end in self._value(ord_result.end + 1, "N"):
                        if self._word(ord_result.end) == "largest":
                            body = sem.kth_largest(k, sem.inp())
                        else:
                            body = sem.kth_smallest(k, sem.inp())
                        yield Result(Value(body, INT, in_ty=LI, label="ordinal"),
                                     end, 2, "ordinal")

    # ----------------------------------------------------------------- NPp
    def _NPp(self, pos: int) -> Iterator[Result]:
        for det in self.parse("Det", pos):
            for nbar, end2 in self._value(det.end, "N"):
                yield Result(nbar, end2, 1, "det")
            # "the odd ones" / "the positive values": an adjective description
            for ap, end2 in self._value(det.end, "AP"):
                if self._word(end2) in ("ones", "one", "numbers", "values",
                                        "elements", "items"):
                    yield Result(ap, end2 + 1, 1, "det-ap-ones")
        for nbar, end in self._value(pos, "N"):
            yield Result(nbar, end, 0, "bare")

    # ------------------------------------------------------------------- N
    def _N(self, pos: int) -> Iterator[Result]:
        for nbar, end in self._lexical_N(pos):
            yield Result(nbar, end, 1, "noun")
            # N + AP
            for ap, end2 in self._value(end, "AP"):
                try:
                    combined = sem.combine_and(nbar.term, ap.term)
                except TypeError:
                    continue
                yield Result(Value(combined, nbar.ty, label="n+ap"), end2, 1, "n+ap")
            # N + that/which/who + Pred
            if self._word(end) in ("that", "which", "who"):
                for pred, end2 in self._value(end + 1, "Pred"):
                    try:
                        combined = sem.combine_and(nbar.term, pred.term)
                    except TypeError:
                        continue
                    yield Result(Value(combined, nbar.ty, label="rel"), end2, 1, "rel")
        # AP + N (premodifier)
        for ap, end in self._value(pos, "AP"):
            for nbar, end2 in self._lexical_N(end):
                try:
                    combined = sem.combine_and(ap.term, nbar.term)
                except TypeError:
                    continue
                yield Result(Value(combined, nbar.ty, label="ap+n"), end2, 1, "ap+n")

    def _lexical_N(self, pos: int) -> Iterator[tuple[Value, int]]:
        for result in self._lexical("N", pos):
            yield result.sem, result.end

    # ------------------------------------------------------------------ AP
    def _AP(self, pos: int) -> Iterator[Result]:
        word = self._word(pos)
        if word == "not":
            for ap, end in self._value(pos + 1, "AP"):
                yield Result(Value(sem.negate_pred(ap.term), ap.ty, label="not"),
                             end, 1, "not")
        if word in ("a", "an"):
            for ap, end in self._value(pos + 1, "AP"):
                yield Result(ap, end, 1, "article")
        if word in ("greater", "less"):
            if self._word(pos + 1) == "than":
                number = morph.number_value(self.tokens, pos + 2)
                if number is not None:
                    n, end = number
                    prim = "gt" if word == "greater" else "lt"
                    term = sem.lam(INT, body=sem.app(sem.prim(prim), Var(0), sem.const(n)))
                    yield Result(Value(term, TFun(INT, BOOL), label=word), end, 2, word)
                else:
                    # computed bound: "greater than twice the smallest number"
                    for bound, end in self._value(pos + 2, "NPv"):
                        if bound.ty != INT:
                            continue
                        prim = "gt" if word == "greater" else "lt"
                        term = sem.lam(INT, body=sem.app(sem.prim(prim), Var(0),
                                                        bound.term))
                        yield Result(Value(term, TFun(INT, BOOL), label=word),
                                     end, 2, word + "-bound")
        if word in ("at",) and self._word(pos + 1) in ("least", "most"):
            number = morph.number_value(self.tokens, pos + 2)
            if number is not None:
                n, end = number
                prim = "ge" if self._word(pos + 1) == "least" else "le"
                term = sem.lam(INT, body=sem.app(sem.prim(prim), Var(0), sem.const(n)))
                yield Result(Value(term, TFun(INT, BOOL), label="bound"), end, 2, "bound")
        if word in ("longer", "shorter") and self._word(pos + 1) == "than":
            number = morph.number_value(self.tokens, pos + 2)
            if number is not None:
                n, end = number
                if self._word(end) in UNITS:
                    end += 1
                prim = "gt" if word == "longer" else "lt"
                term = sem.lam(STR, body=sem.app(sem.prim(prim),
                                                sem.app(sem.prim("slen"), Var(0)),
                                                sem.const(n)))
                yield Result(Value(term, TFun(STR, BOOL), label=word), end, 2, word)
        if word in ("divisible", "multiple", "multiples") and self._word(pos + 1) in ("by", "of"):
            number = morph.number_value(self.tokens, pos + 2)
            if number is not None:
                n, end = number
                term = sem.lam(INT, body=sem.app(
                    sem.prim("eq_int"), sem.app(sem.prim("mod"), Var(0), sem.const(n)),
                    sem.const(0)))
                yield Result(Value(term, TFun(INT, BOOL), label="divisible"), end, 2,
                             "divisible")
        if word == "within":
            number = morph.number_value(self.tokens, pos + 1)
            if number is not None:
                n, end = number
                if (self._word(end) == "of" and self._word(end + 1) == "the"
                        and self._word(end + 2) in ("largest", "smallest")):
                    name = self._word(end + 2)
                    source = sem.inp()
                    bound = sem.aggregate(name, source)
                    diff = sem.app(sem.prim("abs_"),
                                   sem.app(sem.prim("sub"), Var(0), bound))
                    term = sem.lam(INT, body=sem.app(sem.prim("le"), diff, sem.const(n)))
                    yield Result(Value(term, TFun(INT, BOOL), in_ty=LI,
                                       label="within"), end + 3, 2, "within")
        # AP and AP
        for left, end in self._value(pos, "AP"):
            if self._word(end) == "and":
                for right, end2 in self._value(end + 1, "AP"):
                    try:
                        combined = sem.combine_and(left.term, right.term)
                    except TypeError:
                        continue
                    yield Result(Value(combined, left.ty, label="and"), end2, 1, "ap-and")

    # ----------------------------------------------------------------- Pred
    def _Pred(self, pos: int) -> Iterator[Result]:
        if self._word(pos) not in ("is", "are"):
            return
        for ap, end in self._value(pos + 1, "AP"):
            yield Result(ap, end, 1, "copula")

    # ------------------------------------------------------------------ Num
    def _Num(self, pos: int) -> Iterator[Result]:
        number = morph.number_value(self.tokens, pos)
        if number is not None:
            n, end = number
            yield Result(Value(sem.const(n), INT, label="num"), end, 1, "num")

    # -------------------------------------------------------------------- E
    def _E(self, pos: int) -> Iterator[Result]:
        if self._word(pos) == "it":
            yield Result("it", pos + 1, 1, "it")

    # ------------------------------------------------------------------ VPe
    def _VPe(self, pos: int) -> Iterator[Result]:
        for entry, end in self._lexical_entries("VerbEl", pos):
            if entry.words in (("add",), ("multiply",), ("replace",)):
                continue
            fn, elem_ty = entry.sem
            for pronoun in self.parse("E", end):
                body = fn(Var(0))
                term = sem.lam(elem_ty, body=body)
                yield Result(Value(term, TFun(elem_ty, elem_ty), label="vpe"),
                             pronoun.end, 1, "vpe")
        if self._word(pos) == "add":
            number = morph.number_value(self.tokens, pos + 1)
            if number is not None:
                n, end = number
                term = sem.lam(INT, body=sem.app(sem.prim("add"), Var(0), sem.const(n)))
                yield Result(Value(term, TFun(INT, INT), label="add-one"), end, 2,
                             "add-one")
        if self._word(pos) == "multiply" and self._word(pos + 1) == "it":
            if self._word(pos + 2) == "by":
                number = morph.number_value(self.tokens, pos + 3)
                if number is not None:
                    n, end = number
                    term = sem.lam(INT, body=sem.app(sem.prim("mul"), Var(0),
                                                    sem.const(n)))
                    yield Result(Value(term, TFun(INT, INT), label="multiply-it"),
                                 end, 2, "multiply-it")
        if (self._word(pos) == "replace" and self._word(pos + 1) == "it"
                and self._word(pos + 2) == "with"):
            number = morph.number_value(self.tokens, pos + 3)
            if number is not None:
                n, end = number
                term = sem.lam(INT, body=sem.const(n))
                yield Result(Value(term, TFun(INT, INT), label="replace-zero"),
                             end, 2, "replace")
        if (self._word(pos) == "make" and self._word(pos + 1) == "it"
                and self._word(pos + 2) == "positive"):
            term = sem.lam(INT, body=sem.app(sem.prim("abs_"), Var(0)))
            yield Result(Value(term, TFun(INT, INT), label="make-positive"),
                         pos + 3, 2, "make-positive")
        if self._word(pos) == "subtract":
            number = morph.number_value(self.tokens, pos + 1)
            if (number is not None and self._word(number[1]) == "from"
                    and self._word(number[1] + 1) == "it"):
                n, end = number
                term = sem.lam(INT, body=sem.app(sem.prim("sub"), Var(0),
                                                 sem.const(n)))
                yield Result(Value(term, TFun(INT, INT), label="subtract"),
                             end + 2, 2, "subtract")
        if self._word(pos) == "add":
            number = morph.number_value(self.tokens, pos + 1)
            if (number is not None and self._word(number[1]) == "to"
                    and self._word(number[1] + 1) == "it"):
                n, end = number
                term = sem.lam(INT, body=sem.app(sem.prim("add"), Var(0),
                                                 sem.const(n)))
                yield Result(Value(term, TFun(INT, INT), label="add-to"),
                             end + 2, 2, "add-to")
        if self._matches(pos, ("leave", "it", "alone")):
            for elem_ty in (INT, STR):
                term = sem.lam(elem_ty, body=Var(0))
                yield Result(Value(term, TFun(elem_ty, elem_ty), label="leave"),
                             pos + 3, 2, "leave")

    def _lexical_entries(self, cat: str, pos: int) -> Iterator[tuple[LexEntry, int]]:
        if pos >= len(self.tokens):
            return
        for entry in self.index.get(self.tokens[pos], ()):
            if entry.cat != cat:
                continue
            end = pos + len(entry.words)
            if end <= len(self.tokens) and self.tokens[pos:end] == list(entry.words):
                yield entry, end

    # ------------------------------------------------------------------- PP
    def _PP(self, pos: int) -> Iterator[Result]:
        if self._word(pos) == "by":
            number = morph.number_value(self.tokens, pos + 1)
            if number is not None:
                n, end = number
                yield Result(lexicon.multiplier_pp(n), end, 1, "by-n")

    # ------------------------------------------------------------------- Q
    def _Q(self, pos: int) -> Iterator[Result]:
        word = self._word(pos)
        if word in ("exactly", "least", "most"):
            number = morph.number_value(self.tokens, pos + 1)
            if number is not None:
                n, end = number
                kind = {"exactly": "exactly", "least": "at_least",
                        "most": "at_most"}[word]
                yield Result(Quant(kind=kind, n=n), end, 1, kind)
        if word == "at" and self._word(pos + 1) in ("least", "most"):
            number = morph.number_value(self.tokens, pos + 2)
            if number is not None:
                n, end = number
                kind = "at_least" if self._word(pos + 1) == "least" else "at_most"
                yield Result(Quant(kind=kind, n=n), end, 1, kind)

    # ------------------------------------------------------------------ Ord
    def _Ord(self, pos: int) -> Iterator[Result]:
        table = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
        word = self._word(pos)
        if word in table:
            yield Result(table[word], pos + 1, 1, word)


# ------------------------------------------------------------- helpers
def _quant_sentence(quant: Quant, npv: Value, ap: Value) -> Sentence:
    pred = ap.term
    elem = pred.params[0] if hasattr(pred, "params") else ap.ty.arg
    tag = type_tag(elem)
    if quant.kind == "all":
        body = sem.app(sem.prim("all_" + tag), pred, npv.term)
    elif quant.kind == "any":
        body = sem.app(sem.prim("any_" + tag), pred, npv.term)
    elif quant.kind == "none":
        body = sem.app(sem.prim("none_" + tag), pred, npv.term)
    else:
        count = sem.app(sem.prim("len_" + ("LInt" if elem is INT else "LStr")),
                        sem.filter_list(pred, npv.term, elem))
        prim = {"exactly": "eq_int", "at_least": "ge", "at_most": "le"}[quant.kind]
        body = sem.app(sem.prim(prim), count, sem.const(quant.n))
    return Sentence(body=body, in_ty=npv.in_ty or npv.ty, out_ty=BOOL,
                    pattern="quant:" + quant.kind)


def _conditional_sentence(np_pred: Value, ap: Value, f: Value,
                          g: Value) -> Sentence:
    guard = sem.combine_and(np_pred.term, ap.term)
    elem = guard.params[0]
    tag = type_tag(elem)
    if_prim = sem.prim("if_" + tag)
    mapped = sem.lam(elem, body=sem.app(
        if_prim, sem.predicate_body(guard), sem.predicate_body(f.term),
        sem.predicate_body(g.term)))
    body = sem.map_list(mapped, sem.inp(), elem, elem)
    return Sentence(body=body, in_ty=list_of(elem), out_ty=list_of(elem),
                    pattern="if-then-else")


def parse(text: str) -> list[Reading]:
    parser = Parser(text)
    readings: list[Reading] = []
    for result in parser.parse("S", 0):
        if result.end != len(parser.tokens):
            continue
        sent = result.sem
        meaning_per = sem.compile_sentence(sent)
        from .types import Meaning
        meaning = Meaning(term=meaning_per, in_ty=sent.in_ty,
                          out_ty=sent.out_ty, pattern=sent.pattern,
                          cost=result.cost)
        readings.append(Reading(meaning=meaning,
                                derivation=(sent.pattern,), cost=result.cost))
    readings.sort(key=lambda r: r.cost)
    return readings


def parse_best(text: str) -> Reading | None:
    readings = parse(text)
    return readings[0] if readings else None
