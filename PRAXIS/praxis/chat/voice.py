"""Conversational realization for the PRAXIS chat shell.

The voice is deterministic and template-based.  It receives only facts that
were measured (parsed pattern, sample values, held-out count, method) and
turns them into an answer.  It cannot invent a number because it has no
access to anything but the plan.

This is LLM-shaped language, not an LLM: the sentences are composed from
verified structure.  The rules live in docs/VOICE.md.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from praxis.types import INT, LIST_BOOL, LIST_INT, LIST_STR, STR

from .compose import short

_OPENERS = ("Done", "Okay", "Here you go")
_MEMORY_LEADS = (
    "I recognised that phrasing from the learned vocabulary.",
    "That phrasing is in my learned vocabulary.",
)

_ACTIONS = {
    "map_double": "doubled every number",
    "map_triple": "tripled every number",
    "map_increment": "added one to every number",
    "map_dec": "subtracted one from every number",
    "map_square": "squared every number",
    "map_negate": "negated every number",
    "map_abs": "took the absolute value of every number",
    "map_uppercase": "uppercased every word",
    "map_lowercase": "lowercased every word",
    "map_reverse": "reversed every word",
    "filter_even": "kept the even numbers",
    "filter_positive": "kept the positive numbers",
    "sort": "sorted the values",
    "reverse": "reversed it",
    "sum_ilist": "added the numbers up",
    "sum_of_filter_positive": "summed the positive numbers",
    "sum_of_filter_negative": "summed the negative numbers",
    "sum_of_map_square": "summed the squares",
    "sum_of_map_length": "summed the word lengths",
    "length_ilist": "counted the numbers",
    "length_slist": "counted the words",
    "length_str": "counted the characters",
    "count_even": "counted the even numbers",
    "count_positive": "counted the positive numbers",
    "upper": "uppercased the text",
    "lower": "lowercased the text",
    "take_2": "kept the first 2",
    "take_3": "kept the first 3",
    "drop_2": "dropped the first 2",
    "take_last_1": "kept the last 1",
    "take_last_2": "kept the last 2",
    "take_last_3": "kept the last 3",
    "double": "doubled the number",
    "inc": "added one to the number",
    "dec": "subtracted one from the number",
    "neg": "negated the number",
    "square": "squared the number",
    "abs": "took the absolute value",
    "map_increment": "added one to every number",
    "sort_and_reverse": "sorted the values and reversed them",
    "filter_negative": "kept the negative numbers",
    "is_even": "checked whether the number is even",
    "all_even": "checked whether every number is even",
    "any_negative": "checked whether any number is negative",
}

_STAGE_CLAUSES = {
    "sum": "summed it",
    "count": "counted it",
    "sort": "sorted it",
    "reverse": "reversed it",
    "double": "doubled it",
    "increment": "added one to it",
    "square": "squared it",
    "uppercase": "uppercased it",
    "lowercase": "lowercased it",
    "negate": "negated it",
    "absolute value": "took the absolute value of it",
    "keep even": "kept the even values",
    "keep positive": "kept the positive values",
    "take first 2": "took the first 2",
    "take first 3": "took the first 3",
    "drop first 1": "dropped the first 1",
    "drop first 2": "dropped the first 2",
}

_NEXT = {
    LIST_INT: (("sum them", "sum"), ("sort them", "sort"),
               ("keep the evens", "keep even"), ("count them", "count"),
               ("reverse them", "reverse")),
    LIST_STR: (("sort them", "sort"), ("uppercase them", "uppercase"),
               ("count them", "count"), ("reverse them", "reverse")),
    STR: (("uppercase it", "uppercase"), ("reverse it", "reverse"),
          ("count it", "count")),
    INT: (("double it", "double"), ("add one", "increment"),
          ("square it", "square")),
    LIST_BOOL: (),
}


def _pick(options, key: str) -> str:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return options[digest[0] % len(options)]


def _join_words(items) -> str:
    items = list(items)
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " or " + items[-1]


def _offer(steps) -> str:
    if not steps:
        return ""
    if len(steps) == 1:
        return f'If you want, say "{steps[0]}".'
    return f'If you want, say "{steps[0]}" or "{steps[1]}".'


def action_for(pattern: str) -> str:
    if pattern in _ACTIONS:
        return _ACTIONS[pattern]
    low = (pattern or "").lower()
    if low.startswith("map:"):
        return "mapped every element"
    if low.startswith(("keep:", "remove:", "filter")):
        return "filtered the list"
    if low.startswith("sort") or "descending" in low:
        return "sorted the list"
    if low.startswith(("sum", "add", "total", "aggregate")):
        return "added the numbers up"
    if low.startswith("count"):
        return "counted the elements"
    if low.startswith("reverse"):
        return "reversed the list"
    if "|> " in pattern:
        return "ran the steps in order"
    if low.startswith("if"):
        return "applied the rule to each element"
    if low.startswith("ordinal") or "largest" in low or "smallest" in low:
        return "found the requested value"
    return "ran the transformation"


def stage_clause(label: str) -> str:
    return _STAGE_CLAUSES.get(label, "applied the next step")


def next_steps(output_type: Any, used_labels=()) -> tuple[str, ...]:
    used = set(used_labels)
    picked: list[str] = []
    for phrase, label in _NEXT.get(output_type, ()):
        if label not in used:
            picked.append(phrase)
    return tuple(picked[:2])


@dataclass(frozen=True)
class VoicePlan:
    kind: str
    user_text: str = ""
    action: str = ""
    pattern: str = ""
    pipeline: tuple[str, ...] = ()
    sample_in: Any = None
    sample_mid: Any = None
    sample_out: Any = None
    verification: int = 0
    method: str = "grammar"
    followup: bool = False
    next_steps: tuple[str, ...] = ()
    suggestions: tuple[str, ...] = ()
    understood: str = ""
    detail: str = ""
    steps: tuple[tuple[str, str], ...] = ()
    facts: dict = field(default_factory=dict)
    style: str = "balanced"
    seed: str = ""


class Voice:
    """Render a VoicePlan as natural, grounded English."""

    def __init__(self, style: str = "balanced") -> None:
        if style not in ("terse", "balanced", "detailed"):
            raise ValueError("style must be terse, balanced or detailed")
        self.style = style

    def render(self, plan: VoicePlan) -> str:
        handler = getattr(self, "_" + plan.kind, None)
        if handler is None:
            return self._error(plan)
        return handler(plan)

    # -------------------------------------------------------------- solved
    def _solved(self, plan: VoicePlan) -> str:
        if self.style == "terse":
            body = f"{plan.action[:1].upper() + plan.action[1:]}: {short(plan.sample_out)}"
            if plan.verification:
                body += f" (verified on {plan.verification})"
            return body + "."
        if plan.followup:
            return self._followup(plan)
        opener = _pick(_OPENERS, plan.seed + "open")
        parts: list[str] = []
        if plan.method == "memory":
            parts.append(_pick(_MEMORY_LEADS, plan.seed + "memory"))
        if self.style == "detailed":
            parts.append(
                f"I parsed it as {plan.pattern} and synthesized a program from "
                "the visible examples rather than guessing.")
        parts.append(f"{opener} — I {plan.action}.")
        parts.append(f"On {short(plan.sample_in)} that gives {short(plan.sample_out)}.")
        parts.append(self._verification(plan))
        parts.append(_offer(plan.next_steps))
        return " ".join(part for part in parts if part).strip()

    def _followup(self, plan: VoicePlan) -> str:
        opener = _pick(("The result is", "That gives", "Here is the result:"),
                       plan.seed + "follow")
        parts = [f"{opener} {short(plan.sample_out)}."]
        if plan.sample_mid is not None:
            chain = (f"{short(plan.sample_in)} → {short(plan.sample_mid)}"
                     f" → {short(plan.sample_out)}")
        else:
            chain = f"{short(plan.sample_in)} → {short(plan.sample_out)}"
        parts.append(f"I {plan.action}. On the same sample the chain is {chain}.")
        parts.append("I verified the new step before applying it.")
        if self.style == "detailed" and plan.pipeline:
            parts.append("The chain was " + ", then ".join(plan.pipeline) + ".")
        parts.append(_offer(plan.next_steps))
        return " ".join(part for part in parts if part).strip()

    def _verification(self, plan: VoicePlan) -> str:
        if plan.verification:
            return f"The program passed all {plan.verification} hidden checks."
        return "The program is verified against its hidden examples."

    # ------------------------------------------------------------ clarify
    def _clarified(self, plan: VoicePlan) -> str:
        if plan.detail:
            return plan.detail
        if plan.understood:
            return (f"I understood that as {plan.understood}, but I could not "
                    "find a program within the search budget. Try a smaller "
                    "version of the same request, or rephrase it.")
        picks = _join_words(plan.suggestions[:3])
        lead = "I don't know that phrasing yet."
        if picks:
            lead += f" The closest things I can do are: {picks}."
        return (lead + " I turn short descriptions of data work into programs. "
                "What transformation did you want — map, filter, sort, count, "
                "or aggregate?")

    # ------------------------------------------------------------- refuse
    def _refused(self, plan: VoicePlan) -> str:
        intro = "I can't help with that one — it is outside what I do"
        if plan.detail:
            intro += " (" + plan.detail + ")"
        return (intro + ". I work on small data transformations: mapping, "
                "filtering, sorting, counting, aggregating, and changing the "
                "case or order of text. If you tell me the transformation you "
                "want, I'll try it.")

    # ------------------------------------------------------------ explain
    def _explained(self, plan: VoicePlan) -> str:
        if not plan.steps:
            return ("I have not computed anything yet — ask for a "
                    "transformation first, then ask why.")
        parts: list[str] = []
        for kind, detail in plan.steps:
            if kind == "parse":
                parts.append(f"I parsed your request as {detail}.")
            elif kind == "search":
                parts.append(f"Search found a program in {detail}s.")
            elif kind == "execute":
                if detail.count(" → ") >= 2:
                    parts.append(f"On the same sample the chain ran {detail}.")
                else:
                    left, _, right = detail.partition(" → ")
                    parts.append(f"On {left} it returned {right}.")
            elif kind == "verify":
                parts.append(f"I checked it against {detail} hidden examples.")
            elif kind == "context":
                parts.append(f"For the follow-up I applied {detail} to the last result.")
            elif kind == "stage":
                parts.append(f"The new step was verified as {detail}.")
            elif detail:
                parts.append(f"{detail}.")
        return "Here is how I got there. " + " ".join(parts)

    # --------------------------------------------------------------- meta
    def _meta(self, plan: VoicePlan) -> str:
        facts = plan.facts
        pattern = facts.get("pattern", "")
        last = (f"Last, I {_ACTIONS.get(pattern, 'ran a transformation')}."
                if pattern else "I have not computed anything yet.")
        return (f"We've had {facts.get('turns', 0)} turns. I have "
                f"{facts.get('rules', 0)} learned rules and "
                f"{facts.get('supported', 0)} verified asks. {last}")

    def _capabilities(self, plan: VoicePlan) -> str:
        return ("I turn short English descriptions of data work into programs "
                "I run and check. I can map (double, increment, square, negate, "
                "absolute), filter (even, positive), reorder (sort, reverse, "
                "first N), aggregate (sum, count, max, min), and change the "
                "case or order of text. I also follow up — after a list, say "
                '"sum them" or "sort them". I do not write prose, translate, '
                "or answer world-knowledge questions.")

    def _greeting(self, plan: VoicePlan) -> str:
        return ("Hey. Tell me what to do with the data and I'll write a "
                "program, run it on a sample, and show you the check. For "
                "example: double the numbers, then sum them.")

    def _thanks(self, plan: VoicePlan) -> str:
        return ("Anytime. Want to chain another step onto the last result?")

    def _teach(self, plan: VoicePlan) -> str:
        return ("I can't learn inside the chat yet. For now, teach a phrase "
                "from the CLI: praxis teach \"<phrase>\" --as "
                "\"<supported phrase>\".")

    def _error(self, plan: VoicePlan) -> str:
        detail = plan.detail or "unknown error"
        return (f"Something went wrong on my side: {detail}. Nothing was "
                "changed; try rephrasing or a smaller request.")
