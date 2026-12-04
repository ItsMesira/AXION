"""PRAXIS natural-language front end.

A hand-written, fully deterministic semantic parser that turns short English
descriptions of small data transformations into executable PRAXIS tasks.

No learned model and no transformer is involved.  The pipeline is:

1. Normalise the text: lowercase, strip punctuation, collapse whitespace,
   singularise the task vocabulary ("numbers" -> "number", "evens" -> "even").
2. Parse with a small chain grammar.  A sentence is a base list/string/integer
   transformation, optionally wrapped by an aggregate suffix ("sum of ...",
   "length of ...", "largest ...") or a predicate suffix ("are all ... even",
   "is any ... negative").  Aggregate cores are parsed recursively, so e.g.
   "sum of squares of even numbers" becomes filter(even) -> map(square) -> sum.
3. Render a readable Python reference function from the parsed plan and use it
   to generate 8 visible + 4 holdout examples (deterministic seeded rng,
   degenerate cases filtered out, boundary values preferred).
4. Verify that the task is actually solvable: parse() only returns an NLTask
   after praxis.search.synthesize() has found a program that passes the
   holdout examples.  If the engine cannot solve it, the parser returns None,
   so this front end never promises a task PRAXIS cannot deliver.

The result is honest about engine limits, inspectable end to end, and has no
dependencies beyond the Python standard library and the rest of PRAXIS.
"""
from __future__ import annotations

import builtins
import random
import re
import time
import zlib
from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence

from .search import Problem, synthesize, verify_program
from .tasks import Task
from .term import Lam
from .types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type

__all__ = [
    "NLTask",
    "parse",
    "supported_phrases",
    "suggest_phrases",
    "solve_text",
    "to_task",
    "DEFAULT_MAX_COST",
    "DEFAULT_BUDGET",
    "N_VISIBLE",
    "N_HOLDOUT",
]

DEFAULT_MAX_COST = 7
DEFAULT_BUDGET = 3.0
N_VISIBLE = 8
N_HOLDOUT = 4

Value = Any


# --------------------------------------------------------------------- result
@dataclass(frozen=True)
class NLTask:
    """A natural-language task ready for synthesis.

    Attributes
    ----------
    text:
        The original user text (stripped).
    name:
        Stable machine name derived from the parsed plan, e.g. "sum_of_squares".
    input_type / output_type:
        PRAXIS types of the unary function.
    description:
        One-line human description (the original text, sentence-cased).
    examples:
        Eight visible (input, output) pairs generated from the reference.
    holdout:
        Four hidden (input, output) pairs used only for grading.
    reference_src:
        Readable Python source of the reference implementation.
    pattern:
        Identifier of the parsed grammar pattern, e.g. "sum_of_map_square".
    """

    text: str
    name: str
    input_type: Type
    output_type: Type
    description: str
    examples: tuple[tuple[Value, Value], ...]
    holdout: tuple[tuple[Value, Value], ...]
    reference_src: str
    pattern: str


# ------------------------------------------------------------------ plan AST
@dataclass(frozen=True)
class _Plan:
    """Semantic parse of one sentence, before examples are generated.

    lang:
        "ilist" (List[Int]), "slist" (List[Str]), "blist" (List[Bool]),
        "str" (Str) or "int" (Int).
    ops:
        Ordered pipeline stages, e.g. ("filter:even", "map:square").
    terminal:
        "", "sum", "len", "max", "min", "all", "any", "none", "count",
        "count_false", "palindrome", "empty" or "pred".
    pred:
        Optional element predicate attached to a predicate/count terminal.
    """

    lang: str
    ops: tuple[str, ...] = ()
    terminal: str = ""
    pred: str = ""


_INPUT_TYPES: dict[str, Type] = {
    "ilist": LIST_INT,
    "slist": LIST_STR,
    "blist": LIST_BOOL,
    "str": STR,
    "int": INT,
}

_TERMINAL_LABEL = {
    "": "",
    "sum": "sum",
    "len": "length",
    "max": "maximum",
    "min": "minimum",
    "all": "all",
    "any": "any",
    "none": "none",
    "count": "count",
    "count_false": "count_false",
    "palindrome": "palindrome",
    "empty": "empty",
    "pred": "is",
}

_OP_LABEL = {
    "map:square": "map_square",
    "map:double": "map_double",
    "map:inc": "map_increment",
    "map:neg": "map_negate",
    "map:abs": "map_abs",
    "map:slen": "map_length",
    "map:upper": "map_uppercase",
    "map:lower": "map_lowercase",
    "map:srev": "map_reverse",
    "filter:even": "filter_even",
    "filter:odd": "filter_odd",
    "filter:positive": "filter_positive",
    "filter:negative": "filter_negative",
    "sort": "sort",
    "rev": "reverse",
}


def _pred_label(pred: str) -> str:
    if pred.startswith("gt:"):
        return "greater_than_" + pred[3:]
    if pred.startswith("lt:"):
        return "less_than_" + pred[3:]
    if pred.startswith("long:"):
        return "longer_than_" + pred[5:]
    return pred


def _op_label(op: str) -> str:
    if op in _OP_LABEL:
        return _OP_LABEL[op]
    if op.startswith("take:"):
        return "take_" + op[5:]
    if op.startswith("drop:"):
        return "drop_" + op[5:]
    if op.startswith("filter:"):
        return "filter_" + _pred_label(op[7:])
    return op.replace(":", "_")


def _plan_pattern(plan: _Plan) -> str:
    """Stable snake_case identifier for the parsed grammar pattern."""
    ops = [_op_label(op) for op in plan.ops]
    term = _TERMINAL_LABEL.get(plan.terminal, plan.terminal)
    pred = _pred_label(plan.pred) if plan.pred else ""
    if term:
        parts = [term]
        if pred:
            parts.append(pred)
        if ops:
            parts.append("of")
            parts.extend(ops)
        elif not pred:
            parts.append(plan.lang)
        return "_".join(parts)
    if ops:
        return "_and_".join(ops)
    return "identity_" + plan.lang


def _plan_input(plan: _Plan) -> Type:
    return _INPUT_TYPES[plan.lang]


def _plan_output(plan: _Plan) -> Type:
    if plan.terminal == "":
        return _INPUT_TYPES[plan.lang]
    if plan.terminal in ("len", "sum", "max", "min", "count", "count_false"):
        return INT
    return BOOL


# ------------------------------------------------------------- reference code
_INT_EXPR = {
    "double": "2 * ({e})",
    "triple": "3 * ({e})",
    "inc": "({e}) + 1",
    "dec": "({e}) - 1",
    "neg": "-({e})",
    "abs": "abs({e})",
    "square": "({e}) * ({e})",
    "clamp0": "max({e}, 0)",
}

