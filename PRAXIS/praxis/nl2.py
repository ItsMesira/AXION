"""nl2: the E1 English front end adapter.

Parses a sentence with praxis.lang into one typed executable term and returns
a task-like object compatible with the ECT arms. It never executes and never
looks at probes; verification is the caller's job.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from praxis.lang import parser as _parser


@dataclass(frozen=True)
class LangTask:
    pattern: str
    input_type: Any
    output_type: Any
    examples: tuple = ()


def parse_readings(text: str):
    return _parser.parse(text)


def solve_text(text: str, **_ignored):
    """Return (term, LangTask, elapsed); term is None when nothing parses."""
    started = time.perf_counter()
    readings = _parser.parse(text)
    elapsed = time.perf_counter() - started
    if not readings:
        return None, None, elapsed
    best = readings[0]
    task = LangTask(pattern=best.meaning.pattern,
                    input_type=best.meaning.in_ty,
                    output_type=best.meaning.out_ty)
    return best.meaning.term, task, elapsed


def is_supported(text: str) -> bool:
    return _parser.parse_best(text) is not None
