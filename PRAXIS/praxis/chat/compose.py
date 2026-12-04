"""Format Responses.  No business logic lives here."""
from __future__ import annotations

from typing import Any, Sequence


def short(value: Any, limit: int = 72) -> str:
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def solved(pipeline: Sequence[Any], sample_in: Any, sample_out: Any,
           elapsed: float, pattern: str = "") -> str:
    labels = " → ".join(step.label for step in pipeline)
    body = f"{labels}: {short(sample_in)} → {short(sample_out)}  ({elapsed:.2f}s)"
    if pattern:
        body += f"\npattern {pattern}"
    return body


def clarified(text: str, suggestions: Sequence[str],
              understood: str = "") -> str:
    if understood:
        return (f"I understood that as {understood}, but no program was found "
                "within the search budget. Try a smaller task, or rephrase.")
    intro = "Closest supported asks:" if suggestions else "Try one of these:"
    lines = [f"I don't parse that phrasing yet. {intro}"]
    lines += ["· " + item for item in suggestions]
    lines.append("You can also ask a follow-up such as \"now sum them\".")
    return "\n".join(lines)


def refused() -> str:
    return ("That is outside what I can do. I turn short English descriptions "
            "of data transformations into verified programs. I do not write "
            "prose, translate, browse, or answer world-knowledge questions.")


def explained(steps: Sequence[Any]) -> str:
    lines = ["Here is how the last answer was built:"]
    for step in steps:
        detail = f" — {step.detail}" if step.detail else ""
        lines.append(f"· {step.label}{detail}")
    return "\n".join(lines)


def meta(turns: int, rules: int, last_pattern: str, supported: int) -> str:
    parts = [f"{turns} turns", f"{rules} learned rules",
             f"{supported} supported asks"]
    if last_pattern:
        parts.append(f"last pattern {last_pattern}")
    return "PRAXIS chat: " + ", ".join(parts) + "."


def taught(message: str) -> str:
    return message
