"""Tests for PRAXIS Studio (the Textual TUI)."""
from __future__ import annotations
import asyncio
import time

from textual.widgets import TabbedContent

from praxis.tui import PraxisApp


def _run(coro):
    return asyncio.run(coro)


def test_app_boots_and_tab_actions():
    async def go():
        app = PraxisApp()
        async with app.run_test(size=(140, 44)) as pilot:
            await pilot.pause()
            assert app.query_one("#tabs", TabbedContent).active == "tab-train"
            for wid in ("#families", "#depth", "#rounds", "#budget", "#state-path",
                        "#start", "#pause", "#stop", "#save", "#evaluate",
                        "#card-round", "#card-rate", "#spark", "#progress",
                        "#train-log", "#round-table"):
                assert app.query_one(wid) is not None
            app.action_show_use()
            await pilot.pause(0.2)
            assert app.query_one("#tabs", TabbedContent).active == "tab-use"
            assert app.query_one("#ask-input") is not None
            app.action_show_library()
            await pilot.pause(0.2)
            assert app.query_one("#library-table") is not None
            app.action_show_help()
            await pilot.pause(0.2)
            assert app.query_one("#help-scroll") is not None
    _run(go())


def test_short_training_updates_telemetry():
    async def go():
        app = PraxisApp()
        async with app.run_test(size=(140, 44)) as pilot:
            await pilot.pause()
            app.query_one("#rounds").value = "3"
            app.query_one("#quick").value = True
            await pilot.pause(0.1)
            await pilot.click("#start")
            tn = app.query_one("#train-pane")
            deadline = time.time() + 90
            while time.time() < deadline:
                await pilot.pause()
                await asyncio.sleep(0.15)
                if tn._thread is not None and not tn._thread.is_alive():
                    break
            assert tn._thread is not None and not tn._thread.is_alive()
            assert app.query_one("#card-round")._value == "3 / 3"
            assert app.query_one("#tabs", TabbedContent).active == "tab-train"
    _run(go())


def test_use_ask_produces_python():
    async def go():
        app = PraxisApp()
        async with app.run_test(size=(140, 44)) as pilot:
            await pilot.pause()
            app.action_show_use()
            await pilot.pause(0.2)
            app.query_one("#ask-input").value = "sum of squares"
            await pilot.pause(0.1)
            await pilot.click("#ask-go")
            deadline = time.time() + 90
            status = ""
            while time.time() < deadline:
                await pilot.pause()
                await asyncio.sleep(0.15)
                status = str(app.query_one("#use-status").render())
                if "pytest" in status.lower() or "unsupported" in status.lower():
                    break
            assert "pytest" in status.lower()
            code = app.query_one("#use-code")._code
            assert "def solve(xs)" in code
            assert "sum(" in code
    _run(go())
