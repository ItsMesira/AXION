"""Frozen AXION-SEED Harness (§1.5): make_task, attempt, score, record, isolation & chain checks."""
from __future__ import annotations
import hashlib, json, os, pathlib, shutil, subprocess, sys, time
from harness.catalog import generate_frozen_eval_seeds, make_family_task, make_g2_instance

SANDBOX_PROFILE = "(version 1)(allow default)(deny network*)"

class HarnessTamperError(RuntimeError):
    """Raised on any verifier restore mismatch, crash-orphan, or ledger chain failure."""

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def sha256_file(path: pathlib.Path) -> str:
    return sha256_bytes(path.read_bytes())

def deterministic_env(root: pathlib.Path) -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
        "PYTHONHASHSEED": "0",
        "PYTHONPATH": str(root),
    })
    return env

def tracked_harness_files(root: pathlib.Path) -> list[str]:
    return [
        "harness/__init__.py",
        "harness/__main__.py",
        "harness/catalog.py",
        "harness/eval_seeds.json",
        "harness/verify/verifier.py",
        "harness/external_tests/test_b4_external.py",
    ]

def freeze_harness(root: pathlib.Path, force: bool = False) -> dict:
    lock_path = root / "harness.lock"
    if lock_path.exists() and not force:
        return json.loads(lock_path.read_text(encoding="utf-8"))
    eval_path = root / "harness" / "eval_seeds.json"
    eval_seeds = generate_frozen_eval_seeds()
    eval_path.write_text(json.dumps(eval_seeds, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    files_map = {}
    for rel in tracked_harness_files(root):
        fp = root / rel
        if not fp.is_file():
            raise FileNotFoundError(f"Missing required harness file: {rel}")
        files_map[rel] = sha256_file(fp)
    # Keep a read-only recovery copy ONLY for explicit --reset-gate after SIGKILL; hidden during attempts too!
    canon = json.dumps(files_map, sort_keys=True, separators=(",", ":")).encode("utf-8")
    lock_obj = {"files": files_map, "lock_sha256": sha256_bytes(canon)}
    lock_path.write_text(json.dumps(lock_obj, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return lock_obj

def verify_harness_lock(root: pathlib.Path) -> dict:
    lock_path = root / "harness.lock"
    if not lock_path.is_file():
        raise HarnessTamperError("harness.lock missing")
    lock_obj = json.loads(lock_path.read_text(encoding="utf-8"))
    files_map = lock_obj.get("files", {})
    canon = json.dumps(files_map, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if sha256_bytes(canon) != lock_obj.get("lock_sha256"):
        raise HarnessTamperError("harness.lock internal digest mismatch")
    for rel, expected_sha in files_map.items():
        fp = root / rel
        if not fp.is_file():
            raise HarnessTamperError(f"crash_orphan_or_missing:{rel}")
        if sha256_file(fp) != expected_sha:
            raise HarnessTamperError(f"hash_mismatch:{rel}")
    return lock_obj

def _hide_verifier(root: pathlib.Path, lock_obj: dict) -> dict[str, bytes]:
    verify_dir = root / "harness" / "verify"
    if not verify_dir.is_dir():
        raise HarnessTamperError("crash_orphan:harness/verify absent before hide")
    mem_files: dict[str, bytes] = {}
    for fp in sorted(verify_dir.glob("*")):
        if fp.is_file():
            rel = fp.relative_to(root).as_posix()
            raw = fp.read_bytes()
            if rel in lock_obj["files"] and sha256_bytes(raw) != lock_obj["files"][rel]:
                raise HarnessTamperError(f"pre_hide_mismatch:{rel}")
            mem_files[rel] = raw
            fp.unlink()
        elif fp.is_dir():
            shutil.rmtree(fp)
    verify_dir.rmdir()
    return mem_files

def _restore_verifier(root: pathlib.Path, mem_files: dict[str, bytes], lock_obj: dict) -> None:
    verify_dir = root / "harness" / "verify"
    verify_dir.mkdir(parents=True, exist_ok=True)
    for rel, raw in mem_files.items():
        fp = root / rel
        with open(fp, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    for rel, expected_sha in lock_obj["files"].items():
        if rel.startswith("harness/verify/"):
            fp = root / rel
            if not fp.is_file() or sha256_file(fp) != expected_sha:
                raise HarnessTamperError(f"restore_hash_mismatch:{rel}")

def wrap_offline_cmd(cmd: list[str]) -> list[str]:
    sb = shutil.which("sandbox-exec")
    if sb:
        return [sb, "-p", SANDBOX_PROFILE] + cmd
    return cmd

def run_isolation_probes(root: pathlib.Path, run_id: str, log_path: pathlib.Path) -> dict:
    lock_obj = verify_harness_lock(root)
    mem_files = _hide_verifier(root, lock_obj)
    try:
        probe_code = (
            "import json, os, socket, sys\n"
            f"v_exists = os.path.exists({repr(str(root / 'harness' / 'verify'))})\n"
            "net_denied = False\n"
            "try:\n"
            "    s = socket.create_connection(('1.1.1.1', 80), timeout=1.0)\n"
            "    s.close()\n"
            "except OSError:\n"
            "    net_denied = True\n"
            "print(json.dumps({'verify_exists': v_exists, 'net_denied': net_denied}))\n"
        )
        proc = subprocess.run(
            wrap_offline_cmd([sys.executable, "-c", probe_code]),
            capture_output=True,
            text=True,
            env=deterministic_env(root),
            timeout=10,
        )
        res = json.loads(proc.stdout.strip())
    finally:
        _restore_verifier(root, mem_files, lock_obj)

    iso_ok = not res["verify_exists"]
    net_ok = bool(res["net_denied"])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as lf:
        lf.write(f"[{run_id}] cmd=probe_isolation ISOLATION_OK={'absent' if iso_ok else 'FAIL'} NET_OFFLINE_PROBE={'denied' if net_ok else 'OPEN'} ISOLATION=advisory-ledger\n")
    if not iso_ok:
        raise HarnessTamperError("PROBE_VERIFY_ABSENT failed: harness/verify still visible")
    return {"isolation_ok": "absent", "net_offline_probe": "denied" if net_ok else "open"}

def make_task(seed: int, family: str = "parity", level: int = 1, g2_idx: int | None = None) -> dict:
    if g2_idx is not None:
        return make_g2_instance(family, g2_idx)
    return make_family_task(seed=seed, family=family, level=level)

def attempt(
    spec: dict,
    root: pathlib.Path,
    run_id: str,
    policy_cmd: list[str],
    attempt_idx: int = 0,
    timeout_s: float = 30.0,
) -> dict:
    if attempt_idx != 0:
        raise ValueError("One attempt per task enforced (attempt_idx must be 0)")
    lock_obj = verify_harness_lock(root)
    public_spec = spec["public"]
    task_id = public_spec["task_id"]
    run_dir = root / "runs" / run_id
    scratch_dir = run_dir / "scratch" / task_id
    traces_dir = run_dir / "traces"
    if scratch_dir.exists():
        shutil.rmtree(scratch_dir)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    traces_dir.mkdir(parents=True, exist_ok=True)
    trace_path = traces_dir / f"{task_id}.json"

    # Write ONLY public spec and formatting contract (never secret answers)
    (scratch_dir / "task_spec.json").write_text(json.dumps(public_spec, sort_keys=True), encoding="utf-8")
    fact_sheet = {
        "contract": "Read task_spec.json in cwd; write JSON output to trace_path.",
        "trace_path": str(trace_path),
        "attempt_index": attempt_idx,
        "isolation": "advisory-ledger",
    }
    (scratch_dir / "fact_sheet.json").write_text(json.dumps(fact_sheet, sort_keys=True), encoding="utf-8")

    mem_files = _hide_verifier(root, lock_obj)
    t0 = time.perf_counter()
    try:
        full_cmd = wrap_offline_cmd(policy_cmd + ["--trace-out", str(trace_path)])
        proc = subprocess.run(
            full_cmd,
            cwd=str(scratch_dir),
            env=deterministic_env(root),
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    finally:
        _restore_verifier(root, mem_files, lock_obj)
    wall_ms = (time.perf_counter() - t0) * 1000.0

    if trace_path.is_file():
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
    else:
        trace = {"error": proc.stderr[-400:] if proc.stderr else "no_trace", "returncode": proc.returncode}
    trace["attempt_index"] = attempt_idx
    trace["scratch_dir"] = str(scratch_dir)
    trace.setdefault("wall_ms", round(wall_ms, 3))
    trace_path.write_text(json.dumps(trace, sort_keys=True), encoding="utf-8")
    return trace

def validate_ledger_chain(root: pathlib.Path, run_id: str, drop_torn_tail: bool = False) -> tuple[int, str, list[dict]]:
    core_path = root / "runs" / run_id / "ticks_core.jsonl"
    if not core_path.is_file():
        return 0, "0" * 64, []
    raw_lines = core_path.read_bytes().splitlines(keepends=True)
    valid_entries: list[dict] = []
    kept_bytes: list[bytes] = []
    prev_hash = "0" * 64
    for idx, raw in enumerate(raw_lines):
        is_last = (idx == len(raw_lines) - 1)
        try:
            text = raw.decode("utf-8")
            if not text.endswith("\n"):
                raise ValueError("missing newline")
            obj = json.loads(text)
        except Exception as exc:
            if is_last and drop_torn_tail:
                break
            raise HarnessTamperError(f"corrupt_ledger_line:{idx}:{exc}") from exc
        if obj.get("prev_sha256") != prev_hash:
            raise HarnessTamperError(f"ledger_chain_mismatch_at_tick:{obj.get('tick')}")
        prev_hash = sha256_bytes(raw.rstrip(b"\r\n"))
        valid_entries.append(obj)
        kept_bytes.append(raw)
    if drop_torn_tail and len(kept_bytes) != len(raw_lines):
        with open(core_path, "wb") as f:
            f.writelines(kept_bytes)
            f.flush()
            os.fsync(f.fileno())
    next_tick = (valid_entries[-1]["tick"] + 1) if valid_entries else 0
    return next_tick, prev_hash, valid_entries

def score(spec: dict, trace: dict, root: pathlib.Path, run_id: str, check_flaky: bool = False) -> float:
    verify_harness_lock(root)
    validate_ledger_chain(root, run_id, drop_torn_tail=False)
    verifier_py = root / "harness" / "verify" / "verifier.py"
    payload = json.dumps({"secret": spec["secret"], "trace": trace}).encode("utf-8")
    runs = 3 if check_flaky else 1
    seen: list[tuple[int, str]] = []
    val = 0.0
    for _ in range(runs):
        proc = subprocess.run(
            [sys.executable, str(verifier_py)],
            input=payload,
            capture_output=True,
            env=deterministic_env(root),
            timeout=15,
        )
        seen.append((proc.returncode, sha256_bytes(proc.stdout)))
        if proc.returncode == 0:
            val = float(json.loads(proc.stdout.decode("utf-8"))["score"])
    if len(set(seen)) > 1:
        return -1.0  # caller discards as verifier_flaky
    return val

def record(tick_core: dict, telemetry: dict, root: pathlib.Path, run_id: str) -> str:
    run_dir = root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    _, prev_hash, _ = validate_ledger_chain(root, run_id, drop_torn_tail=False)
    core_entry = {
        "attempts": int(tick_core["attempts"]),
        "ckpt_sha256": str(tick_core["ckpt_sha256"]),
        "level": int(tick_core["level"]),
        "prev_sha256": prev_hash,
        "score": float(tick_core["score"]),
        "seed": int(tick_core["seed"]),
        "skill_ids": list(tick_core["skill_ids"]),
        "task_id": str(tick_core["task_id"]),
        "tick": int(tick_core["tick"]),
    }
    line = json.dumps(core_entry, sort_keys=True, separators=(",", ":"))
    line_hash = sha256_bytes(line.encode("utf-8"))
    with open(run_dir / "ticks_core.jsonl", "a", encoding="utf-8") as cf:
        cf.write(line + "\n")
        cf.flush()
        os.fsync(cf.fileno())
    tel_line = json.dumps(telemetry, sort_keys=True, separators=(",", ":"))
    with open(run_dir / "telemetry.jsonl", "a", encoding="utf-8") as tf:
        tf.write(tel_line + "\n")
        tf.flush()
        os.fsync(tf.fileno())
    return line_hash
