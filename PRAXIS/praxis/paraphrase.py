"""Learned paraphrase memory for PRAXIS's English front end.

The built-in grammar in praxis.nl is finite and hand-written, so a novel
phrasing ("flip the list") is rejected even when its meaning is obvious to a
person.  This module lets a correction teach the parser:

    memory = LanguageMemory("runs/language_memory.json")
    memory.teach("flip the list", "reverse the list")
    memory.parse("flip the numbers")        # now works

Learning is deliberately small and auditable.  A correction is aligned token
by token against a canonical phrase that the built-in grammar already parses
and that the synthesizer already solves.  Only *unknown* source spans (plus
article swaps such as a -> the) become rewrite rules: words the grammar
already understands are never redefined, and
every rule must survive the full execution loop before it is stored.  The
memory is a JSON file and is consulted only when the built-in grammar fails.

There is no model, no embedding and no pretraining in this path: the unit of
learning is a token substitution and the oracle is execution.  A learned rule
is context-free, so it can overgeneralise; verification proves that the
rewritten task is solvable, not that it matches an unstated intent.  That
limit is intentional and documented in docs/NL.md.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import tempfile
import time
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterator, Optional

from . import nl
from .library import (
    _term_from_json, _term_to_json, _type_from_json, _type_to_json,
)
from .nl import DEFAULT_BUDGET, DEFAULT_MAX_COST, NLTask
from .search import Problem, synthesize, verify_program
from .term import Lam
from .types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type

__all__ = [
    "Alias",
    "LanguageMemory",
    "ProgramRule",
    "Substitution",
    "TeachError",
    "TeachResult",
    "reserved_words",
    "SCHEMA_VERSION",
]

SCHEMA_VERSION = 1
MAX_SRC_TOKENS = 3
MAX_DST_TOKENS = 4
MAX_ENTRIES = 256
MAX_ALIASES = 128
MAX_PROGRAMS = 64
MIN_PROGRAM_EXAMPLES = 6
MAX_CANDIDATES = 24
MAX_TO_TRY = 8
MAX_EXAMPLES = 3
_MAX_NODES = 4000

#: Words that may be dropped or inserted freely by a correction.  They are
#: not semantics-bearing in this grammar, so no rewrite rule is needed.
_FILLER = frozenset(
    "the a an of to for from in on at with and".split()
)
#: Articles may be swapped freely; "reverse a list" is "reverse the list".
_ARTICLES = frozenset({"the", "a", "an"})

_RESERVED: Optional[frozenset[str]] = None


class TeachError(ValueError):
    """A correction could not be turned into a verified rewrite rule."""


# ------------------------------------------------------------------ data model
@dataclass(frozen=True)
class Substitution:
    """One learned token rewrite, e.g. ('flip',) -> ('reverse',)."""

    src: tuple[str, ...]
    dst: tuple[str, ...]
    count: int = 1
    examples: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.src or not self.dst:
            raise ValueError("a substitution needs non-empty src and dst")
        for token in self.src + self.dst:
            if not isinstance(token, str) or not token:
                raise ValueError("substitution tokens must be non-empty strings")
        if self.count < 1:
            raise ValueError("substitution count must be positive")
        for pair in self.examples:
            if (not isinstance(pair, tuple) or len(pair) != 2
                    or not all(isinstance(item, str) for item in pair)):
                raise ValueError(
                    "substitution examples must be (text, canonical) pairs"
                )

    def to_json(self) -> dict[str, Any]:
        return {
            "src": list(self.src),
            "dst": list(self.dst),
            "count": self.count,
            "examples": [list(pair) for pair in self.examples],
        }

    @classmethod
    def from_json(cls, obj: Any) -> "Substitution":
        if not isinstance(obj, dict):
            raise ValueError("each substitution must be an object")
        src, dst = obj.get("src"), obj.get("dst")
        count, examples = obj.get("count", 1), obj.get("examples", [])
        if not isinstance(src, list) or not isinstance(dst, list):
            raise ValueError("substitution src/dst must be lists")
        if len(src) > MAX_SRC_TOKENS or len(dst) > MAX_DST_TOKENS:
            raise ValueError("substitution is longer than the supported span")
        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("substitution count must be an integer")
        if not isinstance(examples, list):
            raise ValueError("substitution examples must be a list")
        pairs: list[tuple[str, str]] = []
        for item in examples:
            if (not isinstance(item, list) or len(item) != 2
                    or not all(isinstance(part, str) for part in item)):
                raise ValueError("substitution examples must be [text, canonical]")
            pairs.append((item[0], item[1]))
        return cls(tuple(src), tuple(dst), count, tuple(pairs))


@dataclass(frozen=True)
class Alias:
    """An exact phrase grounded to a canonical phrase by example execution."""

    text: tuple[str, ...]
    canonical: str
    count: int = 1
    examples: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.text or not all(
                isinstance(token, str) and token for token in self.text):
            raise ValueError("an alias needs a non-empty token list")
        if not isinstance(self.canonical, str) or not self.canonical.strip():
            raise ValueError("an alias needs a non-empty canonical phrase")
        if self.count < 1:
            raise ValueError("alias count must be positive")
        for pair in self.examples:
            if (not isinstance(pair, tuple) or len(pair) != 2
                    or not all(isinstance(item, str) for item in pair)):
                raise ValueError("alias examples must be (input, output) strings")

    def to_json(self) -> dict[str, Any]:
        return {
            "text": list(self.text),
            "canonical": self.canonical,
            "count": self.count,
            "examples": [list(pair) for pair in self.examples],
        }

    @classmethod
    def from_json(cls, obj: Any) -> "Alias":
        if not isinstance(obj, dict):
            raise ValueError("each alias must be an object")
        text, canonical = obj.get("text"), obj.get("canonical")
        count, examples = obj.get("count", 1), obj.get("examples", [])
        if not isinstance(text, list):
            raise ValueError("alias text must be a list")
        if not isinstance(canonical, str):
            raise ValueError("alias canonical must be a string")
        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("alias count must be an integer")
        if not isinstance(examples, list):
            raise ValueError("alias examples must be a list")
        pairs: list[tuple[str, str]] = []
        for item in examples:
            if (not isinstance(item, list) or len(item) != 2
                    or not all(isinstance(part, str) for part in item)):
                raise ValueError("alias examples must be [input, output]")
            pairs.append((item[0], item[1]))
        return cls(tuple(text), canonical, count, tuple(pairs))


@dataclass(frozen=True)
class ProgramRule:
    """A phrase bound to a program synthesized from demonstrations.

    Used when no built-in plan reproduces the examples.  The program is the
    meaning: it is stored with its types and examples, and replayed exactly
    for that phrase.
    """

    text: tuple[str, ...]
    program: Lam
    input_type: Type
    output_type: Type
    examples: tuple[tuple[Any, Any], ...]
    holdout: tuple[tuple[Any, Any], ...]
    pattern: str
    count: int = 1

    def __post_init__(self) -> None:
        if not self.text or not all(
                isinstance(token, str) and token for token in self.text):
            raise ValueError("a program rule needs a non-empty token list")
        if not isinstance(self.program, Lam) or len(self.program.params) != 1:
            raise ValueError("a learned program must be a unary Lam")
        if self.program.params[0] != self.input_type:
            raise ValueError("program parameter type does not match input_type")
        if not self.pattern:
            raise ValueError("a program rule needs a pattern name")
        if len(self.examples) < 2 or not self.holdout:
            raise ValueError("a program rule needs examples and a holdout")
        if self.count < 1:
            raise ValueError("program-rule count must be positive")

    def to_json(self) -> dict[str, Any]:
        return {
            "text": list(self.text),
            "program": _term_to_json(self.program),
            "input": _type_to_json(self.input_type),
            "output": _type_to_json(self.output_type),
            "examples": [[x, y] for x, y in self.examples],
            "holdout": [[x, y] for x, y in self.holdout],
            "pattern": self.pattern,
            "count": self.count,
        }

    @classmethod
    def from_json(cls, obj: Any) -> "ProgramRule":
        if not isinstance(obj, dict):
            raise ValueError("each program rule must be an object")
        text = obj.get("text")
        pattern = obj.get("pattern")
        count = obj.get("count", 1)
        if not isinstance(text, list) or not isinstance(pattern, str):
            raise ValueError("program rule text/pattern are invalid")
        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("program rule count must be an integer")
        program = _term_from_json(obj.get("program"))
        input_type = _type_from_json(obj.get("input"))
        output_type = _type_from_json(obj.get("output"))
        pairs = _json_pairs(obj.get("examples"), "examples")
        holdout = _json_pairs(obj.get("holdout"), "holdout")
        return cls(tuple(text), program, input_type, output_type,
                   pairs, holdout, pattern, count)


def _json_pairs(items: Any, label: str) -> tuple[tuple[Any, Any], ...]:
    if not isinstance(items, list):
        raise ValueError(f"program rule {label} must be a list")
    pairs: list[tuple[Any, Any]] = []
    for item in items:
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError(f"program rule {label} must be [input, output] pairs")
        pairs.append((item[0], item[1]))
    return tuple(pairs)


@dataclass(frozen=True)
class TeachResult:
    """What one successful correction added to the memory."""

    learned: tuple[Substitution, ...]
    rewritten: str
    task: NLTask
    alias: Optional[Alias] = None
    program_rule: Optional[ProgramRule] = None


# --------------------------------------------------------------- token helpers
def _tokens(text: str) -> tuple[str, ...]:
    return tuple(nl._normalize(text).split())


def _iter_patterns(value: Any) -> Iterator[re.Pattern[str]]:
    if isinstance(value, re.Pattern):
        yield value
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _iter_patterns(item)


def reserved_words() -> frozenset[str]:
    """Vocabulary the built-in grammar already understands.

    Learned rules may not rewrite any of these tokens, which keeps a
    correction from silently redefining a meaning the parser already has.
    The set is derived mechanically from the advertised phrases, the plural
    canonicalisation table, the lead-in prefixes and every regular expression
    in praxis.nl; it is cached after the first call.
    """
    global _RESERVED
    if _RESERVED is None:
        words: set[str] = set(_FILLER)
        for phrase in nl.supported_phrases():
            words.update(nl._normalize(phrase).split())
        words.update(nl._WORD_CANON)
        words.update(nl._WORD_CANON.values())
        for prefix in nl._LEAD_PREFIXES:
            words.update(nl._normalize(prefix).split())
        for name, value in vars(nl).items():
            if not name.startswith("_"):
                continue
            for pattern in _iter_patterns(value):
                words.update(re.findall(r"[a-z]{2,}", pattern.pattern))
        _RESERVED = frozenset(word for word in words if word)
    return _RESERVED


def _learnable(token: str) -> bool:
    return token.isalpha() and len(token) >= 2 and token not in reserved_words()


def _extract_substitutions(
    text_tokens: tuple[str, ...], canonical_tokens: tuple[str, ...]
) -> list[Substitution]:
    """Align a phrase with its canonical form and keep only clean rewrites."""
    matcher = SequenceMatcher(None, text_tokens, canonical_tokens, autojunk=False)
    subs: list[Substitution] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        src = tuple(text_tokens[i1:i2])
        dst = tuple(canonical_tokens[j1:j2])
        if tag == "replace":
            if len(src) > MAX_SRC_TOKENS or len(dst) > MAX_DST_TOKENS:
                raise TeachError(
                    "the correction rewrites too many tokens at once; "
                    "teach a smaller paraphrase"
                )
            if all(token in _ARTICLES for token in src):
                if not all(token in _ARTICLES for token in dst):
                    raise TeachError(
                        "an article cannot be rewritten into a content word"
                    )
            else:
                unknown = [token for token in src if not _learnable(token)]
                if unknown:
                    raise TeachError(
                        "refusing to redefine word(s) the grammar already "
                        "knows: " + ", ".join(unknown)
                    )
            subs.append(Substitution(src, dst))
        elif tag == "insert":
            if not set(dst) <= _FILLER:
                raise TeachError(
                    "the correction adds words; teach a reordering-free "
                    "paraphrase that only swaps vocabulary"
                )
        else:  # delete
            if not set(src) <= _FILLER:
                raise TeachError(
                    "the correction drops words; teach a reordering-free "
                    "paraphrase that only swaps vocabulary"
                )
    return subs


def _apply_substitutions(
    tokens: tuple[str, ...], subs: list[Substitution]
) -> tuple[str, ...]:
    """Apply substitutions to a token list (first match, longest first)."""
    out = list(tokens)
    for sub in sorted(subs, key=lambda item: (-len(item.src), item.src)):
        width = len(sub.src)
        for index in range(len(out) - width + 1):
            if tuple(out[index:index + width]) == sub.src:
                out[index:index + width] = sub.dst
                break
    return tuple(out)


def _retag(task: NLTask, original: str) -> NLTask:
    """Keep the plan and examples, but show the user's own phrasing."""
    return dataclasses.replace(
        task,
        text=original,
        description=nl._describe(original, task.pattern),
    )


