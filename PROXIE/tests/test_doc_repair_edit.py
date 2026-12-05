"""Tests for AST call-site editing used by the D4 harness."""
from __future__ import annotations

from proxie.docs.repair_edit import (
    find_call_sites,
    render_call,
    replace_span,
)


def test_find_and_replace_call_site(tmp_path) -> None:
    path = tmp_path / "mod.py"
    source = (
        "def f(x):\n"
        "    a = helper(x)\n"
        "    return helper(a)\n"
    )
    path.write_text(source, encoding="utf-8")
    sites = find_call_sites(path, "helper", function="f")
    assert len(sites) == 2
    assert sites[0].args == ["x"]
    assert sites[1].args == ["a"]
    patched = replace_span(source, sites[0].start, sites[0].end,
                           render_call("other", sites[0].args))
    assert "a = other(x)" in patched
    assert "return helper(a)" in patched
    assert sites[0].enclosing == "f"


def test_min_args_filter(tmp_path) -> None:
    path = tmp_path / "mod.py"
    path.write_text("def g():\n    return f()\n", encoding="utf-8")
    assert find_call_sites(path, "f", min_args=1) == []
