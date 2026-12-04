"""Execute a request: a fresh task or a typed pipeline stage."""
from __future__ import annotations

import time
from typing import Any, Optional

from praxis import nl
from praxis.interp import EvalError, run_program

from . import context as ctx
from .types import PipelineStep

MAX_COST = 7


class Reasoner:
    """The engine boundary of the chat layer.

    memory_path, when given, is a LanguageMemory JSON so learned paraphrases
    resolve.  max_candidates bounds synthesis by candidate count instead of
    wall-clock time, which keeps a chat turn reproducible.
    """

    def __init__(self, memory_path=None, *, max_candidates: int = 500_000,
                 budget: float = 8.0) -> None:
        self.memory = None
        if memory_path is not None:
            from praxis.paraphrase import LanguageMemory
            self.memory = LanguageMemory(memory_path)
        self.max_candidates = max_candidates
        self.budget = budget

    def solve_text(self, text: str):
        """Return (program, task, elapsed, method) for a full request.

        method is "grammar" when the built-in parser solved it and "memory"
        when a learned paraphrase was needed; the voice tells the user which.
        """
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
                return (program, learned_task,
                        time.perf_counter() - started, "memory")
            if task is None:
                task = learned_task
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
