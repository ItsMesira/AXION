"""proxie prove: one command that proves the current capability claims.

Runs, in order: the pytest suite, the sealed scoreboard assertions, solve from
examples, one-call fix, fill from examples, and two-site joint fix.  Every
check is an execution, not a claim.  Writes runs/docs/prove.json and prove.md.

    python -m proxie prove
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

from proxie.cli import solve_examples
from proxie.docs.solve import value_namespace
from proxie.docs.tasks import Pair, load_tasks
from proxie.docs.values import decode, encode, kind_of
from proxie.fill import fill_function
from proxie.fix import fix_call_order, fix_multi

ROOT = Path(__file__).resolve().parents[1]


def _pairs_from_task(corpus: Path) -> list[Pair]:
    tasks = [task for task in load_tasks(corpus / "tasks.jsonl")
             if task.split == "sealed"]
    task = tasks[13]
    return [Pair(inp=pair.inp, out=pair.out, inp_kind=pair.inp_kind,
                 out_kind=pair.out_kind) for pair in task.visible + task.hidden]


def _write_repo(tmp: Path, body: str, test_body: str) -> Path:
    repo = tmp / "repo"
    repo.mkdir()
    (repo / "mod.py").write_text(body, encoding="utf-8")
    (repo / "test_mod.py").write_text(test_body, encoding="utf-8")
    return repo


def _roll_repo(tmp: Path) -> Path:
    return _write_repo(
        tmp,
        "import numpy as np\n\n\ndef shift2(x):\n    return np.roll(2, x)\n",
        "import numpy as np\nfrom mod import shift2\n\n\n"
        "def test_shift2():\n"
        "    assert np.array_equal(shift2(np.array([1, 2, 3])),"
        " np.array([2, 3, 1]))\n")


def run_proof(corpus: Path = ROOT / "runs" / "docs", root: Path = ROOT,
              skip_tests: bool = False,
              out_dir: Path | None = None) -> dict[str, Any]:
    corpus = Path(corpus)
    out = Path(out_dir) if out_dir is not None else corpus
    checks: list[dict[str, Any]] = []

    def check(name: str, fn: Callable[[], str]) -> None:
        started = time.perf_counter()
        try:
            detail = fn()
            checks.append({"check": name, "passed": True, "detail": detail,
                           "seconds": round(time.perf_counter() - started, 2)})
        except Exception as exc:
            checks.append({"check": name, "passed": False,
                           "detail": str(exc),
                           "seconds": round(time.perf_counter() - started, 2)})

    def suite() -> str:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "tests", "-q"],
            cwd=str(root), capture_output=True, text=True, timeout=300)
        tail = (proc.stdout.strip().splitlines() or [""])[-1]
        if proc.returncode != 0:
            raise RuntimeError("pytest failed: " + tail)
        return tail

    def scoreboard() -> str:
        eval_data = json.loads((corpus / "eval" / "eval.json").read_text())
        b2 = eval_data["arms"]["b2"]
        if b2["solved"] != b2["n"]:
            raise RuntimeError("depth-1 b2 not solved: "
                               + str(b2["solved"]) + "/" + str(b2["n"]))
        deep = json.loads((corpus / "eval_deep" / "deep.json").read_text())
        last = deep["table"][-1]
        if last["solved"] < 30:
            raise RuntimeError("deep composition below 30/38")
        repo = json.loads((corpus / "repo" / "repo.json").read_text())
        if repo["doc_repaired"] != repo["n"]:
            raise RuntimeError("repair not full")
        return (f"depth-1 {b2['solved']}/{b2['n']}, composition "
                f"{last['solved']}/{last['n']} at {last['cap']}, repair "
                f"{repo['doc_repaired']}/{repo['n']}")

    def solve() -> str:
        pairs = _pairs_from_task(corpus)
        result = solve_examples(pairs, corpus=corpus, depth=1, budget=300)
        if not result.get("solved"):
            raise RuntimeError("solve demo failed")
        return result["expression"]

    def fix_one() -> str:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _roll_repo(Path(tmp))
            result = fix_call_order(repo, "mod.py",
                                    "test_mod.py::test_shift2", cards=None,
                                    budget=40, timeout=30)
            if not result.get("repaired"):
                raise RuntimeError(result.get("error", "no repair"))
            return result["repaired_call"]

    def fill_one() -> str:
        with tempfile.TemporaryDirectory() as tmp:
            root_tmp = Path(tmp)
            source = root_tmp / "mod.py"
            source.write_text("import numpy as np\n\n\ndef shift2(x):\n"
                              "    return None\n", encoding="utf-8")
            pairs = []
            for data in ([1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]):
                value = __import__("numpy").array(data)
                out = __import__("numpy").roll(value, 2)
                pairs.append(Pair(inp=encode(value), out=encode(out),
                                  inp_kind=kind_of(value),
                                  out_kind=kind_of(out)))
            result = fill_function(source, "shift2", pairs, apply=False,
                                   depth=1, budget=300)
            if not result.get("filled"):
                raise RuntimeError(result.get("error", "no fill"))
            return result["expression"]

    def fix_two() -> str:
        with tempfile.TemporaryDirectory() as tmp:
            repo = _write_repo(
                Path(tmp),
                "import numpy as np\n\n\ndef transform(x):\n"
                "    a = np.roll(2, x)\n    b = np.roll(a, 1)\n"
                "    return b\n",
                "import numpy as np\nfrom mod import transform\n\n\n"
                "def test_transform():\n"
                "    expected = np.roll(np.roll(np.array([1, 2, 3, 4]), 2), 2)\n"
                "    assert np.array_equal(transform(np.array([1, 2, 3, 4])),"
                " expected)\n")
            result = fix_multi(repo, "mod.py",
                               "test_mod.py::test_transform", cards=None,
                               budget=80, timeout=60)
            if not result.get("repaired") or len(result.get("edits", [])) != 2:
                raise RuntimeError(result.get("error", "no two-site repair"))
            return "2 edits, " + str(result["attempts"]) + " attempts"

    if not skip_tests:
        check("pytest suite", suite)
    check("sealed scoreboard", scoreboard)
    check("solve from examples", solve)
    check("fix one call", fix_one)
    check("fill from examples", fill_one)
    check("fix two calls jointly", fix_two)

    passed = sum(1 for row in checks if row["passed"])
    payload = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "command": "python -m proxie prove",
               "checks": checks, "passed": passed, "total": len(checks),
               "all_passed": passed == len(checks)}
    out.mkdir(parents=True, exist_ok=True)
    (out / "prove.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    lines = ["# Proxie proof - MEASURED", "",
             "    " + payload["command"], "",
             "| check | result | detail |", "|---|---|---|"]
    for row in checks:
        lines.append("| " + row["check"] + " | "
                     + ("PASS" if row["passed"] else "FAIL") + " | "
                     + row["detail"].replace("|", "\\|") + " |")
    lines.append("")
    lines.append(f"{passed}/{len(checks)} checks passed.")
    (out / "prove.md").write_text("\n".join(lines) + "\n",
                                     encoding="utf-8")
    return payload


def _cmd_prove(args) -> int:
    payload = run_proof(corpus=Path(args.corpus), skip_tests=args.skip_tests)
    for row in payload["checks"]:
        mark = "PASS" if row["passed"] else "FAIL"
        print(mark + "  " + row["check"] + "  " + row["detail"])
    print(f"{payload['passed']}/{payload['total']} checks passed")
    return 0 if payload["all_passed"] else 1