_STR_STMT = {
    "upper": "x = x.upper()",
    "lower": "x = x.lower()",
    "rev": "x = x[::-1]",
}

_MAP_EXPR = {
    "square": "v * v",
    "double": "2 * v",
    "triple": "3 * v",
    "inc": "v + 1",
    "dec": "v - 1",
    "neg": "-v",
    "abs": "abs(v)",
    "slen": "len(v)",
    "upper": "v.upper()",
    "lower": "v.lower()",
    "srev": "v[::-1]",
}


def _pred_expr(pred: str, var: str = "v") -> str:
    """Python predicate expression for an element predicate."""
    if not pred:
        return var
    if pred == "even":
        return f"{var} % 2 == 0"
    if pred == "odd":
        return f"{var} % 2 != 0"
    if pred == "positive":
        return f"{var} > 0"
    if pred == "negative":
        return f"{var} < 0"
    if pred == "zero":
        return f"{var} == 0"
    if pred == "true":
        return var
    if pred == "false":
        return f"not {var}"
    if pred.startswith("gt:"):
        return f"{var} > {pred[3:]}"
    if pred.startswith("lt:"):
        return f"{var} < {pred[3:]}"
    if pred.startswith("long:"):
        return f"len({var}) > {pred[5:]}"
    raise ValueError(f"unknown predicate {pred!r}")


