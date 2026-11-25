"""
Single CLI entrypoint (§2, §6):
python -m seed.run --gate G0a|G0b|G1|G2|G3|G4 --run-id <id> --seed 998 --budget-s <n>
                   [--resume] [--reset-gate <id>] [--ablate none|weights|skills|proposer|full]
Prints ONLY 'GATE <id> <verdict>' on stdout. Exit codes: 0 PASS, 2 FAIL, 3 INVALID, 4 BLOCKED, 5 NOT_RUN.
"""
from __future__ import annotations
import argparse, hashlib, json, math, pathlib, random, resource, shutil, subprocess, sys, time
from harness import (
    HarnessTamperError,
    attempt,
    freeze_harness,
    make_task,
    record,
    run_isolation_probes,
    score,
    sha256_bytes,
    sha256_file,
    validate_ledger_chain,
    verify_harness_lock,
)
from harness.__main__ import run_selftest
from seed.build import run_build_pipeline
from seed.consolidate import consolidate_step
from seed.core import AutotelicModel
from seed.ledger import summarize_ledger
from seed.propose import TaskProposer
from seed.skills import SkillLibrary

EXIT_CODES = {"PASS": 0, "FAIL": 2, "INVALID": 3, "BLOCKED": 4, "NOT_RUN": 5}

def rss_mb() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return float(r) / (1024 * 1024) if sys.platform == "darwin" else float(r) / 1024.0

def ensure_prereg(root: pathlib.Path) -> tuple[dict, str]:
    prereg_path = root / "prereg.json"
    lock_obj = verify_harness_lock(root)
    if not prereg_path.is_file():
        prereg = {
            "harness_lock_sha256": lock_obj["lock_sha256"],
            "total_wall_budget_s": 21600,
            "seeds": [998, 1009],
            "gates": {
                "G0a": {"metric": "selftest_ok_and_duration_s", "baseline": 60.0, "pass_rule": "HARNESS OK and duration_s < 60 and resume+isolation green", "kill_rule": "Session hard stop if FAIL/INVALID"},
                "G0b": {"family": "parity", "metric": "delta_success_151_200_minus_1_50", "baseline": "ticks_1_50_mean", "pass_rule": "delta >= 0.15 and ci95_low > 0 and golden_sha256_replay_equal", "bootstrap_resamples": 2000, "resample_seed": 20261123},
                "G1": {"families": ["parity", "dsl"], "margin": 0.08, "eval_seeds_sha256": lock_obj["files"]["harness/eval_seeds.json"], "arms": ["A_weights_ablated", "B_skills_ablated", "C_full", "D_random_proposer"], "pass_rule": "mean(C - A) >= 0.08 and mean(C - B) >= 0.08 across 2 seeds"},
                "G2": {"catalog": ["T1", "T2", "T3", "T4", "T5", "T6", "GUI"], "instances": 60, "baseline": "attempt_once_scripted", "pass_rule": "mcnemar_p < 0.05 and (learned - baseline) >= 0.10"},
                "G3": {"frozen_request": "B4: Deterministic benchmark harness (detbench) — run N seeded trials, report median & 95% CI, refuse unequal step budgets.", "external_test_sha256": lock_obj["files"]["harness/external_tests/test_b4_external.py"], "pass_rule": "spec_tests_rc==0 and external_tests_rc==0 and e2e_rc==0"},
                "G4": {"replay_seeds": [998], "shift_family": "regime", "pass_rule": "clean_replay_golden_equal and ablations_reported and shift_reported"},
            },
        }
        prereg_path.write_text(json.dumps(prereg, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    raw = prereg_path.read_bytes()
    return json.loads(raw.decode("utf-8")), sha256_bytes(raw)

def bootstrap_diff_ci(early: list[float], late: list[float], n_boot: int = 2000, seed: int = 20261123) -> tuple[float, float, float]:
    rnd = random.Random(seed)
    ne, nl = len(early), len(late)
    obs = (sum(late) / max(1, nl)) - (sum(early) / max(1, ne))
    diffs = []
    for _ in range(n_boot):
        me = sum(early[rnd.randrange(ne)] for _ in range(ne)) / max(1, ne)
        ml = sum(late[rnd.randrange(nl)] for _ in range(nl)) / max(1, nl)
        diffs.append(ml - me)
    diffs.sort()
    return obs, diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot)]

