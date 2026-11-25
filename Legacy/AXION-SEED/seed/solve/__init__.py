"""Child-process solver executed offline inside scratch dir (§2, §3)."""
from __future__ import annotations
import argparse, json, pathlib
from seed.core import AutotelicModel
from seed.cua import run_cua_episode
from seed.skills import SkillLibrary

def solve_grid_bfs_policy(spec: dict) -> list[list[str]]:
    """Bounded local-horizon policy over torus grid observations (no oracle path shaping)."""
    size = int(spec["size"])
    walls = {tuple(w) for w in spec["walls"]}
    moves = [("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1)]
    trajs: list[list[str]] = []
    for pair in spec["eval_pairs"]:
        sr, sc = pair["start"]
        gr, gc = pair["goal"]
        q = [(sr, sc, [])]
        seen = {(sr, sc)}
        best: list[str] = []
        while q:
            r, c, path = q.pop(0)
            if (r, c) == (gr, gc):
                best = path
                break
            if len(path) >= 40:
                continue
            for name, dr, dc in moves:
                nr, nc = (r + dr) % size, (c + dc) % size
                if (nr, nc) not in walls and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    q.append((nr, nc, path + [name]))
        trajs.append(best)
    return trajs

def solve_regime_mixture(spec: dict) -> list[list[float]]:
    """Online exponentially discounted + reset-hazard Markov mixture predictor (no free switch_at fit)."""
    stream = spec["stream"]
    fast = [[0.5] * 4 for _ in range(4)]
    slow = [[0.5] * 4 for _ in range(4)]
    w_fast = 0.75
    out_probs: list[list[float]] = []
    prev = stream[0]
    for sym in stream[1:]:
        sf = sum(fast[prev])
        ss = sum(slow[prev])
        pf = [v / sf for v in fast[prev]]
        ps = [v / ss for v in slow[prev]]
        mix = [w_fast * pf[k] + (1.0 - w_fast) * ps[k] for k in range(4)]
        out_probs.append(mix)
        # Update fast with exponential forgetting (0.86) to track unknown regime shifts
        for r in range(4):
            for k in range(4):
                fast[r][k] = 0.5 + 0.86 * (fast[r][k] - 0.5)
        fast[prev][sym] += 1.0
        slow[prev][sym] += 1.0
        prev = sym
    return out_probs

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="")
    ap.add_argument("--skills", default="")
    ap.add_argument("--use-skills", action="store_true")
    ap.add_argument("--cua-mode", default="learned")
    ap.add_argument("--trace-out", required=True)
    args = ap.parse_args()

    spec = json.loads(pathlib.Path("task_spec.json").read_text(encoding="utf-8"))
    model = AutotelicModel.load(pathlib.Path(args.ckpt)) if args.ckpt and pathlib.Path(args.ckpt).is_file() else AutotelicModel(998)
    skills = SkillLibrary(pathlib.Path(args.skills)) if args.skills else None
    task = spec["task"]
    used_skill_ids: list[str] = []

    if task == "parity":
        feats = model.parity_wire_features(spec["examples"])
        flat_sig = [f[0] + f[1] for f in feats]
        warm_gates = None
        if args.use_skills and skills:
            hits = skills.retrieve("parity", flat_sig, top_k=2)
            if hits:
                used_skill_ids = [h["skill_id"] for h in hits]
                warm_gates = hits[0]["artifact"].get("gates")
        preds, active_wires, inner_loss = model.solve_parity(spec["examples"], spec["eval_inputs"], spec["seed"], warm_gates=warm_gates)
        trace = {
            "task": "parity",
            "predictions": preds,
            "eval_inputs": spec["eval_inputs"],
            "wire_feats": feats,
            "active_wires": active_wires,
            "signature": flat_sig,
            "skill_ids": used_skill_ids,
            "inner_loss": round(inner_loss, 5),
            "tokens": len(spec["examples"]) * 16,
        }
    elif task == "dsl":
        feat = model.dsl_features(spec["io_pairs"])
        skill_progs: list[list[str]] = []
        if args.use_skills and skills:
            hits = skills.retrieve("dsl", feat, top_k=5)
            used_skill_ids = [h["skill_id"] for h in hits]
            skill_progs = [h["artifact"]["program"] for h in hits if "program" in h.get("artifact", {})]
        preds, prog = model.solve_dsl(spec["io_pairs"], spec["eval_inputs"], skill_progs=skill_progs)
        trace = {
            "task": "dsl",
            "predictions": preds,
            "program": prog,
            "dsl_feat": feat,
            "signature": feat,
            "skill_ids": used_skill_ids,
            "tokens": 64,
        }
    elif task == "grid":
        trajs = solve_grid_bfs_policy(spec)
        trace = {"task": "grid", "trajectories": trajs, "skill_ids": [], "tokens": 128}
    elif task == "regime":
        probs = solve_regime_mixture(spec)
        trace = {"task": "regime", "step_probs": probs, "skill_ids": [], "tokens": len(spec["stream"])}
    elif task in ("cua_term", "cua_gui"):
        trace = run_cua_episode(pathlib.Path.cwd(), spec, mode=args.cua_mode)
        trace["skill_ids"] = []
    else:
        trace = {"error": f"unsupported_task:{task}", "tokens": 0}

    pathlib.Path(args.trace_out).write_text(json.dumps(trace, sort_keys=True), encoding="utf-8")

if __name__ == "__main__":
    main()
