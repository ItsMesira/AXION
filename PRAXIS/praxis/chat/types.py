"""Data contracts for the PRAXIS conversational layer.

The chat layer is a thin shell over the engine: it classifies a turn, resolves
context, calls the reasoner, and formats a Response.  It never prints and
never imports the GUI.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Intent:
    name: str            # solve | correct | explain | meta | teach | refuse | unknown
    confidence: float = 1.0
    slots: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TraceStep:
    kind: str            # parse | plan | context | search | execute | verify
    label: str
    detail: str = ""
    value: Any = None
    ok: bool = True


@dataclass(frozen=True)
class PipelineStep:
    """One executed stage of a conversation.

    program maps this step's input_type to its output_type.  A pipeline is
    executed left to right on a sample input so every answer is reproducible.
    """

    label: str
    program: Any
    input_type: Any
    output_type: Any


@dataclass(frozen=True)
class Turn:
    role: str            # user | assistant
    text: str
    intent: str = ""
    kind: str = ""
    pattern: str = ""
    ok: bool = False
    ts: float = 0.0


@dataclass(frozen=True)
class Response:
    text: str
    kind: str            # solved | clarified | refused | explained | meta | error
    intent: Intent
    trace: tuple[TraceStep, ...] = ()
    task: Any = None
    program: Any = None
    pipeline: tuple[PipelineStep, ...] = ()
    source: str = ""
    confidence: float = 0.0
