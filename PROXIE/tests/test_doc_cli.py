"""Tests for the Proxie CLI."""
from __future__ import annotations

import json

import numpy as np

from proxie.cli import main


def test_cli_bench_prints_scoreboard(capsys) -> None:
    assert main(["bench"]) == 0
    out = capsys.readouterr().out
    assert "depth-1" in out
    assert "composition" in out
    assert "37/38" in out


def test_cli_solve_from_examples(tmp_path, capsys) -> None:
    inputs = [np.array([1, 2, 3, 4]), np.array([5, 6, 7, 8]),
              np.array([9, 10, 11, 12])]
    pairs = [{"in": value.tolist(), "out": np.roll(value, 2).tolist()}
             for value in inputs]
    path = tmp_path / "examples.json"
    path.write_text(json.dumps(pairs))
    rc = main(["solve", "--pairs", str(path), "--array", "--depth", "1",
               "--budget", "300"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "SOLVED" in out
    assert "holdout" in out