# ---------------------------------------------------- plan inference by example
_PLAN_CATALOG: Optional[dict[tuple[str, str], tuple[Any, str]]] = None


def _normalise_value(value: Any) -> Any:
    """Turn tuples into lists so they compare with the DSL's list outputs."""
    if isinstance(value, (list, tuple)):
        return [_normalise_value(item) for item in value]
    return value


def _validate_examples(examples: Any) -> list[tuple[Any, Any]]:
    if not isinstance(examples, (list, tuple)) or len(examples) < 2:
        raise TeachError("at least two (input, output) examples are required")
    pairs: list[tuple[Any, Any]] = []
    for item in examples:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise TeachError("each example must be an (input, output) pair")
        pairs.append((_normalise_value(item[0]), _normalise_value(item[1])))
    return pairs


def _plan_catalog() -> dict[tuple[str, str], tuple[Any, str]]:
    """One canonical phrase per (language, plan) the built-in grammar supports."""
    global _PLAN_CATALOG
    if _PLAN_CATALOG is None:
        catalog: dict[tuple[str, str], tuple[Any, str]] = {}
        for phrase in nl.supported_phrases():
            plan = nl._parse_plan(phrase)
            if plan is None:
                continue
            key = (plan.lang, nl._plan_pattern(plan))
            catalog.setdefault(key, (plan, phrase))
        _PLAN_CATALOG = catalog
    return _PLAN_CATALOG


