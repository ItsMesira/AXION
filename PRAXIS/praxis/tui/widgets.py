"""Reusable TUI widgets for the PRAXIS studio."""
from __future__ import annotations

from textual.widgets import Static
from textual.containers import Vertical


class StatCard(Vertical):
    """A large-number card: value on top, label underneath."""

    def __init__(self, label: str, value: str = "—", *, id: str | None = None,
                 accent: str = "") -> None:
        super().__init__(id=id, classes=f"stat-card {accent}".strip())
        self._label = label
        self._value = value

    def compose(self):
        yield Static(self._value, classes="stat-value")
        yield Static(self._label, classes="stat-label")

    def set_value(self, value: str) -> None:
        self._value = value
        self.query_one(".stat-value", Static).update(value)


class CodeBlock(Static):
    """Syntax-highlighted Python output."""

    def __init__(self, code: str = "", *, id: str | None = None) -> None:
        super().__init__("", id=id, classes="code-block")
        self._code = code
        self._mounted = False

    def on_mount(self) -> None:
        self._mounted = True
        self._refresh_code()

    def set_code(self, code: str) -> None:
        self._code = code
        if self._mounted:
            self._refresh_code()

    def _refresh_code(self) -> None:
        from rich.syntax import Syntax
        if not self._code.strip():
            self.update("[dim]no program yet[/dim]")
            return
        self.update(Syntax(self._code, "python", theme="monokai",
                           word_wrap=True, padding=0))


class PanelTitle(Static):
    def __init__(self, text: str) -> None:
        super().__init__(text.upper(), classes="panel-title")


class MiniLabel(Static):
    def __init__(self, text: str) -> None:
        super().__init__(text, classes="mini-label")
