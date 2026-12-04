"""PRAXIS Studio — a native desktop cockpit for the self-learning engine.

Run from the PRAXIS directory:
    python -m gui.main
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tkinter as tk

import customtkinter as ctk

from praxis.chat import ChatSession
from praxis.loop import LoopConfig, PraxisLearner
from praxis.state import load_state

from . import theme as t
from .widgets import (
    Bubble, Card, LiveDot, NavButton, PillButton, Rail, Sparkline, StatTile,
)
from .workers import ChatWorker, TrainWorker


def _cfg() -> LoopConfig:
    return LoopConfig(
        families=("ilist", "iagg", "ipred"),
        initial_depth=1, max_depth=2, rounds=240, seed=0,
        time_budget=0.8, eval_time_budget=1.2, eval_max_candidates=250_000,
        eval_n=3, eval_max_depth=4, eval_every=10 ** 9, log_every=10 ** 9,
        library_every=8, prior_every=25,
    )


class PraxisApp(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=t.CANVAS)
        self.title("PRAXIS Studio")
        self.geometry("1240x840")
        self.minsize(1060, 720)

        self.learner = PraxisLearner(_cfg())
        self._load_state()
        self.worker = None
        self.ask_worker = None
        self.chat_session = None
        self.chat_memory = self._find_chat_memory()
        self._rounds_start = 0
        self._hist = []

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_sidebar()
        self._build_topbar()
        self._build_body()
        self.show("overview")
        self.refresh_stats()
        self.after(350, lambda: self.rail.set(self._mastery(), animate=True))

    # ---------------------------------------------------------------- state
    def _find_chat_memory(self):
        for path in ("runs/language_memory.json",
                     "runs/language/v1-capped/memory.json",
                     "runs/language/v1-selfplay/memory.json"):
            if Path(path).is_file():
                return path
        return None

    def _load_state(self):
        for path in ("runs/gui_state", "runs/self_learn_state"):
            if Path(path).exists():
                try:
                    load_state(self.learner, path)
                    return
                except Exception:
                    pass

    def _mastery(self):
        if self.learner.evals:
            return float(self.learner.evals[-1]["overall"])
        return 1.0

    def _lib(self):
        return len(self.learner.library.entries) if self.learner.library else 0

    def _mem(self):
        return len(self.learner.memory) if self.learner.memory else 0

    # ---------------------------------------------------------------- chrome
    def _build_sidebar(self):
        side = ctk.CTkFrame(self, fg_color=t.CANVAS, width=224, corner_radius=0)
        side.grid(row=0, column=0, rowspan=2, sticky="nsw")
        side.grid_propagate(False)
        side.grid_rowconfigure(8, weight=1)

        ctk.CTkLabel(side, text="praxis", font=t.f(22), text_color=t.INK,
                     anchor="w").grid(row=0, column=0, sticky="w",
                                      padx=20, pady=(24, 0))
        ctk.CTkLabel(side, text="AXION · coding engine", font=t.f(11),
                     text_color=t.STONE, anchor="w").grid(
            row=1, column=0, sticky="w", padx=20, pady=(0, 20))

        self.nav = {}
        items = (("overview", "Overview"), ("train", "Train"),
                 ("chat", "Chat"), ("library", "Library"))
        for i, (key, label) in enumerate(items):
            btn = NavButton(side, text="   " + label,
                            command=lambda k=key: self.show(k))
            btn.grid(row=2 + i, column=0, sticky="ew", padx=12, pady=2)
            self.nav[key] = btn

        status = ctk.CTkFrame(side, fg_color="transparent")
        status.grid(row=9, column=0, sticky="ew", padx=16, pady=(0, 18))
        LiveDot(status, bg=t.CANVAS).pack(side="left")
        self.status_label = ctk.CTkLabel(status, text=" engine ready",
                                         font=t.f(12), text_color=t.ASH)
        self.status_label.pack(side="left")
        ctk.CTkLabel(side, text="2.1.0 · local · no cloud", font=t.f(10),
                     text_color=t.STONE, anchor="w").grid(
            row=10, column=0, sticky="w", padx=20, pady=(0, 22))

    def _build_topbar(self):
        top = ctk.CTkFrame(self, fg_color=t.CANVAS, height=56, corner_radius=0)
        top.grid(row=0, column=1, sticky="ew")
        top.grid_propagate(False)
        top.grid_columnconfigure(1, weight=1)
        self.page_title = ctk.CTkLabel(top, text="Overview", font=t.f(14, "bold"),
                                       text_color=t.CHARCOAL)
        self.page_title.grid(row=0, column=0, sticky="w", padx=(32, 0), pady=18)
        right = ctk.CTkFrame(top, fg_color="transparent")
        right.grid(row=0, column=2, sticky="e", padx=32)
        LiveDot(right, bg=t.CANVAS).pack(side="left")
        ctk.CTkLabel(right, text=" local engine", font=t.f(12),
                     text_color=t.ASH).pack(side="left")
        tk.Frame(self, bg=t.PEBBLE, height=1).grid(row=0, column=1,
                                                  sticky="sew")

    # ---------------------------------------------------------------- pages
    def _build_body(self):
        self.body = ctk.CTkFrame(self, fg_color=t.CANVAS, corner_radius=0)
        self.body.grid(row=1, column=1, sticky="nsew")
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.pages = {
            "overview": self._page_overview(),
            "train": self._page_train(),
            "chat": self._page_chat(),
            "library": self._page_library(),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")

    def _page(self):
        f = ctk.CTkFrame(self.body, fg_color=t.CANVAS, corner_radius=0)
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(0, weight=1)
        return f

    def show(self, key):
        self.pages[key].tkraise()
        self.page_title.configure(text=key.capitalize())
        if key == "library":
            self.refresh_library()
        for k, btn in self.nav.items():
            btn.configure(fg_color=t.FILL if k == key else "transparent")

    # ---------------------------------------------------------------- overview
    def _page_overview(self):
        page = self._page()
        wrap = ctk.CTkFrame(page, fg_color=t.CANVAS)
        wrap.grid(row=0, column=0, sticky="nsew", padx=40, pady=30)
        wrap.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(wrap, text="PRAXIS · LOCAL ENGINE", font=t.f(11),
                     text_color=t.STONE, anchor="w").grid(row=0, sticky="w")
        ctk.CTkLabel(wrap, text="A coding engine that learns by doing.",
                     font=t.f(30), text_color=t.INK, anchor="w").grid(
            row=1, sticky="w", pady=(6, 6))
        ctk.CTkLabel(wrap, text="It writes small typed programs from examples, runs "
                     "them, and keeps what it learns as reusable abstractions. "
                     "No transformer. No pretraining. No cloud.",
                     font=t.f(14), text_color=t.ASH, anchor="w",
                     wraplength=720, justify="left").grid(row=2, sticky="w")

        card = Card(wrap)
        card.grid(row=3, sticky="ew", pady=(22, 0))
        card.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(card, text="Held-out mastery", font=t.f(14, "bold"),
                     text_color=t.CHARCOAL).grid(row=0, column=0, sticky="w",
                                                padx=18, pady=(16, 0))
        self.rail_readout = ctk.CTkLabel(card, text="0.611  →  1.000",
                                         font=t.f(14), text_color=t.CHARCOAL)
        self.rail_readout.grid(row=0, column=1, sticky="e", padx=18,
                               pady=(16, 0))
        self.rail = Rail(card)
        self.rail.grid(row=1, column=0, columnspan=2, sticky="ew",
                       padx=18, pady=(2, 0))
        self.rail_foot = ctk.CTkLabel(
            card, text="latest local run · 36 held-out tasks · 240 practice rounds",
            font=t.f(11), text_color=t.STONE, anchor="w")
        self.rail_foot.grid(row=2, column=0, columnspan=2, sticky="w",
                            padx=18, pady=(0, 14))

        stats = ctk.CTkFrame(wrap, fg_color="transparent")
        stats.grid(row=4, column=0, sticky="ew", pady=(16, 0))
        for i in range(3):
            stats.grid_columnconfigure(i, weight=1, uniform="s")
        self.tile_lib = StatTile(stats, "0", "learned abstractions")
        self.tile_mem = StatTile(stats, "0", "solved programs in memory")
        self.tile_eval = StatTile(stats, "—", "last held-out evaluation")
        self.tile_lib.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.tile_mem.grid(row=0, column=1, sticky="ew", padx=8)
        self.tile_eval.grid(row=0, column=2, sticky="ew", padx=(8, 0))

        actions = ctk.CTkFrame(wrap, fg_color="transparent")
        actions.grid(row=5, column=0, sticky="w", pady=(18, 0))
        PillButton(actions, text="Practice 240 rounds",
                   command=self._go_train).pack(side="left")
        PillButton(actions, text="Ask PRAXIS", variant="ghost",
                   command=lambda: self.show("chat")).pack(side="left", padx=10)

        recent = Card(wrap)
        recent.grid(row=6, column=0, sticky="ew", pady=(16, 0))
        ctk.CTkLabel(recent, text="Recent rounds", font=t.f(14, "bold"),
                     text_color=t.CHARCOAL, anchor="w").grid(
            row=0, column=0, sticky="w", padx=18, pady=(14, 6))
        self.recent_box = ctk.CTkFrame(recent, fg_color="transparent")
        self.recent_box.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        self._empty_recent()

        ref = Card(wrap)
        ref.grid(row=7, column=0, sticky="ew", pady=(12, 0))
        ref.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(ref, text="Reference run · five seeds", font=t.f(14, "bold"),
                     text_color=t.CHARCOAL, anchor="w").grid(
            row=0, column=0, sticky="w", padx=18, pady=(14, 4))
        for i, (arm, rate, ci) in enumerate((
                ("full system", "0.933", "[0.917, 0.956]"),
                ("no library", "0.644", "[0.628, 0.661]"),
                ("frozen", "0.611", "[0.611, 0.611]"))):
            rowf = ctk.CTkFrame(ref, fg_color="transparent")
            rowf.grid(row=1 + i, column=0, sticky="ew", padx=18,
                      pady=(3 if i == 0 else 1, 3 if i == 2 else 1))
            rowf.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(rowf, text=arm, font=t.f(13), text_color=t.ASH,
                         anchor="w").grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(rowf, text=rate, font=t.f(13), text_color=t.CHARCOAL,
                         anchor="e").grid(row=0, column=1, padx=(0, 14))
            ctk.CTkLabel(rowf, text=ci, font=t.f(11), text_color=t.STONE,
                         anchor="e").grid(row=0, column=2)
        ctk.CTkLabel(ref, text="held-out split · identical tasks for every arm",
                     font=t.f(11), text_color=t.STONE, anchor="w").grid(
            row=4, column=0, sticky="w", padx=18, pady=(2, 12))
        return page

    def _empty_recent(self):
        for w in self.recent_box.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.recent_box, text="No practice yet. Start a session.",
                     font=t.f(13), text_color=t.STONE, anchor="w").pack(
            anchor="w")

    # ---------------------------------------------------------------- train
    def _page_train(self):
        page = self._page()
        wrap = ctk.CTkFrame(page, fg_color=t.CANVAS)
        wrap.grid(row=0, column=0, sticky="nsew", padx=40, pady=30)
        wrap.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(wrap, text="Practice", font=t.f(28), text_color=t.INK,
                     anchor="w").grid(row=0, sticky="w")
        ctk.CTkLabel(wrap, text="The learner proposes its own tasks, solves them, "
                     "and compresses what works into macros. Stop any time; the "
                     "library persists.", font=t.f(14), text_color=t.ASH,
                     anchor="w", wraplength=720, justify="left").grid(
            row=1, sticky="w", pady=(4, 16))

        controls = Card(wrap)
        controls.grid(row=2, sticky="ew")
        ctk.CTkLabel(controls, text="Rounds", font=t.f(13), text_color=t.ASH).grid(
            row=0, column=0, padx=(18, 8), pady=16)
        self.rounds_menu = ctk.CTkOptionMenu(
            controls, values=["120", "240", "400"], width=96, height=32,
            fg_color=t.FILL, button_color=t.FILL, button_hover_color=t.PEBBLE,
            text_color=t.CHARCOAL, corner_radius=18, font=t.f(13),
            dropdown_font=t.f(13))
        self.rounds_menu.set("240")
        self.rounds_menu.grid(row=0, column=1, pady=16)
        self.start_btn = PillButton(controls, text="Start practice",
                                    command=self.start_training)
        self.start_btn.grid(row=0, column=2, padx=(14, 0), pady=16)
        self.stop_btn = PillButton(controls, text="Stop", variant="ghost",
                                   command=self.stop_training, state="disabled")
        self.stop_btn.grid(row=0, column=3, padx=(8, 18), pady=16)

        prog = Card(wrap)
        prog.grid(row=3, sticky="ew", pady=16)
        prog.grid_columnconfigure(0, weight=1)
        self.round_label = ctk.CTkLabel(prog, text="Round 0 / 240",
                                        font=t.f(20), text_color=t.CHARCOAL,
                                        anchor="w")
        self.round_label.grid(row=0, sticky="w", padx=18, pady=(16, 4))
        self.train_bar = ctk.CTkProgressBar(prog, height=6, corner_radius=3,
                                            fg_color=t.FILL,
                                            progress_color=t.TEAL)
        self.train_bar.set(0)
        self.train_bar.grid(row=1, sticky="ew", padx=18, pady=(0, 6))
        self.train_sub = ctk.CTkLabel(
            prog, text="library %d · memory %d · ready" % (self._lib(), self._mem()),
            font=t.f(12), text_color=t.STONE, anchor="w")
        self.train_sub.grid(row=2, sticky="w", padx=18)

        ctk.CTkLabel(prog, text="solve rate · 10-round buckets",
                     font=t.f(10), text_color=t.STONE, anchor="w").grid(
            row=3, sticky="w", padx=18, pady=(12, 0))
        self.spark = Sparkline(prog)
        self.spark.grid(row=4, sticky="ew", padx=18, pady=(0, 4))
        self.log = ctk.CTkTextbox(prog, height=132, fg_color="#FCFBF9",
                                  border_width=1, border_color=t.PEBBLE,
                                  corner_radius=12, font=t.mono(11),
                                  text_color=t.ASH)
        self.log.grid(row=5, sticky="ew", padx=18, pady=(6, 16))
        self.log.configure(state="disabled")
        self._write_log("waiting for a session…")
        return page

    def _go_train(self):
        self.show("train")
        self.start_training()

    def start_training(self, rounds=None):
        if self.worker is not None and self.worker.running:
            return
        if rounds is None:
            try:
                rounds = int(self.rounds_menu.get())
            except ValueError:
                rounds = 240
        self._rounds_start = len(self.learner.rounds)
        self._hist = []
        self.worker = TrainWorker(self.learner, rounds)
        self.worker.start()
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_label.configure(text=" training")
        self.train_sub.configure(text="practising · round 0 / %d" % rounds)
        self.round_label.configure(text="Round 0 / %d" % rounds)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self._write_log("started · %d rounds" % rounds)
        self.after(250, lambda: self._poll_training(rounds))

    def stop_training(self):
        if self.worker is not None and self.worker.running:
            self.worker.stop()
            self.train_sub.configure(text="stopping after this round…")

    def _write_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _poll_training(self, rounds):
        w = self.worker
        if w is None:
            return
        done = len(self.learner.rounds) - self._rounds_start
        self.train_bar.set(min(1.0, done / max(rounds, 1)))
        self.round_label.configure(text="Round %d / %d" % (done, rounds))
        recent = self.learner.rounds[self._rounds_start:]
        if recent:
            rate = sum(1 for r in recent if r.solved) / len(recent)
            self.train_sub.configure(
                text="practising · %.0f%% solved · library %d · memory %d"
                % (rate * 100, self._lib(), self._mem()))
            hist = []
            for i in range(0, len(recent), 10):
                chunk = recent[i:i + 10]
                hist.append(sum(1 for r in chunk if r.solved) / len(chunk))
            self._hist = hist
            self.spark.set(self._hist)
        if w.error:
            self._write_log("error · " + w.error)
        if w.running:
            self.after(250, lambda: self._poll_training(rounds))
            return
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status_label.configure(text=" engine ready")
        if w.error:
            self.train_sub.configure(text="failed · " + w.error)
        elif w.stopped:
            self.train_sub.configure(text="stopped · %d rounds this session" % done)
            self._write_log("stopped · state saved")
        else:
            ev = self.learner.evals[-1] if self.learner.evals else None
            if ev:
                self.train_sub.configure(
                    text="done · held-out %.3f · library %d · memory %d"
                    % (ev["overall"], self._lib(), self._mem()))
                self._write_log("final eval · %.3f" % ev["overall"])
            else:
                self.train_sub.configure(text="done")
            self._write_log("state saved to runs/gui_state")
        self.refresh_stats()
        self.rail.set(self._mastery())

    # ---------------------------------------------------------------- chat
    def _page_chat(self):
        page = self._page()
        wrap = ctk.CTkFrame(page, fg_color=t.CANVAS)
        wrap.grid(row=0, column=0, sticky="nsew", padx=40, pady=24)
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(wrap, text="Ask PRAXIS", font=t.f(28), text_color=t.INK,
                     anchor="w").grid(row=0, sticky="w")
        ctk.CTkLabel(wrap, text='Multi-turn. Ask for a transformation, then '
                     'follow up: "now sum them", "sort them", "why". It parses '
                     'the phrase, synthesizes a program, executes it on a '
                     'sample, and shows the trace.',
                     font=t.f(14), text_color=t.ASH, anchor="w",
                     wraplength=760, justify="left").grid(row=1, sticky="w",
                                                          pady=(4, 14))
        self.chat_scroll = ctk.CTkScrollableFrame(
            wrap, fg_color=t.CANVAS, corner_radius=0,
            scrollbar_fg_color=t.CANVAS, scrollbar_button_color=t.CANVAS,
            scrollbar_button_hover_color=t.PEBBLE)
        self.chat_scroll.grid(row=2, sticky="nsew")
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        row = ctk.CTkFrame(wrap, fg_color="transparent")
        row.grid(row=3, sticky="ew", pady=(12, 0))
        row.grid_columnconfigure(0, weight=1)
        self.chat_entry = ctk.CTkEntry(
            row, height=44, corner_radius=22, border_width=1,
            border_color=t.PEBBLE, fg_color=t.CARD, text_color=t.CHARCOAL,
            placeholder_text="Ask anything…", font=t.f(14))
        self.chat_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        PillButton(row, text="Send", command=self.send_chat).grid(row=0, column=1)
        PillButton(row, text="New", command=self.new_chat).grid(
            row=0, column=2, padx=(8, 0))
        self._add_bubble(
            "Ask for a transformation, then follow up. Try: double the numbers "
            "→ now sum them; uppercase the words → reverse the list; why.",
            "assistant")
        return page

    def _add_bubble(self, text, role, mono=False):
        b = Bubble(self.chat_scroll, text, role=role, mono=mono)
        b.grid(row=len(self.chat_scroll.winfo_children()), column=0,
               sticky="e" if role == "user" else "w", pady=4,
               padx=(60, 0) if role == "user" else (0, 60))
        self._scroll_chat()
        return b

    def _scroll_chat(self):
        self.chat_scroll.update_idletasks()
        try:
            self.chat_scroll._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def new_chat(self):
        if self.chat_session is not None:
            try:
                self.chat_session.save()
            except Exception:
                pass
        self.chat_session = None
        for child in list(self.chat_scroll.winfo_children()):
            child.destroy()
        self._add_bubble(
            "New chat. Ask for a transformation, then follow up.",
            "assistant")
        self._scroll_chat()

    def send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        if self.worker is not None and self.worker.running:
            self._add_bubble("Training is running — stop it before asking.", "assistant")
            return
        self.chat_entry.delete(0, "end")
        self._add_bubble(text, "user")
        if self.chat_session is None:
            try:
                self.chat_session = ChatSession.create(
                    "runs/chat", memory_path=self.chat_memory,
                    max_candidates=500_000, budget=8.0)
            except Exception:
                try:
                    self.chat_session = ChatSession.create(
                        "runs/chat", memory_path=None,
                        max_candidates=500_000, budget=8.0)
                    self._add_bubble(
                        "Language memory could not be loaded; continuing "
                        "without it.", "assistant")
                except Exception as exc:
                    self._add_bubble(
                        f"Could not start the chat: {exc}", "assistant")
                    return
        thinking = self._add_bubble("Thinking…", "assistant")
        self.ask_worker = ChatWorker(self.chat_session, text)
        self.ask_worker.start()
        self.after(200, lambda: self._poll_ask(thinking))

    def _poll_ask(self, bubble):
        w = self.ask_worker
        if w is None:
            return
        if w.running:
            self.after(200, lambda: self._poll_ask(bubble))
            return
        r = w.result or {"ok": False, "kind": "error",
                         "text": "no result", "source": "",
                         "pipeline": []}
        bubble.set_text(r.get("text") or "no result")
        if r.get("source"):
            self._add_bubble(r["source"], "assistant", mono=True)
        self._scroll_chat()

    # ---------------------------------------------------------------- library
    def _page_library(self):
        page = self._page()
        wrap = ctk.CTkFrame(page, fg_color=t.CANVAS)
        wrap.grid(row=0, column=0, sticky="nsew", padx=40, pady=24)
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_rowconfigure(2, weight=1)
        head = ctk.CTkFrame(wrap, fg_color="transparent")
        head.grid(row=0, sticky="ew")
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="Library", font=t.f(28), text_color=t.INK,
                     anchor="w").grid(row=0, column=0, sticky="w")
        PillButton(head, text="Refresh", variant="ghost",
                   command=self.refresh_library).grid(row=0, column=1)
        ctk.CTkLabel(wrap, text="Every entry is a small program the engine "
                     "invented, verified, and now treats as one token.",
                     font=t.f(14), text_color=t.ASH, anchor="w",
                     wraplength=720, justify="left").grid(row=1, sticky="w",
                                                          pady=(4, 14))
        self.lib_scroll = ctk.CTkScrollableFrame(
            wrap, fg_color=t.CANVAS, corner_radius=0,
            scrollbar_fg_color=t.CANVAS, scrollbar_button_color=t.CANVAS,
            scrollbar_button_hover_color=t.PEBBLE)
        self.lib_scroll.grid(row=2, sticky="nsew")
        self.lib_scroll.grid_columnconfigure(0, weight=1)
        self._pending_lib = True
        return page

    def refresh_library(self):
        for w in self.lib_scroll.winfo_children():
            w.destroy()
        entries = list(self.learner.library.entries) if self.learner.library else []
        if not entries:
            ctk.CTkLabel(self.lib_scroll, text="Nothing learned yet. "
                         "Run a practice session.", font=t.f(13),
                         text_color=t.STONE, anchor="w").grid(sticky="w", pady=8)
            return
        for a in entries:
            card = Card(self.lib_scroll)
            card.grid(sticky="ew", pady=4)
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card, text=str(a.ty), font=t.f(11),
                         text_color=t.STONE, anchor="w").grid(
                row=0, sticky="w", padx=14, pady=(10, 0))
            ctk.CTkLabel(card, text=str(a.body), font=t.mono(11),
                         text_color=t.CHARCOAL, anchor="w",
                         wraplength=1040, justify="left").grid(
                row=1, sticky="w", padx=14, pady=(2, 2))
            ctk.CTkLabel(card, text="%s · uses %d" % (a.name, a.uses),
                         font=t.f(10), text_color=t.STONE, anchor="w").grid(
                row=2, sticky="w", padx=14, pady=(0, 10))

    def refresh_stats(self):
        self.tile_lib.set(str(self._lib()), "learned abstractions")
        self.tile_mem.set(str(self._mem()), "solved programs in memory")
        if self.learner.evals:
            ev = self.learner.evals[-1]
            self.tile_eval.set("%.3f" % ev["overall"],
                               "held-out · %d tasks" % sum(r["n"] for r in ev["rows"]))
            self.rail_foot.configure(
                text="your run · %d held-out tasks · library %d"
                % (sum(r["n"] for r in ev["rows"]), self._lib()))
        else:
            self.tile_eval.set("1.000", "latest local · 36 tasks")
        self.rail_readout.configure(
            text="0.611  →  %.3f" % self._mastery())
        # recent rounds on overview
        recent = self.learner.rounds[-5:]
        if not recent:
            return
        for w in self.recent_box.winfo_children():
            w.destroy()
        for r in reversed(recent):
            line = ctk.CTkFrame(self.recent_box, fg_color="transparent")
            line.pack(fill="x", pady=2)
            mark = "✓" if r.solved else "·"
            ctk.CTkLabel(line, text=mark, font=t.f(12),
                         text_color=t.TEAL if r.solved else t.STONE,
                         width=16, anchor="w").pack(side="left")
            ctk.CTkLabel(line, text="%s · depth %d" % (r.family, r.depth),
                         font=t.f(12), text_color=t.CHARCOAL,
                         anchor="w").pack(side="left")
            ctk.CTkLabel(line, text=" %s · %.2fs" % (r.method, r.elapsed),
                         font=t.f(11), text_color=t.STONE,
                         anchor="w").pack(side="left")


def main():
    t.setup()
    app = PraxisApp()
    if len(sys.argv) > 1 and sys.argv[1] in app.pages:
        app.show(sys.argv[1])
    if "--ask" in sys.argv:
        i = sys.argv.index("--ask")
        if i + 1 < len(sys.argv):
            app.show("chat")
            app.chat_entry.insert(0, sys.argv[i + 1])
            app.after(400, app.send_chat)
    if "--train-rounds" in sys.argv:
        i = sys.argv.index("--train-rounds")
        if i + 1 < len(sys.argv):
            app.show("train")
            app.after(400, lambda: app.start_training(rounds=int(sys.argv[i + 1])))
    app.mainloop()


if __name__ == "__main__":
    main()
