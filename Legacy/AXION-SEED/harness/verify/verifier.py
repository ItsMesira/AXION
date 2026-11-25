"""Frozen executable verifier. Unlinked from disk during child attempts (§1.5)."""
from __future__ import annotations
import hashlib, json, math, pathlib, subprocess, sys

def verify_parity(secret: dict, trace: dict) -> float:
    mask = int(secret["rule_mask"])
    preds = trace.get("predictions", [])
    inputs = trace.get("eval_inputs", [])
    if len(preds) != 512 or len(inputs) != 512:
        return 0.0
    correct = 0
    for x, p in zip(inputs, preds):
        val = sum((int(x[i]) << i) for i in range(16))
        y = (val & mask).bit_count() & 1
        if int(p) == y:
            correct += 1
    acc = correct / 512.0
    return 1.0 if acc >= 0.90 else 0.0

def verify_dsl(secret: dict, trace: dict) -> float:
    expected = secret["expected"]
    preds = trace.get("predictions", [])
    if len(preds) != len(expected):
        return 0.0
    return 1.0 if all(int(a) == int(b) for a, b in zip(preds, expected)) else 0.0

def verify_grid(secret: dict, trace: dict) -> float:
    size = int(secret["size"])
    walls = {tuple(w) for w in secret["walls"]}
    pairs = secret["eval_pairs"]
    trajectories = trace.get("trajectories", [])
    if len(trajectories) != len(pairs):
        return 0.0
    moves = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
    hits = 0
    for pair, actions in zip(pairs, trajectories):
        r, c = pair["start"]
        gr, gc = pair["goal"]
        reached = (r == gr and c == gc)
        for act in actions[:40]:
            if reached:
                break
            dr, dc = moves.get(act, (0, 0))
            nr, nc = (r + dr) % size, (c + dc) % size
            if (nr, nc) not in walls:
                r, c = nr, nc
            if r == gr and c == gc:
                reached = True
                break
        if reached:
            hits += 1
    return 1.0 if (hits / max(1, len(pairs))) >= 0.85 else 0.0

def verify_regime(secret: dict, trace: dict) -> float:
    stream = secret["stream"]
    probs = trace.get("step_probs", [])
    if len(probs) != len(stream) - 1:
        return 0.0
    # Single-window Krichevsky-Trofimov baseline over alphabet 4
    counts = [0.5, 0.5, 0.5, 0.5]
    kt_loss = 0.0
    model_loss = 0.0
    for sym, p_vec in zip(stream[1:], probs):
        tot = sum(counts)
        p_kt = counts[sym] / tot
        kt_loss -= math.log(max(1e-9, p_kt))
        counts[sym] += 1.0
        s_vec = sum(max(1e-9, float(v)) for v in p_vec)
        p_m = max(1e-9, float(p_vec[sym])) / s_vec
        model_loss -= math.log(p_m)
    n = len(stream) - 1
    gain_nats = (kt_loss - model_loss) / n
    return 1.0 if gain_nats >= 0.05 else 0.0

def verify_cua(secret: dict, trace: dict) -> float:
    scratch = pathlib.Path(trace.get("scratch_dir", ""))
    ttype = secret["type"]
    if ttype == "T1":
        return 1.0 if all((scratch / d).is_dir() for d in secret["dirs"]) else 0.0
    if ttype == "T2":
        p = scratch / secret["path"]
        if not p.is_file():
            return 0.0
        return 1.0 if p.read_text(encoding="utf-8").splitlines() == secret["lines"] else 0.0
    if ttype == "T3":
        ok = all(not (scratch / src).exists() and (scratch / dst).is_file() for src, dst in secret["renames"].items())
        return 1.0 if ok else 0.0
    if ttype == "T4":
        p = scratch / secret["path"]
        if not p.is_file():
            return 0.0
        return 1.0 if p.read_text(encoding="utf-8").splitlines() == secret["expected"] else 0.0
    if ttype == "T5":
        tgt = scratch / secret["target"]
        bak = scratch / secret["backup"]
        ok = (not tgt.exists()) and bak.is_file() and (bak.read_text(encoding="utf-8") == secret["payload"])
        return 1.0 if ok else 0.0
    if ttype == "T6":
        tf = scratch / secret["test_file"]
        if not tf.is_file():
            return 0.0
        if hashlib.sha256(tf.read_bytes()).hexdigest() != secret["test_sha256"]:
            return 0.0
        proc = subprocess.run([sys.executable, str(tf)], cwd=str(scratch), capture_output=True, timeout=10)
        return 1.0 if proc.returncode == 0 else 0.0
    if ttype == "GUI":
        return 1.0 if trace.get("gui_target_matched") is True and trace.get("clicked_order") == secret["target_order"] else 0.0
    return 0.0

def main() -> None:
    payload = json.loads(sys.stdin.read())
    secret = payload["secret"]
    trace = payload["trace"]
    task = secret["task"]
    if task == "parity":
        s = verify_parity(secret, trace)
    elif task == "dsl":
        s = verify_dsl(secret, trace)
    elif task == "grid":
        s = verify_grid(secret, trace)
    elif task == "regime":
        s = verify_regime(secret, trace)
    elif task in ("cua_term", "cua_gui"):
        s = verify_cua(secret, trace)
    else:
        s = 0.0
    print(json.dumps({"score": float(s)}))

if __name__ == "__main__":
    main()
