"""Build a single self-contained evidence dashboard (docs/dashboard.html).

Reads the main learning-curve runs and the transfer-study runs, recomputes the
headline tables with bootstrap confidence intervals, optionally re-runs the
repository-repair benchmark, and embeds the figures as base64 so the resulting
HTML file has no external dependencies and can be opened offline.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python -m experiments.build_site \
      --results runs/exp_v3 --transfer runs/exp_transfer \
      --figures docs/figures_v1 --transfer-figures docs/figures_transfer \
      --out docs/dashboard.html
"""
from __future__ import annotations

import argparse
import base64
import datetime as _dt
import html
import json
from pathlib import Path

import praxis
from experiments.report import depth_values, load
from experiments.report_transfer import final_rate, heldin_rate, test_evals
from praxis.stats import bootstrap_ci, paired_bootstrap_diff, wilson_ci


def _img(path: Path) -> str:
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<img src="data:image/png;base64,{data}" alt="{html.escape(path.name)}">'


def _table(headers, rows) -> str:
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _main_arms(results: Path):
    arms = load(results)
    order = [a for a in ("full", "no_dream", "no_library", "frozen") if a in arms]
    rows = []
    for arm in order:
        runs = arms[arm]
        rates = [r["evals"][-1]["overall"] for r in runs]
        est, lo, hi = bootstrap_ci(rates)
        finals = [r["evals"][-1] for r in runs]
        unl = sum(f.get("unlocked", 0) for f in finals)
        den = sum(f.get("initial_failed_n", 0) for f in finals)
        u, ulo, uhi = wilson_ci(unl, den)
        rows.append([
            f"<b>{html.escape(arm)}</b>",
            f"{est:.3f}",
            f"[{lo:.3f}, {hi:.3f}]",
            f"{unl}/{den} ({u:.0%})",
            f"[{ulo:.2f}, {uhi:.2f}]",
            str(len(runs)),
        ])
    comparisons = []
    for a, b in (("full", "frozen"), ("full", "no_library"), ("full", "no_dream")):
        if a in arms and b in arms and len(arms[a]) == len(arms[b]):
            ra = [r["evals"][-1]["overall"] for r in arms[a]]
            rb = [r["evals"][-1]["overall"] for r in arms[b]]
            d = paired_bootstrap_diff(ra, rb)
            comparisons.append([
                f"{a} - {b}", f"{d['diff']:+.3f}",
                f"[{d['low']:+.3f}, {d['high']:+.3f}]", f"{d['p']:.3f}"])
    depths = []
    if order:
        depth_list = sorted({x["depth"] for r in arms[order[0]]
                             for x in r["evals"][-1]["rows"]})
        for d in depth_list:
            cells = []
            for arm in order:
                dv = depth_values(arms[arm], [d])[d]
                cells.append(f"{dv:.2f}")
            depths.append([str(d)] + cells)
    return order, rows, comparisons, depths


def _transfer_arms(transfer: Path):
    conds = {}
    for p in sorted(transfer.glob("*/result.json")):
        r = json.loads(p.read_text())
        cond = r.get("transfer", {}).get("condition",
                                         p.parent.name.rsplit("_seed", 1)[0])
        conds.setdefault(cond, []).append(r)
    order = [c for c in ("mixed", "transfer", "frozen") if c in conds]
    rows = []
    for cond in order:
        runs = conds[cond]
        rates = [final_rate(r) for r in runs]
        est, lo, hi = bootstrap_ci(rates)
        held = [heldin_rate(r) for r in runs if heldin_rate(r) is not None]
        rows.append([
            f"<b>{html.escape(cond)}</b>", f"{est:.3f}",
            f"[{lo:.3f}, {hi:.3f}]",
            f"{sum(held)/len(held):.3f}" if held else "—",
            str(len(runs))])
    comparisons = []
    for a, b in (("transfer", "frozen"), ("mixed", "transfer")):
        if a in conds and b in conds and len(conds[a]) == len(conds[b]):
            ra = [final_rate(r) for r in conds[a]]
            rb = [final_rate(r) for r in conds[b]]
            d = paired_bootstrap_diff(ra, rb)
            comparisons.append([
                f"{a} - {b}", f"{d['diff']:+.3f}",
                f"[{d['low']:+.3f}, {d['high']:+.3f}]", f"{d['p']:.3f}"])
    return order, rows, comparisons


