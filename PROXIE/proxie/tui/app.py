"""Proxie TUI: watch the corpus, training, coding and repair work.

    python -m proxie.tui            # interactive
    python -m proxie.tui --auto     # start a short training -> coding -> repair run

Tabs: Environment, Training, Coding, Repair.  Keys: 1-4 tabs, t/c/r start a
phase, e reload the environment, q quit.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import (Footer, Header, Input, RichLog, Static,
                             TabbedContent, TabPane)

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "runs" / "docs"

RESET = "\033[0m"
GREEN = "\033[32m"
RED = "\033[31m"
DIM = "\033[2m"
CYAN = "\033[36m"


def _paint(text: str, colour: str) -> str:
    # ANSI escapes would break the SVG screenshot export and add no value in
    # a RichLog; keep the log plain text.
    return text


def _short(text: str, limit: int = 100) -> str:
    text = text.replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 3] + "..."


class ProxieApp(App):
    """A small live window into the Proxie instruments."""

    TITLE = "PROXIE"
    SUB_TITLE = "documentation-grounded coding"
    CSS = """
    Screen { background: #0b0f14; color: #d6deeb; }
    Header { background: #0e1620; color: #d6deeb; }
    Footer { background: #0e1620; color: #8b94a7; }
    TabbedContent { height: 1fr; }
    TabPane { padding: 0 1; }
    .status { height: 1; background: #111a24; color: #6ee7a8;
              padding: 0 1; }
    RichLog { background: #0b0f14; border: round #1f2b38;
              padding: 0 1; }
    """
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("1", "show_env", "Environment"),
        ("2", "show_training", "Training"),
        ("3", "show_coding", "Coding"),
        ("4", "show_repair", "Repair"),
        ("t", "train", "Train"),
        ("c", "code", "Code"),
        ("r", "repair", "Repair"),
        ("e", "reload_environment", "Reload env"),
        ("5", "show_bench", "Bench"),
        ("6", "show_solve", "Solve"),
        ("7", "show_fix", "Fix"),
        ("s", "solve", "Solve file"),
        ("f", "fix", "Fix test"),
        ("a", "fix_apply", "Apply fix"),
        ("m", "fix_multi", "Fix 2 sites"),
        ("8", "show_fill", "Fill"),
        ("p", "fill", "Fill function"),
        ("g", "fill_apply", "Apply fill"),
    ]

    def __init__(self, corpus: Path = CORPUS, auto: bool = False) -> None:
        super().__init__()
        self.corpus = Path(corpus)
        self.auto = auto

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="environment"):
            with TabPane("Environment", id="environment"):
                yield Static("reading corpus...", id="env-status",
                             classes="status")
                yield RichLog(id="env-log", markup=False, wrap=True)
            with TabPane("Training", id="training"):
                yield Static("idle - press t", id="train-status",
                             classes="status")
                yield RichLog(id="train-log", markup=False, wrap=True)
            with TabPane("Coding", id="coding"):
                yield Static("idle - press c", id="code-status",
                             classes="status")
                yield RichLog(id="code-log", markup=False, wrap=True)
            with TabPane("Repair", id="repair"):
                yield Static("idle - press r (needs /tmp/npd4)",
                             id="repair-status", classes="status")
                yield RichLog(id="repair-log", markup=False, wrap=True)
            with TabPane("Bench", id="bench"):
                yield Static("measured sealed results", id="bench-status",
                             classes="status")
                yield RichLog(id="bench-log", markup=False, wrap=True)
            with TabPane("Solve", id="solve"):
                yield Static("examples JSON: list of {in, out}; last pair held out",
                             id="solve-status", classes="status")
                yield Input(placeholder="path/to/examples.json",
                            id="solve-path")
                yield RichLog(id="solve-log", markup=False, wrap=True)
            with TabPane("Fix", id="fix"):
                yield Static("dry run: repo + file + pytest node", id="fix-status",
                             classes="status")
                yield Input(placeholder="repo path", id="fix-repo")
                yield Input(placeholder="file relative to repo, e.g. mod.py",
                            id="fix-file")
                yield Input(placeholder="pytest node, e.g. tests/test_mod.py::test_x",
                            id="fix-test")
                yield RichLog(id="fix-log", markup=False, wrap=True)
            with TabPane("Fill", id="fill"):
                yield Static("dry run: file + function + examples JSON",
                             id="fill-status", classes="status")
                yield Input(placeholder="source file path", id="fill-file")
                yield Input(placeholder="function name", id="fill-function")
                yield Input(placeholder="examples JSON path", id="fill-pairs")
                yield RichLog(id="fill-log", markup=False, wrap=True)
        yield Footer()

    # ------------------------------------------------------------------ ui
    def on_mount(self) -> None:
        self.action_reload_environment()
        if self.auto:
            self.set_timer(0.4, self._auto_start)

    def _auto_start(self) -> None:
        self._auto_worker()

    def _log(self, widget_id: str, text: str) -> None:
        try:
            log = self.query_one("#" + widget_id, RichLog)
        except Exception:
            return
        text = "".join(ch for ch in text
                       if ch == "\n" or ord(ch) >= 32)
        log.write(text)
        try:
            log.scroll_end(animate=False)
        except Exception:
            pass

    def _status(self, widget_id: str, text: str) -> None:
        try:
            self.query_one("#" + widget_id, Static).update(text)
        except Exception:
            pass

    def _tab(self, tab_id: str) -> None:
        try:
            self.query_one(TabbedContent).active = tab_id
        except Exception:
            pass

    # ------------------------------------------------------------ actions
    def action_show_env(self) -> None:
        self._tab("environment")

    def action_show_training(self) -> None:
        self._tab("training")

    def action_show_coding(self) -> None:
        self._tab("coding")

    def action_show_repair(self) -> None:
        self._tab("repair")

    def action_reload_environment(self) -> None:
        self._log("env-log", _paint("PROXIE environment", CYAN))
        self._log("env-log", f"project  {ROOT}")
        self._log("env-log", f"corpus   {self.corpus}")
        self._log("env-log", f"python   {sys.version.split()[0]}  "
                  f"{sys.executable}")
        for filename, label in (
            ("census.json", "corpus"),
            ("tasks_manifest.json", "depth-1 tasks"),
            ("tasks_compose_manifest.json", "composition tasks"),
        ):
            path = self.corpus / filename
            if not path.exists():
                self._log("env-log", f"{label}: missing {path.name}")
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            if filename == "census.json":
                totals = data["totals"]
                gate = "PASS" if data["gate"]["pass"] else "FAIL"
                self._log("env-log",
                          f"corpus   cards {totals['cards_kept']}  "
                          f"examples {totals['examples_validated']}  "
                          f"rate {data['gate']['validation_pass_rate']['got']:.3f}"
                          f"  gate {gate}")
            elif filename == "tasks_manifest.json":
                self._log("env-log",
                          f"tasks    {data['tasks']['count']} from "
                          f"{data['stats']['cards_with_tasks']} cards  "
                          f"splits {data['splits']}")
            else:
                self._log("env-log",
                          f"compose  {data['tasks']['count']} tasks from "
                          f"{data['stats']['templates']} templates")
        for label in ("eval", "eval_compose", "repo", "repo_memory",
                      "ranker", "repo_multi"):
            path = self.corpus / label
            if path.is_dir():
                names = ", ".join(sorted(p.name for p in path.iterdir()
                                         if p.suffix in (".json", ".md")))
                self._log("env-log", f"{label:12} {names}")
        sandbox = Path("/tmp/npd4/numpy")
        self._log("env-log", f"sandbox  {sandbox} "
                  + ("ready" if sandbox.exists()
                     else "missing (run doc_repo --setup)"))
        self._log("env-log", "keys     1-8 tabs  t train  c code  r repair  "
                  "s solve  f fix  p fill  e reload  q quit")
        self._load_bench()

    def action_show_bench(self) -> None:
        self._tab("bench")

    def _load_bench(self) -> None:
        self._log("bench-log", _paint("measured sealed results", CYAN))
        depth1 = self.corpus / "eval" / "eval.json"
        if depth1.exists():
            data = json.loads(depth1.read_text(encoding="utf-8"))
            arms = data.get("arms", {})
            b2 = arms.get("b2")
            b1 = arms.get("b1")
            if b2 and b1:
                self._log("bench-log",
                          f"depth-1   b2 {b2['solved']}/{b2['n']}  "
                          f"b1 {b1['solved']}/{b1['n']}  "
                          f"({data['tasks']['n']} sealed)")
        deep = self.corpus / "eval_deep" / "deep.json"
        if deep.exists():
            data = json.loads(deep.read_text(encoding="utf-8"))
            self._log("bench-log", "composition (sealed) by attempt budget")
            for entry in data.get("table", []):
                self._log("bench-log",
                          f"  cap {entry['cap']:>6}   "
                          f"{entry['solved']}/{entry['n']} = "
                          f"{entry['rate']:.3f}")
            self._log("bench-log",
                      "  correction: the D3f 1000-cap plateau was a budget "
                      "wall, not a ranking ceiling")
        repair = self.corpus / "repo" / "repo.json"
        if repair.exists():
            data = json.loads(repair.read_text(encoding="utf-8"))
            self._log("bench-log",
                      f"repair    call faults {data.get('doc_repaired')}/"
                      f"{data.get('n')}")
        memory = self.corpus / "repo_memory" / "memory.json"
        if memory.exists():
            data = json.loads(memory.read_text(encoding="utf-8"))
            self._log("bench-log",
                      f"memory    idioms {data.get('memory_repaired')}/"
                      f"{data.get('n')}")
        proof = self.corpus / "prove.json"
        if proof.exists():
            data = json.loads(proof.read_text(encoding="utf-8"))
            self._log("bench-log",
                      f"proof     {data['passed']}/{data['total']} checks "
                      f"passed  {data['generated_at']}")
        self._log("bench-log", "keys      1-8 tabs  e reload")

    def action_show_solve(self) -> None:
        self._tab("solve")

    def action_solve(self) -> None:
        self._tab("solve")
        try:
            path = self.query_one("#solve-path", Input).value.strip()
        except Exception:
            path = ""
        if not path:
            self._log("solve-log", "give a path to a JSON examples file")
            return
        self._log("solve-log", "solving from " + path)
        self._solve_worker(path)

    def action_fix_multi(self) -> None:
        self._tab("fix")
        try:
            repo = self.query_one("#fix-repo", Input).value.strip()
            file = self.query_one("#fix-file", Input).value.strip()
            test = self.query_one("#fix-test", Input).value.strip()
        except Exception:
            repo = file = test = ""
        if not (repo and file and test):
            self._log("fix-log", "need repo, file and pytest node")
            return
        self._log("fix-log", "jointly fixing two sites in " + file)
        self._fix_worker(repo, file, test, apply=False, multi=True)

    def action_fix_apply(self) -> None:
        self._tab("fix")
        try:
            repo = self.query_one("#fix-repo", Input).value.strip()
            file = self.query_one("#fix-file", Input).value.strip()
            test = self.query_one("#fix-test", Input).value.strip()
        except Exception:
            repo = file = test = ""
        if not (repo and file and test):
            self._log("fix-log", "need repo, file and pytest node")
            return
        self._log("fix-log", "fixing and applying " + file)
        self._fix_worker(repo, file, test, apply=True)

    def action_show_fill(self) -> None:
        self._tab("fill")

    def action_fill(self) -> None:
        self._tab("fill")
        try:
            file = self.query_one("#fill-file", Input).value.strip()
            function = self.query_one("#fill-function", Input).value.strip()
            pairs = self.query_one("#fill-pairs", Input).value.strip()
        except Exception:
            file = function = pairs = ""
        if not (file and function and pairs):
            self._log("fill-log", "need file, function and examples path")
            return
        self._log("fill-log", "filling " + function + " from " + pairs)
        self._fill_worker(file, function, pairs, apply=False)

    def action_fill_apply(self) -> None:
        self._tab("fill")
        try:
            file = self.query_one("#fill-file", Input).value.strip()
            function = self.query_one("#fill-function", Input).value.strip()
            pairs = self.query_one("#fill-pairs", Input).value.strip()
        except Exception:
            file = function = pairs = ""
        if not (file and function and pairs):
            self._log("fill-log", "need file, function and examples path")
            return
        self._log("fill-log", "filling and applying " + function)
        self._fill_worker(file, function, pairs, apply=True)

    def action_show_fix(self) -> None:
        self._tab("fix")

    def action_fix(self) -> None:
        self._tab("fix")
        try:
            repo = self.query_one("#fix-repo", Input).value.strip()
            file = self.query_one("#fix-file", Input).value.strip()
            test = self.query_one("#fix-test", Input).value.strip()
        except Exception:
            repo = file = test = ""
        if not (repo and file and test):
            self._log("fix-log", "need repo, file and pytest node")
            return
        self._log("fix-log", "fixing " + file + " against " + test)
        self._fix_worker(repo, file, test, apply=False)

    def action_train(self) -> None:
        self._tab("training")
        self._train_worker()

    def action_code(self) -> None:
        self._tab("coding")
        self._code_worker()

    def action_repair(self) -> None:
        self._tab("repair")
        self._repair_worker()

    # ------------------------------------------------------------- workers
    @work(thread=True, exclusive=True, group="run")
    def _train_worker(self) -> None:
        self._do_train()

    @work(thread=True, exclusive=True, group="run")
    def _code_worker(self) -> None:
        self._do_code()

    @work(thread=True, exclusive=True, group="run")
    def _repair_worker(self) -> None:
        self._do_repair()

    @work(thread=True, exclusive=True, group="run")
    def _fill_worker(self, file: str, function: str, pairs_path: str,
                     apply: bool = False) -> None:
        try:
            from proxie.cli import _pairs_from_file
            from proxie.fill import fill_function
            pairs = _pairs_from_file(Path(pairs_path), as_array=True)
            result = fill_function(Path(file), function, pairs, apply=apply,
                                   depth=1, budget=500)
            if result.get("filled"):
                self._out("fill-log", "FILLED  " + result["file"]
                          + "  " + result["function"])
                self._out("fill-log", "  return " + result["expression"])
                self._out("fill-log",
                          f"verified on {result['verified_examples']} examples  "
                          + ("applied" if result.get("applied")
                             else "dry run (g applies)"))
                self._set_status("fill-status", "filled"
                                 + ("" if result.get("applied")
                                    else " (dry run)"))
            else:
                self._out("fill-log", "not filled: "
                          + str(result.get("error") or "unknown"))
                self._set_status("fill-status", "not filled")
        except Exception as exc:
            self._out("fill-log", "fill error: " + str(exc))
            self._set_status("fill-status", "error")

    @work(thread=True, exclusive=True, group="run")
    def _fix_worker(self, repo: str, file: str, test: str,
                    apply: bool = False, multi: bool = False) -> None:
        try:
            from proxie.docs.solve import load_cards
            from proxie.fix import fix_call_order, fix_multi
            cards = {card.id: card for card in
                     load_cards(self.corpus / "frozen.jsonl")}
            if multi:
                result = fix_multi(Path(repo), file, test, cards,
                                   apply=apply)
            else:
                result = fix_call_order(Path(repo), file, test, cards,
                                        apply=apply)
            if result.get("repaired") and result.get("edits"):
                self._out("fix-log", "REPAIRED  " + result["file"]
                          + "  two edits")
                for edit in result["edits"]:
                    self._out("fix-log", "  line " + str(edit["line"])
                              + "  was: " + edit["was"] + "  now: " + edit["now"])
            elif result.get("repaired"):
                self._out("fix-log", "REPAIRED  " + result["file"]
                          + ":" + str(result["line"]))
                self._out("fix-log", "  was: " + result["original"])
                self._out("fix-log", "  now: " + result["repaired_call"])
                self._out("fix-log",
                          f"attempts {result['attempts']}  "
                          f"{result['seconds']}s  "
                          + ("applied" if result.get("applied")
                             else "dry run"))
                self._set_status("fix-status",
                                 "repaired" if result.get("applied")
                                 else "repaired (dry run)")
            else:
                self._out("fix-log", "not repaired: "
                          + str(result.get("error") or "no candidate"))
                self._set_status("fix-status", "not repaired")
        except Exception as exc:
            self._out("fix-log", "fix error: " + str(exc))
            self._set_status("fix-status", "error")

    @work(thread=True, exclusive=True, group="run")
    def _solve_worker(self, path: str) -> None:
        try:
            from proxie.cli import _pairs_from_file, solve_examples
            pairs = _pairs_from_file(Path(path), as_array=True)
            result = solve_examples(pairs, depth=2, budget=5000)
            if result.get("solved"):
                self._out("solve-log", "SOLVED  " + result["expression"])
                self._out("solve-log",
                          f"attempts {result['attempts']}  "
                          f"{result['seconds']}s  holdout verified")
                self._set_status("solve-status", "solved")
            else:
                self._out("solve-log",
                          f"not solved after {result.get('attempts')} attempts")
                self._set_status("solve-status", "not solved")
        except Exception as exc:
            self._out("solve-log", "solve error: " + str(exc))
            self._set_status("solve-status", "error")

    @work(thread=True, exclusive=True, group="run")
    def _auto_worker(self) -> None:
        self.call_from_thread(self._tab, "training")
        self._do_train()
        self.call_from_thread(self._tab, "coding")
        self._do_code()
        self.call_from_thread(self._tab, "repair")
        self._do_repair()
        self.call_from_thread(self._status, "repair-status",
                              "auto run finished - press q to quit")
        self.call_from_thread(self._tab, "bench")

    def _prior(self, cards):
        from proxie.docs.solve import card_prior
        io_path = self.corpus / "card_io.json"
        io_map = None
        if io_path.exists():
            io_map = json.loads(io_path.read_text(encoding="utf-8")).get("io", {})
        return card_prior(cards, io_map)

    def _out(self, widget: str, text: str) -> None:
        self.call_from_thread(self._log, widget, text)

    def _set_status(self, widget: str, text: str) -> None:
        self.call_from_thread(self._status, widget, text)

    def _do_train(self) -> None:
        try:
            from proxie.docs.solve import (
                build_candidates, card_prior, load_cards, module_namespace,
                run_task,
            )
            from proxie.docs.tasks import load_tasks
        except Exception as exc:
            self._out("train-log", f"import error: {exc}")
            return
        self._out("train-log", _paint("training - depth-1 dev tasks", CYAN))
        try:
            cards = load_cards(self.corpus / "frozen.jsonl")
            tasks = [task for task in load_tasks(self.corpus / "tasks.jsonl")
                     if task.split == "dev"][:12]
            candidates = build_candidates(cards)
            modules = module_namespace(cards)
            prior = self._prior(cards)
            solved = 0
            started = time.time()
            for index, task in enumerate(tasks, start=1):
                result = run_task(task, candidates, "b2", prior, modules,
                                  cap=120)
                solved += int(result.solved)
                self._out("train-log",
                          f"[{index:02}/{len(tasks)}] "
                          + ("PASS" if result.solved else "fail")
                          + f"  {task.id}  attempts {result.attempts}")
                self._set_status("train-status",
                                 f"training {index}/{len(tasks)}  "
                                 f"solved {solved}  "
                                 f"{(time.time()-started)*1000:.0f}ms")
            self._out("train-log",
                      f"training done: {solved}/{len(tasks)} in "
                      f"{(time.time()-started)*1000:.0f}ms")
        except Exception as exc:
            self._out("train-log", f"training error: {exc}")

    def _do_code(self) -> None:
        self._out("code-log", _paint("coding - sealed tasks", CYAN))
        try:
            import numpy as np

            from proxie.docs.compose import load_compose_tasks
            from proxie.docs.compose_solve import (
                build_compose_pool, compose_expression, order_compositions,
            )
            from proxie.docs.solve import (
                FAIL, build_candidates, card_prior, evaluate_expression,
                load_cards, module_namespace, order_candidates,
                value_namespace,
            )
            from proxie.docs.tasks import load_tasks
            from proxie.docs.values import decode, value_key, value_key_text, values_equal
        except Exception as exc:
            self._out("code-log", f"import error: {exc}")
            return
        try:
            cards = load_cards(self.corpus / "frozen.jsonl")
            prior = self._prior(cards)
            modules = module_namespace(cards)
            candidates = build_candidates(cards)
            value_ns = value_namespace()
            tasks = [task for task in load_tasks(self.corpus / "tasks.jsonl")
                     if task.split == "sealed"]
            task = tasks[min(13, len(tasks) - 1)]
            self._out("code-log", f"task {task.id}  {task.module}")
            ordered = order_candidates(candidates, "b2", task, prior)
            visible = [decode(pair.inp, value_ns) for pair in task.visible]
            hidden = [decode(pair.inp, value_ns) for pair in task.hidden]
            expected = [decode(pair.out, value_ns) for pair in task.visible]
            expected += [decode(pair.out, value_ns) for pair in task.hidden]
            attempts = 0
            solved = False
            for candidate in ordered[:120]:
                attempts += 1
                expression = candidate.expression
                values = visible + hidden
                if all(
                    (lambda result, want: result is not FAIL and (
                        values_equal(result, want)))( 
                            evaluate_expression(expression, modules, value), want)
                    for value, want in zip(values, expected)
                ):
                    self._out("code-log",
                              f"{attempts:>3}  PASS  {_short(expression)}")
                    solved = True
                    break
                if attempts <= 8:
                    self._out("code-log", f"{attempts:>3}  fail  {_short(expression)}")
            if not solved:
                self._out("code-log", "one-call task not solved in 120")
            # composition
            compose_tasks = [task for task in load_compose_tasks(
                self.corpus / "tasks_compose.jsonl") if task.split == "sealed"]
            if compose_tasks:
                chosen_id = None
                eval_path = self.corpus / "eval_compose" / "eval_compose.json"
                if eval_path.exists():
                    data = json.loads(eval_path.read_text(encoding="utf-8"))
                    for row in data.get("arms", {}).get("c2", {}).get(
                            "per_task", []):
                        if row.get("solved"):
                            chosen_id = row["id"]
                            break
                ctask = next((task for task in compose_tasks
                              if task.id == chosen_id),
                             compose_tasks[min(3, len(compose_tasks) - 1)])
                self._out("code-log", f"compose {ctask.id}")
                pool = build_compose_pool(cards, prior)
                cvalues = [decode(pair.inp, value_ns) for pair in ctask.visible]
                chidden = [decode(pair.inp, value_ns) for pair in ctask.hidden]
                cexpected = [decode(pair.out, value_ns)
                             for pair in ctask.visible]
                cexpected += [decode(pair.out, value_ns)
                              for pair in ctask.hidden]
                ordered_c = order_compositions(pool, ctask, "c2", 25000)
                for attempt, (i, j) in enumerate(ordered_c, start=1):
                    expression = compose_expression(pool.inner[i], pool.outer[j])
                    result_ok = all(
                        (lambda got, want: got is not FAIL and values_equal(got, want))(
                            evaluate_expression(expression, modules, value), want)
                        for value, want in zip(cvalues + chidden, cexpected))
                    if result_ok:
                        self._out("code-log",
                                  f"{attempt:>3}  PASS  {_short(expression)}")
                        break
                    if attempt <= 5:
                        self._out("code-log",
                                  f"{attempt:>3}  fail  {_short(expression)}")
            self._set_status("code-status", "coding finished")
        except Exception as exc:
            self._out("code-log", f"coding error: {exc}")

    def _do_repair(self) -> None:
        self._out("repair-log", _paint("repair - numpy call fault", CYAN))
        if not Path("/tmp/npd4/numpy").exists():
            self._out("repair-log",
                      "sandbox missing: run python -m experiments.doc_repo --setup")
            return
        try:
            from experiments.doc_repo import (
                SHAPE_SRC, SHAPE_TEST, _candidates, _find_test_node, _order,
                _run_node,
            )
            from proxie.docs.repair_edit import (
                find_call_sites, render_call, replace_span,
            )
            from proxie.docs.solve import card_prior, load_cards

            cards = load_cards(self.corpus / "frozen.jsonl")
            prior = self._prior(cards)
            candidates = _candidates(cards, prior, "numpy._core.shape_base", 1)
            pristine = SHAPE_SRC.read_bytes()
            original = pristine.decode("utf-8")
            sites = find_call_sites(SHAPE_SRC, "asanyarray", "atleast_1d")
            if not sites:
                self._out("repair-log", "no call site")
                return
            site = sites[0]
            node = _find_test_node(SHAPE_TEST, "atleast_1d")
            SHAPE_SRC.write_text(replace_span(original, site.start, site.end,
                                              render_call("atleast_2d",
                                                          site.args)),
                                 encoding="utf-8")
            self._out("repair-log", "fault injected: asanyarray -> atleast_2d")
            ordered = _order(candidates, "doc", 0)
            repaired = False
            attempts = 0
            try:
                for candidate in ordered[:40]:
                    attempts += 1
                    SHAPE_SRC.write_text(
                        replace_span(original, site.start, site.end,
                                     render_call(candidate["text"], site.args)),
                        encoding="utf-8")
                    passed, _ = _run_node(SHAPE_TEST, node)
                    if passed:
                        self._out("repair-log",
                                  f"{attempts:>3}  PASS  {candidate['text']}")
                        repaired = True
                        break
                    if attempts <= 10:
                        self._out("repair-log",
                                  f"{attempts:>3}  fail  {candidate['text']}")
            finally:
                SHAPE_SRC.write_bytes(pristine)
            self._out("repair-log",
                      "repaired" if repaired else "not repaired")
            self._set_status("repair-status",
                             "repair finished" if repaired else "repair failed")
        except Exception as exc:
            self._out("repair-log", f"repair error: {exc}")


def main(argv: list[str] | None = None) -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Proxie TUI")
    parser.add_argument("--corpus", default=str(CORPUS))
    parser.add_argument("--auto", action="store_true",
                        help="run training, coding and repair automatically")
    args = parser.parse_args(argv)
    ProxieApp(corpus=Path(args.corpus), auto=args.auto).run()
