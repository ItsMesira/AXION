"""One-command proof test (skips the nested pytest run)."""
from __future__ import annotations

from proxie.prove import run_proof


def test_proof_all_checks_pass(tmp_path) -> None:
    payload = run_proof(skip_tests=True, out_dir=tmp_path)
    assert payload["all_passed"], payload["checks"]
    assert payload["passed"] == payload["total"]
    assert {row["check"] for row in payload["checks"]} >= {
        "sealed scoreboard", "solve from examples", "fix one call",
        "fill from examples", "fix two calls jointly",
    }