def _repo_card() -> str:
    try:
        from praxis.repo import fix_repo
        fixture = Path("experiments/fixtures/mini_ledger")
        if not fixture.is_dir():
            return ""
        res = fix_repo(fixture, max_rounds=20)
    except Exception as exc:  # pragma: no cover - dashboard is best-effort
        return f"<p>repo benchmark unavailable: {html.escape(repr(exc))}</p>"
    fixed = max(0, res.failed_before - res.failed_after)
    return (
        '<div class="card">'
        f'<div class="big">{fixed}/{res.failed_before}</div>'
        f'<p>injected bugs repaired by <code>praxis repo</code> — '
        f'{res.passed_before}/{res.tests_before} → '
        f'{res.passed_after}/{res.tests_after} tests passing in '
        f'{res.elapsed:.1f}s across {len(res.changed)} modules</p></div>')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="runs/exp_v3")
    ap.add_argument("--transfer", default="runs/exp_transfer")
    ap.add_argument("--figures", default="docs/figures_v1")
    ap.add_argument("--transfer-figures", default="docs/figures_transfer")
    ap.add_argument("--out", default="docs/dashboard.html")
    args = ap.parse_args(argv)

    order, arm_rows, arm_cmp, depth_rows = _main_arms(Path(args.results))
    transfer_order, transfer_rows, transfer_cmp = _transfer_arms(
        Path(args.transfer))
    figures = Path(args.figures)
    tfigures = Path(args.transfer_figures)
    images = "\n".join(
        f"<figure><figcaption>{html.escape(p.name)}</figcaption>{_img(p)}</figure>"
        for p in (figures / "learning_curves.png",
                  figures / "unlock_curves.png",
                  figures / "by_depth.png",
                  tfigures / "transfer_bars.png",
                  tfigures / "transfer_by_depth.png")
        if p.exists())

    stamp = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PRAXIS — evidence dashboard</title>
<style>
:root {{ --bg:#0b0d12; --panel:#141821; --line:#253041; --fg:#e6edf7;
         --dim:#8b98ad; --accent:#4cc9f0; --good:#3ddc97; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg);
        font:15px/1.55 -apple-system, "SF Pro Text", Segoe UI, sans-serif; }}
header {{ padding:48px 32px 20px; max-width:1100px; margin:0 auto; }}
h1 {{ margin:0 0 6px; font-size:30px; letter-spacing:-0.02em; }}
h1 span {{ color:var(--accent); }}
.sub {{ color:var(--dim); }}
main {{ max-width:1100px; margin:0 auto; padding:0 32px 64px; }}
section {{ margin:36px 0; }}
h2 {{ font-size:19px; border-bottom:1px solid var(--line); padding-bottom:8px; }}
h3 {{ font-size:14px; color:var(--dim); font-weight:600; margin:22px 0 8px;
      text-transform:uppercase; letter-spacing:0.06em; }}
table {{ border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums;
         font-size:14px; }}
th {{ text-align:left; color:var(--dim); font-weight:600; padding:6px 10px;
      border-bottom:1px solid var(--line); }}
