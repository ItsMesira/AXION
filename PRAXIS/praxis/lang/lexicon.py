"""Lexical inventory for the E1 English parser (fragment v0.1).

Every entry is data: surface words, a category atom and a semantic carrier.
Verbs carry a Frame (argument categories + builder). This is the monomorphic
typed lexicon from PLAN_ENGLISH section 4.3: an English word has one entry per
concrete type it can have, never a type variable.
"""
from __future__ import annotations

from typing import Any, Callable

from praxis.term import Term, Var
from praxis.types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, TFun

from . import semantics as sem
from .types import (
    Conj, Det, Frame, LexEntry, PPVal, Quant, Sentence, Value,
)

LI = LIST_INT
LS = LIST_STR
LB = LIST_BOOL


def list_of(elem):
    return {INT: LI, STR: LS, BOOL: LB}[elem]


def pred_ty(elem):
    return TFun(elem, BOOL)


def _map_or_scalar(np: Value, elem_ty, elem_fn: Term,
                   scalar_fn: Callable[[Term], Term], label: str) -> Sentence:
    if np.ty == elem_ty:
        body = scalar_fn(np.term)
        return Sentence(body=body, in_ty=np.in_ty or elem_ty,
                        out_ty=elem_ty, pattern=label)
    if np.ty == list_of(elem_ty):
        body = sem.map_list(elem_fn, np.term, elem_ty, elem_ty)
        return Sentence(body=body, in_ty=np.in_ty or list_of(elem_ty),
                        out_ty=list_of(elem_ty), pattern="map:" + label)
    raise TypeError(label + ": cannot apply to " + str(np.ty))


def _elem_fn(fn: Callable[[Term], Term], elem_ty) -> Term:
    return sem.lam(elem_ty, body=fn(Var(0)))


def keep_frame(mode: str) -> Frame:
    def build(args):
        np = args[0]
        pred = np.term
        if not isinstance(pred, Term):
            raise TypeError("keep expects a predicate")
        elem_ty = pred.params[0]
        if mode == "keep":
            condition = pred
        else:
            condition = sem.negate_pred(pred)
        body = sem.filter_list(condition, sem.inp(), elem_ty)
        return Sentence(body=body, in_ty=list_of(elem_ty),
                        out_ty=list_of(elem_ty),
                        pattern=mode + ":" + str(elem_ty))
    return Frame(arg_cats=("NPp",), build=build, label=mode)


def sum_frame(label: str = "sum") -> Frame:
    def build(args):
        np = args[0]
        if np.ty != LI:
            raise TypeError("sum needs List[Int]")
        return Sentence(body=sem.aggregate("sum", np.term),
                        in_ty=np.in_ty or LI, out_ty=INT, pattern=label)
    return Frame(arg_cats=("NPv",), build=build, label=label)


def count_frame(label: str = "count") -> Frame:
    def build(args):
        np = args[0]
        if np.ty == LI:
            body = sem.app(sem.prim("len_LInt"), np.term)
        elif np.ty == LS:
            body = sem.app(sem.prim("len_LStr"), np.term)
        elif np.ty == STR:
            body = sem.app(sem.prim("slen"), np.term)
        else:
            raise TypeError("count needs a list or string")
        out = INT
        return Sentence(body=body, in_ty=np.in_ty or np.ty, out_ty=out,
                        pattern=label)
    return Frame(arg_cats=("NPv",), build=build, label=label)


def identity_verb(label: str, pp_arg: bool = False) -> Frame:
    def build(args):
        np = args[0]
        sent = Sentence(body=np.term, in_ty=np.in_ty or np.ty,
                        out_ty=np.ty, pattern=label)
        if pp_arg:
            sent = args[1].apply(sent)
        return sent
    cats = ("NPv", "PP") if pp_arg else ("NPv",)
    return Frame(arg_cats=cats, build=build, label=label)


def sort_frame(pp: bool = False) -> Frame:
    def build(args):
        np = args[0]
        if np.ty not in (LI, LS):
            raise TypeError("sort needs a list")
        prim = "sort_LInt" if np.ty == LI else "sort_LStr"
        sent = Sentence(body=sem.app(sem.prim(prim), np.term),
                        in_ty=np.in_ty or np.ty, out_ty=np.ty, pattern="sort")
        if pp:
            sent = args[1].apply(sent)
        return sent
    cats = ("NPv", "PP") if pp else ("NPv",)
    return Frame(arg_cats=cats, build=build, label="sort")


