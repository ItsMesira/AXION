"""Public API of the PRAXIS conversational layer.

Core modules never import this package; the GUI and CLI use only these names.
"""
from __future__ import annotations

from .session import ChatSession
from .types import Intent, PipelineStep, Response, TraceStep, Turn

__all__ = ["ChatSession", "Intent", "PipelineStep", "Response", "TraceStep",
           "Turn", "respond"]


def respond(text: str, *, session: ChatSession | None = None) -> Response:
    """One turn against a session (a fresh one when none is given)."""
    return (session or ChatSession.create()).respond(text)