td {{ padding:6px 10px; border-bottom:1px solid #1b2230; }}
tr:hover td {{ background:#151b26; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
          gap:14px; }}
.card {{ background:var(--panel); border:1px solid var(--line);
         border-radius:12px; padding:16px; }}
.card .big {{ font-size:26px; font-weight:700; color:var(--good);
             letter-spacing:-0.02em; }}
.card p {{ margin:6px 0 0; color:var(--dim); font-size:13px; }}
code {{ background:#1a2029; padding:1px 5px; border-radius:4px;
        font-size:12.5px; }}
figure {{ margin:18px 0; background:var(--panel); border:1px solid var(--line);
          border-radius:12px; padding:12px; }}
figure img {{ width:100%; display:block; border-radius:6px; }}
figcaption {{ color:var(--dim); font-size:12px; margin-bottom:8px; }}
footer {{ color:var(--dim); font-size:12.5px; border-top:1px solid var(--line);
          margin-top:40px; padding-top:14px; }}
</style></head><body>
<header>
  <h1>PRAXIS <span>· evidence dashboard</span></h1>
  <p class="sub">A self-learning coding engine with no transformer and no
  pretrained weights. Every number below was produced by executing programs and
  running the test suite; confidence intervals are percentile bootstrap over
  seeds.</p>
</header>
<main>
<section>
  <div class="cards">
    <div class="card"><div class="big">v{praxis.__version__}</div>
      <p>release · 85 verified English phrases · 3-suite test gate</p></div>
    <div class="card"><div class="big">{len(order)} arms</div>
      <p>learning-curve conditions · 5 seeds each · fixed held-out split</p></div>
    <div class="card"><div class="big">{len(transfer_order)} conditions</div>
      <p>zero-shot transfer to coding families never practised</p></div>
  </div>
</section>
<section>
  <h2>Learning-curve arms</h2>
  {_table(["arm", "final solve rate", "95% CI", "initially-unsolved now solved", "unlock 95% CI", "seeds"], arm_rows)}
  <h3>Paired comparisons (same seeds)</h3>
  {_table(["comparison", "difference", "95% CI", "bootstrap p"], arm_cmp)}
  <h3>Final solve rate by composition depth (trained only on depth ≤ 2)</h3>
  {_table(["depth"] + order, [[r[0]] + r[1:] for r in depth_rows])}
</section>
<section>
  <h2>Transfer to unseen families</h2>
  <p class="sub">Train on <code>ilist, iagg, ipred</code>; evaluate on
  <code>str, slist</code> — never practised. <code>mixed</code> trains on all
  five families (reference); <code>frozen</code> disables learning.</p>
  <p class="sub"><b>Retracted after audit (2.0.1):</b> four of the sixteen
  unseen tasks were identity-degenerate (identity was unsearchable; fixed in
  2.0.1) and the rest were already solved by the frozen solver, so this
  benchmark had no headroom. The null result is not evidence about transfer —
  see <code>docs/FINDINGS_V3.md</code>.</p>
  <p class="sub"><b>Calibrated follow-up (2.1.0):</b> a 21-task headroom pool
  was built from reference costs and run with frozen / chain_only / transfer /
  mixed arms. Transfer solved 2/21 in one seed, frozen and chain_only 0. The
  attainability check was corrected on 2026-12-03 (the mixed learner had
  omitted <code>iint</code>); with all families it finds 2/25 attainable
  candidates, exactly the two tasks transfer solved in that seed. A two-task
  effect is too small to measure transfer —
  <code>docs/FINDINGS_V4.md</code>.</p>
  {_table(["condition", "unseen-family rate", "95% CI", "held-in rate", "seeds"], transfer_rows)}
  <h3>Paired comparisons</h3>
  {_table(["comparison", "difference", "95% CI", "bootstrap p"], transfer_cmp)}
</section>
<section>
  <h2>Repository-level repair</h2>
  {_repo_card()}
</section>
<section>
  <h2>Figures</h2>
  {images}
</section>
<footer>
  Generated by <code>python -m experiments.build_site</code> on {stamp} from the
  raw JSON under <code>{html.escape(args.results)}</code> and
  <code>{html.escape(args.transfer)}</code>. PRAXIS does not use a transformer,
  pretrained weights or a cloud service; execution is the only oracle.
</footer>
</main></body></html>
"""
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
