"""D6 - regression sweep across the doc-grounded instruments.

Two tiers:

    --tier fast   manifests, corpus counts, D2 sealed eval, 250-cap budget sweep
    --tier full   the above plus composition eval, D4/D4b/D4c repair harnesses

Expected values are the measured results recorded in the plan; a mismatch is
reported as FAIL, not auto-updated.  Outputs go to runs/docs/regression/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(args: list[str], timeout: float = 600.0) -> tuple[int, str, str]:
    proc = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True,
                          timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr


def _check(rows: list[dict], name: str, passed: bool, detail: str,
           seconds: float = 0.0) -> None:
    rows.append({"check": name, "pass": bool(passed), "detail": detail,
                 "seconds": round(seconds, 1)})


def _manifest_check(rows: list[dict], corpus: Path) -> None:
    frozen = corpus / "frozen.jsonl"
    manifest = json.loads((corpus / "manifest.json").read_text())
    _check(rows, "frozen hash", manifest["frozen"]["sha256"] == _sha256(frozen),
           "manifest " + manifest["frozen"]["sha256"][:12] + " vs file "
           + _sha256(frozen)[:12])
    tasks = corpus / "tasks.jsonl"
    tasks_manifest = json.loads((corpus / "tasks_manifest.json").read_text())
    _check(rows, "tasks hash",
           tasks_manifest["tasks"]["sha256"] == _sha256(tasks),
           "tasks.jsonl")
    compose = corpus / "tasks_compose.jsonl"
    compose_manifest = json.loads(
        (corpus / "tasks_compose_manifest.json").read_text())
    _check(rows, "compose hash",
           compose_manifest["tasks"]["sha256"] == _sha256(compose),
           "tasks_compose.jsonl")
    census = json.loads((corpus / "census.json").read_text())
    totals = census["totals"]
    _check(rows, "corpus counts",
           totals["cards_kept"] == 435 and totals["examples_validated"] == 1782,
           f"cards {totals['cards_kept']}, examples "
           f"{totals['examples_validated']}")
    _check(rows, "task counts",
           tasks_manifest["tasks"]["count"] == 67
           and tasks_manifest["stats"]["cards_with_tasks"] == 59,
           f"tasks {tasks_manifest['tasks']['count']} from "
           f"{tasks_manifest['stats']['cards_with_tasks']} cards")
    _check(rows, "compose counts",
           compose_manifest["tasks"]["count"] == 120
           and compose_manifest["stats"]["templates"] == 99,
           f"compose {compose_manifest['tasks']['count']} from "
           f"{compose_manifest['stats']['templates']} templates")
    io_path = corpus / "card_io.json"
    shapes_path = corpus / "card_shapes.json"
    _check(rows, "annotations",
           io_path.exists() and shapes_path.exists(),
           "card_io.json and card_shapes.json present")


def _d2_check(rows: list[dict], corpus: Path) -> None:
    started = time.perf_counter()
    code, _, err = _run([sys.executable, "-m", "experiments.doc_eval",
                         "--corpus", str(corpus), "--split", "sealed",
                         "--arms", "b0,b1,b2", "--cap", "120",
                         "--out", "/tmp/reg_d2"], timeout=300)
    elapsed = time.perf_counter() - started
    if code != 0:
        _check(rows, "D2 sealed eval", False, "rc " + str(code) + " " + err[-120:],
               elapsed)
        return
    data = json.loads(Path("/tmp/reg_d2/eval.json").read_text())
    arms = data["arms"]
    _check(rows, "D2 b2 sealed",
           arms["b2"]["solved"] == 27 and arms["b2"]["n"] == 27,
           f"{arms['b2']['solved']}/{arms['b2']['n']}", elapsed)
    _check(rows, "D2 b1 sealed", arms["b1"]["solved"] == 9,
           f"{arms['b1']['solved']}/{arms['b1']['n']}")


def _sweep_check(rows: list[dict], corpus: Path) -> None:
    started = time.perf_counter()
    code, _, err = _run([sys.executable, "-m", "experiments.doc_budget_sweep",
                         "--corpus", str(corpus), "--split", "sealed",
                         "--max-cap", "250", "--caps", "250",
                         "--out", "/tmp/reg_sweep"], timeout=300)
    elapsed = time.perf_counter() - started
    if code != 0:
        _check(rows, "D3f sweep 250", False,
               "rc " + str(code) + " " + err[-120:], elapsed)
        return
    data = json.loads(Path("/tmp/reg_sweep/sweep.json").read_text())
    c2 = data["table"][0]["c2"]
    _check(rows, "D3f c2 @250", c2["solved"] == 18,
           f"{c2['solved']}/{c2['n']}", elapsed)


def _compose_check(rows: list[dict], corpus: Path) -> None:
    started = time.perf_counter()
    code, _, err = _run([sys.executable, "-m",
                         "experiments.doc_compose_eval", "--corpus",
                         str(corpus), "--split", "sealed", "--arms",
                         "c0,c1,c2,c2s", "--cap", "1000", "--out",
                         "/tmp/reg_compose"], timeout=600)
    elapsed = time.perf_counter() - started
    if code != 0:
        _check(rows, "D3 compose eval", False,
               "rc " + str(code) + " " + err[-120:], elapsed)
        return
    data = json.loads(Path("/tmp/reg_compose/eval_compose.json").read_text())
    arms = data["arms"]
    _check(rows, "D3 c2 sealed",
           arms["c2"]["solved"] == 24 and arms["c2"]["n"] == 38,
           f"{arms['c2']['solved']}/{arms['c2']['n']}", elapsed)
    _check(rows, "D3 c2s sealed", arms["c2s"]["solved"] == 25,
           f"{arms['c2s']['solved']}/{arms['c2s']['n']}")


def _repair_checks(rows: list[dict], corpus: Path) -> None:
    jobs = [
        ("D4 call repair", ["-m", "experiments.doc_repo", "--corpus",
                            str(corpus), "--out", "/tmp/reg_repo"],
         Path("/tmp/reg_repo"), "repo.json", "doc_repaired", 5),
        ("D4b order repair", ["-m", "experiments.doc_repo_argswap",
                              "--corpus", str(corpus), "--out",
                              "/tmp/reg_argswap"],
         Path("/tmp/reg_argswap"), "argswap.json", "doc_repaired", 3),
        ("D4b scanned", ["-m", "experiments.doc_repo_argswap_scan",
                         "--corpus", str(corpus), "--out",
                         "/tmp/reg_scan", "--limit", "12"],
         Path("/tmp/reg_scan"), "scan.json", "doc_repaired", 3),
        ("D4c memory", ["-m", "experiments.doc_repair_memory", "--corpus",
                        str(corpus), "--out", "/tmp/reg_memory"],
         Path("/tmp/reg_memory"), "memory.json", "memory_repaired", 5),
    ]
    for name, args, path, filename, field, expected in jobs:
        started = time.perf_counter()
        code, _, err = _run([sys.executable, *args], timeout=900)
        elapsed = time.perf_counter() - started
        if code != 0:
            _check(rows, name, False, "rc " + str(code) + " " + err[-120:],
                   elapsed)
            continue
        data = json.loads((path / filename).read_text())
        actual = data.get(field)
        _check(rows, name, actual == expected,
               f"{actual}/{data.get('n')}", elapsed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D6 regression sweep")
    parser.add_argument("--corpus", default="runs/docs")
    parser.add_argument("--tier", default="fast", choices=["fast", "full"])
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    corpus = Path(args.corpus)
    out = Path(args.out) if args.out else corpus / "regression"
    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    started = time.time()
    _manifest_check(rows, corpus)
    _d2_check(rows, corpus)
    _sweep_check(rows, corpus)
    if args.tier == "full":
        _compose_check(rows, corpus)
        _repair_checks(rows, corpus)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "command": "python -m experiments.doc_regression " + " ".join(sys.argv[1:]),
        "tier": args.tier,
        "checks": rows,
        "passed": sum(1 for row in rows if row["pass"]),
        "failed": sum(1 for row in rows if not row["pass"]),
        "runtime_seconds": round(time.time() - started, 1),
    }
    (out / "regression.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Regression sweep (D6) - tier " + args.tier, ""]
    lines.append("    " + payload["command"])
    lines.append("")
    lines.append("| check | status | detail | s |")
    lines.append("|---|---|---|---|")
    for row in rows:
        lines.append("| " + row["check"] + " | "
                     + ("PASS" if row["pass"] else "FAIL") + " | "
                     + row["detail"].replace("|", "\\|") + " | "
                     + str(row["seconds"]) + " |")
    lines.append("")
    lines.append("**" + str(payload["passed"]) + " passed, "
                 + str(payload["failed"]) + " failed, "
                 + str(payload["runtime_seconds"]) + " s.**")
    lines.append("")
    (out / "regression.md").write_text("\n".join(lines) + "\n",
                                       encoding="utf-8")
    print(f"tier {args.tier}: {payload['passed']} passed, "
          f"{payload['failed']} failed, {payload['runtime_seconds']}s")
    for row in rows:
        print(("PASS " if row["pass"] else "FAIL ") + row["check"]
              + "  " + row["detail"])
    print(f"wrote {out / 'regression.md'}")
    return 0 if payload["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
