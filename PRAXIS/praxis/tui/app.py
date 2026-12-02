"""PRAXIS Studio — a terminal UI for training, using and testing the engine."""
from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import Footer, Static, TabbedContent, TabPane

from .. import __version__
from .screens import HelpPane, LibraryPane, TrainPane, UsePane


class TopBar(Horizontal):
    """Brand + live status line."""

    def __init__(self, version: str) -> None:
        super().__init__(id="topbar")
        self.version = version

    def compose(self) -> ComposeResult:
        yield Static(
            "[b #6ee7a8]PRAXIS[/b #6ee7a8]  "
            "[#8b94a7]self-learning coding engine[/#8b94a7]",
            id="brand")
        yield Static(f"[#8b94a7]v{self.version}  ·[/#8b94a7]  [#6ee7a8]●[/#6ee7a8] ready",
                     id="status")


class PraxisApp(App):
    """The Studio: TRAIN, USE, LIBRARY and HELP in one terminal window."""

    TITLE = "PRAXIS Studio"
    SUB_TITLE = "self-learning coding engine"
    CSS_PATH = "styles.tcss"

    BINDINGS = [
        ("f1", "show_train", "Train"),
        ("f2", "show_use", "Use"),
        ("f3", "show_library", "Library"),
        ("f4", "show_help", "Help"),
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.learner = None          # live PraxisLearner, if a run exists
        self.state_path = "runs/tui_state"
        self.training = False

    def compose(self) -> ComposeResult:
        yield TopBar(__version__)
        with TabbedContent(initial="tab-train", id="tabs"):
            with TabPane("TRAIN", id="tab-train"):
                yield TrainPane()
            with TabPane("USE", id="tab-use"):
                yield UsePane()
            with TabPane("LIBRARY", id="tab-library"):
                yield LibraryPane()
            with TabPane("HELP", id="tab-help"):
                yield HelpPane()
        yield Footer()

    # ------------------------------------------------------------- status bar
    def set_status(self, text: str, ok: bool = True) -> None:
        dot = "[#6ee7a8]●[/#6ee7a8]" if ok else "[#ff7b72]●[/#ff7b72]"
        self.query_one("#status", Static).update(
            f"[#8b94a7]v{__version__}  ·[/#8b94a7]  {dot} {text}")

    # ------------------------------------------------------------------ tabs
    def _activate(self, tab_id: str) -> None:
        # Blur first: a focused widget inside the outgoing pane can re-focus its
        # TabPane and snap the tab back during the switch.
        try:
            self.set_focus(None)
        except Exception:
            pass
        self.query_one(TabbedContent).active = tab_id

    def action_show_train(self) -> None:
        self._activate("tab-train")

    def action_show_use(self) -> None:
        self._activate("tab-use")

    def action_show_library(self) -> None:
        self._activate("tab-library")

    def action_show_help(self) -> None:
        self._activate("tab-help")

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        if event.pane is not None and event.pane.id == "tab-library":
            try:
                self.query_one(LibraryPane).refresh_view()
            except Exception:
                pass
