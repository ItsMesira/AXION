"""Background threads for the desktop app (training, chat)."""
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


class ChatWorker(threading.Thread):
    """Run one ChatSession turn off the UI thread."""

    def __init__(self, session, text):
        super().__init__(daemon=True)
        self.session = session
        self.text = text
        self.running = True
        self.result = None

    def run(self):
        try:
            response = self.session.respond(self.text)
            source = ""
            if response.program is not None and len(response.pipeline) == 1:
                from praxis.codegen import program_to_source
                try:
                    doc = (response.task.description
                           if response.task is not None else self.text)
                    source = program_to_source(
                        response.program, docstring=f"PRAXIS: {doc}")
                except Exception:
                    source = ""
            self.result = {
                "ok": response.kind == "solved",
                "kind": response.kind,
                "text": response.text,
                "source": source,
                "pipeline": [step.label for step in response.pipeline],
                "task": response.task.name if response.task is not None else "",
                "confidence": response.confidence,
            }
        except Exception as exc:  # surface in the UI, never crash the app
            self.result = {
                "ok": False, "kind": "error",
                "text": f"Something failed: {type(exc).__name__}: {exc}",
                "source": "", "pipeline": [], "task": "", "confidence": 0.0,
            }
        finally:
            self.running = False

