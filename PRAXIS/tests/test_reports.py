"""Tests for the experiment report builders and the evidence dashboard."""
from __future__ import annotations

import json
from pathlib import Path

from experiments import build_site, report, report_transfer


def _eval(round_no: int, overall: float, unlocked: int = 0,
          initial_failed: int = 4, depth: int = 2, tag: str = "final"):
    return {
        "tag": tag,
        "round": round_no,
        "overall": overall,
        "unlocked": unlocked,
        "initial_failed_n": initial_failed,
        "unlock_rate": (unlocked / initial_failed) if initial_failed else 0.0,
        "library_size": 3,
        "memory_size": 5,
        "rows": [
            {"family": "ilist", "depth": depth, "n": 2, "solved": round(overall * 2),
             "rate": overall, "unlocked": unlocked, "methods": {}, "elapsed": 0.0},
        ],
    }


def _result(seed: int, rate: float, unlocked: int) -> dict:
    return {
        "config": {"seed": seed, "families": ["ilist", "iagg", "ipred"],
                   "eval_n": 2, "eval_families": []},
        "wall": 10.0,
        "library_stats": {"entries": 3},
        "memory_stats": {"entries": 5},
        "evals": [_eval(0, 0.4, 0, tag="initial"),
                  _eval(10, rate, unlocked, tag="final")],
        "rounds": 10,
    }


def _write_run(root: Path, name: str, payload: dict) -> None:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "result.json").write_text(json.dumps(payload), encoding="utf-8")


def test_main_report_writes_ci_tables(tmp_path):
    results = tmp_path / "runs"
    for arm, seed, rate, unlocked in (
            ("full", 0, 0.9, 3), ("full", 1, 0.8, 2),
            ("frozen", 0, 0.4, 0), ("frozen", 1, 0.4, 0)):
        payload = _result(seed, rate, unlocked)
        _write_run(results, f"{arm}_seed{seed}", payload)
    out_dir = tmp_path / "fig"
    report_path = tmp_path / "RESULTS.md"
    rc = report.main(["--results", str(results),
                      "--baseline", str(tmp_path / "missing.json"),
                      "--out-dir", str(out_dir),
                      "--report", str(report_path)])
    assert rc == 0
    text = report_path.read_text(encoding="utf-8")
    assert "95% CI" in text
    assert "Paired arm comparisons" in text
    assert "Per-seed final solve rate" in text
    assert "| full |" in text
    assert (out_dir / "learning_curves.png").is_file()
    assert (out_dir / "by_depth.png").is_file()


def _transfer_result(seed: int, rate: float, heldin: float) -> dict:
    payload = _result(seed, rate, 2)
    payload["transfer"] = {
        "condition": "transfer", "arm": "full",
        "train_families": ["ilist", "iagg", "ipred"],
        "test_families": ["str", "slist"],
        "heldin_final": _eval(10, heldin, 3, initial_failed=4, depth=2,
                              tag="heldin_final"),
    }
    payload["evals"].append(_eval(10, heldin, 3, initial_failed=4, depth=2,
                                  tag="heldin_final"))
    return payload


def test_transfer_report_ignores_heldin_probe(tmp_path):
    results = tmp_path / "runs"
    for seed in (0, 1):
        _write_run(results, f"transfer_seed{seed}",
                   _transfer_result(seed, 0.5, 0.9))
    report_path = tmp_path / "RESULTS_TRANSFER.md"
    rc = report_transfer.main(["--results", str(results),
                               "--out-dir", str(tmp_path / "fig"),
                               "--report", str(report_path)])
    assert rc == 0
    text = report_path.read_text(encoding="utf-8")
    assert "unseen-family rate" in text
    # the transfer score must come from the run's final eval (0.5), not the
    # held-in probe (0.9) appended afterwards
    row = [line for line in text.splitlines() if line.startswith("| transfer |")]
    assert row
    cells = [cell.strip() for cell in row[0].strip("|").split("|")]
    # condition, unseen-family rate, CI, unlocked, held-in rate
    assert cells[1] == "0.500"
    assert cells[4] == "0.900"


def test_build_site_writes_self_contained_dashboard(tmp_path, monkeypatch):
    results = tmp_path / "runs"
    for arm, seed, rate, unlocked in (
            ("full", 0, 0.9, 3), ("frozen", 0, 0.4, 0)):
        _write_run(results, f"{arm}_seed{seed}", _result(seed, rate, unlocked))
    transfer = tmp_path / "transfer"
    _write_run(transfer, "transfer_seed0", _transfer_result(0, 0.5, 0.9))
    monkeypatch.setattr(build_site, "_repo_card", lambda: "<p>stub</p>")
    out = tmp_path / "dashboard.html"
    rc = build_site.main(["--results", str(results),
                          "--transfer", str(transfer),
                          "--figures", str(tmp_path / "nofig"),
                          "--transfer-figures", str(tmp_path / "nofig2"),
                          "--out", str(out)])
    assert rc == 0
    html = out.read_text(encoding="utf-8")
    assert "PRAXIS" in html and "evidence dashboard" in html
    assert "Learning-curve arms" in html
    assert "Transfer to unseen families" in html
    assert "stub" in html
    # no external resource references: fully self-contained
    assert "http://" not in html and "https://" not in html
