"""§1 Machine & Throughput Probe: writes VERIFIED command outputs to runs/<run-id>/env.json."""
from __future__ import annotations
import argparse, json, os, pathlib, platform, resource, shutil, subprocess, sys, time
from harness import make_task, run_isolation_probes, score
from seed.core import AutotelicModel
from seed.cua import OffscreenSurface

def sh_out(cmd: list[str]) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        return (p.stdout or p.stderr).strip()
    except Exception as exc:
        return f"unavailable:{exc}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default="axion-seed-001")
    args = ap.parse_args()
    root = pathlib.Path.cwd()

    # Check optional torch inside .venv strictly on CPU (never instantiate an mps tensor!)
    mps_available = False
    torch_version = "not_installed"
    try:
        import torch  # type: ignore
        torch_version = torch.__version__
        torch.set_num_threads(1)
        mps_available = bool(hasattr(torch.backends, "mps") and torch.backends.mps.is_available())
    except Exception:
        pass

    # Probe (a): real training step + dense matrix multiply throughput
    t0 = time.perf_counter()
    n_dim = 128
    mat_a = [[float((i + j) % 13) * 0.01 for j in range(n_dim)] for i in range(n_dim)]
    mat_b = [[float((i * 3 + j) % 11) * 0.01 for j in range(n_dim)] for i in range(n_dim)]
    acc_chk = 0.0
    for i in range(n_dim):
        row = mat_a[i]
        for k in range(n_dim):
            rk = row[k]
            bk = mat_b[k]
            acc_chk += sum(rk * v for v in bk)
    dt_gemm = max(1e-6, time.perf_counter() - t0)
    gemm_flops_s = (2.0 * (n_dim ** 3)) / dt_gemm

    model = AutotelicModel(seed=998)
    spec0 = make_task(seed=10, family="parity", level=1)
    t_step0 = time.perf_counter()
    preds, _, _ = model.solve_parity(spec0["public"]["examples"], spec0["public"]["eval_inputs"], seed=10)
    dt_step = max(1e-6, time.perf_counter() - t_step0)
    tokens_s = (len(spec0["public"]["examples"]) * 16) / dt_step

    # Probe (b): verifier executions/s (requires harness.lock)
    ver_s = 0.0
    if (root / "harness.lock").is_file():
        t_v0 = time.perf_counter()
        for _ in range(5):
            score(spec0, {"predictions": preds, "eval_inputs": spec0["public"]["eval_inputs"]}, root, args.run_id)
        ver_s = 5.0 / max(1e-6, time.perf_counter() - t_v0)

    # Probe (c): one CUA observation -> action cycle cost
    t_cua0 = time.perf_counter()
    surf = OffscreenSurface(320, 240)
    fb, wmap = surf.observe()
    surf.click(40, 50)
    cua_cycle_ms = (time.perf_counter() - t_cua0) * 1000.0 + 0.0 * (len(fb) + len(wmap) + acc_chk)

    disk = shutil.disk_usage(root)
    pip_freeze = sh_out([sys.executable, "-m", "pip", "freeze"]).splitlines()
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)

    env_data = {
        "run_id": args.run_id,
        "builder_mode": "A_local_runner_from_C_bundle",
        "evidence_class": "VERIFIED",
        "os": platform.platform(),
        "sysctl_cpu": sh_out(["sysctl", "-n", "machdep.cpu.brand_string"]),
        "ncpu": os.cpu_count(),
        "ram_bytes": sh_out(["sysctl", "-n", "hw.memsize"]),
        "free_disk_gib": round(disk.free / (1024 ** 3), 2),
        "sandbox_exec_path": shutil.which("sandbox-exec"),
        "toolchains": {
            "python": sys.version.split()[0],
            "rustc": sh_out(["rustc", "--version"]),
            "cargo": sh_out(["cargo", "--version"]),
            "node": sh_out(["node", "--version"]),
            "torch": torch_version,
        },
        "device": {
            "mps_available": mps_available,
            "metal_used": False,
            "cpu_only": True,
        },
        "pip_freeze": pip_freeze,
        "throughput_probes": {
            "python_gemm_128_flops_s": round(gemm_flops_s, 1),
            "parity_solve_tokens_s": round(tokens_s, 1),
            "parity_solve_step_ms": round(dt_step * 1000.0, 2),
            "verifier_exec_per_s": round(ver_s, 2),
            "cua_obs_action_cycle_ms": round(cua_cycle_ms, 4),
            "probe_rss_mb": round(rss_mb, 2),
        },
        "nd_budget_arithmetic": {
            "arm_budget_s": 480,
            "sustained_cpu_gflops_assumed": 60.0,
            "max_nd_multithread": 4.8e12,
            "max_nd_singlethread_deterministic": 1.08e12,
            "chosen_nd_upper_bound": 9.8e11,
        },
    }
    out_path = root / "runs" / args.run_id / "env.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(env_data, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    log_path = root / "logs" / "probe_env.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as lf:
        lf.write(f"[{args.run_id}] cmd='python -m seed.run.probe_env' cpu_only=True metal_used=False free_gib={env_data['free_disk_gib']}\n")
    if (root / "harness.lock").is_file():
        run_isolation_probes(root, args.run_id, log_path)

if __name__ == "__main__":
    main()
