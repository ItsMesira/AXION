"""ChatSession: one turn loop over the engine.

The session owns no I/O beyond its own JSON transcript.  It resolves a turn,
executes verified work, and lets praxis.chat.voice say it in natural English.
The GUI and, later, the REPL call respond().
"""
from __future__ import annotations

import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

from praxis import nl

from . import compose, context as ctx, intent as intent_mod
from .reasoner import Reasoner
from .store import atomic_write, read_json
from .types import Intent, PipelineStep, Response, TraceStep, Turn

_ANAPHORIC = ("them", " it", "those", "these", "the rest", "the result")


def _is_anaphoric(text: str) -> bool:
    normalized = " " + str(text or "").lower() + " "
    return any(marker in normalized for marker in _ANAPHORIC)
from .voice import Voice, VoicePlan, action_for, next_steps, stage_clause

SCHEMA_VERSION = 1


def _interesting(value: Any) -> bool:
    if isinstance(value, list):
        return len(value) >= 2 and any(item not in (0, "", False) for item in value)
    if isinstance(value, str):
        return len(value) >= 2
    if isinstance(value, bool):
        return True
    return isinstance(value, int) and value != 0


def _sample_input(task) -> Any:
    examples = list(getattr(task, "examples", ()) or ())
    if not examples:
        return None
    for value, _ in examples:
        if _interesting(value):
            return value
    return examples[0][0]


