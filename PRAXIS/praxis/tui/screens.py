"""TUI panes: TRAIN, USE, LIBRARY, HELP."""
from __future__ import annotations
import threading
import time
import traceback
from collections import deque
from pathlib import Path

from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button, ContentSwitcher, DataTable, Input, Label, ProgressBar, RichLog,
    Select, SelectionList, Sparkline, Static, Switch,
)


from ..loop import LoopConfig, PraxisLearner
from ..search import synthesize, verify_program
from .widgets import CodeBlock, PanelTitle, StatCard


FAMILIES = ("ilist", "iagg", "ipred")
FAMILY_LABELS = {
    "ilist": "list transforms",
    "iagg": "aggregates",
    "ipred": "predicates",
}
EXAMPLE_CHIPS = (
    ("squares", "sum of squares"),
    ("positives", "keep the positives"),
    ("doubles", "double every element"),
    ("sort+rev", "sort and reverse"),
    ("count", "count the numbers"),
    ("palindrome", "is a palindrome"),
)


# --------------------------------------------------------------------- TRAIN
class TrainPane(Vertical):
    """Configure and run the self-learning loop with live telemetry."""

    def __init__(self) -> None:
        super().__init__(id="train-pane")
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._pause = threading.Event()
        self._target = 0
        self._done = 0
        self._rates: deque[float] = deque(maxlen=80)
        self._held: float | None = None
        self._history: list[tuple] = []
        self._t0 = 0.0

    def compose(self):
        with Vertical(id="train-root"):
            with Horizontal(id="train-top"):
                with Vertical(classes="panel", id="train-config"):
                    yield PanelTitle("configuration")
                    yield Label("task families")
                    yield SelectionList(
                        *[(FAMILY_LABELS[f], f, True) for f in FAMILIES],
                        id="families",
                    )
                    with Horizontal(classes="row"):
                        with Vertical(classes="field"):
                            yield Label("max depth")
                            yield Select([(str(i), i) for i in (1, 2, 3, 4)],
                                         value=2, allow_blank=False, id="depth")
                        with Vertical(classes="field"):
                            yield Label("rounds")
                            yield Input("140", id="rounds", type="integer")
                    with Horizontal(classes="row"):
                        with Vertical(classes="field"):
                            yield Label("budget (s / task)")
                            yield Input("0.8", id="budget")
                        with Vertical(classes="field"):
                            yield Label("state dir")
                            yield Input("runs/tui_state", id="state-path")
                    with Horizontal(classes="row switches"):
                        yield Switch(False, id="resume")
                        yield Label("resume", classes="inline")
                        yield Switch(True, id="quick")
                        yield Label("quick", classes="inline")
                with Vertical(classes="panel", id="train-live"):
                    yield PanelTitle("live telemetry")
                    with Grid(classes="cards"):
                        yield StatCard("round", "— / —", id="card-round")
                        yield StatCard("practice solve", "—", id="card-rate")
                        yield StatCard("held-out eval", "—", id="card-held")
                        yield StatCard("library", "0", id="card-lib")
                        yield StatCard("memory", "0", id="card-mem")
                        yield StatCard("wall", "0s", id="card-wall")
                    yield Static("practice solve rate", classes="mini-label")
                    yield Sparkline([0.0, 0.0], id="spark",
                                    min_color="#7cc4ff", max_color="#6ee7a8")
                    yield Static("", classes="mini-label", id="progress-label")
                    yield ProgressBar(total=100, id="progress", show_eta=False)
                    yield Static("held-out: —   ·   library: 0   ·   memory: 0",
                                 id="summary")
            with Horizontal(id="train-actions"):
                yield Button("▶ start training", id="start", variant="success")
                yield Button("⏸ pause", id="pause", variant="warning")
                yield Button("⏹ stop", id="stop", variant="error")
                yield Button("💾 save", id="save")
                yield Button("🧪 evaluate", id="evaluate")
            with Horizontal(id="train-bottom"):
                yield RichLog(id="train-log", markup=True, wrap=True)
                yield DataTable(id="round-table", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#round-table", DataTable)
        table.add_columns("round", "solve", "held-out", "library", "time")
        self._log("[#8b94a7]studio ready. configure the run and press "
                  "[b #6ee7a8]start[/b #6ee7a8].[/]")
        self.query_one("#progress", ProgressBar).total = 100
        self.query_one("#progress", ProgressBar).progress = 0

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "start":
            self._start()
        elif bid == "pause":
            self._toggle_pause()
        elif bid == "stop":
            self._request_stop()
        elif bid == "save":
            self._save()
        elif bid == "evaluate":
            self._evaluate_now()

    def _ui(self, fn, *args):
        try:
            self.app.call_from_thread(fn, *args)
        except Exception:
            pass

    def _log(self, text: str) -> None:
        try:
            self.query_one("#train-log", RichLog).write(text)
        except Exception:
            pass

    def _read_config(self):
        fams = list(self.query_one("#families", SelectionList).selected)
        if not fams:
            raise ValueError("select at least one task family")
        depth = int(self.query_one("#depth", Select).value)
        rounds = int(self.query_one("#rounds", Input).value or 0)
        if rounds < 1:
            raise ValueError("rounds must be >= 1")
        budget = float(self.query_one("#budget", Input).value or 0.8)
        path = self.query_one("#state-path", Input).value.strip()
        resume = bool(self.query_one("#resume", Switch).value)
        quick = bool(self.query_one("#quick", Switch).value)
        return fams, depth, rounds, budget, path, resume, quick

    def _start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            self._log("[#ffd479]training already running[/]")
            return
        try:
            fams, depth, rounds, budget, path, resume, quick = self._read_config()
        except Exception as exc:
            self._log(f"[#ff7b72]{exc}[/]")
            return
        cfg = LoopConfig(
            families=tuple(fams), initial_depth=1, max_depth=depth,
            rounds=rounds, time_budget=budget,
            eval_time_budget=0.8, eval_max_candidates=80_000,
            eval_n=1, eval_max_depth=4,
            eval_every=10 ** 9, log_every=10 ** 9,
            library_every=6, prior_every=20, seed=0,
        )
        learner = None
        if resume and path and (Path(path) / "meta.json").exists():
            try:
                from ..state import load_learner
                learner = load_learner(cfg, path)
                self._log(f"[#6ee7a8]resumed[/] {path} "
                          f"({len(learner.library.entries)} abstractions, "
                          f"{len(learner.memory)} memories)")
            except Exception as exc:
                self._log(f"[#ffd479]could not resume ({exc}); starting fresh[/]")
        if learner is None:
            learner = PraxisLearner(cfg)
            self._log(f"[#6ee7a8]new learner[/] · families={','.join(fams)} "
                      f"· max depth={depth}")
        self.app.learner = learner
        self.app.state_path = path
        self._target = rounds
        self._done = 0
        self._held = None
        self._rates.clear()
        self._history.clear()
        self._t0 = time.time()
        self._stop.clear()
        self._pause.clear()
        self.query_one("#round-table", DataTable).clear(columns=False)
        self._set_running(True)
        self.app.set_status("training")
        self._thread = threading.Thread(
            target=self._train_loop, args=(learner, rounds, path, quick),
            daemon=True)
        self._thread.start()

    def _train_loop(self, learner, target: int, path: str, quick: bool) -> None:
        try:
            if not quick:
                self._ui(self._log, "[#8b94a7]evaluating baseline on held-out tasks…[/]")
                rec = learner.evaluate("initial")
                self._ui(self._update_ui, learner, 0, target, rec)
                self._ui(self._log, f"[#8b94a7]baseline held-out: "
                          f"{rec['overall']:.1%}[/]")
            done = 0
            chunk = 3
            while done < target and not self._stop.is_set():
                while self._pause.is_set() and not self._stop.is_set():
                    time.sleep(0.1)
                if self._stop.is_set():
                    break
                step = min(chunk, target - done)
                learner.run(rounds=step, eval_every=10 ** 9,
                            initial_eval=False, final_eval=False)
                done += step
                rec = None
                if done % 24 < chunk:
                    rec = learner.evaluate(f"tui_{done}")
                self._ui(self._update_ui, learner, done, target, rec)
                if done % 6 < step:
                    learner.consolidate()
                    self._ui(self._log, f"[#8b94a7]sleep phase · library "
                              f"{len(learner.library.entries) if learner.library else 0} "
                              f"abstractions[/]")
                if path and done % 48 < chunk:
                    from ..state import save_state
                    save_state(learner, path)
                    self._ui(self._log, f"[#8b94a7]checkpoint → {path}[/]")
            learner.consolidate()
            self._ui(self._log, "[#8b94a7]final evaluation…[/]")
            rec = learner.evaluate("tui_final")
            if path:
                from ..state import save_state
                save_state(learner, path)
            self._ui(self._finish, learner, rec, done, target, path)
        except Exception:
            self._ui(self._error, traceback.format_exc())

    def _update_ui(self, learner, done: int, target: int, rec=None) -> None:
        recent = learner.rounds[-20:]
        rate = (sum(1 for r in recent if r.solved) / len(recent)) if recent else 0.0
        self._rates.append(rate)
        if rec is not None:
            self._held = rec["overall"]
        lib_n = len(learner.library.entries) if learner.library else 0
        mem_n = len(learner.memory) if learner.memory else 0
        wall = time.time() - self._t0
        self.query_one("#card-round", StatCard).set_value(f"{done} / {target}")
        self.query_one("#card-rate", StatCard).set_value(f"{rate:.0%}")
        self.query_one("#card-held", StatCard).set_value(
            "—" if self._held is None else f"{self._held:.1%}")
        self.query_one("#card-lib", StatCard).set_value(str(lib_n))
        self.query_one("#card-mem", StatCard).set_value(str(mem_n))
        self.query_one("#card-wall", StatCard).set_value(f"{wall:.0f}s")
        spark = self.query_one("#spark", Sparkline)
        spark.data = list(self._rates) or [0.0, 0.0]
        prog = self.query_one("#progress", ProgressBar)
        prog.update(total=max(1, target), progress=min(done, target))
        self.query_one("#summary", Static).update(
            f"held-out: {'—' if self._held is None else f'{self._held:.1%}'}"
            f"   ·   library: {lib_n}   ·   memory: {mem_n}")
        self._history.append((done, f"{rate:.0%}",
                              "—" if self._held is None else f"{self._held:.1%}",
                              str(lib_n), f"{wall:.0f}s"))
        table = self.query_one("#round-table", DataTable)
        table.clear(columns=False)
        for row in self._history[-40:]:
            table.add_row(*row)
        self.app.set_status(f"training · round {done}/{target} · solve {rate:.0%}")

    def _finish(self, learner, rec, done: int, target: int, path: str) -> None:
        self._update_ui(learner, done, target, rec)
        self._set_running(False)
        self.app.learner = learner
        self.app.set_status(f"ready · trained {done}/{target}" if done >= target
                            else "ready · stopped")
        self._log(f"[b #6ee7a8]done[/] · {done}/{target} rounds · "
                  f"held-out {rec['overall']:.1%} · "
                  f"library {len(learner.library.entries) if learner.library else 0} · "
                  f"memory {len(learner.memory) if learner.memory else 0}")
        if path:
            self._log(f"[#8b94a7]state saved → {path} (LIBRARY tab shows it)[/]")

    def _error(self, msg: str) -> None:
        self._set_running(False)
        self.app.set_status("error", ok=False)
        self._log("[#ff7b72]training failed:[/]")
        for line in msg.strip().splitlines()[-6:]:
            self._log(f"[#ff7b72]{line}[/]")

    def _set_running(self, running: bool) -> None:
        self.query_one("#start", Button).disabled = running
        self.query_one("#pause", Button).disabled = not running
        self.query_one("#stop", Button).disabled = not running
        if not running:
            self.query_one("#pause", Button).label = "⏸ pause"

    def _toggle_pause(self) -> None:
        if not (self._thread and self._thread.is_alive()):
            return
        if self._pause.is_set():
            self._pause.clear()
            self.query_one("#pause", Button).label = "⏸ pause"
            self._log("[#8b94a7]resumed[/]")
            self.app.set_status("training")
        else:
            self._pause.set()
            self.query_one("#pause", Button).label = "▶ resume"
            self._log("[#ffd479]paused[/]")
            self.app.set_status("paused")

    def _request_stop(self) -> None:
        if self._thread and self._thread.is_alive():
            self._stop.set()
            self._log("[#ffd479]stopping after the current chunk…[/]")
            self.app.set_status("stopping")

    def _save(self) -> None:
        learner = self.app.learner
        path = self.query_one("#state-path", Input).value.strip()
        if learner is None or not path:
            self._log("[#ffd479]nothing to save yet[/]")
            return
        try:
            from ..state import save_state
            save_state(learner, path)
            self._log(f"[#6ee7a8]saved[/] → {path}")
        except Exception as exc:
            self._log(f"[#ff7b72]save failed: {exc}[/]")

    def _evaluate_now(self) -> None:
        learner = self.app.learner
        if learner is None:
            self._log("[#ffd479]run something first[/]")
            return
        self._log("[#8b94a7]evaluating held-out…[/]")

        def job():
            try:
                rec = learner.evaluate("manual")
                self._ui(self._update_ui, learner, self._done, self._target, rec)
                self._ui(self._log, f"[#6ee7a8]held-out: {rec['overall']:.1%}[/]")
            except Exception:
                self._ui(self._log, f"[#ff7b72]{traceback.format_exc()}[/]")

        threading.Thread(target=job, daemon=True).start()


# ----------------------------------------------------------------------- USE
class UsePane(Horizontal):
    """Natural language, real tasks, repair and benchmarks."""

    def __init__(self) -> None:
        super().__init__(id="use-pane")
        self._busy = False

    def compose(self):
        with VerticalScroll(id="use-controls", classes="panel"):
            yield PanelTitle("use / test")
            with Horizontal(classes="mode-row"):
                yield Button("ask", id="mode-ask", variant="primary")
                yield Button("real", id="mode-real")
                yield Button("repair", id="mode-repair")
                yield Button("bench", id="mode-bench")
            with ContentSwitcher(initial="pane-ask", id="use-switch"):
                with Vertical(id="pane-ask", classes="mode-pane"):
                    yield Label("describe the function you want")
                    yield Input(placeholder="e.g. sum of squares", id="ask-input")
                    with Grid(classes="chips"):
                        for i, (label, _phrase) in enumerate(EXAMPLE_CHIPS):
                            yield Button(label, id=f"chip-{i}", classes="chip")
                    yield Button("✦ solve & test", id="ask-go", variant="success")
                with Vertical(id="pane-real", classes="mode-pane"):
                    yield Label("curated real tasks")
                    from ..tasks_real import REAL_TASKS
                    yield Select([(rt.tid, rt.tid) for rt in REAL_TASKS],
                                 value=REAL_TASKS[0].tid, allow_blank=False,
                                 id="real-select")
                    yield Static("", id="real-desc")
                    yield Button("✦ solve & test", id="real-go", variant="success")
                with Vertical(id="pane-repair", classes="mode-pane"):
                    yield Label("buggy python file")
                    yield Input("examples/fixtures/buggy_double.py", id="repair-file")
                    yield Label("pytest file")
                    yield Input("examples/fixtures/test_buggy_double.py", id="repair-tests")
                    yield Button("✦ repair", id="repair-go", variant="success")
                with Vertical(id="pane-bench", classes="mode-pane"):
                    yield Label("quick benchmark · 2 tasks per family/depth")
                    yield Button("✦ run benchmark", id="bench-go", variant="success")
        with Vertical(classes="panel", id="use-output"):
            yield PanelTitle("output")
            yield Static("ready — pick a mode and run", id="use-status")
            yield CodeBlock(id="use-code")
            yield RichLog(id="use-log", markup=True, wrap=True)

    def on_mount(self) -> None:
        self._update_real_desc()

    def _ui(self, fn, *args):
        try:
            self.app.call_from_thread(fn, *args)
        except Exception:
            pass

    def _log(self, text: str) -> None:
        self.query_one("#use-log", RichLog).write(text)

    def _status(self, text: str) -> None:
        self.query_one("#use-status", Static).update(text)

    def _code(self, source: str) -> None:
        self.query_one("#use-code", CodeBlock).set_code(source)

    def _run_bg(self, fn, *args) -> None:
        if self._busy:
            self._log("[#ffd479]busy — wait for the current action[/]")
            return
        self._busy = True
        self._status("[#ffd479]working…[/]")
        self.app.set_status("working")

        def job():
            try:
                fn(*args)
            except Exception:
                self._ui(self._log, f"[#ff7b72]{traceback.format_exc()}[/]")
                self._ui(self._status, "[#ff7b72]failed[/]")
            finally:
                self._ui(self._done_bg)

        threading.Thread(target=job, daemon=True).start()

    def _done_bg(self) -> None:
        self._busy = False
        self.app.set_status("ready")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid.startswith("mode-"):
            modes = {"mode-ask": "pane-ask", "mode-real": "pane-real",
                     "mode-repair": "pane-repair", "mode-bench": "pane-bench"}
            self.query_one("#use-switch", ContentSwitcher).current = modes[bid]
            for key, btn_id in zip(modes, ("mode-ask", "mode-real", "mode-repair", "mode-bench")):
                btn = self.query_one(f"#{btn_id}", Button)
                btn.variant = "primary" if modes[bid] == key else "default"
        elif bid.startswith("chip-"):
            phrase = EXAMPLE_CHIPS[int(bid.split("-")[1])][1]
            self.query_one("#ask-input", Input).value = phrase
            self._run_bg(self._do_ask, phrase)
        elif bid == "ask-go":
            text = self.query_one("#ask-input", Input).value.strip()
            if text:
                self._run_bg(self._do_ask, text)
            else:
                self._log("[#ffd479]type a phrase first[/]")
        elif bid == "real-go":
            tid = str(self.query_one("#real-select", Select).value)
            self._run_bg(self._do_real, tid)
        elif bid == "repair-go":
            src = self.query_one("#repair-file", Input).value.strip()
            tests = self.query_one("#repair-tests", Input).value.strip()
            self._run_bg(self._do_repair, src, tests)
        elif bid == "bench-go":
            self._run_bg(self._do_bench)

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "real-select":
            self._update_real_desc()

    def _update_real_desc(self) -> None:
        try:
            from ..tasks_real import get_task
            tid = str(self.query_one("#real-select", Select).value)
            rt = get_task(tid)
            if rt:
                self.query_one("#real-desc", Static).update(
                    f"[#8b94a7]{rt.description}[/]")
        except Exception:
            pass

    def _do_ask(self, text: str) -> None:
        from ..nl import parse, solve_text, to_task
        from ..codegen import program_to_source, write_and_verify
        try:
            from ..paraphrase import LanguageMemory
            memory = LanguageMemory("runs/language_memory.json")
        except ValueError:
            memory = None
        self._ui(self._log, f"[#9ad1ff]ask[/] {text!r}")
        if memory is not None:
            nl, rewritten = memory.resolve(text)
        else:
            nl, rewritten = parse(text), None
        if rewritten is not None:
            self._ui(self._log,
                     f"[#8b94a7]learned paraphrase -> {rewritten!r}[/]")
        if nl is None:
            from ..nl import supported_phrases
            self._ui(self._log, "[#ffd479]not supported (or not solvable yet). "
                                "Try one of:[/]")
            for phrase in supported_phrases()[:12]:
                self._ui(self._log, f"  [#8b94a7]· {phrase}[/]")
            self._ui(self._status, "[#ffd479]unsupported phrase[/]")
            return
        program = None
        elapsed = 0.0
        method = "search"
        learned = memory.program_for(text) if memory is not None else None
        if learned is not None:
            program, nl = learned
            task = to_task(nl)
            method = "learned"
            self._ui(self._log,
                     f"[#8b94a7]learned program: {nl.pattern}[/]")
        else:
            task = to_task(nl)
            learner = self.app.learner
            if learner is not None:
                program, method, elapsed, _c, _cost = learner.solve(
                    task, budget=4.0)
        if program is None:
            if memory is not None:
                program, _nl2, elapsed = memory.solve_text(text, budget=4.0)
            else:
                program, _nl2, elapsed = solve_text(text, budget=4.0)
        if program is None:
            self._ui(self._log, f"[#ff7b72]no program found in {elapsed:.2f}s[/]")
            self._ui(self._status, "[#ff7b72]no program found[/]")
            return
        source = program_to_source(program, docstring=f"PRAXIS: {nl.description}")
        self._ui(self._code, source)
        info = write_and_verify(program, task, "solutions/tui")
        ok = bool(info.get("passed"))
        self._ui(self._log,
                 f"[#6ee7a8]solved[/] in {elapsed:.2f}s via {method} · "
                 f"pattern={nl.pattern}")
        self._ui(self._log,
                 f"[{'#6ee7a8' if ok else '#ff7b72'}]pytest "
                 f"{'PASS' if ok else 'FAIL'}[/] → {info.get('path')}")
        self._ui(self._status,
                 f"[{'#6ee7a8' if ok else '#ff7b72'}]"
                 f"{'written and pytest-verified' if ok else 'written but tests failed'}[/]")

    def _do_real(self, tid: str) -> None:
        from ..codegen import program_to_source, write_and_verify
        from ..tasks import Task
        from ..tasks_real import get_task
        rt = get_task(tid)
        if rt is None:
            self._ui(self._log, f"[#ff7b72]unknown task {tid}[/]")
            return
        task = Task(tid=rt.tid, family="real", depth=0,
                    input_type=rt.input_type, output_type=rt.output_type,
                    examples=tuple(rt.examples), holdout=tuple(rt.holdout),
                    chain=(), seed=0)
        learner = self.app.learner
        if learner is not None:
            program, method, elapsed, _c, _cost = learner.solve(task, budget=4.0)
        else:
            res = synthesize(task.problem(), max_cost=7, time_budget=4.0)
            program = res.program if res else None
            method = "search"
            elapsed = res.elapsed if res else 0.0
        if program is None:
            self._ui(self._log, f"[#ff7b72]{tid}: no program found[/]")
            self._ui(self._status, "[#ff7b72]no program found[/]")
            return
        source = program_to_source(program, docstring=rt.description)
        self._ui(self._code, source)
        info = write_and_verify(program, task, "solutions/tui")
        ok = bool(info.get("passed"))
        self._ui(self._log, f"[#6ee7a8]{tid}[/] solved via {method} in "
                            f"{elapsed:.2f}s · pytest "
                            f"{'PASS' if ok else 'FAIL'}")
        self._ui(self._status,
                 f"[{'#6ee7a8' if ok else '#ff7b72'}]{tid} · "
                 f"{'pytest PASS' if ok else 'pytest FAIL'}[/]")

    def _do_repair(self, src: str, tests: str) -> None:
        from ..repair import repair_file
        self._ui(self._log, f"[#9ad1ff]repair[/] {src}")
        res = repair_file(src, tests)
        for line in res.log.splitlines():
            self._ui(self._log, f"[#8b94a7]{line}[/]")
        ok = res.repaired
        self._ui(self._status,
                 f"[{'#6ee7a8' if ok else '#ff7b72'}]"
                 f"{'repaired' if ok else 'not repaired'} · "
                 f"failures {res.failures_before} → {res.failures_after}[/]")
        if ok:
            try:
                fixed = Path(res.path).read_text()
                self._ui(self._code, fixed)
            except Exception:
                pass

    def _do_bench(self) -> None:
        from ..tasks import make_task
        rows = []
        for fam in ("ilist", "iagg", "ipred"):
            for depth in (1, 2):
                solved = 0
                total = 0
                elapsed = 0.0
                for seed in range(2):
                    task = make_task(fam, depth, seed)
                    if task is None:
                        continue
                    total += 1
                    t0 = time.time()
                    res = synthesize(task.problem(), max_cost=7, time_budget=1.2)
                    elapsed += time.time() - t0
                    solved += int(res is not None and
                                  verify_program(res.program, task.holdout))
                rows.append((fam, str(depth), f"{solved}/{total}",
                             f"{elapsed / max(1, total):.2f}s"))
        self._ui(self._log, "[#6ee7a8]benchmark complete[/]")
        for row in rows:
            self._ui(self._log,
                     f"  [#8b94a7]{row[0]:6s} depth {row[1]}  "
                     f"{row[2]}  {row[3]}[/]")
        self._ui(self._status, "[#6ee7a8]benchmark complete[/]")

# ------------------------------------------------------------------- LIBRARY
class LibraryPane(Vertical):
    """Browse the learned Python vocabulary."""

    def __init__(self) -> None:
        super().__init__(id="library-pane")

    def compose(self):
        with Vertical(id="library-root"):
            with Horizontal(id="library-top", classes="panel"):
                yield PanelTitle("learned vocabulary")
                yield Input("runs/tui_state", id="library-path")
                yield Button("load state", id="library-load")
                yield Button("refresh", id="library-refresh", variant="primary")
            yield Static("", id="library-summary")
            yield DataTable(id="library-table", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#library-table", DataTable)
        table.add_columns("name", "type", "uses", "definition")
        self.refresh_view()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "library-load":
            self._load_state()
        elif event.button.id == "library-refresh":
            self.refresh_view()

    def _load_state(self) -> None:
        from ..loop import LoopConfig
        from ..state import load_state
        path = self.query_one("#library-path", Input).value.strip()
        try:
            cfg = LoopConfig(families=("ilist", "iagg", "ipred"), rounds=1,
                             eval_n=1, eval_max_depth=1, eval_every=10 ** 9,
                             log_every=10 ** 9)
            learner = PraxisLearner(cfg)
            load_state(learner, path)
            self.app.learner = learner
            self.app.state_path = path
            self.refresh_view()
        except Exception as exc:
            self.query_one("#library-summary", Static).update(
                f"[#ff7b72]could not load {path}: {exc}[/]")

    def refresh_view(self) -> None:
        table = self.query_one("#library-table", DataTable)
        table.clear(columns=False)
        learner = self.app.learner
        if learner is None or learner.library is None:
            self.query_one("#library-summary", Static).update(
                "[#8b94a7]no learner yet — train in the TRAIN tab or load a "
                "state directory above.[/]")
            return
        entries = learner.library.entries
        for a in entries:
            try:
                from ..library import render_term
                src = render_term(a.body, names=("xs",))
            except Exception:
                src = str(a.body)
            table.add_row(f"[#6ee7a8]{a.name}[/]", str(a.ty), str(a.uses),
                          f"def {a.name}(xs): return {src}")
        mem = len(learner.memory) if learner.memory else 0
        traces = len(learner.traces)
        held = "—"
        if learner.evals:
            held = f"{learner.evals[-1].get('overall', 0):.1%}"
        self.query_one("#library-summary", Static).update(
            f"library: [#6ee7a8]{len(entries)}[/] abstractions   ·   "
            f"memory: {mem} programs   ·   traces: {traces}   ·   "
            f"held-out: {held}")


# ---------------------------------------------------------------------- HELP
HELP_TEXT = """[b #6ee7a8]PRAXIS Studio[/b #6ee7a8]
[#8b94a7]A terminal cockpit for the PRAXIS self-learning coding engine.[/]  No
transformer, no pretrained weights: it writes programs, runs them, and learns
from its own practice.

[b #9ad1ff]TABS[/b #9ad1ff]
  [b]TRAIN[/b]   configure and run the self-learning loop; watch rounds, solve
           rate, held-out eval, library and memory grow live. State can be
           checkpointed and resumed.
  [b]USE[/b]     four ways to exercise the engine:
            [b]ask[/b]     English task -> real Python + pytest verification
            [b]real[/b]    solve one of the 19 curated coding tasks
            [b]repair[/b]  fix a failing function in a buggy file
            [b]bench[/b]   quick synthesis benchmark
  [b]LIBRARY[/b] browse the Python functions the system invented, or load state
  [b]HELP[/b]    this page

[b #9ad1ff]KEYS[/b #9ad1ff]
  [#ffd479]F1[/#ffd479] TRAIN    [#ffd479]F2[/#ffd479] USE    [#ffd479]F3[/#ffd479] LIBRARY    [#ffd479]F4[/#ffd479] HELP
  [#ffd479]Ctrl+Q[/#ffd479] quit    [#ffd479]Tab[/#ffd479] move between controls

[b #9ad1ff]WHAT THE NUMBERS MEAN[/b #9ad1ff]
  [#6ee7a8]practice solve[/#6ee7a8]  success rate over the learner's last 20 self-proposed tasks
  [#9ad1ff]held-out eval[/#9ad1ff]   a fixed task set never used for training -- the honest measure
  [#b9a6ff]library[/#b9a6ff]        abstractions mined in the sleep phase and injected back
                  into the language, including macros over macros
  [#ffd479]memory[/#ffd479]         solved programs in the hyperdimensional episodic memory

[b #9ad1ff]UNDER THE HOOD[/b #9ad1ff]
  Typed lambda DSL -> execution-guided synthesis -> MDL abstraction mining ->
  HDC episodic memory -> MLX neural prior -> autotelic curriculum. Everything
  runs locally; neural parts use Apple Metal through MLX.

[b #9ad1ff]TIP[/b #9ad1ff]
  Start with [b]quick start[/b] enabled (skips the slow baseline eval), watch
  the practice rate rise, then press [#ffd479]evaluate[/#ffd479] to measure held-out
  performance. Stop any time; [#ffd479]save[/#ffd479] checkpoints runs/tui_state.
"""


class HelpPane(VerticalScroll):
    def __init__(self) -> None:
        super().__init__(id="help-pane")

    def compose(self):
        yield Static(HELP_TEXT, id="help-scroll")
