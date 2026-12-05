"""Learned English vocabulary for the E5 layer.

A correction teaches an unknown word as a verified substitution for a known
one ("flip means reverse"). The rule is admitted only when the rewritten
examples parse and execute correctly; it is stored with its evidence and a
schema version. This is typed by construction: the admitted rule is the
target word, whose lexical entries carry the concrete types, and the
verification executes those types on the examples.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from praxis.interp import EvalError, run_program

from . import lexicon, morph, parser

SCHEMA_VERSION = 1


class LearningError(ValueError):
    """A correction cannot be admitted (and nothing was stored)."""


def _builtin_words() -> set:
    return {word for entry in lexicon.entries() for word in entry.words}


class LanguageMemory:
    """Verified word substitutions learned from corrections."""

    def __init__(self, path=None) -> None:
        self.path = Path(path) if path is not None else None
        self.aliases: dict = {}
        if self.path is not None and self.path.is_file():
            self._load()

    # ------------------------------------------------------------ loading
    def _load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise LearningError("corrupt language memory: " + str(exc)) from exc
        if not isinstance(data, dict) or data.get("version") != SCHEMA_VERSION:
            raise LearningError("unsupported language-memory version")
        aliases = data.get("aliases")
        if not isinstance(aliases, dict):
            raise LearningError("language memory aliases must be an object")
        self.aliases = aliases

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": SCHEMA_VERSION, "aliases": self.aliases}
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(payload, indent=2) + chr(10), encoding="utf-8")
        os.replace(temp, self.path)

    # ------------------------------------------------------------ teaching
    def teach_alias(self, word: str, target: str, examples, *,
                    now: str | None = None) -> str:
        """Admit word -> target after executing every example.

        examples is a sequence of (sentence, probes) pairs where probes is a
        sequence of (input, expected) pairs. Raises LearningError when the
        correction cannot be verified; nothing is stored in that case.
        """
        word = " ".join(str(word or "").lower().split())
        target = " ".join(str(target or "").lower().split())
        if not word or " " in word:
            raise LearningError("the taught word must be one unknown token")
        if word in _builtin_words():
            raise LearningError("word is already known: " + word)
        target_tokens = morph.tokenize(target)
        if not target_tokens:
            raise LearningError("the target phrase is empty")
        if len(examples) < 1:
            raise LearningError("a correction needs at least one example")
        for sentence, probes in examples:
            sentence_tokens = morph.tokenize(sentence)
            if word not in sentence_tokens:
                raise LearningError("example does not use the taught word")
            if not probes:
                raise LearningError("every example needs probes")
            expanded = self._expand_tokens(sentence_tokens, word, target_tokens)
            reading = parser.parse_best(" ".join(expanded))
            if reading is None:
                raise LearningError("the rewritten example does not parse")
            for value, expected in probes:
                try:
                    got = run_program(reading.meaning.term, value)
                except (EvalError, RecursionError) as exc:
                    raise LearningError("the rewritten example failed: "
                                        + str(exc)) from exc
                if got != expected:
                    raise LearningError("the rewritten example is wrong")
        record = self.aliases.get(word, {"target": target, "count": 0,
                                           "examples": [], "created": ""})
        record["target"] = target
        record["count"] = int(record.get("count", 0)) + 1
        record["created"] = record.get("created") or (
            now or datetime.now().astimezone().isoformat(timespec="seconds"))
        record["examples"] = [{"sentence": sentence,
                               "probes": [[v, e] for v, e in probes]}
                              for sentence, probes in examples]
        self.aliases[word] = record
        self.save()
        return target

    # ------------------------------------------------------------ solving
    def _expand_tokens(self, tokens, word: str, target_tokens) -> list:
        out: list[str] = []
        for token in tokens:
            if token == word:
                out.extend(target_tokens)
            else:
                out.append(token)
        return out

    def expand(self, text: str) -> str:
        tokens = morph.tokenize(text)
        changed = True
        guard = 0
        while changed and guard < 4:
            changed = False
            guard += 1
            for word, record in self.aliases.items():
                if word in tokens:
                    tokens = self._expand_tokens(
                        tokens, word, morph.tokenize(record["target"]))
                    changed = True
        return " ".join(tokens)

    def solve_text(self, text: str):
        """Return the best reading after applying learned substitutions."""
        return parser.parse_best(self.expand(text))

    def lookup(self, word: str):
        return self.aliases.get(word)
