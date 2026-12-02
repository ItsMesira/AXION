"""Build plots and a markdown report from PRAXIS experiment results."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from praxis.stats import bootstrap_ci, paired_bootstrap_diff, wilson_ci


ARM_ORDER = ["full", "no_dream", "no_library", "no_memory", "no_prior", "frozen"]
COLORS = {"full": "#1f77b4", "no_dream": "#8c564b", "no_library": "#ff7f0e",
          "no_memory": "#2ca02c", "no_prior": "#d62728", "frozen": "#7f7f7f",
          "no_curriculum": "#9467bd"}


def load(results_dir: Path):
    arms = {}
    for p in sorted(results_dir.glob("*/result.json")):
        r = json.loads(p.read_text())
        arm = p.parent.name.rsplit("_seed", 1)[0]
        arms.setdefault(arm, []).append(r)
    return arms


def mean_curve(runs):
    # evals are aligned by index in these experiments
    n = min(len(r["evals"]) for r in runs)
    out = []
    for i in range(n):
        overall = sum(r["evals"][i]["overall"] for r in runs) / len(runs)
        unlock = sum(r["evals"][i].get("unlock_rate", 0.0) for r in runs) / len(runs)
        rounds = sum(r["evals"][i]["round"] for r in runs) / len(runs)
        out.append({"round": rounds, "overall": overall, "unlock": unlock})
    return out


def depth_values(runs, depths):
    """Mean final solve rate per depth, aggregated over seeds."""
    out = {}
    for d in depths:
        s = n = 0
        for r in runs:
            rows = [x for x in r["evals"][-1]["rows"] if x["depth"] == d]
            n += sum(x["n"] for x in rows)
            s += sum(x["solved"] for x in rows)
        out[d] = s / n if n else 0.0
    return out


def depth_rate(run, depth):
    """Final solve rate of one run at one depth (probability, not counts)."""
    rows = [x for x in run["evals"][-1]["rows"] if x["depth"] == depth]
    n = sum(x["n"] for x in rows)
    s = sum(x["solved"] for x in rows)
    return s / n if n else 0.0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="runs/exp_main")
    ap.add_argument("--baseline", default="runs/exp_baseline/result.json")
    ap.add_argument("--out-dir", default="docs/figures")
    ap.add_argument("--report", default="docs/RESULTS.md")
    args = ap.parse_args(argv)
    res = Path(args.results)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    arms = load(res)
    if not arms:
        raise SystemExit(f"no results under {res}")

    order = [a for a in ARM_ORDER if a in arms] + [a for a in arms if a not in ARM_ORDER]
    plt.figure(figsize=(7, 4.2))
    for arm in order:
        curve = mean_curve(arms[arm])
        plt.plot([c["round"] for c in curve], [c["overall"] for c in curve],
                 marker="o", label=arm, color=COLORS.get(arm, "black"))
    plt.xlabel("self-practice rounds")
    plt.ylabel("held-out solve rate")
    plt.ylim(0, 1.02)
    plt.grid(alpha=0.3)
    plt.legend(fontsize=8)
    n_fam = len(arms[order[0]][0]["config"]["families"])
    plt.title(f"PRAXIS learning curves ({n_fam} coding families, held-out tasks)")
    plt.tight_layout()
    fig1 = out / "learning_curves.png"
    plt.savefig(fig1, dpi=160)
    plt.close()

    plt.figure(figsize=(7, 4.2))
    for arm in order:
        curve = mean_curve(arms[arm])
        plt.plot([c["round"] for c in curve], [c["unlock"] for c in curve],
                 marker="s", label=arm, color=COLORS.get(arm, "black"))
    plt.xlabel("self-practice rounds")
    plt.ylabel("initially-unsolved tasks now solved")
    plt.ylim(0, 1.02)
    plt.grid(alpha=0.3)
    plt.legend(fontsize=8)
    plt.title("Unlock rate on the hard held-out set")
    plt.tight_layout()
    fig2 = out / "unlock_curves.png"
    plt.savefig(fig2, dpi=160)
    plt.close()

    # final by-depth bars for full vs frozen
    plt.figure(figsize=(7, 4.2))
    depths = sorted({r["depth"] for r in arms[order[0]][0]["evals"][-1]["rows"]})
    width = 0.8 / max(1, len(order))
    for i, arm in enumerate(order):
        vals, errs = [], []
        for d in depths:
            seed_rates = [depth_rate(r, d) for r in arms[arm]]
            est, lo, hi = bootstrap_ci(seed_rates)
            vals.append(est)
            errs.append([est - lo, hi - est])
        plt.bar([x + i * width for x in range(len(depths))], vals, width=width,
                label=arm, color=COLORS.get(arm, "black"),
                yerr=[[e[0] for e in errs], [e[1] for e in errs]],
                capsize=2, error_kw={"elinewidth": 0.8, "ecolor": "black"})
    plt.xticks([x + 0.4 - width / 2 for x in range(len(depths))],
               [f"depth {d}" for d in depths])
    plt.ylabel("final held-out solve rate")
    plt.ylim(0, 1.02)
    plt.grid(alpha=0.3, axis="y")
    plt.legend(fontsize=8)
    plt.title("Generalization by composition depth (trained only on depth<=2)")
    plt.tight_layout()
    fig3 = out / "by_depth.png"
    plt.savefig(fig3, dpi=160)
    plt.close()

    # markdown
    seed_counts = ", ".join(f"{a}: {len(arms[a])}" for a in order)
    lines = ["# PRAXIS experiment results", "",
             "Generated by experiments/report.py from the raw JSON in the run "
             "directories.", "",
             f"Seeds per arm: {seed_counts}. Confidence intervals are "
             "percentile bootstrap over seeds (10k resamples).", "",
             "## Final held-out performance by arm", "",
             "| arm | final solve rate | 95% CI | initially-unsolved now solved | "
             "unlock 95% CI | library | memory | wall (s) |",
             "|---|---|---|---|---|---|---|---|"]
    for arm in order:
        runs = arms[arm]
        finals = [r["evals"][-1] for r in runs]
        rates = [f["overall"] for f in finals]
        est, lo, hi = bootstrap_ci(rates)
        unl = sum(f.get("unlocked", 0) for f in finals)
        den = sum(f.get("initial_failed_n", 0) for f in finals)
        u, ulo, uhi = wilson_ci(unl, den)
        lib = sum(r["library_stats"].get("entries", 0) for r in runs) / len(runs)
        mem = sum(r["memory_stats"].get("entries", 0) for r in runs) / len(runs)
        wall = sum(r["wall"] for r in runs) / len(runs)
        lines.append(
            f"| {arm} | {est:.3f} | [{lo:.3f}, {hi:.3f}] | {unl}/{den} "
            f"({u:.0%}) | [{ulo:.2f}, {uhi:.2f}] | {lib:.0f} | {mem:.0f} | "
            f"{wall:.0f} |")
    lines += ["", "## Paired arm comparisons (paired by seed)", "",
              "| comparison | difference | 95% CI | bootstrap p |",
              "|---|---|---|---|"]
    for a, b in (("full", "frozen"), ("full", "no_library"),
                 ("full", "no_dream")):
        if a in arms and b in arms and len(arms[a]) == len(arms[b]):
            ra = [r["evals"][-1]["overall"] for r in arms[a]]
            rb = [r["evals"][-1]["overall"] for r in arms[b]]
            res = paired_bootstrap_diff(ra, rb)
            lines.append(
                f"| {a} - {b} | {res['diff']:+.3f} | "
                f"[{res['low']:+.3f}, {res['high']:+.3f}] | {res['p']:.3f} |")
    lines += ["", "## Per-seed final solve rate", ""]
    all_seeds = sorted({r["config"]["seed"] for a in order for r in arms[a]})
    lines.append("| seed | " + " | ".join(order) + " |")
    lines.append("|" + "---|" * (len(order) + 1))
    by_seed = {}
    for arm in order:
        for r in arms[arm]:
            by_seed[(arm, r["config"]["seed"])] = r["evals"][-1]["overall"]
    for seed in all_seeds:
        cells = []
        for arm in order:
            rate = by_seed.get((arm, seed))
            cells.append("—" if rate is None else f"{rate:.3f}")
        lines.append(f"| {seed} | " + " | ".join(cells) + " |")
    lines += ["", "## Per-depth final solve rate (mean over seeds)", ""]
    header = "| depth | " + " | ".join(order) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(order) + 1))
    for d in depths:
        cells = []
        for arm in order:
            dv = depth_values(arms[arm], [d])[d]
            cells.append(f"{dv:.2f}")
        lines.append(f"| {d} | " + " | ".join(cells) + " |")
    rel = lambda p: Path(p).relative_to(Path(args.report).parent).as_posix() \
        if str(p).startswith(str(Path(args.report).parent)) else p.as_posix()
    lines += ["", f"![learning curves]({rel(fig1)})", "",
              f"![unlock curves]({rel(fig2)})", "",
              f"![by depth]({rel(fig3)})", ""]

    bp = Path(args.baseline)
    if bp.exists():
        b = json.loads(bp.read_text())
        lines += ["## Transformer foil (same self-generated traces)", "",
                  "| system | overall | by depth | train wall (s) | eval wall (s) |",
                  "|---|---|---|---|---|"]
        for name in ("praxis", "transformer"):
            s = b[name]
            bd = ", ".join(f"d{k}: {v[0]}/{v[1]}" for k, v in s["by_depth"].items())
            lines.append(f"| {s['system']} | {s['overall']:.3f} | {bd} | "
                         f"{s['train_wall']} | {s['eval_wall']} |")
        lines.append("")
        lines.append(f"k samples per task for the transformer: {b.get('k')}; "
                     f"traces: {b.get('traces')}.")
    Path(args.report).write_text("\n".join(lines) + "\n")
    print(f"wrote {args.report}")
    print(f"figures: {fig1}, {fig2}, {fig3}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