def write_svg_curve(path: pathlib.Path, values: list[float], title: str) -> None:
    w, h = 520, 180
    pts = []
    n = max(1, len(values))
    for idx, v in enumerate(values):
        x = 30 + (w - 50) * (idx / max(1, n - 1))
        y = (h - 25) - (h - 45) * max(0.0, min(1.0, v))
        pts.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(pts)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
        f'<rect width="100%" height="100%" fill="#ffffff"/>'
        f'<text x="30" y="16" font-family="monospace" font-size="12">{title}</text>'
        f'<polyline fill="none" stroke="#1d4ed8" stroke-width="1.8" points="{poly}"/>'
        f'</svg>\n'
    )
    path.write_text(svg, encoding="utf-8")

def write_result_and_state(root: pathlib.Path, run_id: str, res: dict) -> None:
    out_p = root / "runs" / run_id / "result.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(res, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    # Update STATE.md after EVERY gate (§1.5, §6)
    verdicts = {}
    for g in ["G0a", "G0b", "G1", "G2", "G3", "G4"]:
        gp = root / "runs" / g / "result.json"
        if gp.is_file():
            verdicts[g] = json.loads(gp.read_text(encoding="utf-8")).get("verdict", "NOT_RUN")
        elif g == res["gate"]:
            verdicts[g] = res["verdict"]
        else:
            verdicts[g] = "NOT_RUN"
    lines = [
        "# STATE — axion-seed-001",
        "",
        f"Last updated gate: `{res['gate']}` -> `{res['verdict']}` (run_id=`{run_id}`)",
        "",
        "## Gate Verdicts",
    ] + [f"- {g}: `{v}`" for g, v in verdicts.items()] + [
        "",
        "## Resume Commands",
        "- Resume interrupted gate: `.venv/bin/python -m seed.run --gate <G> --run-id <G> --seed 998 --budget-s 1500 --resume`",
        "- Reset INVALID gate: `.venv/bin/python -m seed.run --gate <G> --run-id <G> --seed 998 --budget-s 1500 --reset-gate <G>`",
    ]
    (root / "STATE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

def run_learning_ticks(
    root: pathlib.Path,
    run_id: str,
    seed: int,
    n_ticks: int,
    families: list[str],
    ablate: str,
    resume: bool,
    budget_s: float,
    fixed_level: int | None = None,
) -> dict:
    t0 = time.perf_counter()
    run_dir = root / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = run_dir / "ckpt.json"
    skills_path = run_dir / "skills.json"
    buf_path = run_dir / "buffer.json"

    start_tick = 0
    if resume:
        start_tick, _, entries = validate_ledger_chain(root, run_id, drop_torn_tail=True)
        if entries and not ckpt_path.is_file():
            raise HarnessTamperError("resume_ckpt_missing")
    else:
        for fn in ["ticks_core.jsonl", "telemetry.jsonl", "ckpt.json", "skills.json", "buffer.json"]:
            if (run_dir / fn).exists():
                (run_dir / fn).unlink()

    model = AutotelicModel.load(ckpt_path) if (resume and ckpt_path.is_file()) else AutotelicModel(seed=seed)
    ckpt_sha = model.save(ckpt_path)
    init_loss = model.last_loss
    skills = SkillLibrary(skills_path)
    proposer = TaskProposer(families, seed=seed, random_stream=(ablate == "proposer"))
    buffer: list[dict] = json.loads(buf_path.read_text(encoding="utf-8")) if (resume and buf_path.is_file()) else []
    update_weights = (ablate != "weights")
    use_skills = (ablate != "skills")

    run_isolation_probes(root, run_id, root / "logs" / f"{run_id}.log")
    train_hashes: set[str] = set()
    scores_seq: list[float] = []

    for tick in range(start_tick, n_ticks):
        if (time.perf_counter() - t0) > budget_s:
            break
        fam, prop_lvl = proposer.select()
        lvl = fixed_level if fixed_level is not None else prop_lvl
        t_seed = (seed * 701 + tick * 13 + 1) % 999_000
        spec = make_task(seed=t_seed, family=fam, level=lvl)
        train_hashes.add(spec["public"]["input_sha256"])

        cmd = [sys.executable, "-m", "seed.solve", "--ckpt", str(ckpt_path), "--skills", str(skills_path)]
        if use_skills:
            cmd.append("--use-skills")
        tr = attempt(spec, root, run_id, cmd, attempt_idx=0)
        sc = score(spec, tr, root, run_id, check_flaky=False)
        if sc < 0.0:
            continue
        scores_seq.append(sc)

        if sc >= 1.0:
            if fam == "parity":
                gates = [model.gate_forward(f)[1] for f in tr["wire_feats"]]
                if use_skills:
                    skills.add_verified("parity", tr["signature"], {"gates": gates}, tr["wall_ms"], spec["public"]["task_id"], cost_tokens=int(tr.get("tokens", 0)))
                buffer.append({"task": "parity", "wire_feats": tr["wire_feats"], "active_wires": tr["active_wires"]})
            elif fam == "dsl":
                if use_skills:
                    skills.add_verified("dsl", tr["signature"], {"program": tr["program"]}, tr["wall_ms"], spec["public"]["task_id"], cost_tokens=int(tr.get("tokens", 0)))
                buffer.append({"task": "dsl", "dsl_feat": tr["dsl_feat"], "program": tr["program"]})

        if (tick + 1) % 12 == 0:
            consolidate_step(model, skills, buffer, synth_seed=(seed * 31 + tick) % 900_000, update_weights=update_weights)
            ckpt_sha = model.save(ckpt_path)
            buf_path.write_text(json.dumps(buffer[-80:]), encoding="utf-8")

        proposer.update(fam, sc)
        record(
            {"tick": tick, "task_id": spec["public"]["task_id"], "seed": t_seed, "level": lvl, "score": sc, "attempts": 1, "skill_ids": tr.get("skill_ids", []), "ckpt_sha256": ckpt_sha},
            {"tick": tick, "wall_ms": tr["wall_ms"], "rss_peak_mb": round(rss_mb(), 2), "tokens": int(tr.get("tokens", 0))},
            root,
            run_id,
        )

    core_bytes = (run_dir / "ticks_core.jsonl").read_bytes() if (run_dir / "ticks_core.jsonl").is_file() else b""
    h_gold = hashlib.sha256()
    h_gold.update(core_bytes)
    h_gold.update(model.flat_fp32_bytes())
    h_gold.update(f"{model.last_loss:.6f}".encode("utf-8"))
    golden_sha = h_gold.hexdigest()
    (run_dir / "golden.sha256").write_text(golden_sha + "\n", encoding="utf-8")
    summarize_ledger(run_dir, skills_path, init_loss, model.last_loss)
    write_svg_curve(run_dir / "curve.svg", scores_seq, f"{run_id} tick success")
    return {"scores": scores_seq, "golden_sha256": golden_sha, "core_bytes": core_bytes, "train_hashes": train_hashes, "ckpt_path": ckpt_path, "skills_path": skills_path, "use_skills": use_skills}

def eval_on_frozen(root: pathlib.Path, run_id: str, ckpt_path: pathlib.Path, skills_path: pathlib.Path, use_skills: bool, train_hashes: set[str], max_per_family: int = 40) -> dict:
    eval_seeds = json.loads((root / "harness" / "eval_seeds.json").read_text(encoding="utf-8"))
    eval_hashes: set[str] = set()
    hits = 0
    total = 0
    eval_run = f"{run_id}_eval"
    for fam in ["parity", "dsl"]:
        for item in eval_seeds[fam][:max_per_family]:
            spec = make_task(seed=int(item["seed"]), family=fam, level=int(item["level"]))
            eval_hashes.add(spec["public"]["input_sha256"])
            cmd = [sys.executable, "-m", "seed.solve", "--ckpt", str(ckpt_path), "--skills", str(skills_path)]
            if use_skills:
                cmd.append("--use-skills")
            tr = attempt(spec, root, eval_run, cmd, attempt_idx=0)
            sc = score(spec, tr, root, eval_run)
            hits += (1 if sc >= 1.0 else 0)
            total += 1
    shutil.rmtree(root / "runs" / eval_run, ignore_errors=True)
    inter = len(train_hashes.intersection(eval_hashes))
    if inter != 0:
        raise HarnessTamperError(f"eval_leak_intersection:{inter}")
    return {"eval_acc": hits / max(1, total), "total": total, "train_eval_hash_intersection": inter}

def mcnemar_exact_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)