def _value_kind(value: Any) -> str:
    """PRAXIS language name inferred from one Python value."""
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, str):
        return "str"
    if isinstance(value, (list, tuple)):
        if not value:
            return "empty"
        kinds = {_value_kind(item) for item in value}
        if len(kinds) != 1:
            raise TeachError("example lists must be homogeneous")
        kind = kinds.pop()
        if kind == "int":
            return "ilist"
        if kind == "str":
            return "slist"
        if kind == "bool":
            return "blist"
        raise TeachError("only lists of int, str or bool are supported")
    raise TeachError(f"unsupported example value: {type(value).__name__}")


_TYPE_BY_KIND: dict[str, Type] = {
    "ilist": LIST_INT,
    "slist": LIST_STR,
    "blist": LIST_BOOL,
    "str": STR,
    "int": INT,
    "bool": BOOL,
}


def _infer_kind(values: list[Any], role: str = "input") -> str:
    kinds = {_value_kind(value) for value in values}
    kinds.discard("empty")
    if len(kinds) != 1:
        raise TeachError(
            f"the {role} examples must share one type; add a non-empty, "
            "well-typed example"
        )
    kind = kinds.pop()
    if kind not in _TYPE_BY_KIND:
        raise TeachError(f"unsupported {role} type: {kind}")
    return kind


