"""Background threads for the desktop app (training, ask)."""
import threading
import traceback


class TrainWorker(threading.Thread):
    def __init__(self, learner, rounds):
        super().__init__(daemon=True)
        self.learner = learner
        self.rounds = rounds
        self.stop_event = threading.Event()
        self.running = True
        self.error = None
        self.stopped = False

    def stop(self):
        self.stop_event.set()

    def run(self):
        try:
            self.learner.run(
                rounds=self.rounds,
                eval_every=10 ** 9,
                initial_eval=False,
                final_eval=False,
                should_stop=self.stop_event.is_set,
            )
            self.stopped = self.stop_event.is_set()
            if not self.stopped:
                self.learner.evaluate("gui_final")
            from praxis.state import save_state
            save_state(self.learner, "runs/gui_state")
        except Exception as exc:  # surface in the UI, never crash the app
            self.error = f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        finally:
            self.running = False


class AskWorker(threading.Thread):
    def __init__(self, learner, text):
        super().__init__(daemon=True)
        self.learner = learner
        self.text = text
        self.running = True
        self.result = None

    def run(self):
        try:
            from praxis import nl as nlmod
            from praxis.codegen import program_to_source, write_and_verify
            from praxis.nl import (
                parse, suggest_phrases, supported_phrases, to_task,
            )

            try:
                from praxis.paraphrase import LanguageMemory
                memory = LanguageMemory("runs/language_memory.json")
            except ValueError:
                memory = None
            parsed, rewritten = (memory.resolve(self.text)
                                 if memory is not None
                                 else (parse(self.text), None))
            if parsed is None:
                suggestions = suggest_phrases(self.text, 4)
                self.result = {
                    "ok": False,
                    "kind": "unsupported",
                    "phrases": suggestions or supported_phrases()[:4],
                    "suggested": bool(suggestions),
                    "count": len(supported_phrases()),
                }
                return
            task = to_task(parsed)
            learned = memory.program_for(self.text) if memory is not None else None
            if learned is not None:
                program, parsed = learned
                task = to_task(parsed)
                method, elapsed = "learned", 0.0
            else:
                program, method, elapsed, cands, cost = self.learner.solve(
                    task, budget=8.0, max_candidates=1_000_000)
            if program is None:
                self.result = {"ok": False, "kind": "unsolved", "task": parsed}
                return
            info = write_and_verify(program, task, "solutions")
            source = program_to_source(
                program, docstring=f"PRAXIS: {parsed.description}")
            self.result = {
                "ok": bool(info.get("passed")),
                "kind": "solved",
                "task": parsed,
                "method": method,
                "elapsed": elapsed,
                "source": source,
                "path": info.get("path", ""),
                "stdout": info.get("stdout", "")[-600:],
                "rewritten": rewritten,
            }
        except Exception as exc:
            self.result = {
                "ok": False,
                "kind": "error",
                "message": f"{type(exc).__name__}: {exc}",
            }
        finally:
            self.running = False