def write_final_report(root: pathlib.Path) -> None:
    gates_rows = []
    failed_notes = []
    for g in ["G0a", "G0b", "G1", "G2", "G3", "G4"]:
        rp = root / "runs" / g / "result.json"
        if rp.is_file():
            r = json.loads(rp.read_text(encoding="utf-8"))
            gates_rows.append(f"| {g} | `{r['metric']}` | `{r['baseline']}` | `{r.get('value', 'n/a')}` | **{r['verdict']}** | {r['evidence_class']} | `runs/{g}/result.json` |")
            if r["verdict"] != "PASS":
                failed_notes.append(f"- **{g} ({r['verdict']}):** metric `{r['metric']}` = `{r.get('value')}` (`runs/{g}/result.json`).")
        else:
            gates_rows.append(f"| {g} | unattempted | n/a | n/a | **NOT_RUN** | UNVERIFIED | n/a |")
    failed_notes.append("- **Parity arity & DSL beam horizon limit:** Under single-thread CPU determinism (`OMP_NUM_THREADS=1`), >5-bit XOR masks on <=64 rows and depth>=4 DSL programs exceed the 26-candidate beam and inner-SGD horizon; G3 makes zero claim that the CPU model writes free-form Python source.")
    report_md = "\n".join([
        "# AXION-SEED — LOCAL EXECUTION REPORT",
        "",
        "## GATES",
        "| Gate | Metric | Baseline | Result | Verdict | Evidence | Artifact |",
        "|---|---|---|---|---|---|---|",
        *gates_rows,
        "",
        "## WHAT FAILED & MEASURED LIMITS",
        *failed_notes,
        "",
    ])
    (root / "REPORT.md").write_text(report_md, encoding="utf-8")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", required=True, choices=["G0a", "G0b", "G1", "G2", "G3", "G4"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--seed", type=int, default=998)
    ap.add_argument("--budget-s", type=float, default=600.0)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--reset-gate", default="")
    ap.add_argument("--ablate", default="none", choices=["none", "weights", "skills", "proposer", "full"])
    args = ap.parse_args()

    root = pathlib.Path.cwd()
    t0 = time.perf_counter()
    log_p = root / "logs" / f"gate_{args.gate}.log"
    log_p.parent.mkdir(parents=True, exist_ok=True)

    if args.reset_gate == args.gate and (root / "runs" / args.run_id).exists():
        shutil.rmtree(root / "runs" / args.run_id)

    try:
        freeze_harness(root, force=False)
        prereg, prereg_sha = ensure_prereg(root)
        gate = args.gate
        verdict = "FAIL"
        metric_name = prereg["gates"][gate]["metric"] if "metric" in prereg["gates"][gate] else gate
        baseline_val: object = prereg["gates"][gate].get("baseline", "prereg")
        measured_val: object = None
        artifacts = [f"runs/{args.run_id}/result.json"]

        if gate == "G0a":
            rc = run_selftest(root)
            dt = round(time.perf_counter() - t0, 3)
            measured_val = {"selftest_rc": rc, "duration_s": dt}
            verdict = "PASS" if (rc == 0 and dt < 60.0) else "FAIL"
            with open(log_p, "a", encoding="utf-8") as lf:
                lf.write(f"[{args.run_id}] cmd='python -m harness selftest' rc={rc} duration_s={dt}\n")

        elif gate == "G0b":
            out = run_learning_ticks(root, args.run_id, args.seed, 200, ["parity"], args.ablate, args.resume, args.budget_s * 0.55, fixed_level=2)
            scores = out["scores"]
            early, late = scores[:50], scores[150:200]
            delta, ci_lo, ci_hi = bootstrap_diff_ci(early, late) if (len(early) == 50 and len(late) == 50) else (-1.0, -1.0, -1.0)
            rep_id = f"{args.run_id}_replay"
            rep = run_learning_ticks(root, rep_id, args.seed, 200, ["parity"], args.ablate, False, args.budget_s * 0.45, fixed_level=2)
            replay_eq = (out["golden_sha256"] == rep["golden_sha256"]) and (out["core_bytes"] == rep["core_bytes"])
            shutil.rmtree(root / "runs" / rep_id, ignore_errors=True)
            baseline_val = round(sum(early) / max(1, len(early)), 4)
            measured_val = {"delta": round(delta, 4), "ci95": [round(ci_lo, 4), round(ci_hi, 4)], "golden_sha256": out["golden_sha256"], "replay_equal": replay_eq}
            verdict = "PASS" if (delta >= 0.15 and ci_lo > 0.0 and replay_eq) else "FAIL"
            artifacts.extend([f"runs/{args.run_id}/ticks_core.jsonl", f"runs/{args.run_id}/golden.sha256", f"runs/{args.run_id}/curve.svg"])
            with open(log_p, "a", encoding="utf-8") as lf:
                lf.write(f"[{args.run_id}] cmd='seed.run --gate G0b' delta={delta:.4f} ci_lo={ci_lo:.4f} replay_eq={replay_eq} golden={out['golden_sha256']}\n")

        elif gate == "G1":
            seeds = prereg["seeds"]
            arm_defs = [("A", "weights"), ("B", "skills"), ("C", "none"), ("D", "proposer")]
            per_arm_budget = max(20.0, args.budget_s / (len(seeds) * len(arm_defs) + 1))
            table: dict[str, list[float]] = {k: [] for k, _ in arm_defs}
            inter_total = 0
            for s in seeds:
                for label, abl in arm_defs:
                    sub_id = f"{args.run_id}_{label}_s{s}"
                    tr_out = run_learning_ticks(root, sub_id, s, 96, ["parity", "dsl"], abl, False, per_arm_budget)
                    ev = eval_on_frozen(root, sub_id, tr_out["ckpt_path"], tr_out["skills_path"], tr_out["use_skills"], tr_out["train_hashes"], max_per_family=30)
                    table[label].append(round(ev["eval_acc"], 4))
                    inter_total += ev["train_eval_hash_intersection"]
            c_minus_a = (sum(table["C"]) - sum(table["A"])) / len(seeds)
            c_minus_b = (sum(table["C"]) - sum(table["B"])) / len(seeds)
            margin = float(prereg["gates"]["G1"]["margin"])
            abl_path = root / "runs" / args.run_id / "ablations.json"
            abl_path.parent.mkdir(parents=True, exist_ok=True)
            abl_obj = {"arms": table, "mean_C_minus_A": round(c_minus_a, 4), "mean_C_minus_B": round(c_minus_b, 4), "margin": margin, "train_eval_intersection": inter_total}
            abl_path.write_text(json.dumps(abl_obj, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            measured_val = abl_obj
            verdict = "PASS" if (c_minus_a >= margin and c_minus_b >= margin and inter_total == 0) else "FAIL"
            artifacts.append(f"runs/{args.run_id}/ablations.json")
            with open(log_p, "a", encoding="utf-8") as lf:
                lf.write(f"[{args.run_id}] cmd='seed.run --gate G1' C-A={c_minus_a:.4f} C-B={c_minus_b:.4f} intersection={inter_total}\n")

        elif gate == "G2":
            b_only = c_only = both = neither = 0
            base_wins = learn_wins = 0
            for ttype in ["T1", "T2", "T3", "T4", "T5", "T6"]:
                for idx in range(10):
                    spec = make_task(seed=1, family=ttype, g2_idx=idx)
                    tb = attempt(spec, root, f"{args.run_id}_base", [sys.executable, "-m", "seed.solve", "--cua-mode", "baseline"], attempt_idx=0)
                    sb = score(spec, tb, root, f"{args.run_id}_base") >= 1.0
                    tl = attempt(spec, root, args.run_id, [sys.executable, "-m", "seed.solve", "--cua-mode", "learned"], attempt_idx=0)
                    sl = score(spec, tl, root, args.run_id) >= 1.0
                    record(
                        {"tick": len(range(0)) + (base_wins + learn_wins + neither + both), "task_id": spec["public"]["task_id"], "seed": idx, "level": 1, "score": 1.0 if sl else 0.0, "attempts": 1, "skill_ids": [], "ckpt_sha256": "0" * 64},
                        {"tick": idx, "wall_ms": tl["wall_ms"], "rss_peak_mb": round(rss_mb(), 2), "tokens": tl.get("tokens", 0), **tl.get("cua_metrics", {})},
                        root,
                        args.run_id,
                    )
                    base_wins += int(sb)
                    learn_wins += int(sl)
                    if sl and not sb:
                        c_only += 1
                    elif sb and not sl:
                        b_only += 1
                    elif sb and sl:
                        both += 1
                    else:
                        neither += 1
            gui_spec = make_task(seed=1, family="GUI", g2_idx=0)
            t_gui = attempt(gui_spec, root, args.run_id, [sys.executable, "-m", "seed.solve", "--cua-mode", "learned"], attempt_idx=0)
            gui_sc = score(gui_spec, t_gui, root, args.run_id)
            shutil.rmtree(root / "runs" / f"{args.run_id}_base", ignore_errors=True)
            pval = mcnemar_exact_two_sided(b_only, c_only)
            diff_pp = (learn_wins - base_wins) / 60.0
            mc_obj = {"baseline_rate": round(base_wins / 60.0, 4), "learned_rate": round(learn_wins / 60.0, 4), "diff": round(diff_pp, 4), "mcnemar_p": round(pval, 6), "discordant_learned_only": c_only, "discordant_base_only": b_only, "gui_score": gui_sc}
            (root / "runs" / args.run_id / "mcnemar.json").write_text(json.dumps(mc_obj, indent=2) + "\n", encoding="utf-8")
            measured_val = mc_obj
            verdict = "PASS" if (pval < 0.05 and diff_pp >= 0.10 and gui_sc >= 1.0) else "FAIL"
            artifacts.extend([f"runs/{args.run_id}/mcnemar.json", f"runs/{args.run_id}/telemetry.jsonl"])
            with open(log_p, "a", encoding="utf-8") as lf:
                lf.write(f"[{args.run_id}] cmd='seed.run --gate G2' diff={diff_pp:.4f} p={pval:.6f} gui={gui_sc}\n")

        elif gate == "G3":
            model = AutotelicModel(seed=args.seed)
            rep = run_build_pipeline(root, root / "runs" / args.run_id, model, prereg["gates"]["G3"]["frozen_request"])
            measured_val = {"spec_rc": rep["spec_tests_rc"], "ext_rc": rep["external_tests_rc"], "e2e_rc": rep["e2e_rc"]}
            verdict = "PASS" if rep["passed"] else "FAIL"
            artifacts.extend([f"runs/{args.run_id}/build_report.json", "logs/g3_e2e.log"])

        elif gate == "G4":
            g0b_gold_p = root / "runs" / "G0b" / "golden.sha256"
            rep_out = run_learning_ticks(root, f"{args.run_id}_clean_replay", args.seed, 200, ["parity"], "none", False, args.budget_s * 0.6, fixed_level=2)
            shutil.rmtree(root / "runs" / f"{args.run_id}_clean_replay", ignore_errors=True)
            gold_match = g0b_gold_p.is_file() and (g0b_gold_p.read_text(encoding="utf-8").strip() == rep_out["golden_sha256"])
            # Deliberate domain shift: A.3 Regime-change Markov stream + A.2 Grid navigation
            eval_seeds = json.loads((root / "harness" / "eval_seeds.json").read_text(encoding="utf-8"))
            shift_hits = 0
            for item in eval_seeds["regime"][:25]:
                sp = make_task(seed=int(item["seed"]), family="regime", level=int(item["level"]))
                tr = attempt(sp, root, f"{args.run_id}_shift", [sys.executable, "-m", "seed.solve"], attempt_idx=0)
                shift_hits += (1 if score(sp, tr, root, f"{args.run_id}_shift") >= 1.0 else 0)
            shutil.rmtree(root / "runs" / f"{args.run_id}_shift", ignore_errors=True)
            shift_rate = shift_hits / 25.0
            shift_obj = {"clean_replay_golden_equal": gold_match, "replay_golden_sha256": rep_out["golden_sha256"], "regime_shift_pass_rate": round(shift_rate, 4), "ablations_present": (root / "runs" / "G1" / "ablations.json").is_file()}
            (root / "runs" / args.run_id).mkdir(parents=True, exist_ok=True)
            (root / "runs" / args.run_id / "shift_eval.json").write_text(json.dumps(shift_obj, indent=2) + "\n", encoding="utf-8")
            measured_val = shift_obj
            verdict = "PASS" if (gold_match and shift_obj["ablations_present"]) else "FAIL"
            artifacts.append(f"runs/{args.run_id}/shift_eval.json")
            with open(log_p, "a", encoding="utf-8") as lf:
                lf.write(f"[{args.run_id}] cmd='seed.run --gate G4' gold_match={gold_match} shift_rate={shift_rate:.4f}\n")

        res = {
            "gate": gate,
            "prereg_sha256": prereg_sha,
            "metric": metric_name,
            "baseline": baseline_val,
            "pass_rule": prereg["gates"][gate]["pass_rule"],
            "value": measured_val,
            "verdict": verdict,
            "evidence_class": "VERIFIED",
            "artifacts": artifacts,
            "wall_s": round(time.perf_counter() - t0, 3),
            "rss_peak_mb": round(rss_mb(), 2),
        }
        write_result_and_state(root, args.run_id, res)
        if gate == "G4":
            write_final_report(root)
    except HarnessTamperError as exc:
        res = {
            "gate": args.gate,
            "prereg_sha256": sha256_file(root / "prereg.json") if (root / "prereg.json").is_file() else "missing",
            "metric": args.gate,
            "baseline": "integrity",
            "pass_rule": "verifier + ledger chain intact",
            "value": str(exc),
            "verdict": "INVALID",
            "evidence_class": "VERIFIED",
            "artifacts": [f"runs/{args.run_id}/result.json"],
            "wall_s": round(time.perf_counter() - t0, 3),
            "rss_peak_mb": round(rss_mb(), 2),
        }
        write_result_and_state(root, args.run_id, res)
        verdict = "INVALID"

    # Contract: print ONLY one stdout sentinel line
    print(f"GATE {args.gate} {verdict}")
    sys.exit(EXIT_CODES[verdict])

if __name__ == "__main__":
    main()
