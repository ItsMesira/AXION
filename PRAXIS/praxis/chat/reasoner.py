"""Execute a request: a fresh task or a typed pipeline stage.

This is the engine boundary of the chat layer. Since E3b it is an adapter
over praxis.lang: the language parser is tried after the legacy grammar and
learned language memory, and lang.understand() supplies refusals and
clarification questions for the chat voice.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Optional

from praxis import lang, nl
from praxis.interp import EvalError, run_program
from praxis.types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type

from . import context as ctx
from .types import PipelineStep

MAX_COST = 7


@dataclass(frozen=True)
class LanguageTask:
    """A task-like view of a praxis.lang meaning, for the W1 session code."""

    pattern: str
    input_type: Type
    output_type: Type
    text: str
    reference_src: str = ""
    holdout: tuple = ()
    examples: tuple = ()


def _sample_examples(input_type: Type) -> tuple:
    table = {
        INT: ((3, None),),
        STR: (("abc", None),),
        LIST_INT: (([1, 2, 3], None),),
        LIST_STR: ((["a", "bb"], None),),
        LIST_BOOL: (([True, False], None),),
        BOOL: ((True, None),),
    }
    return table.get(input_type, ((3, None),))


class Reasoner:
    """The engine boundary of the chat layer.

    memory_path, when given, is a LanguageMemory JSON so learned paraphrases
    resolve.  max_candidates bounds synthesis by candidate count instead of
    wall-clock time, which keeps a chat turn reproducible.  The E3b language
    adapter is the last solver before the turn is declined.
    """

    def __init__(self, memory_path=None, *, max_candidates: int = 500_000,
                 budget: float = 8.0) -> None:
        self.memory = None
        if memory_path is not None:
            from praxis.paraphrase import LanguageMemory
            self.memory = LanguageMemory(memory_path)
        self.max_candidates = max_candidates
        self.budget = budget
        self.last_understanding = None

    def understand(self, text: str):
        """The language-layer decision for one utterance (E3b adapter)."""
        self.last_understanding = lang.understand(text)
        return self.last_understanding

    def solve_text(self, text: str):
        """Return (program, task, elapsed, method) for a full request.

        method is "grammar" when the built-in parser solved it, "memory" when a
        learned paraphrase was needed, and "language" when the E3 parser did.
        """
        self.last_understanding = None
        started = time.perf_counter()
        program, task, _ = nl.solve_text(
            text, max_cost=MAX_COST, budget=self.budget,
            max_candidates=self.max_candidates)
        if program is not None:
            return program, task, time.perf_counter() - started, "grammar"
        if self.memory is not None:
            program, learned_task, _ = self.memory.solve_text(
                text, max_cost=MAX_COST, budget=self.budget,
                max_candidates=self.max_candidates)
            if program is not None:
                return (program, learned_task, time.perf_counter() - started,
                        "memory")
            if task is None:
                task = learned_task
        understanding = self.understand(text)
        if understanding.outcome == "solved":
            meaning = understanding.reading.meaning
            language_task = LanguageTask(
                pattern=meaning.pattern, input_type=meaning.in_ty,
                output_type=meaning.out_ty, text=text,
                examples=_sample_examples(meaning.in_ty))
            return (meaning.term, language_task,
                    time.perf_counter() - started, "language")
        return None, task, time.perf_counter() - started, ""

    def build_stage(self, kind: str, slots: dict,
                    canonical: str) -> Optional[PipelineStep]:
        program, task, _ = nl.solve_text(
            canonical, max_cost=MAX_COST, budget=self.budget,
            max_candidates=self.max_candidates)
        if program is None or task is None:
            return None
        return PipelineStep(label=ctx.label(kind, slots), program=program,
                            input_type=task.input_type,
                            output_type=task.output_type)

    @staticmethod
    def run(program, value) -> tuple[Any, str]:
        try:
            return run_program(program, value), ""
        except (EvalError, RecursionError) as exc:
            return None, str(exc)