def reverse_frame() -> Frame:
    def build(args):
        np = args[0]
        if np.ty == LI:
            body = sem.app(sem.prim("rev_LInt"), np.term)
        elif np.ty == LS:
            body = sem.app(sem.prim("rev_LStr"), np.term)
        elif np.ty == STR:
            body = sem.app(sem.prim("srev"), np.term)
        else:
            raise TypeError("reverse needs a list or string")
        return Sentence(body=body, in_ty=np.in_ty or np.ty, out_ty=np.ty,
                        pattern="reverse")
    return Frame(arg_cats=("NPv",), build=build, label="reverse")


def multiply_frame() -> Frame:
    def build(args):
        np, pp = args[0], args[1]
        sent = Sentence(body=np.term, in_ty=np.in_ty or np.ty,
                        out_ty=np.ty, pattern="multiply")
        return pp.apply(sent)
    return Frame(arg_cats=("NPv", "PP"), build=build, label="multiply")


def map_verb(label: str, elem_ty, elem_fn: Callable[[Term], Term],
             scalar_fn: Callable[[Term], Term]) -> Frame:
    fn_term = _elem_fn(elem_fn, elem_ty)

    def build(args):
        return _map_or_scalar(args[0], elem_ty, fn_term, scalar_fn, label)

    return Frame(arg_cats=("NPv",), build=build, label=label)


def pp_constant(label: str, fn: Callable[[Sentence], Sentence]) -> PPVal:
    return PPVal(apply=fn, label=label)


def _order_asc(sent: Sentence) -> Sentence:
    return sent


def _order_desc(sent: Sentence) -> Sentence:
    if sent.out_ty == LI:
        body = sem.app(sem.prim("rev_LInt"), sent.body)
    elif sent.out_ty == LS:
        body = sem.app(sem.prim("rev_LStr"), sent.body)
    else:
        raise TypeError("descending order needs a list")
    return Sentence(body=body, in_ty=sent.in_ty, out_ty=sent.out_ty,
                    pattern=sent.pattern + " |> descending")


def _reverse_text(sent: Sentence) -> Sentence:
    if sent.out_ty != STR:
        raise TypeError("in reverse needs a string")
    return Sentence(body=sem.app(sem.prim("srev"), sent.body),
                    in_ty=sent.in_ty, out_ty=sent.out_ty,
                    pattern=sent.pattern + " |> srev")


def _upper_text(sent: Sentence) -> Sentence:
    if sent.out_ty != STR:
        raise TypeError("uppercase needs a string")
    return Sentence(body=sem.app(sem.prim("upper"), sent.body),
                    in_ty=sent.in_ty, out_ty=sent.out_ty,
                    pattern=sent.pattern + " |> upper")


def _lower_text(sent: Sentence) -> Sentence:
    if sent.out_ty != STR:
        raise TypeError("lowercase needs a string")
    return Sentence(body=sem.app(sem.prim("lower"), sent.body),
                    in_ty=sent.in_ty, out_ty=sent.out_ty,
                    pattern=sent.pattern + " |> lower")


def multiplier_pp(n: int) -> PPVal:
    def apply(sent: Sentence) -> Sentence:
        if sent.out_ty == INT:
            body = sem.app(sem.prim("mul"), sent.body, sem.const(n))
        elif sent.out_ty == LI:
            body = sem.map_list(sem.lam(INT, body=sem.app(sem.prim("mul"), Var(0), sem.const(n))),
                                sent.body, INT, INT)
        else:
            raise TypeError("multiply by needs an int or list of ints")
        return Sentence(body=body, in_ty=sent.in_ty, out_ty=sent.out_ty,
                        pattern=sent.pattern + " |> *" + str(n))
    return PPVal(apply=apply, label="by " + str(n))


def np_apply(label: str, build: Callable[[Value], Value]) -> dict:
    return {"label": label, "build": build}


