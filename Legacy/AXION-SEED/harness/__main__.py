"""CLI for freezing harness.lock and running the <60s G0a selftest."""
from __future__ import annotations
import argparse, json, pathlib, shutil, sys, time
from harness import (
    attempt,
    freeze_harness,
    make_task,
    record,
    run_isolation_probes,
    score,
    validate_ledger_chain,
    verify_harness_lock,
)

DUMMY_POLICY = (
    "import json, pathlib, sys\n"
    "out = sys.argv[sys.argv.index('--trace-out') + 1]\n"
    "spec = json.loads(pathlib.Path('task_spec.json').read_text())\n"
    "preds = [0 for _ in spec.get('eval_inputs', [])]\n"
    "pathlib.Path(out).write_text(json.dumps({'predictions': preds, 'eval_inputs': spec.get('eval_inputs', []), 'tokens': 16}))\n"
)

def run_selftest(root: pathlib.Path) -> int:
    t0 = time.perf_counter()
    lock_obj = freeze_harness(root, force=False)
    verify_harness_lock(root)
    run_id = "_selftest_tmp"
    run_dir = root / "runs" / run_id
    if run_dir.exists():
        shutil.rmtree(run_dir)
    log_path = root / "logs" / "selftest.log"
    run_isolation_probes(root, run_id, log_path)

    for t in range(4):
        spec = make_task(seed=100 + t, family="parity", level=0)
        tr = attempt(spec, root, run_id, [sys.executable, "-c", DUMMY_POLICY], attempt_idx=0)
        sc = score(spec, tr, root, run_id, check_flaky=True)
        record(
            {"tick": t, "task_id": spec["public"]["task_id"], "seed": 100 + t, "level": 0, "score": max(0.0, sc), "attempts": 1, "skill_ids": [], "ckpt_sha256": "0" * 64},
            {"tick": t, "wall_ms": tr["wall_ms"], "rss_peak_mb": 16.0, "tokens": 16},
            root,
            run_id,
        )

    # Inject simulated torn tail and test --resume recovery
    core_file = run_dir / "ticks_core.jsonl"
    with open(core_file, "ab") as f:
        f.write(b'{"attempts":1,"broken_torn_line')
    next_tick, _, entries = validate_ledger_chain(root, run_id, drop_torn_tail=True)
    assert next_tick == 4 and len(entries) == 4, "Torn-tail resume failed"

    spec4 = make_task(seed=104, family="parity", level=0)
    tr4 = attempt(spec4, root, run_id, [sys.executable, "-c", DUMMY_POLICY], attempt_idx=0)
    sc4 = score(spec4, tr4, root, run_id)
    record(
        {"tick": 4, "task_id": spec4["public"]["task_id"], "seed": 104, "level": 0, "score": sc4, "attempts": 1, "skill_ids": [], "ckpt_sha256": "0" * 64},
        {"tick": 4, "wall_ms": tr4["wall_ms"], "rss_peak_mb": 16.0, "tokens": 16},
        root,
        run_id,
    )
    validate_ledger_chain(root, run_id, drop_torn_tail=False)
    shutil.rmtree(run_dir)
    dt = time.perf_counter() - t0
    if dt >= 60.0:
        print(f"HARNESS FAIL duration={dt:.2f}s", file=sys.stderr)
        return 2
    print(f"HARNESS OK sha256={lock_obj['lock_sha256']} duration_s={dt:.2f}")
    return 0

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["freeze", "selftest"])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path.cwd()
    if args.cmd == "freeze":
        lock_obj = freeze_harness(root, force=args.force)
        print(f"FROZEN sha256={lock_obj['lock_sha256']}")
        sys.exit(0)
    sys.exit(run_selftest(root))

if __name__ == "__main__":
    main()