def _infer_input_lang(values: list[Any]) -> str:
    kind = _infer_kind(values, "input")
    if kind == "bool":
        raise TeachError("no built-in plan takes a Bool input")
    return kind


def _infer_output_type(values: list[Any]) -> Type:
    return _TYPE_BY_KIND[_infer_kind(values, "output")]


def _strict_eq(left: Any, right: Any) -> bool:
    """Equality that does not confuse bool with int (True == 1)."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, list) and isinstance(right, list):
        return (len(left) == len(right)
                and all(_strict_eq(a, b) for a, b in zip(left, right)))
    if type(left) is not type(right):
        return False
    return left == right


def _evaluate_plan(plan: Any, pairs: list[tuple[Any, Any]]) -> bool:
    source = nl._render_reference(plan, "reference")
    namespace: dict[str, Any] = {}
    try:
        exec(compile(source, "<learned-plan>", "exec"), namespace)
        reference = namespace["reference"]
        for value, expected in pairs:
            if not _strict_eq(reference(value), expected):
                return False
    except Exception:
        return False
    return True


def _matching_plans(
    input_lang: str, pairs: list[tuple[Any, Any]]
) -> list[tuple[str, str, Any]]:
    """Every (pattern, canonical phrase, plan) that reproduces the examples."""
    matches: list[tuple[str, str, Any]] = []
    for (lang, pattern), (plan, phrase) in _plan_catalog().items():
        if lang != input_lang:
            continue
        if _evaluate_plan(plan, pairs):
            matches.append((pattern, phrase, plan))
    return matches


def _match_plan(input_lang: str,
                pairs: list[tuple[Any, Any]]) -> tuple[Any, str]:
    """Return the unique (plan, canonical phrase) that fits the examples."""
    matches = _matching_plans(input_lang, pairs)
    if not matches:
        raise TeachError(
            "no built-in plan matches these examples; add more examples, "
            "teach with --as a supported phrase, or extend the grammar"
        )
    if len(matches) > 1:
        labelled = ", ".join(
            f"{pattern} ({phrase!r})" for pattern, phrase, _plan in sorted(matches)
        )
        raise TeachError(
            "the examples are ambiguous between: " + labelled
            + "; add a discriminating example or use --as"
        )
    pattern, phrase, plan = matches[0]
    return plan, phrase


def _program_pattern(text: str, program: Lam) -> str:
    """Stable task name for a program learned from demonstrations."""
    blob = json.dumps(_term_to_json(program), sort_keys=True)
    digest = hashlib.sha1(f"{text}|{blob}".encode("utf-8")).hexdigest()
    return "learned_" + digest[:8]


def _task_from_rule(rule: ProgramRule, text: str) -> NLTask:
    from .codegen import program_to_source
    return NLTask(
        text=str(text).strip(),
        name=rule.pattern,
        input_type=rule.input_type,
        output_type=rule.output_type,
        description=nl._describe(text, rule.pattern),
        examples=rule.examples,
        holdout=rule.holdout,
        reference_src=program_to_source(rule.program),
        pattern=rule.pattern,
    )


# -------------------------------------------------------------------- memory
class LanguageMemory:
    """A persistent set of learned token rewrites, consulted after the grammar.

    Parameters
    ----------
    path:
        JSON file to load and (on teach) save.  None keeps the memory in RAM
        only, which is what tests and experiments should use.

    A file that exists but cannot be read or validated raises ValueError;
    the memory never silently discards a corrupted state.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._entries: list[Substitution] = []
        self._aliases: list[Alias] = []
        self._programs: list[ProgramRule] = []
        if self.path is not None and self.path.exists():
            self._load()

    # ------------------------------------------------------------ persistence
    def _load(self) -> None:
        assert self.path is not None
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ValueError(
                f"cannot read language memory {self.path}: {exc}"
            ) from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"language memory {self.path} is not valid JSON: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise ValueError(f"language memory {self.path} must be a JSON object")
        if data.get("version") != SCHEMA_VERSION:
            raise ValueError(
                f"unsupported language-memory version in {self.path}: "
                f"{data.get('version')!r}"
            )
        items = data.get("substitutions")
        if not isinstance(items, list):
            raise ValueError(
                f"language memory {self.path} must contain a substitutions list"
            )
        entries = [Substitution.from_json(item) for item in items]
        seen: set[tuple[tuple[str, ...], tuple[str, ...]]] = set()
        for entry in entries:
            key = (entry.src, entry.dst)
            if key in seen:
                raise ValueError(
                    f"duplicate substitution in language memory {self.path}"
                )
            seen.add(key)
        alias_items = data.get("aliases", [])
        if not isinstance(alias_items, list):
            raise ValueError(
                f"language memory {self.path} aliases must be a list"
            )
        aliases = [Alias.from_json(item) for item in alias_items]
        seen_text: set[tuple[str, ...]] = set()
        for alias in aliases:
            if alias.text in seen_text:
                raise ValueError(
                    f"duplicate alias in language memory {self.path}"
                )
            seen_text.add(alias.text)
        program_items = data.get("programs", [])
        if not isinstance(program_items, list):
            raise ValueError(
                f"language memory {self.path} programs must be a list"
            )
        try:
            programs = [ProgramRule.from_json(item) for item in program_items]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(
                f"invalid program rule in language memory {self.path}: {exc}"
            ) from exc
        seen_program_text: set[tuple[str, ...]] = set()
        for program in programs:
            if program.text in seen_program_text:
                raise ValueError(
                    f"duplicate program rule in language memory {self.path}"
                )
            seen_program_text.add(program.text)
        self._entries = entries
        self._aliases = aliases
        self._programs = programs

    def save(self) -> None:
        """Write the memory atomically (temp file + os.replace)."""
        if self.path is None:
            raise ValueError(
                "this language memory has no path; construct it with one to save"
            )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": SCHEMA_VERSION,
            "substitutions": [entry.to_json() for entry in self._entries],
            "aliases": [alias.to_json() for alias in self._aliases],
            "programs": [rule.to_json() for rule in self._programs],
        }
        fd, tmp = tempfile.mkstemp(
            prefix=".language-memory-", suffix=".json",
            dir=str(self.path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    # --------------------------------------------------------------- teaching
    def teach(self, text: str, canonical: str) -> TeachResult:
        """Learn text as a paraphrase of canonical.

        canonical must be understood by the built-in grammar and solved by
        the synthesizer.  The correction is accepted only if the induced
        rewrite also solves; otherwise it is rolled back and TeachError is
        raised.
        """
        raw = " ".join(str(text or "").split()).strip()
        canon = " ".join(str(canonical or "").split()).strip()
        if not raw or not canon:
            raise TeachError("both the phrase and its canonical form are required")
        if nl._normalize(raw) == nl._normalize(canon):
            raise TeachError("the phrase and its canonical form are identical")
        if nl.parse(raw) is not None:
            raise TeachError("this phrase is already supported by the built-in grammar")

        canonical_task = nl.parse(canon)
        if canonical_task is None:
            raise TeachError(
                "the canonical form is not supported and solvable by the "
                "built-in grammar; choose a phrase from the supported list"
            )

        text_tokens = _tokens(raw)
        canonical_tokens = _tokens(canon)
        if not text_tokens or not canonical_tokens:
            raise TeachError("the phrase is empty after normalisation")

        subs = _extract_substitutions(text_tokens, canonical_tokens)
        if not subs:
            raise TeachError(
                "no learnable substitution: the sentences differ only by "
                "filler words or word order"
            )
        rewritten = " ".join(_apply_substitutions(text_tokens, subs))
        if nl._parse_plan(rewritten) is None:
            raise TeachError(
                f"the induced rewrite {rewritten!r} is not grammatical; "
                "teach a reordering-free paraphrase"
            )

        backup = list(self._entries)
        try:
            for sub in subs:
                self._add(sub, raw, canon)
            task = self.parse(raw)
            if task is None:
                raise TeachError(
                    "the taught paraphrase still does not solve; correction rejected"
                )
            if self.path is not None:
                self.save()
        except Exception:
            self._entries = backup
            raise
        return TeachResult(tuple(subs), rewritten, task)

    def teach_examples(self, text: str,
                       examples: list[tuple[Any, Any]], *,
                       max_cost: int = 8,
                       budget: float = 5.0) -> TeachResult:
        """Learn text by demonstration: examples select one built-in plan.

        Every (input, output) pair is executed against each supported plan of
        the inferred input type.  Exactly one plan must fit; otherwise the
        correction is rejected as ambiguous or unknown.  The exact phrase is
        stored as an alias to that plan's canonical phrase, and safe token
        substitutions are derived when possible so the meaning generalizes
        to new slots.
        """
        raw = " ".join(str(text or "").split()).strip()
        if not raw:
            raise TeachError("the phrase is required")
        if nl.parse(raw) is not None:
            raise TeachError("this phrase is already supported by the built-in grammar")
        pairs = _validate_examples(examples)
        input_kind = _infer_kind([value for value, _ in pairs], "input")
        if input_kind == "bool":
            matches: list[tuple[str, str, Any]] = []
        else:
            matches = _matching_plans(input_kind, pairs)
        if not matches:
            if len(pairs) >= MIN_PROGRAM_EXAMPLES:
                return self.teach_program(
                    raw, pairs, max_cost=max_cost, budget=budget
                )
            raise TeachError(
                "no built-in plan matches these examples; give at least "
                f"{MIN_PROGRAM_EXAMPLES} examples to synthesize a new program, "
                "or use --as a supported phrase"
            )
        if len(matches) > 1:
            labelled = ", ".join(
                f"{pattern} ({phrase!r})"
                for pattern, phrase, _plan in sorted(matches)
            )
            raise TeachError(
                "the examples are ambiguous between: " + labelled
                + "; add a discriminating example or use --as"
            )
        _pattern, canonical, _plan = matches[0]

        backup_entries = list(self._entries)
        backup_aliases = list(self._aliases)
        provenance = tuple(
            (repr(value), repr(expected)) for value, expected in pairs
        )[:MAX_EXAMPLES]
        subs: list[Substitution] = []
        try:
            self._add_alias(raw, canonical, provenance)
            try:
                subs = _extract_substitutions(_tokens(raw), _tokens(canonical))
            except TeachError:
                subs = []
            if subs:
                rewritten = " ".join(_apply_substitutions(_tokens(raw), subs))
                if nl._parse_plan(rewritten) is None:
                    subs = []
            for sub in subs:
                self._add(sub, raw, canonical)
            task = self.parse(raw)
            if task is None:
                raise TeachError(
                    "the demonstrated paraphrase still does not solve; "
                    "correction rejected"
                )
            if self.path is not None:
                self.save()
            alias = self._lookup_alias(raw)
            assert alias is not None
            return TeachResult(tuple(subs), canonical, task, alias=alias)
        except Exception:
            self._entries = backup_entries
            self._aliases = backup_aliases
            raise


    def teach_program(self, text: str, examples: list[tuple[Any, Any]],
                      *, max_cost: int = 8,
                      budget: float = 5.0) -> TeachResult:
        """Synthesize a new program from demonstrations and bind the phrase.

        This is the open-ended path: when no built-in plan reproduces the
        examples, the synthesizer searches for a program, part of the examples
        is held out to check generalization, and the resulting term is stored
        with its types.  The phrase is then replayed exactly.
        """
        raw = " ".join(str(text or "").split()).strip()
        if not raw:
            raise TeachError("the phrase is required")
        if nl.parse(raw) is not None:
            raise TeachError("this phrase is already supported by the built-in grammar")
        pairs = _validate_examples(examples)
        if len(pairs) < MIN_PROGRAM_EXAMPLES:
            raise TeachError(
                f"open-ended learning needs at least {MIN_PROGRAM_EXAMPLES} "
                "examples so part of the behaviour can be held out"
            )
        input_type = _TYPE_BY_KIND[_infer_kind(
            [value for value, _ in pairs], "input")]
        output_type = _infer_output_type([expected for _, expected in pairs])
        holdout_n = 2 if len(pairs) < 10 else 4
        visible = tuple(pairs[:-holdout_n])
        holdout = tuple(pairs[-holdout_n:])
        problem = Problem(
            name=raw,
            input_type=input_type,
            output_type=output_type,
            examples=visible,
            holdout=holdout,
            family="learned",
            depth=0,
            meta={"text": raw},
        )
        result = synthesize(problem, max_cost=max_cost, time_budget=budget)
        if result is None:
            raise TeachError(
                "could not synthesize a program for these examples within "
                f"cost {max_cost} and {budget:.1f}s"
            )
        program = result.program
        if not verify_program(program, pairs):
            raise TeachError(
                "the synthesized program did not reproduce every example"
            )
        rule = ProgramRule(
            _tokens(raw), program, input_type, output_type,
            visible, holdout, _program_pattern(raw, program),
        )
        backup = list(self._programs)
        try:
            self._add_program(rule)
            if self.path is not None:
                self.save()
        except Exception:
            self._programs = backup
            raise
        stored = self._lookup_program(raw)
        assert stored is not None
        return TeachResult((), raw, _task_from_rule(stored, raw),
                           program_rule=stored)

    def _add_program(self, rule: ProgramRule) -> None:
        for index, existing in enumerate(self._programs):
            if existing.text == rule.text:
                same_program = (
                    _term_to_json(existing.program)
                    == _term_to_json(rule.program)
                )
                if (not same_program
                        or existing.input_type != rule.input_type
                        or existing.output_type != rule.output_type):
                    raise TeachError(
                        "this phrase is already bound to a different learned "
                        "program"
                    )
                merged = (existing.examples + rule.examples)[:16]
                self._programs[index] = dataclasses.replace(
                    existing, count=existing.count + 1, examples=merged
                )
                return
        if len(self._programs) >= MAX_PROGRAMS:
            raise TeachError(
                f"language memory is full ({MAX_PROGRAMS} programs)"
            )
        self._programs.append(rule)

    def _add_alias(self, text: str, canonical: str,
                   examples: tuple[tuple[str, str], ...]) -> None:
        key = _tokens(text)
        for index, alias in enumerate(self._aliases):
            if alias.text == key:
                if alias.canonical != canonical:
                    raise TeachError(
                        "this phrase is already grounded to "
                        f"{alias.canonical!r}"
                    )
                merged = (alias.examples + examples)[:MAX_EXAMPLES]
                self._aliases[index] = Alias(
                    alias.text, alias.canonical, alias.count + 1, merged
                )
                return
        if len(self._aliases) >= MAX_ALIASES:
            raise TeachError(
                f"language memory is full ({MAX_ALIASES} aliases)"
            )
        self._aliases.append(Alias(key, canonical, 1, examples))

    def _add(self, sub: Substitution, text: str, canonical: str) -> None:
        for index, entry in enumerate(self._entries):
            if entry.src == sub.src and entry.dst == sub.dst:
                examples = (entry.examples + ((text, canonical),))[:MAX_EXAMPLES]
                self._entries[index] = Substitution(
                    entry.src, entry.dst, entry.count + 1, examples
                )
                return
        if len(self._entries) >= MAX_ENTRIES:
            raise TeachError(
                f"language memory is full ({MAX_ENTRIES} substitutions)"
            )
        self._entries.append(
            Substitution(sub.src, sub.dst, 1, ((text, canonical),))
        )

    # ------------------------------------------------------------- inference
    def __len__(self) -> int:
        return len(self._entries)

    def substitutions(self) -> tuple[Substitution, ...]:
        return tuple(self._entries)

    def aliases(self) -> tuple[Alias, ...]:
        return tuple(self._aliases)

    def programs(self) -> tuple[ProgramRule, ...]:
        return tuple(self._programs)

    def _lookup_program(self, text: str) -> Optional[ProgramRule]:
        key = _tokens(text)
        for rule in self._programs:
            if rule.text == key:
                return rule
        return None

    def program_for(self, text: str) -> Optional[tuple[Lam, NLTask]]:
        """Return (stored program, task) for an exactly learned phrase."""
        rule = self._lookup_program(text)
        if rule is None:
            return None
        return rule.program, _task_from_rule(rule, str(text).strip())

    def _lookup_alias(self, text: str) -> Optional[Alias]:
        key = _tokens(text)
        for alias in self._aliases:
            if alias.text == key:
                return alias
        return None

    def examples(self) -> tuple[tuple[str, str], ...]:
        return tuple(pair for entry in self._entries for pair in entry.examples)

    def candidates(self, text: str) -> list[str]:
        """All grammatical rewrites of text allowed by the memory."""
        tokens = _tokens(text)
        if not tokens or not self._entries:
            return []
        by_first: dict[str, list[Substitution]] = {}
        for entry in self._entries:
            by_first.setdefault(entry.src[0], []).append(entry)
        for bucket in by_first.values():
            bucket.sort(key=lambda item: (-len(item.src), -item.count, item.dst))

        original = " ".join(tokens)
        found: dict[str, int] = {}
        nodes = 0

        def walk(index: int, out: list[str], score: int) -> None:
            nonlocal nodes
            nodes += 1
            if nodes > _MAX_NODES or len(found) >= MAX_CANDIDATES * 4:
                return
            if index == len(tokens):
                candidate = " ".join(out)
                if candidate != original:
                    found[candidate] = max(found.get(candidate, -1), score)
                return
            for entry in by_first.get(tokens[index], ()):
                width = len(entry.src)
                if tuple(tokens[index:index + width]) == entry.src:
                    walk(index + width, out + list(entry.dst),
                         score + entry.count)
            walk(index + 1, out + [tokens[index]], score)

        walk(0, [], 0)
        ordered = sorted(found.items(), key=lambda item: (-item[1], item[0]))
        return [candidate for candidate, _ in ordered[:MAX_CANDIDATES]]

    def resolve(self, text: str) -> tuple[Optional[NLTask], Optional[str]]:
        """Return (task, rewritten_text); rewritten_text is None if built-in."""
        original = str(text or "").strip()
        task = nl.parse(original)
        if task is not None:
            return task, None
        alias = self._lookup_alias(original)
        if alias is not None:
            alias_task = nl.parse(alias.canonical)
            if alias_task is not None:
                return _retag(alias_task, original), alias.canonical
        rule = self._lookup_program(original)
        if rule is not None:
            return _task_from_rule(rule, original), None
        for candidate in self.candidates(original)[:MAX_TO_TRY]:
            if nl._parse_plan(candidate) is None:
                continue
            candidate_task = nl.parse(candidate)
            if candidate_task is None:
                continue
            return _retag(candidate_task, original), candidate
        return None, None

    def parse(self, text: str) -> Optional[NLTask]:
        """Like praxis.nl.parse, with learned paraphrases as a fallback."""
        return self.resolve(text)[0]

    def solve_text(
        self,
        text: str,
        max_cost: int = DEFAULT_MAX_COST,
        budget: float = DEFAULT_BUDGET,
        max_candidates: Optional[int] = None,
    ) -> tuple[Optional[Any], Optional[NLTask], float]:
        """Like praxis.nl.solve_text, with learned paraphrases as a fallback.

        max_candidates is forwarded to every nl.solve_text call so a bounded
        evaluation stays deterministic.
        """
        started = time.perf_counter()
        original = str(text or "").strip()
        program, task, _ = nl.solve_text(
            original, max_cost=max_cost, budget=budget,
            max_candidates=max_candidates)
        if program is not None and task is not None:
            return program, task, time.perf_counter() - started
        alias = self._lookup_alias(original)
        if alias is not None:
            program, alias_task, _ = nl.solve_text(
                alias.canonical, max_cost=max_cost, budget=budget,
                max_candidates=max_candidates
            )
            if program is not None and alias_task is not None:
                return (
                    program,
                    _retag(alias_task, original),
                    time.perf_counter() - started,
                )
        rule = self._lookup_program(original)
        if rule is not None:
            return (
                rule.program,
                _task_from_rule(rule, original),
                time.perf_counter() - started,
            )
        for candidate in self.candidates(original)[:MAX_TO_TRY]:
            if nl._parse_plan(candidate) is None:
                continue
            program, candidate_task, _ = nl.solve_text(
                candidate, max_cost=max_cost, budget=budget,
                max_candidates=max_candidates
            )
            if program is None or candidate_task is None:
                continue
            return (
                program,
                _retag(candidate_task, original),
                time.perf_counter() - started,
            )
        return None, None, time.perf_counter() - started
