"""Compute & description-length proxy ledger (§2)."""
from __future__ import annotations
import gzip, json, math, pathlib

def summarize_ledger(run_dir: pathlib.Path, skills_path: pathlib.Path, init_loss: float, final_loss: float) -> dict:
    core_path = run_dir / "ticks_core.jsonl"
    tel_path = run_dir / "telemetry.jsonl"
    cores = [json.loads(l) for l in core_path.read_text(encoding="utf-8").splitlines() if l.strip()] if core_path.is_file() else []
    tels = [json.loads(l) for l in tel_path.read_text(encoding="utf-8").splitlines() if l.strip()] if tel_path.is_file() else []

    raw_skills = skills_path.read_bytes() if skills_path.is_file() else b"[]"
    gz_bits = len(gzip.compress(raw_skills)) * 8.0
    delta_nats = max(0.0, init_loss - final_loss)
    delta_bits = delta_nats / math.log(2.0)
    total_tokens = sum(int(t.get("tokens", 0)) for t in tels)
    total_wall_ms = sum(float(t.get("wall_ms", 0.0)) for t in tels)
    peak_rss = max([float(t.get("rss_peak_mb", 0.0)) for t in tels] or [0.0])

    # Prequential score bits over Bernoulli outcomes using Laplace predictor
    s_hits = 1.0
    preq_bits = 0.0
    for idx, c in enumerate(cores):
        p = s_hits / (idx + 2.0)
        y = 1.0 if float(c["score"]) >= 1.0 else 0.0
        prob = p if y == 1.0 else (1.0 - p)
        preq_bits += -math.log2(max(1e-6, prob))
        s_hits += y

    summary = {
        "ticks": len(cores),
        "mean_score": sum(float(c["score"]) for c in cores) / max(1, len(cores)),
        "prequential_bits": round(preq_bits, 3),
        "skill_gzip_bits": round(gz_bits, 1),
        "delta_val_loss_bits": round(delta_bits, 4),
        "description_length_proxy_bits": round(gz_bits - delta_bits, 3),
        "description_length_note": "proxy, not algorithmic information",
        "total_tokens": total_tokens,
        "total_wall_s": round(total_wall_ms / 1000.0, 3),
        "rss_peak_mb": round(peak_rss, 2),
    }
    (run_dir / "ledger_summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return summary