def _render_reference(plan: _Plan, func_name: str) -> str:
    """Render the parsed plan as readable, standalone Python source."""
    lines = [f"def {func_name}(x):"]
    if plan.lang == "int":
        expr = "x"
        for op in plan.ops:
            expr = _INT_EXPR[op].format(e=expr)
        if plan.terminal == "pred":
            lines.append(f"    return {_pred_expr(plan.pred, 'x')}")
        else:
            lines.append(f"    return {expr}")
    elif plan.lang == "str":
        lines.extend("    " + _STR_STMT[op] for op in plan.ops)
        terminal = plan.terminal
        if terminal == "":
            lines.append("    return x")
        elif terminal == "len":
            lines.append("    return len(x)")
        elif terminal == "palindrome":
            lines.append("    return x == x[::-1]")
        elif terminal == "empty":
            lines.append('    return x == ""')
        else:
            raise ValueError(f"bad str terminal {terminal!r}")
    else:
        for op in plan.ops:
            kind, _, arg = op.partition(":")
            if kind == "map":
                lines.append(f"    x = [{_MAP_EXPR[arg]} for v in x]")
            elif kind == "filter":
                lines.append(f"    x = [v for v in x if {_pred_expr(arg)}]")
            elif kind == "sort":
                lines.append("    x = sorted(x)")
            elif kind == "rev":
                lines.append("    x = list(reversed(x))")
            elif kind == "take":
                lines.append(f"    x = list(x)[:{arg}]")
            elif kind == "take_last":
                lines.append(f"    x = list(x)[max(0, len(x) - {arg}):]")
            elif kind == "drop":
                lines.append(f"    x = list(x)[{arg}:]")
            else:
                raise ValueError(f"bad op {op!r}")
        terminal = plan.terminal
        if terminal == "":
            lines.append("    return x")
        elif terminal == "sum":
            lines.append("    return sum(x)")
        elif terminal == "len":
            lines.append("    return len(x)")
        elif terminal == "max":
            lines.append("    return max(x)")
        elif terminal == "min":
            lines.append("    return min(x)")
        elif terminal in ("all", "any", "none"):
            lines.append(
                f"    return {terminal}({_pred_expr(plan.pred)} for v in x)")
        elif terminal == "count":
            lines.append(
                f"    return sum(1 for v in x if {_pred_expr(plan.pred)})")
        elif terminal == "count_false":
            lines.append("    return sum(1 for v in x if not v)")
        else:
            raise ValueError(f"bad list terminal {terminal!r}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------- normalisation
_WORD_CANON = {
    "numbers": "number",
    "elements": "element",
    "items": "item",
    "integers": "integer",
    "values": "value",
    "entries": "entry",
    "lists": "list",
    "evens": "even",
    "odds": "odd",
    "positives": "positive",
    "negatives": "negative",
    "booleans": "boolean",
    "bools": "bool",
    "trues": "true",
    "falses": "false",
    "words": "word",
    "strings": "string",
    "texts": "text",
    "squares": "square",
    "lengths": "length",
}

_LEAD_PREFIXES = (
    "please ",
    "write a function that ",
    "write a function to ",
    "write me a function that ",
    "return ",
    "compute ",
    "calculate ",
    "find ",
)


def _normalize(text: str) -> str:
    """Lowercase, depunctuate and canonicalise an English description."""
    s = str(text or "").strip().lower()
    s = s.replace("\u2019", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    words = [_WORD_CANON.get(w, w) for w in s.split()]
    s = " ".join(words)
    changed = True
    while changed:
        changed = False
        for prefix in _LEAD_PREFIXES:
            if s.startswith(prefix):
                s = s[len(prefix):].strip()
                changed = True
                break
    return s


# --------------------------------------------------------------- core parser
_NOUN_ILIST = r"(?:number|element|item|integer|value|list)"
_NOUN_ELEM = r"(?:number|element|item|integer|value)"

_SIMPLE_ILIST_PRED = re.compile(
    rf"^(?:the )?(?P<pred>even|odd|positive|negative)(?: {_NOUN_ILIST})?$")
_SIMPLE_ILIST_IDENTITY = re.compile(rf"^(?:the )?{_NOUN_ILIST}$")
_SIMPLE_ILIST_GT = re.compile(
    rf"^(?:the )?{_NOUN_ILIST} (?:greater|bigger|larger) than (?P<k>-?\d+)$")
_SIMPLE_ILIST_LT = re.compile(
    rf"^(?:the )?{_NOUN_ILIST} (?:less|smaller) than (?P<k>-?\d+)$")
_SIMPLE_ILIST_ABOVE = re.compile(
    rf"^(?:the )?{_NOUN_ILIST} (?:above|over) (?P<k>-?\d+)$")
_SIMPLE_ILIST_BELOW = re.compile(
    rf"^(?:the )?{_NOUN_ILIST} (?:below|under) (?P<k>-?\d+)$")
_SIMPLE_SLIST_IDENTITY = re.compile(
    r"^(?:the )?(?:word|word list|list of word)$")
_SIMPLE_SLIST_LEN = re.compile(
    r"^(?:the )?(?:word length|length of (?:the )?word)$")
_SIMPLE_SLIST_LONG = re.compile(
    r"^(?:the )?word (?:longer|bigger|larger) than (?P<k>-?\d+)$")
_SIMPLE_STR_IDENTITY = re.compile(r"^(?:the )?(?:text|string|it)$")
_SIMPLE_STR_REV = re.compile(r"^(?:the )?reversed (?:text|string)$")
_SIMPLE_STR_UPPER = re.compile(r"^(?:the )?uppercase (?:text|string)$")
_SIMPLE_STR_LOWER = re.compile(r"^(?:the )?lowercase (?:text|string)$")
_SIMPLE_BLIST_IDENTITY = re.compile(
    r"^(?:the )?(?:boolean|bool|value|list|boolean list|true value|false value)$")
_MAP_OF = re.compile(
    r"^(?:the )?(?P<fn>square|absolute value)(?: of)? (?P<rest>.+)$")


def _parse_core(text: str, langs: Sequence[str] = ("ilist", "slist", "str", "blist")
                ) -> Optional[_Plan]:
    """Parse the noun phrase a suffix applies to, e.g. "squares of even numbers"."""
    t = text.strip()
    if not t:
        return None
    m = _MAP_OF.match(t)
    if m:
        base = _parse_core(m.group("rest"), langs)
        if base is not None:
            fn = "map:square" if m.group("fn") == "square" else "map:abs"
            if base.lang == "ilist":
                return _Plan("ilist", base.ops + (fn,))
    for lang in langs:
        if lang == "ilist":
            if _SIMPLE_ILIST_IDENTITY.match(t):
                return _Plan("ilist")
            m = _SIMPLE_ILIST_PRED.match(t)
            if m:
                return _Plan("ilist", ("filter:" + m.group("pred"),))
            for rx, kind in ((_SIMPLE_ILIST_GT, "gt"), (_SIMPLE_ILIST_LT, "lt"),
                             (_SIMPLE_ILIST_ABOVE, "gt"),
                             (_SIMPLE_ILIST_BELOW, "lt")):
                m = rx.match(t)
                if m:
                    return _Plan("ilist", (f"filter:{kind}:{m.group('k')}",))
            if t in ("square", "the square"):
                return _Plan("ilist", ("map:square",))
            if t in ("absolute value", "the absolute value"):
                return _Plan("ilist", ("map:abs",))
            if t in ("double", "the double"):
                return _Plan("ilist", ("map:double",))
        elif lang == "slist":
            if _SIMPLE_SLIST_IDENTITY.match(t):
                return _Plan("slist")
            if _SIMPLE_SLIST_LEN.match(t):
                return _Plan("slist", ("map:slen",))
            m = _SIMPLE_SLIST_LONG.match(t)
            if m:
                return _Plan("slist", (f"filter:long:{m.group('k')}",))
        elif lang == "str":
            if _SIMPLE_STR_IDENTITY.match(t):
                return _Plan("str")
            if _SIMPLE_STR_REV.match(t):
                return _Plan("str", ("rev",))
            if _SIMPLE_STR_UPPER.match(t):
                return _Plan("str", ("upper",))
            if _SIMPLE_STR_LOWER.match(t):
                return _Plan("str", ("lower",))
        elif lang == "blist":
            if _SIMPLE_BLIST_IDENTITY.match(t):
                return _Plan("blist")
    return None


# --------------------------------------------------------- suffix: aggregate
_SUM_RES = (
    re.compile(r"^(?:the )?(?:sum|total)(?: of)?(?: the)? (?P<rest>.+)$"),
    re.compile(r"^(?:add up|sum up|total up)(?: the)? (?P<rest>.+)$"),
)
_LEN_RES = (
    re.compile(r"^(?:the )?(?:length|size) of(?: the)? (?P<rest>.+)$"),
    re.compile(r"^(?:the )?(?:number|count) of(?: the)? (?P<rest>.+)$"),
)
_MAX_RES = (
    re.compile(r"^(?:the )?(?:maximum|largest|biggest|max)(?: of)?(?: the)? (?P<rest>.+)$"),
)
_MIN_RES = (
    re.compile(r"^(?:the )?(?:minimum|smallest|min)(?: of)?(?: the)? (?P<rest>.+)$"),
)


def _terminal_allowed(terminal: str, core: _Plan) -> bool:
    if terminal in ("sum", "max", "min"):
        if core.lang == "ilist":
            return True
        return core.lang == "slist" and bool(core.ops) and core.ops[-1] == "map:slen"
    if terminal == "len":
        return core.lang in ("ilist", "slist", "blist", "str")
    return False


def _try_aggregate(norm: str, regexes, terminal: str) -> Optional[_Plan]:
    for rx in regexes:
        m = rx.match(norm)
        if not m:
            continue
        core = _parse_core(m.group("rest"))
        if core is None or not _terminal_allowed(terminal, core):
            continue
        return _Plan(core.lang, core.ops, terminal)
    return None


# --------------------------------------------------------- suffix: predicates
_ALL_RES = (
    re.compile(r"^(?:are|is) (?:all|every|each)(?: of)?(?: the)? (?P<rest>.+)$"),
)
_ANY_RES = (
    re.compile(r"^(?:is|are) (?:any|some)(?: of)?(?: the)? (?P<rest>.+)$"),
    re.compile(r"^(?:is|are) there(?: any| a| an)? (?P<rest>.+)$"),
)
_NONE_RES = (
    re.compile(r"^(?:are|is) (?:none|no)(?: of)?(?: the)? (?P<rest>.+)$"),
)

_SIMPLE_PRED_TAIL = (
    ("even", "even"),
    ("odd", "odd"),
    ("positive", "positive"),
    ("negative", "negative"),
    ("zero", "zero"),
    ("true", "true"),
    ("false", "false"),
)

_TAIL_COMPARE = (
    (re.compile(r"^(?P<core>.*?) (?:greater|bigger|larger) than (?P<k>-?\d+)$"), "gt"),
    (re.compile(r"^(?P<core>.*?) (?:less|smaller) than (?P<k>-?\d+)$"), "lt"),
    (re.compile(r"^(?P<core>.*?) (?:above|over) (?P<k>-?\d+)$"), "gt"),
    (re.compile(r"^(?P<core>.*?) (?:below|under) (?P<k>-?\d+)$"), "lt"),
)

_HEAD_PRED_ILIST = re.compile(
    rf"^(?:the )?(?P<pred>even|odd|positive|negative) {_NOUN_ELEM}$")
_HEAD_PRED_BLIST = re.compile(r"^(?:the )?(?P<pred>true|false) (?:value|boolean|bool)$")


def _pred_plan(rest: str, terminal: str) -> Optional[_Plan]:
    """Build an all/any/none/count plan from '<core> <predicate>' text."""
    rest = rest.strip()
    pred = ""
    core_text = ""
    for word, name in _SIMPLE_PRED_TAIL:
        if rest == word:
            pred, core_text = name, ""
            break
        if rest.endswith(" " + word):
            pred, core_text = name, rest[: -(len(word) + 1)].strip()
            break
    if not pred:
        for rx, kind in _TAIL_COMPARE:
            m = rx.match(rest)
            if m:
                pred = f"{kind}:{m.group('k')}"
                core_text = m.group("core").strip()
                break
    if not pred:
        m = _HEAD_PRED_ILIST.match(rest)
        if m:
            pred, core_text = m.group("pred"), "number"
        else:
            m = _HEAD_PRED_BLIST.match(rest)
            if m:
                pred, core_text = m.group("pred"), "boolean"
    if not pred:
        return None
    lang = "blist" if pred in ("true", "false") else "ilist"
    if core_text:
        core = _parse_core(core_text, (lang,))
        if core is None:
            return None
    else:
        core = _Plan(lang)
    return _Plan(lang, core.ops, terminal, pred)


def _try_predicate(norm: str, regexes, terminal: str) -> Optional[_Plan]:
    for rx in regexes:
        m = rx.match(norm)
        if not m:
            continue
        plan = _pred_plan(m.group("rest"), terminal)
        if plan is not None:
            return plan
    return None


# -------------------------------------------------------------- suffix: count
_COUNT_RE = re.compile(r"^(?:count|number of) (?:the )?(?P<rest>.+)$")
_COUNT_HOW_CORE = re.compile(
    r"^how many (?:of )?(?:the )?(?P<core>.+?) (?:are|is) (?P<pred>.+)$")
_COUNT_HOW_PRED = re.compile(
    r"^how many (?:number )?(?:are|is) (?P<pred>.+)$")
_BARE_ILIST_COUNT_PREDS = ("even", "odd", "positive", "negative", "zero")


def _count_rest(rest: str) -> Optional[_Plan]:
    rest = rest.strip()
    if rest in ("true", "false", "true value", "false value"):
        pred = "true" if rest.startswith("true") else "false"
        return _Plan("blist", (), "count", pred)
    core = _parse_core(rest)
    if core is not None:
        if core.ops and core.ops[-1].startswith("filter:"):
            pred = core.ops[-1].split(":", 1)[1]
            return _Plan(core.lang, core.ops[:-1], "count", pred)
        return _Plan(core.lang, core.ops, "len")
    if rest in _BARE_ILIST_COUNT_PREDS:
        return _Plan("ilist", (), "count", rest)
    core = _parse_core(rest + " number")
    if core is not None and core.ops and core.ops[-1].startswith("filter:"):
        pred = core.ops[-1].split(":", 1)[1]
        return _Plan(core.lang, core.ops[:-1], "count", pred)
    return None


def _try_count(norm: str) -> Optional[_Plan]:
    m = _COUNT_RE.match(norm)
    if m:
        return _count_rest(m.group("rest"))
    m = _COUNT_HOW_CORE.match(norm)
    if m:
        return _pred_plan(m.group("core").strip() + " " + m.group("pred").strip(),
                          "count")
    m = _COUNT_HOW_PRED.match(norm)
    if m:
        return _pred_plan("number " + m.group("pred").strip(), "count")
    return None


# --------------------------------------------------------------- base parser
def _k(match: re.Match) -> int:
    return int(match.group("k"))


def _longest_rule(match: re.Match) -> _Plan:
    text = match.group(0)
    terminal = "min" if "shortest" in text else "max"
    return _Plan("slist", ("map:slen",), terminal)


def _base_table() -> list[tuple[re.Pattern[str], Callable[[re.Match], _Plan]]]:
    rules: list[tuple[re.Pattern[str], Callable[[re.Match], _Plan]]] = []

    def add(pattern: str, builder: Callable[[re.Match], _Plan]) -> None:
        rules.append((re.compile(pattern), builder))

    # ---- List[Int] element maps
    for verb, op in (("double", "map:double"), ("triple", "map:triple"),
                     ("square", "map:square"), ("negate", "map:neg"),
                     ("decrement", "map:dec")):
        add(rf"^{verb} (?:(?:every|each|all)(?: of)? )?(?:the )?{_NOUN_ILIST}$",
            lambda m, op=op: _Plan("ilist", (op,)))
        add(rf"^{verb} (?:every|each|all)$",
            lambda m, op=op: _Plan("ilist", (op,)))
    add(rf"^(?:add|increment by) (?:one|1) (?:to|on) "
        rf"(?:(?:every|each|all)(?: of)? )?(?:the )?{_NOUN_ELEM}$",
        lambda m: _Plan("ilist", ("map:inc",)))
    add(rf"^increment (?:(?:every|each|all)(?: of)? )?(?:the )?{_NOUN_ELEM}$",
        lambda m: _Plan("ilist", ("map:inc",)))
    add(r"^increment (?:every|each|all)$",
        lambda m: _Plan("ilist", ("map:inc",)))
    add(rf"^(?:take )?(?:the )?absolute value of "
        rf"(?:(?:every|each|all)(?: of)? )?(?:the )?{_NOUN_ELEM}$",
        lambda m: _Plan("ilist", ("map:abs",)))

    # ---- List[Int] filters
    for prefix in (r"only", r"keep", r"filter"):
        add(rf"^{prefix} (?:(?:only|the) ){{0,2}}"
            rf"(?P<pred>even|odd|positive|negative) {_NOUN_ILIST}$",
            lambda m: _Plan("ilist", ("filter:" + m.group("pred"),)))
    add(r"^keep (?:(?:only|the) ){0,2}"
        r"(?P<pred>even|odd|positive|negative)$",
        lambda m: _Plan("ilist", ("filter:" + m.group("pred"),)))
    add(r"^only (?:the )?(?P<pred>even|odd|positive|negative)$",
        lambda m: _Plan("ilist", ("filter:" + m.group("pred"),)))
    add(rf"^(?:the )?(?P<pred>even|odd|positive|negative) {_NOUN_ILIST}$",
        lambda m: _Plan("ilist", ("filter:" + m.group("pred"),)))
    for compare in ("greater|bigger|larger", "less|smaller"):
        kind = "gt" if compare.startswith("greater") else "lt"
        add(rf"^(?:keep|only|keep only|filter)(?: the)? {_NOUN_ILIST} "
            rf"(?:{compare}) than (?P<k>-?\d+)$",
            lambda m, kind=kind: _Plan("ilist", (f"filter:{kind}:{_k(m)}",)))
        add(rf"^only (?:the )?{_NOUN_ILIST} (?:{compare}) than (?P<k>-?\d+)$",
            lambda m, kind=kind: _Plan("ilist", (f"filter:{kind}:{_k(m)}",)))
    add(rf"^(?:keep|only|filter)(?: the)? {_NOUN_ILIST} above (?P<k>-?\d+)$",
        lambda m: _Plan("ilist", (f"filter:gt:{_k(m)}",)))
    add(rf"^(?:keep|only|filter)(?: the)? {_NOUN_ILIST} below (?P<k>-?\d+)$",
        lambda m: _Plan("ilist", (f"filter:lt:{_k(m)}",)))

    # ---- List[Int] reorderings
    add(r"^sort and reverse$", lambda m: _Plan("ilist", ("sort", "rev")))
    add(r"^reverse sorted$", lambda m: _Plan("ilist", ("sort", "rev")))
    add(r"^reverse sort$", lambda m: _Plan("ilist", ("sort", "rev")))
    add(rf"^sort(?: (?:the )?{_NOUN_ILIST})? in descending order$",
        lambda m: _Plan("ilist", ("sort", "rev")))
    add(r"^sort descending$", lambda m: _Plan("ilist", ("sort", "rev")))
    add(r"^descending sort$", lambda m: _Plan("ilist", ("sort", "rev")))
    add(rf"^sort(?: (?:the )?{_NOUN_ILIST})?$",
        lambda m: _Plan("ilist", ("sort",)))
    add(rf"^reverse (?:the )?{_NOUN_ILIST}$",
        lambda m: _Plan("ilist", ("rev",)))
    add(rf"^reverse the order of the {_NOUN_ILIST}$",
        lambda m: _Plan("ilist", ("rev",)))
    add(r"^(?:take |keep )?(?:the )?first (?P<k>\d+)"
        rf"(?: {_NOUN_ELEM})?$",
        lambda m: _Plan("ilist", (f"take:{_k(m)}",)))
    add(r"^take (?P<k>\d+)" rf"(?: {_NOUN_ELEM})?$",
        lambda m: _Plan("ilist", (f"take:{_k(m)}",)))
    add(r"^(?:drop|remove|skip) (?:the )?first (?P<k>\d+)"
        rf"(?: {_NOUN_ELEM})?$",
        lambda m: _Plan("ilist", (f"drop:{_k(m)}",)))
    add(r"^(?:drop|remove|skip) (?P<k>\d+)$",
        lambda m: _Plan("ilist", (f"drop:{_k(m)}",)))

    # ---- List[Str]
    add(r"^reverse (?:(?:every|each) )?(?:the )?word$",
        lambda m: _Plan("slist", ("map:srev",)))
    add(r"^(?:uppercase|upper case) (?:(?:every|each) )?(?:the )?word$",
        lambda m: _Plan("slist", ("map:upper",)))
    add(r"^(?:lowercase|lower case) (?:(?:every|each) )?(?:the )?word$",
        lambda m: _Plan("slist", ("map:lower",)))
    add(r"^sort (?:the )?(?:word|word list)$",
        lambda m: _Plan("slist", ("sort",)))
    add(r"^reverse (?:the )?(?:word list|list of word|order of the word)$",
        lambda m: _Plan("slist", ("rev",)))
    add(r"^(?:keep|only|keep only) (?:the )?word "
        r"(?:longer|bigger|larger) than (?P<k>\d+)$",
        lambda m: _Plan("slist", (f"filter:long:{_k(m)}",)))
    add(r"^(?:the )?(?:(?:longest|shortest) word(?: length| size)?|"
        r"length of the (?:longest|shortest) word)$", _longest_rule)

    # ---- Str
    add(r"^(?:uppercase|upper case)$", lambda m: _Plan("str", ("upper",)))
    add(r"^uppercase (?:the )?(?:text|string)$",
        lambda m: _Plan("str", ("upper",)))
    add(r"^(?:convert|make|turn) (?:the )?(?:text|string|it) to upper ?case$",
        lambda m: _Plan("str", ("upper",)))
    add(r"^make (?:the )?(?:text|string|it) uppercase$",
        lambda m: _Plan("str", ("upper",)))
    add(r"^(?:lowercase|lower case)$", lambda m: _Plan("str", ("lower",)))
    add(r"^lowercase (?:the )?(?:text|string)$",
        lambda m: _Plan("str", ("lower",)))
    add(r"^(?:convert|make|turn) (?:the )?(?:text|string|it) to lower ?case$",
        lambda m: _Plan("str", ("lower",)))
    add(r"^make (?:the )?(?:text|string|it) lowercase$",
        lambda m: _Plan("str", ("lower",)))
    add(r"^reverse (?:the )?(?:text|string)$",
        lambda m: _Plan("str", ("rev",)))
    add(r"^reverse it$", lambda m: _Plan("str", ("rev",)))
    add(r"^reverse the order of the (?:text|string)$",
        lambda m: _Plan("str", ("rev",)))
    add(r"^is a palindrome$", lambda m: _Plan("str", (), "palindrome"))
    add(r"^is it a palindrome$", lambda m: _Plan("str", (), "palindrome"))
    add(r"^is the (?:text|string) a palindrome$",
        lambda m: _Plan("str", (), "palindrome"))
    add(r"^(?:check|check if|check whether|determine if) "
        r"(?:it|the (?:text|string)) (?:is )?a palindrome$",
        lambda m: _Plan("str", (), "palindrome"))
    add(r"^is (?:the )?(?:text|string) empty$",
        lambda m: _Plan("str", (), "empty"))
    add(r"^is it empty$", lambda m: _Plan("str", (), "empty"))

    # ---- Int
    add(r"^(?:double|twice)(?: the (?:number|integer)| it)? plus one$",
        lambda m: _Plan("int", ("double", "inc")))
    add(r"^(?:the )?absolute value(?: of (?:the )?(?:number|integer))?$",
        lambda m: _Plan("int", ("abs",)))
    add(r"^clamp (?:at|to) zero$", lambda m: _Plan("int", ("clamp0",)))
    add(r"^clamp (?:the )?(?:number|integer) (?:at|to) zero$",
        lambda m: _Plan("int", ("clamp0",)))
    add(r"^clamp (?:negative )?(?:number|integer) (?:at|to) zero$",
        lambda m: _Plan("int", ("clamp0",)))
    add(r"^(?:double|twice)(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("double",)))
    add(r"^(?:increment|add one|add 1)(?: to)?"
        r"(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("inc",)))
    add(r"^negate(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("neg",)))
    add(r"^square(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("square",)))
    for pred in ("even", "odd", "positive", "negative", "zero"):
        add(rf"^is (?:the )?(?:number|integer|it) {pred}$",
            lambda m, pred=pred: _Plan("int", (), "pred", pred))

    # ---- Int combinations (the reference renderer already had triple/dec)
    add(r"^(?:triple|thrice)(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("triple",)))
    add(r"^(?:decrement|subtract one|minus one)"
        r"(?: (?:the )?(?:number|integer|it))?$",
        lambda m: _Plan("int", ("dec",)))

    # ---- List[Int]: removing elements, and taking elements from the end
    for removed, kept in (("negative", "positive"), ("positive", "negative"),
                          ("even", "odd"), ("odd", "even")):
        add(rf"^(?:remove|drop|delete|filter out) (?:the )?{removed}"
            rf"(?: {_NOUN_ILIST})?$",
            lambda m, kept=kept: _Plan("ilist", ("filter:" + kept,)))
    add(rf"^(?:take |keep )?(?:the )?last (?P<k>\d+)(?: {_NOUN_ELEM})?$",
        lambda m: _Plan("ilist", (f"take_last:{_k(m)}",)))
    return rules


_BASE_RULES: list[tuple[re.Pattern[str], Callable[[re.Match], _Plan]]] = _base_table()


def _try_base(norm: str) -> Optional[_Plan]:
    for rx, builder in _BASE_RULES:
        m = rx.match(norm)
        if m:
            return builder(m)
    return None


# ------------------------------------------------------------------- parser
_INT_SINGULAR_OPS = {
    "double": "double",
    "triple": "triple",
    "negate": "neg",
    "square": "square",
    "increment": "inc",
    "decrement": "dec",
}
_INT_SINGULAR_NORM = re.compile(
    r"^(?:the )?(?P<verb>double|triple|negate|square|increment|decrement) "
    r"(?:the )?(?:number|integer)$")
_INT_ABS_NORM = re.compile(
    r"^(?:take )?(?:the )?absolute value of (?:the )?(?:number|integer)$")


def _singular_int_plan(text: str, norm: str) -> Optional[_Plan]:
    """Int-domain reading when the original text says a singular number.

    _normalize folds plurals ("numbers" -> "number"), so "double the number"
    and "double the numbers" collapse to one string.  The List[Int] element
    map matches first and types the singular phrase as a list, which then
    raises on the integer it describes.  The original text still carries the
    plural, so only a bare singular noun selects the int plan.
    """
    if re.search(r"\b(?:numbers|integers)\b", str(text or "").lower()):
        return None
    match = _INT_SINGULAR_NORM.match(norm)
    if match:
        return _Plan("int", (_INT_SINGULAR_OPS[match.group("verb")],))
    if _INT_ABS_NORM.match(norm):
        return _Plan("int", ("abs",))
    return None


def _parse_plan(text: str) -> Optional[_Plan]:
    """Parse a description into a semantic plan (no synthesis involved)."""
    norm = _normalize(text)
    if not norm:
        return None
    singular = _singular_int_plan(text, norm)
    if singular is not None:
        return singular
    for regexes, terminal in ((_SUM_RES, "sum"), (_LEN_RES, "len"),
                              (_MAX_RES, "max"), (_MIN_RES, "min")):
        plan = _try_aggregate(norm, regexes, terminal)
        if plan is not None:
            return plan
    for regexes, terminal in ((_ALL_RES, "all"), (_ANY_RES, "any"),
                              (_NONE_RES, "none")):
        plan = _try_predicate(norm, regexes, terminal)
        if plan is not None:
            return plan
    plan = _try_count(norm)
    if plan is not None:
        return plan
    return _try_base(norm)


# ------------------------------------------------------------ example pools
_BASE_POOLS: dict[Type, tuple[Value, ...]] = {
    INT: (0, 1, -1, 2, -2, 3, 5, -7, 9, 12, -4, 4, -3, 7, -11, 6, 10, -20),
    STR: ("", "a", "ab", "abc", "aba", "AbC", "z", "hello", "madam", "xyz",
          "Ab", "hi", "abcba", "Q", "level", "No"),
    LIST_INT: ([], [0], [-1], [1, 2, 3], [-2, 3, -4], [2, 4, 6, 8],
               [1, 3, 5, 7], [6, 3, 9, 1], [4, -2, 9, -7, 3], [-8, -8],
               [0, 0], [7], [-3], [10, -10], [5, 5], [9], [-1, 1],
               [3, 1, 2], [100, -100], [12, -5, 3]),
    LIST_BOOL: ([], [True, False], [False, True, False], [True], [False],
                [True, True], [False, False], [True, True, True],
                [False, False, False], [False, True, True],
                [True, False, False], [True, False, True]),
    LIST_STR: ([], [""], ["a"], ["Ab", "cD"], ["abc"], ["hello", "hi"],
               ["x", "yz"], ["qwerty", "a", "zz"], ["Hello", "World"],
               ["A", "b"], ["ok", "NO"], ["aaa", "bb", "c"],
               ["alpha", "beta", "gamma"], ["z"], ["ab", "c"],
               ["hi", "there"], ["No", "YES"], ["QWERTY"]),
}


def _stable_seed(text: str) -> int:
    """Stable (not Python-hash-randomised) seed for deterministic generation."""
    return zlib.crc32(str(text).encode("utf-8")) & 0xFFFFFFFF


def _value_key(value: Value) -> str:
    return repr(value)


def _output_ok(value: Value) -> bool:
    """Reject degenerate reference outputs (huge ints/lists/strings)."""
    if isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) <= 1_000_000
    if isinstance(value, str):
        return len(value) <= 200
    if isinstance(value, (list, tuple)):
        return len(value) <= 50
    return False


def _boundary_score(plan: _Plan, value: Value) -> int:
    """Prefer examples that exercise boundary values (empty/zero/negative/bool)."""
    lang = plan.lang
    if lang == "int":
        return 2 if value == 0 else (1 if value < 0 else 0)
    if lang == "str":
        return 2 if value == "" else 0
    if not value:
        return 3
    score = 0
    if lang == "blist":
        if any(v is True for v in value):
            score += 1
        if any(v is False for v in value):
            score += 1
    elif lang == "ilist":
        for v in value:
            if isinstance(v, int) and not isinstance(v, bool):
                if v < 0:
                    score += 2
                if v == 0:
                    score += 1
    elif lang == "slist":
        for v in value:
            if v == "":
                score += 2
    return score


def _compile_reference(source: str) -> Callable[[Value], Value]:
    """Compile reference source and return its single top-level function."""
    namespace: dict[str, Any] = {}
    exec(compile(source, "<nl-reference>", "exec"), namespace)
    functions = [value for key, value in namespace.items()
                 if callable(value) and not key.startswith("__")]
    if len(functions) != 1:
        raise ValueError(
            "reference source must define exactly one function, found "
            f"{[f.__name__ for f in functions]!r}")
    return functions[0]


def _reference_name(pattern: str) -> str:
    """Name for the generated reference function (never shadows a builtin)."""
    name = _slug(pattern)
    if hasattr(builtins, name) or name == "x":
        name = name + "_ref"
    return name


def _bucket_tags(plan: _Plan, value: Value) -> tuple[str, ...]:
    """Informative feature tags used to spread visible examples."""
    lang = plan.lang
    tags: list[str] = []
    if lang == "int":
        if value == 0:
            tags.append("zero")
        elif value < 0:
            tags.append("neg_small" if value >= -3 else "neg_big")
        else:
            tags.append("pos_small" if value <= 2 else "pos_big")
        tags.append("even" if value % 2 == 0 else "odd")
    elif lang == "str":
        if value == "":
            tags.append("empty")
        else:
            tags.append("one" if len(value) == 1 else
                        "long" if len(value) >= 5 else "short")
            if value == value[::-1]:
                tags.append("palindrome")
            else:
                tags.append("nonpalindrome")
            has_upper = any(ch.isupper() for ch in value)
            has_lower = any(ch.islower() for ch in value)
            if has_upper and has_lower:
                tags.append("mixedcase")
            if has_upper:
                tags.append("has_upper")
            if has_lower:
                tags.append("has_lower")
    else:
        if not value:
            tags.append("empty")
        else:
            tags.append("singleton" if len(value) == 1 else
                        "long" if len(value) >= 4 else "short")
            if lang == "ilist":
                if any(v < 0 for v in value):
                    tags.append("has_negative")
                if any(v == 0 for v in value):
                    tags.append("has_zero")
                if any(v > 0 for v in value):
                    tags.append("has_positive")
                if all(v >= 0 for v in value):
                    tags.append("all_nonnegative")
                if len(set(value)) < len(value):
                    tags.append("duplicates")
            elif lang == "blist":
                if all(value):
                    tags.append("all_true")
                if not any(value):
                    tags.append("all_false")
                if any(value) and not all(value):
                    tags.append("mixed")
            elif lang == "slist":
                if any(v == "" for v in value):
                    tags.append("has_empty_string")
                if any(any(ch.isupper() for ch in v) for v in value):
                    tags.append("has_uppercase")
                if any(any(ch.islower() for ch in v) for v in value):
                    tags.append("has_lowercase")
                if any(len(v) >= 4 for v in value):
                    tags.append("has_long_word")
                if len({len(v) for v in value}) >= 2:
                    tags.append("mixed_lengths")
    return tuple(tags)


def _generate_examples(plan: _Plan, reference_src: str
                       ) -> Optional[tuple[tuple[tuple[Value, Value], ...],
                                           tuple[tuple[Value, Value], ...]]]:
    """Derive 8 visible + 4 holdout examples from the reference function."""
    try:
        reference = _compile_reference(reference_src)
    except Exception:
        return None
    pool = _BASE_POOLS[_plan_input(plan)]
    rng = random.Random(_stable_seed(_plan_pattern(plan)))
    pairs: list[tuple[Value, Value]] = []
    seen_inputs: set[str] = set()
    for value in pool:
        key = _value_key(value)
        if key in seen_inputs:
            continue
        seen_inputs.add(key)
        try:
            output = reference(value)
        except Exception:
            continue
        if not _output_ok(output):
            continue
        pairs.append((value, output))
    if len(pairs) < N_VISIBLE + N_HOLDOUT:
        return None

    required = 2 if _plan_output(plan) is BOOL else 3
    chosen: list[tuple[Value, Value]] = []
    seen_outputs: set[str] = set()
    for pair in pairs:
        key = _value_key(pair[1])
        if key in seen_outputs:
            continue
        chosen.append(pair)
        seen_outputs.add(key)
        if len(seen_outputs) >= required:
            break
    if len(seen_outputs) < required:
        return None

    # Structural transforms need at least two examples where output != input;
    # otherwise the search could mistake them for a do-nothing pipeline.
    if _plan_output(plan) is not BOOL:
        non_identity = sum(1 for x, y in chosen if _value_key(y) != _value_key(x))
        for pair in pairs:
            if non_identity >= 2:
                break
            if pair in chosen:
                continue
            if _value_key(pair[1]) != _value_key(pair[0]):
                chosen.append(pair)
                non_identity += 1

    rest = [pair for pair in pairs if pair not in chosen]
    rng.shuffle(rest)
    visible = list(chosen)
    covered: set[str] = set()
    for pair in visible:
        covered.update(_bucket_tags(plan, pair[0]))
    index = 0
    # Spread the visible set across informative input buckets: the cheapest
    # program matching the visible examples must not coincide with a wrong
    # program that happens to agree on a narrow slice of inputs.
    while index < len(rest) and len(visible) < N_VISIBLE:
        pair = rest[index]
        index += 1
        tags = set(_bucket_tags(plan, pair[0]))
        if tags - covered:
            visible.append(pair)
            covered.update(tags)
    # Boolean targets need both outcomes twice so truthiness shortcuts fail.
    if _plan_output(plan) is BOOL:
        for want in (False, True):
            have = sum(1 for _, output in visible if output is want)
            for pair in pairs:
                if have >= 2 or len(visible) >= N_VISIBLE:
                    break
                if pair in visible or pair[1] is not want:
                    continue
                visible.append(pair)
                have += 1
    # Fill remaining slots, preferring boundary cases (empty/zero/negative).
    leftover = [pair for pair in rest if pair not in visible]
    leftover.sort(key=lambda pair: -_boundary_score(plan, pair[0]))
    for pair in leftover:
        if len(visible) >= N_VISIBLE:
            break
        visible.append(pair)
    if len(visible) < N_VISIBLE:
        return None

    remaining = [pair for pair in pairs if pair not in visible]
    rng.shuffle(remaining)
    holdout: list[tuple[Value, Value]] = []
    holdout_outputs: set[str] = set()
    for pair in remaining:
        key = _value_key(pair[1])
        if key in holdout_outputs:
            continue
        holdout.append(pair)
        holdout_outputs.add(key)
        if len(holdout) >= N_HOLDOUT:
            break
    for pair in remaining:
        if len(holdout) >= N_HOLDOUT:
            break
        if pair not in holdout:
            holdout.append(pair)
    if len(holdout) < N_HOLDOUT:
        return None
    return tuple(visible[:N_VISIBLE]), tuple(holdout[:N_HOLDOUT])


# ------------------------------------------------------------ task assembly
def _slug(name: str) -> str:
    slug = re.sub(r"[^0-9a-z_]+", "_", str(name).lower()).strip("_")
    if not slug:
        slug = "nl_task"
    if not slug[0].isalpha():
        slug = "nl_" + slug
    return slug


def _describe(text: str, pattern: str) -> str:
    cleaned = " ".join(str(text or "").split()).strip().rstrip(".")
    if not cleaned:
        return pattern.replace("_", " ")
    return cleaned[0].upper() + cleaned[1:] + "."


def _build_nltask(text: str, plan: _Plan) -> Optional[NLTask]:
    """Materialise one plan into an NLTask (examples only, no synthesis)."""
    try:
        pattern = _plan_pattern(plan)
        reference_src = _render_reference(plan, _reference_name(pattern))
        generated = _generate_examples(plan, reference_src)
    except Exception:
        return None
    if generated is None:
        return None
    examples, holdout = generated
    return NLTask(
        text=str(text).strip(),
        name=pattern,
        input_type=_plan_input(plan),
        output_type=_plan_output(plan),
        description=_describe(text, pattern),
        examples=examples,
        holdout=holdout,
        reference_src=reference_src,
        pattern=pattern,
    )


def _solve_nltask(nl: NLTask, max_cost: int, budget: float,
                  max_candidates: Optional[int] = None) -> Optional[Lam]:
    """Run the PRAXIS synthesizer on an NLTask; return the verified program."""
    problem = Problem(
        name=nl.name,
        input_type=nl.input_type,
        output_type=nl.output_type,
        examples=nl.examples,
        holdout=nl.holdout,
        family="nl",
        depth=0,
        meta={"pattern": nl.pattern, "text": nl.text},
    )
    result = synthesize(problem, max_cost=max_cost, time_budget=budget,
                        max_candidates=max_candidates)
    if result is None:
        return None
    if not verify_program(result.program, nl.holdout):
        return None
    return result.program


# -------------------------------------------------------------- public API
#: Example descriptions that parse and are solvable by the PRAXIS engine.
#: One canonical phrase per grammar pattern; variants are accepted too.
_SUPPORTED_PHRASES: tuple[str, ...] = (
    "double every element",
    "add one to each element",
    "negate all numbers",
    "only even numbers",
    "keep the positives",
    "sort and reverse",
    "first 3",
    "drop the first 2",
    "sum of the numbers",
    "sum of squares",
    "sum of the positive numbers",
    "are all numbers even",
    "is any number negative",
    "count the positives",
    "count the numbers",
    "largest number",
    "uppercase",
    "lowercase",
    "reverse the text",
    "length of the text",
    "is a palindrome",
    "length of the reversed text",
    "reverse the words",
    "uppercase every word",
    "sum of word lengths",
    "longest word length",
    "double plus one",
    "absolute value",
    "clamp at zero",
    "count the trues",
    "are all true",
    "sum of the negative numbers",
    "total of the numbers",
    "add up the numbers",
    "count the odd numbers",
    "are all numbers positive",
    "are any numbers positive",
    "is every number negative",
    "sort the numbers",
    "reverse the list",
    "double the numbers",
    "increment every element",
    "negate every number",
    "square every element",
    "absolute value of every number",
    "keep the even numbers",
    "keep only the positive numbers",
    "uppercase the text",
    "make the text uppercase",
    "lowercase the text",
    "reverse the string",
    "length of the string",
    "is the text empty",
    "is it empty",
    "reverse every word",
    "sort the words",
    "reverse the word list",
    "shortest word length",
    "double the number",
    "increment the number",
    "negate the number",
    "square the number",
    "absolute value of the number",
    "is the number even",
    "is the number positive",
    "is the number negative",
    "is it zero",
    "smallest number",
    "minimum number",
    "maximum number",
    "are all false",
    "count the false values",
    "triple every element",
    "decrement every element",
    "triple the number",
    "decrement the number",
    "is the number odd",
    "remove the negatives",
    "drop the negative numbers",
    "remove the odd numbers",
    "last 3 numbers",
    "last 2 elements",
    "take the last 1",
    "keep the last 2",
    "is any true",
)


def supported_phrases() -> list[str]:
    """Example English phrases that the parser accepts and the engine solves."""
    return list(_SUPPORTED_PHRASES)


def _norm_phrase(text: str) -> str:
    return " ".join(str(text).lower().strip(" ?.!,\t\n").split())


def suggest_phrases(text: str, k: int = 3) -> list[str]:
    """Closest supported phrasings when the grammar does not match.

    The grammar is exact, so a natural variant ("reverse a list" instead of
    "reverse the list") otherwise dead-ends.  This is a suggestion only; the
    caller must not run it automatically.
    """
    from difflib import SequenceMatcher

    phrases = supported_phrases()
    lookup = {_norm_phrase(p): p for p in phrases}
    query = _norm_phrase(text)
    scored = sorted(
        ((SequenceMatcher(None, query, key).ratio(), key)
         for key in lookup),
        reverse=True,
    )
    # Below 0.55 the "match" is noise (an unrelated request); return nothing
    # so the UI can show a few canonical examples instead.
    return [lookup[key] for ratio, key in scored[:k] if ratio >= 0.65]


def parse(text: str) -> Optional[NLTask]:
    """Parse an English description into a solvable NLTask, or return None.

    A phrase parses only if the grammar recognises it *and*
    praxis.search.synthesize finds a program that passes the generated holdout
    examples within the default (cost 7, 3 s) budget.  This guarantees the UI
    never advertises a task the engine cannot actually solve.
    """
    plan = _parse_plan(text)
    if plan is None:
        return None
    nl = _build_nltask(text, plan)
    if nl is None:
        return None
    program = _solve_nltask(nl, DEFAULT_MAX_COST, DEFAULT_BUDGET)
    if program is None:
        return None
    return nl


def solve_text(text: str, max_cost: int = DEFAULT_MAX_COST,
               budget: float = DEFAULT_BUDGET,
               max_candidates: Optional[int] = None
               ) -> tuple[Optional[Lam], Optional[NLTask], float]:
    """Parse an English description and synthesize a program for it.

    Returns (program, nl_task, elapsed_seconds).  On unsupported or unsolvable
    text the program is None; the NLTask is still returned when the grammar
    understood the text (so a caller can show the examples), and None when it
    did not.  The elapsed time is always measured.  max_candidates, when
    given, bounds the search by candidate count instead of wall-clock time;
    that is what makes an evaluation reproducible on a loaded machine.
    """
    started = time.perf_counter()
    plan = _parse_plan(text)
    if plan is None:
        return None, None, time.perf_counter() - started
    nl = _build_nltask(text, plan)
    if nl is None:
        return None, None, time.perf_counter() - started
    program = _solve_nltask(nl, max_cost, budget, max_candidates)
    return program, nl, time.perf_counter() - started


def to_task(nl: NLTask) -> Task:
    """Wrap an NLTask as a praxis.tasks.Task (usable with learner.solve)."""
    if not isinstance(nl, NLTask):
        raise TypeError(f"to_task expects an NLTask, got {type(nl).__name__}")
    return Task(
        tid=f"nl-{nl.name}",
        family="nl",
        depth=0,
        input_type=nl.input_type,
        output_type=nl.output_type,
        examples=tuple(nl.examples),
        holdout=tuple(nl.holdout),
        chain=(nl.pattern,),
        seed=_stable_seed(nl.pattern),
    )
