"""Smoke tests for the Proxie TUI."""
from __future__ import annotations

import asyncio
import json

from textual.widgets import Input, RichLog, TabbedContent

from proxie.tui.app import ProxieApp


def test_tui_mounts_and_reads_environment() -> None:
    async def run() -> None:
        app = ProxieApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await pilot.pause()
            tabs = app.query_one(TabbedContent)
            assert tabs.active == "environment"
            log = app.query_one("#env-log", RichLog)
            text = "\n".join(str(line) for line in log.lines)
            assert "corpus" in text
            assert "cards" in text
            assert app.query_one("#train-log", RichLog) is not None
            assert app.query_one("#solve-log", RichLog) is not None
            assert app.query_one("#fix-log", RichLog) is not None
            assert app.query_one("#fill-log", RichLog) is not None
            assert app.query_one("#fill-file", Input) is not None
            assert app.query_one("#solve-path").placeholder

    asyncio.run(run())


def test_tui_bindings_present() -> None:
    keys = set()
    for binding in ProxieApp.BINDINGS:
        keys.add(binding[0] if isinstance(binding, tuple)
                 else getattr(binding, "key", ""))
    assert {"t", "c", "r", "e", "q", "s", "f", "a", "m", "p", "g",
            "5", "6", "7", "8"} <= keys


def test_tui_fix_runs(tmp_path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "mod.py").write_text(
        "import numpy as np\n\n\ndef shift2(x):\n"
        "    return np.roll(2, x)\n")
    (repo / "test_mod.py").write_text(
        "import numpy as np\nfrom mod import shift2\n\n\n"
        "def test_shift2():\n"
        "    assert np.array_equal(shift2(np.array([1, 2, 3])),"
        " np.array([2, 3, 1]))\n")

    async def run() -> None:
        app = ProxieApp()
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause(0.4)
            app.query_one("#fix-repo", Input).value = str(repo)
            app.query_one("#fix-file", Input).value = "mod.py"
            app.query_one("#fix-test", Input).value = "test_mod.py::test_shift2"
            app.action_fix()
            for _ in range(150):
                await pilot.pause(0.2)
                if not app.workers:
                    break
            await pilot.pause(0.3)
            log = app.query_one("#fix-log", RichLog)
            text = "\n".join(str(line) for line in log.lines)
            assert "REPAIRED" in text

    asyncio.run(run())


def test_tui_fill_runs(tmp_path) -> None:
    source = tmp_path / "mod.py"
    source.write_text("import numpy as np\n\n\ndef shift2(x):\n"
                      "    return None\n")
    pairs = [
        {"in": [1, 2, 3, 4], "out": [3, 4, 1, 2]},
        {"in": [5, 6, 7, 8], "out": [7, 8, 5, 6]},
        {"in": [9, 10, 11, 12], "out": [11, 12, 9, 10]},
    ]
    pairs_path = tmp_path / "pairs.json"
    pairs_path.write_text(json.dumps(pairs))

    async def run() -> None:
        app = ProxieApp()
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause(0.4)
            app.query_one("#fill-file", Input).value = str(source)
            app.query_one("#fill-function", Input).value = "shift2"
            app.query_one("#fill-pairs", Input).value = str(pairs_path)
            app.action_fill()
            for _ in range(150):
                await pilot.pause(0.2)
                if not app.workers:
                    break
            await pilot.pause(0.3)
            log = app.query_one("#fill-log", RichLog)
            text = "\n".join(str(line) for line in log.lines)
            assert "FILLED" in text
            assert "np.roll" in text

    asyncio.run(run())