def entries() -> list[LexEntry]:
    out: list[LexEntry] = []

    def add(words, cat, sem_value, cost=1):
        out.append(LexEntry(words=tuple(words), cat=cat, sem=sem_value, cost=cost))

    # ---- NPv literals: the input value, typed 
    for words, ty in (
        (("the", "numbers"), LI), (("the", "values"), LI),
        (("the", "elements"), LI), (("the", "items"), LI),
        (("the", "integers"), LI), (("the", "list"), LI),
        (("the", "words"), LS), (("the", "strings"), LS),
        (("the", "names"), LS), (("the", "word", "list"), LS),
        (("the", "text"), STR), (("the", "string"), STR),
    ):
        add(words, "NPv", Value(term=sem.inp(), ty=ty, in_ty=ty, label="input"))
    for words in (("the", "number"), ("the", "total"), ("the", "result"),
                  ("the", "count"), ("the", "sum")):
        add(words, "NPv", Value(term=sem.inp(), ty=INT, in_ty=INT, label="input-int"))
    for words in (("it",), ("them",), ("those",), ("these",), ("the", "rest")):
        for ty in (LI, LS, INT, STR):
            add(words, "NPv", Value(term=sem.inp(), ty=ty, in_ty=ty,
                                    label="pronoun"))

    # ---- nouns (descriptions over elements) 
    for words, elem in (
        (("numbers",), INT), (("values",), INT), (("elements",), INT),
        (("items",), INT), (("integers",), INT), (("value",), INT),
        (("number",), INT), (("element",), INT), (("item",), INT),
        (("words",), STR), (("strings",), STR), (("names",), STR),
        (("word",), STR), (("string",), STR), (("name",), STR),
        (("booleans",), BOOL), (("letters",), STR), (("characters",), STR),
        (("letter",), STR), (("character",), STR),
    ):
        add(words, "N", Value(term=sem.pred("true", elem), ty=pred_ty(elem),
                              label="noun"))
    for words, elem, pname in (
        (("zeros",), INT, "zero"), (("positives",), INT, "positive"),
        (("negatives",), INT, "negative"), (("odds",), INT, "odd"),
        (("evens",), INT, "even"),
    ):
        add(words, "N", Value(term=sem.pred(pname, elem), ty=pred_ty(elem),
                              label=pname))

    # ---- adjectives / predicates 
    for words, elem, pname in (
        (("even",), INT, "even"), (("odd",), INT, "odd"),
        (("positive",), INT, "positive"), (("negative",), INT, "negative"),
        (("zero",), INT, "zero"), (("nonzero",), INT, "nonzero"),
        (("palindrome",), STR, "palindrome"), (("palindromes",), STR, "palindrome"),
        (("empty",), STR, "empty"),
    ):
        add(words, "AP", Value(term=sem.pred(pname, elem), ty=pred_ty(elem),
                               label=pname))

    # ---- determiners and coordination 
    for word in ("the", "every", "each", "all", "any", "some", "a", "an",
                 "no", "both"):
        add((word,), "Det", Det(word=word))
    add(("and",), "Conj", Conj("and"))
    add(("or",), "Conj", Conj("or"))

    # ---- quantifiers (question frames) 
    for word, kind in (("all", "all"), ("any", "any"), ("none", "none"),
                       ("no", "none"), ("every", "all"), ("each", "all")):
        add((word,), "Q", Quant(kind=kind))

    # ---- verbs 
    add(("double",), "Verb", map_verb("double", INT, lambda x: sem.app(sem.prim("mul"), x, sem.const(2)),
                                      lambda x: sem.app(sem.prim("mul"), x, sem.const(2))))
    add(("triple",), "Verb", map_verb("triple", INT, lambda x: sem.app(sem.prim("mul"), x, sem.const(3)),
                                      lambda x: sem.app(sem.prim("mul"), x, sem.const(3))))
    add(("square",), "Verb", map_verb("square", INT, lambda x: sem.app(sem.prim("mul"), x, x),
                                      lambda x: sem.app(sem.prim("mul"), x, x)))
    add(("negate",), "Verb", map_verb("negate", INT, lambda x: sem.app(sem.prim("neg"), x),
                                      lambda x: sem.app(sem.prim("neg"), x)))
    add(("increment",), "Verb", map_verb("increment", INT, lambda x: sem.app(sem.prim("add"), x, sem.const(1)),
                                         lambda x: sem.app(sem.prim("add"), x, sem.const(1))))
    add(("decrement",), "Verb", map_verb("decrement", INT, lambda x: sem.app(sem.prim("sub"), x, sem.const(1)),
                                         lambda x: sem.app(sem.prim("sub"), x, sem.const(1))))
    add(("uppercase",), "Verb", map_verb("uppercase", STR, lambda x: sem.app(sem.prim("upper"), x),
                                         lambda x: sem.app(sem.prim("upper"), x)))
    add(("lowercase",), "Verb", map_verb("lowercase", STR, lambda x: sem.app(sem.prim("lower"), x),
                                         lambda x: sem.app(sem.prim("lower"), x)))
    add(("keep",), "Verb", keep_frame("keep"))
    add(("retain",), "Verb", keep_frame("keep"))
    add(("remove",), "Verb", keep_frame("remove"))
    add(("drop",), "Verb", keep_frame("remove"))
    add(("filter",), "Verb", keep_frame("keep"))
    add(("add", "up"), "Verb", sum_frame("sum"))
    add(("sum", "up"), "Verb", sum_frame("sum"))
    add(("total",), "Verb", sum_frame("sum"))
    add(("add",), "Verb", sum_frame("sum"))
    add(("sum",), "Verb", sum_frame("sum"))
    add(("total", "up"), "Verb", sum_frame("sum"))
    add(("add", "up"), "Verb", sum_frame("sum"))
    add(("count",), "Verb", count_frame("count"))
    add(("reverse",), "Verb", reverse_frame())
    add(("sort",), "Verb", sort_frame(False))
    add(("sort",), "Verb", sort_frame(True))
    add(("arrange",), "Verb", sort_frame(False))
    add(("arrange",), "Verb", sort_frame(True))
    add(("return",), "Verb", identity_verb("return"))
    add(("put",), "Verb", identity_verb("put", pp_arg=True))
    add(("read",), "Verb", identity_verb("read", pp_arg=True))
    add(("write",), "Verb", identity_verb("write", pp_arg=True))
    add(("multiply",), "Verb", multiply_frame())

    # ---- element verbs (for conditionals) 
    add(("double",), "VerbEl", (lambda e: sem.app(sem.prim("mul"), e, sem.const(2)), INT))
    add(("triple",), "VerbEl", (lambda e: sem.app(sem.prim("mul"), e, sem.const(3)), INT))
    add(("square",), "VerbEl", (lambda e: sem.app(sem.prim("mul"), e, e), INT))
    add(("halve",), "VerbEl", (lambda e: sem.app(sem.prim("floordiv"), e, sem.const(2)), INT))
    add(("negate",), "VerbEl", (lambda e: sem.app(sem.prim("neg"), e), INT))
    add(("uppercase",), "VerbEl", (lambda e: sem.app(sem.prim("upper"), e), STR))
    add(("lowercase",), "VerbEl", (lambda e: sem.app(sem.prim("lower"), e), STR))
    add(("add",), "VerbEl", (lambda e: e, INT))
    add(("multiply",), "VerbEl", (lambda e: e, INT))
    add(("replace",), "VerbEl", (lambda e: e, INT))
    add(("it",), "E", "it")

    # ---- post-modifiers 
    add(("in", "increasing", "order"), "PP", pp_constant("ascending", _order_asc))
    add(("in", "ascending", "order"), "PP", pp_constant("ascending", _order_asc))
    add(("in", "alphabetical", "order"), "PP", pp_constant("alphabetical", _order_asc))
    add(("from", "smallest", "to", "largest"), "PP", pp_constant("ascending", _order_asc))
    add(("from", "largest", "to", "smallest"), "PP", pp_constant("descending", _order_desc))
    add(("in", "descending", "order"), "PP", pp_constant("descending", _order_desc))
    add(("in", "decreasing", "order"), "PP", pp_constant("descending", _order_desc))
    add(("in", "reverse"), "PP", pp_constant("reverse-text", _reverse_text))
    add(("in", "uppercase"), "PP", pp_constant("uppercase", _upper_text))
    add(("in", "lowercase"), "PP", pp_constant("lowercase", _lower_text))

    # ---- NPv/NPv heads (take an NPv to their right) 
    def np_head(label: str, build: Callable[[Value], Value]):
        add((label,), "NPNP", build)

    add(("twice",), "NPNP", lambda np: Value(
        term=sem.app(sem.prim("mul"), np.term, sem.const(2)), ty=INT,
        in_ty=np.in_ty, label="twice"))
    add(("half", "of"), "NPNP", lambda np: Value(
        term=sem.app(sem.prim("floordiv"), np.term, sem.const(2)), ty=INT,
        in_ty=np.in_ty, label="half"))
    add(("the", "sum", "of"), "NPNP", lambda np: Value(
        term=sem.aggregate("sum", np.term), ty=INT, in_ty=np.in_ty or LI,
        label="sum-of"))
    add(("sum", "of"), "NPNP", lambda np: Value(
        term=sem.aggregate("sum", np.term), ty=INT, in_ty=np.in_ty or LI,
        label="sum-of"))
    add(("the", "squares", "of"), "NPNP", lambda np: Value(
        term=sem.map_list(sem.lam(INT, body=sem.app(sem.prim("mul"), Var(0), Var(0))), np.term, INT, INT),
        ty=LI, in_ty=np.in_ty or LI, label="squares-of"))
    add(("squares", "of"), "NPNP", lambda np: Value(
        term=sem.map_list(sem.lam(INT, body=sem.app(sem.prim("mul"), Var(0), Var(0))), np.term, INT, INT),
        ty=LI, in_ty=np.in_ty or LI, label="squares-of"))
    add(("the", "order", "of"), "NPNP", lambda np: Value(
        term=np.term, ty=np.ty, in_ty=np.in_ty, label="order-of"))
    add(("each", "of"), "NPNP", lambda np: Value(
        term=np.term, ty=np.ty, in_ty=np.in_ty, label="each-of"))

    return out


def by_word(entries_list: list[LexEntry]) -> dict[str, list[LexEntry]]:
    index: dict[str, list[LexEntry]] = {}
    for entry in entries_list:
        index.setdefault(entry.words[0], []).append(entry)
    return index
