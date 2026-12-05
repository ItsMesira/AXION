"""Tests for proxie fill (write a function body from examples)."""
from __future__ import annotations

import importlib.util

import numpy as np

from proxie.docs.tasks import Pair
from proxie.docs.values import encode, kind_of
from proxie.fill import fill_function


def _pairs():
    pairs = []
    for data in ([1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]):
        value = np.array(data)
        output = np.roll(value, 2)
        pairs.append(Pair(inp=encode(value), out=encode(output),
                          inp_kind=kind_of(value), out_kind=kind_of(output)))
    return pairs


def _stub(tmp_path):
    path = tmp_path / "mod.py"
    path.write_text("import numpy as np\n\n\ndef shift2(x):\n"
                    "    return None\n")
    return path


def test_fill_rewrites_stub(tmp_path) -> None:
    path = _stub(tmp_path)
    result = fill_function(path, "shift2", _pairs(), apply=True, depth=1,
                           budget=300)
    assert result["filled"]
    assert "np.roll(x, 2)" in path.read_text()
    spec = importlib.util.spec_from_file_location("filled_mod", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert np.array_equal(module.shift2(np.array([1, 2, 3, 4])),
                          np.array([3, 4, 1, 2]))


def test_fill_dry_run_does_not_write(tmp_path) -> None:
    path = _stub(tmp_path)
    before = path.read_text()
    result = fill_function(path, "shift2", _pairs(), apply=False, depth=1,
                           budget=300)
    assert result["filled"]
    assert path.read_text() == before