class ChatSession:
    """A multi-turn session over nl / paraphrase / search.

    Follow-ups are typed pipeline stages: "double the numbers" then "now sum
    them" builds [map_double, sum] and executes both on one sample input.
    A wrong stage is never guessed; the response clarifies.
    """

    def __init__(self, root: str | Path = "runs/chat", *, memory_path=None,
                 session_id: str | None = None,
                 max_candidates: int = 500_000, budget: float = 8.0,
                 style: str = "balanced") -> None:
        self.root = Path(root)
        self.session_id = (session_id
                           or time.strftime("%Y%m%d-%H%M%S") + "-"
                           + uuid.uuid4().hex[:6])
        self.reasoner = Reasoner(memory_path, max_candidates=max_candidates,
                                  budget=budget)
        self.memory_path = memory_path
        self.voice = Voice(style)
        self._turns: list[Turn] = []
        self._pipeline: tuple[PipelineStep, ...] = ()
        self._last_input: Any = None
        self._last_output: Any = None
        self._last_task: Any = None
        self._last_trace: tuple[TraceStep, ...] = ()
        self._last_steps: tuple[tuple[str, str], ...] = ()
        self._last_text = ""
        self._created = time.time()

    @classmethod
    def create(cls, root: str | Path = "runs/chat", *, memory_path=None,
               **kwargs) -> "ChatSession":
        return cls(root, memory_path=memory_path, **kwargs)

    @classmethod
    def load(cls, path: str | Path, *, root: str | Path = "runs/chat",
             memory_path=None) -> "ChatSession":
        data = read_json(path)
        if data.get("version") != SCHEMA_VERSION:
            raise ValueError(f"unsupported chat session version: {data.get('version')!r}")
        session = cls(root, memory_path=memory_path,
                      session_id=data.get("session_id"),
                      style=data.get("style", "balanced"))
        for item in data.get("turns", []):
            session._turns.append(Turn(
                role=item["role"], text=item["text"], intent=item.get("intent", ""),
                kind=item.get("kind", ""), pattern=item.get("pattern", ""),
                ok=bool(item.get("ok", False)), ts=float(item.get("ts", 0.0))))
        session._created = float(data.get("created", session._created))
        session._last_text = str(data.get("last_text", ""))
        return session

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    @property
    def pipeline(self) -> tuple[PipelineStep, ...]:
        return self._pipeline

    @property
    def last_output(self) -> Any:
        return self._last_output

    @property
    def last_trace(self) -> tuple[TraceStep, ...]:
        return self._last_trace

    def respond(self, text: str) -> Response:
        text = " ".join(str(text or "").split()).strip()
        self._turns.append(Turn("user", text, ts=time.time()))
        intent = intent_mod.classify(text)
        if not text:
            response = self._clarify("Type a request first.", [], intent)
        elif intent.name == "meta":
            response = self._meta(intent)
        elif intent.name == "capabilities":
            response = self._capabilities(intent)
        elif intent.name == "greeting":
            response = self._greeting(intent)
        elif intent.name == "thanks":
            response = self._thanks(intent)
        elif intent.name == "explain":
            response = self._explain(intent)
        elif intent.name == "teach":
            response = self._teach(intent)
        elif intent.name == "refuse":
            response = self._refuse(intent, str(intent.slots.get("reason", "")))
        elif intent.name == "correct":
            response = self._solve_fresh(
                str(intent.slots.get("text", "")), intent)
        else:
            stage = ctx.parse_stage(text) if self._pipeline else None
            fits = (stage is not None and ctx.canonical(
                stage[0], self._pipeline[-1].output_type, stage[1]) is not None)
            if fits:
                response = self._apply_stage(stage[0], stage[1], intent)
            else:
                response = self._solve_fresh(text, intent)
        self._last_text = text
        self._turns.append(Turn(
            "assistant", response.text, response.intent.name, response.kind,
            pattern=response.task.pattern if response.task is not None else "",
            ok=response.kind == "solved", ts=time.time()))
        self.save()
        return response

    # ------------------------------------------------------------- branches
    def _solve_fresh(self, text: str, intent: Intent) -> Response:
        if _is_anaphoric(text):
            stage = ctx.parse_stage(text) if self._pipeline else None
            fits = (stage is not None and self._pipeline is not None
                    and ctx.canonical(stage[0], self._pipeline[-1].output_type,
                                      stage[1]) is not None)
            if not fits:
                return self._clarify("", [], intent)
        program, task, elapsed, method = self.reasoner.solve_text(text)
        if program is None:
            understanding = getattr(self.reasoner, "last_understanding", None)
            if understanding is not None:
                if understanding.outcome == "refused":
                    return self._refuse(intent, understanding.reason)
                if (understanding.outcome == "clarified"
                        and understanding.clarify is not None):
                    return self._clarify(understanding.clarify.question, [],
                                         intent)
            if task is not None:
                return self._clarify("", [], intent, understood=task.pattern)
            suggestions = nl.suggest_phrases(text, 4) or nl.supported_phrases()[:4]
            return self._clarify("", suggestions, intent)
        sample_in = _sample_input(task)
        sample_out, error = self.reasoner.run(program, sample_in)
        if error:
            return self._generic_error(error, intent)
        step = PipelineStep(task.pattern, program, task.input_type,
                            task.output_type)
        self._pipeline = (step,)
        self._last_input, self._last_output = sample_in, sample_out
        self._last_task = task
        trace = (
            TraceStep("parse", "parsed", task.text, task.pattern),
            TraceStep("plan", "planned", task.reference_src.strip().splitlines()[0]
                      if task.reference_src else "", task.pattern),
            TraceStep("search", f"solved in {elapsed:.2f}s", "", program),
            TraceStep("execute", "sample",
                      f"{compose.short(sample_in)} -> {compose.short(sample_out)}",
                      sample_out),
            TraceStep("verify", "holdout", f"{len(task.holdout)} cases"),
        )
        self._last_trace = trace
        self._last_steps = (
            ("parse", task.pattern),
            ("search", f"{elapsed:.2f}"),
            ("execute", f"{compose.short(sample_in)} → {compose.short(sample_out)}"),
            ("verify", str(len(task.holdout))),
        )
        labels = tuple(s.label for s in self._pipeline)
        plan = VoicePlan(
            kind="solved", user_text=text, action=action_for(task.pattern),
            pattern=task.pattern, pipeline=labels, sample_in=sample_in,
            sample_out=sample_out, verification=len(task.holdout),
            method=method, next_steps=next_steps(task.output_type, labels),
            style=self.voice.style, seed=f"{text}:{len(self._turns)}")
        return self._response(self.voice.render(plan), "solved", intent,
                              task=task, program=program,
                              pipeline=self._pipeline, trace=trace)

    def _apply_stage(self, kind: str, slots: dict, intent: Intent) -> Response:
        previous = self._pipeline[-1]
        previous_value = self._last_output
        canonical = ctx.canonical(kind, previous.output_type, slots)
        if canonical is None:
            return self._clarify("", [], intent)
        step = self.reasoner.build_stage(kind, slots, canonical)
        if step is None:
            return self._clarify(f"I could not build {canonical!r}.", [], intent)
        value, error = self.reasoner.run(step.program, previous_value)
        if error:
            return self._clarify(
                f"That step failed on the last result: {error}", [], intent)
        self._pipeline = self._pipeline + (step,)
        self._last_output = value
        trace = (
            TraceStep("context", "follow-up",
                      f"apply {step.label} to the last result", kind),
            TraceStep("search", "stage", canonical, step.program),
            TraceStep("execute", "result",
                      f"{compose.short(self._last_input)} -> {compose.short(value)}",
                      value),
        )
        self._last_trace = trace
        self._last_steps = (
            ("context", step.label),
            ("stage", canonical),
            ("execute", f"{compose.short(self._last_input)} → "
                        f"{compose.short(previous_value)} → {compose.short(value)}"),
        )
        labels = tuple(s.label for s in self._pipeline)
        plan = VoicePlan(
            kind="solved", action=stage_clause(step.label), pattern=step.label,
            pipeline=labels, sample_in=self._last_input,
            sample_mid=previous_value, sample_out=value, followup=True,
            next_steps=next_steps(step.output_type, labels),
            style=self.voice.style, seed=f"{step.label}:{len(self._turns)}")
        return self._response(self.voice.render(plan), "solved", intent,
                              program=step.program, pipeline=self._pipeline,
                              trace=trace)

    def _explain(self, intent: Intent) -> Response:
        plan = VoicePlan(kind="explained", steps=self._last_steps,
                         style=self.voice.style)
        return self._response(self.voice.render(plan), "explained", intent,
                              trace=self._last_trace)

    def _meta(self, intent: Intent) -> Response:
        rules = (len(self.reasoner.memory.substitutions())
                 if self.reasoner.memory is not None else 0)
        pattern = self._last_task.pattern if self._last_task is not None else ""
        plan = VoicePlan(kind="meta", facts={
            "turns": len(self._turns), "rules": rules,
            "supported": len(nl.supported_phrases()), "pattern": pattern,
        }, style=self.voice.style)
        return self._response(self.voice.render(plan), "meta", intent)

    def _capabilities(self, intent: Intent) -> Response:
        plan = VoicePlan(kind="capabilities", style=self.voice.style)
        return self._response(self.voice.render(plan), "meta", intent)

    def _greeting(self, intent: Intent) -> Response:
        plan = VoicePlan(kind="greeting", style=self.voice.style)
        return self._response(self.voice.render(plan), "meta", intent)

    def _thanks(self, intent: Intent) -> Response:
        plan = VoicePlan(kind="thanks", style=self.voice.style)
        return self._response(self.voice.render(plan), "meta", intent)

    def _teach(self, intent: Intent) -> Response:
        plan = VoicePlan(kind="teach", style=self.voice.style)
        return self._response(self.voice.render(plan), "clarified", intent)

    def _refuse(self, intent: Intent, detail: str = "") -> Response:
        plan = VoicePlan(kind="refused", detail=detail, style=self.voice.style)
        return self._response(self.voice.render(plan), "refused", intent)

    def _generic_error(self, detail: str, intent: Intent) -> Response:
        plan = VoicePlan(kind="error", detail=detail,
                         style=self.voice.style)
        return self._response(self.voice.render(plan), "error", intent)

    def _clarify(self, message: str, suggestions, intent: Intent,
                 understood: str = "") -> Response:
        seed = (self._turns[-1].text if self._turns else "") + f":{len(self._turns)}"
        plan = VoicePlan(kind="clarified", detail=message,
                         suggestions=tuple(suggestions),
                         understood=understood, style=self.voice.style,
                         seed=seed)
        return self._response(self.voice.render(plan), "clarified", intent)

    def _response(self, text: str, kind: str, intent: Intent,
                  **kwargs) -> Response:
        return Response(text=text, kind=kind, intent=intent,
                        confidence=intent.confidence, **kwargs)

    # ------------------------------------------------------------ commands
    def command(self, name: str, *args) -> Response:
        verb = str(name or "").lstrip(":").lower()
        intent = Intent("meta", 1.0)
        if verb == "reset":
            self._turns.clear()
            self._pipeline = ()
            self._last_input = self._last_output = self._last_task = None
            self._last_trace = ()
            self._last_steps = ()
            return self._response("Session reset.", "meta", intent)
        if verb in ("status", "info"):
            return self._meta(intent)
        if verb == "style":
            name = str(args[0]).lower() if args else ""
            if name in ("terse", "balanced", "detailed"):
                self.voice = Voice(name)
                return self._response(f"Style set to {name}.", "meta", intent)
            return self._clarify("Style must be terse, balanced or detailed.",
                                 [], intent)
        if verb == "memory":
            memory = self.reasoner.memory
            if memory is None:
                return self._response("No language memory is loaded.", "meta", intent)
            rules = memory.substitutions()
            lines = [f"{len(rules)} learned rules:"]
            lines += [f"· {' '.join(rule.src)} -> {' '.join(rule.dst)}"
                      for rule in rules[:20]]
            return self._response("\n".join(lines), "meta", intent)
        return self._clarify(
            f"Unknown command :{verb}.", ["status", "memory", "style", "reset"],
            intent)

    # ----------------------------------------------------------- persistence
    def save(self) -> None:
        payload = {
            "version": SCHEMA_VERSION,
            "session_id": self.session_id,
            "created": self._created,
            "style": self.voice.style,
            "turns": [asdict(turn) for turn in self._turns],
            "last_text": self._last_text,
            "pipeline": [step.label for step in self._pipeline],
        }
        atomic_write(self.root / "sessions" / f"{self.session_id}.json", payload)

    def transcript(self) -> str:
        return "\n".join(
            ("you: " if turn.role == "user" else "praxis: ") + turn.text
            for turn in self._turns)
