"""PRAXIS dashboard: a self-contained HTML view of a learning run.

Reads a run or state directory (summary.json + optional library.json) and emits
a single static HTML file with inline SVG charts: solve-rate over rounds,
unlock rate on the hard held-out set, library growth, and the learned Python
functions.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Optional

from .library import Library, render_term


def _svg_line(points, width=640, height=180, pad=28, color="#1f77b4") -> str:
    pts = [(float(x), float(y)) for x, y in points if y is not None]
    if not pts:
        return "<p class='muted'>no data</p>"
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    if x1 == x0:
        x1 = x0 + 1
    def sx(v): return pad + (v - x0) / (x1 - x0) * (width - 2 * pad)
    def sy(v): return height - pad - v * (height - 2 * pad)
    path = " ".join(("M" if i == 0 else "L") + f"{sx(x):.1f},{sy(y):.1f}"
                    for i, (x, y) in enumerate(pts))
    dots = "".join(f"<circle cx='{sx(x):.1f}' cy='{sy(y):.1f}' r='3.5' fill='{color}'/>"
                   for x, y in pts)
    grid = "".join(
        f"<line x1='{pad}' x2='{width-pad}' y1='{sy(v):.1f}' y2='{sy(v):.1f}' stroke='#e7e7e7'/>"
        f"<text x='6' y='{sy(v)+4:.1f}' font-size='10' fill='#777'>{v:.1f}</text>"
        for v in (0.0, 0.25, 0.5, 0.75, 1.0))
    return (f"<svg viewBox='0 0 {width} {height}' role='img'>"
            f"{grid}<path d='{path}' fill='none' stroke='{color}' stroke-width='2.2'/>{dots}</svg>")


def _fmt_pct(v: float) -> str:
    return f"{100 * v:.1f}%"


def build_dashboard(run_dir: str | Path, out_html: str | Path,
                    refresh: int = 0, title: str = "PRAXIS") -> Path:
    d = Path(run_dir)
    summary_path = d / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"no summary.json in {d}")
    summary: dict[str, Any] = json.loads(summary_path.read_text(encoding="utf-8"))
    evals = summary.get("evals") or []
    rounds = summary.get("rounds") or []

    overall = [(e.get("round", 0), e.get("overall")) for e in evals]
    unlock = [(e.get("round", 0), e.get("unlock_rate")) for e in evals]


    lib = Library()
    lib_rows = []
    if (d / "library.json").exists():
        try:
            lib.load(d / "library.json")
            lib_rows = [(a.name, str(a.ty), a.uses,
                         render_term(a.body, names=("xs",))) for a in lib.entries]
        except Exception:
            lib_rows = []

    final = evals[-1] if evals else {}
    solved_rounds = sum(1 for r in rounds if r.get("solved"))
    n_rounds = len(rounds)
    memories = (summary.get("memory_stats") or {}).get("entries", 0)
    traces = summary.get("n_traces", 0)
    wall = summary.get("wall", 0)
    config = summary.get("config") or {}
    families = config.get("families") or []

    rows_html = "".join(
        f"<tr><td>{r.get('rnd', 0)}</td><td>{r.get('family', '')}</td>"
        f"<td>{r.get('depth', '')}</td><td>{'yes' if r.get('solved') else 'no'}</td>"
        f"<td>{r.get('method', '')}</td><td>{r.get('elapsed', 0):.2f}s</td></tr>"
        for r in rounds[-40:])
    lib_html = "".join(
        f"<tr><td><code>{name}</code></td><td>{ty}</td><td>{uses}</td>"
        f"<td><code>def {name}(xs): return {src}</code></td></tr>"
        for name, ty, uses, src in lib_rows)

    html = f"""<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{'<meta http-equiv="refresh" content="' + str(refresh) + '">' if refresh else ''}
<title>{title}</title>
<style>
 body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        margin: 0; background: #0f1115; color: #e8e8ea; }}
 .wrap {{ max-width: 1040px; margin: 0 auto; padding: 28px 20px 60px; }}
 h1 {{ font-size: 26px; letter-spacing: .3px; margin: 0 0 4px; }}
 h2 {{ font-size: 15px; text-transform: uppercase; letter-spacing: 1.2px;
       color: #9aa0ad; margin: 34px 0 10px; }}
 .sub {{ color: #9aa0ad; font-size: 13px; }}
 .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
           gap: 12px; margin-top: 22px; }}
 .card {{ background: #181b22; border: 1px solid #252a34; border-radius: 10px; padding: 14px 16px; }}
 .card .v {{ font-size: 24px; font-weight: 600; margin-top: 2px; }}
 .card .l {{ font-size: 11px; color: #9aa0ad; text-transform: uppercase; letter-spacing: .8px; }}
 .panel {{ background: #181b22; border: 1px solid #252a34; border-radius: 10px; padding: 16px; }}
 svg {{ width: 100%; height: auto; background: #14171d; border-radius: 8px; }}
 table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
 th {{ text-align: left; color: #9aa0ad; font-weight: 500; border-bottom: 1px solid #252a34; padding: 6px; }}
 td {{ border-bottom: 1px solid #1d222b; padding: 6px; vertical-align: top; }}
 code {{ font-family: "SF Mono", ui-monospace, monospace; font-size: 12px; color: #9ad1ff; }}
 .muted {{ color: #9aa0ad; }}
 .ok {{ color: #5fd38d; }} .bad {{ color: #ff7b72; }}
</style></head><body><div class="wrap">
<h1>{title} <span class="sub">· self-learning coding engine</span></h1>
<div class="sub">{len(families)} training families · {n_rounds} rounds · {wall:.0f}s wall ·
 {solved_rounds}/{n_rounds} practice solved · state: {d.name}</div>
<div class="cards">
 <div class="card"><div class="l">held-out solve rate</div><div class="v">{_fmt_pct(final.get('overall', 0.0))}</div></div>
 <div class="card"><div class="l">initially-failed now solved</div><div class="v">{final.get('unlocked', 0)}/{final.get('initial_failed_n', 0)}</div></div>
 <div class="card"><div class="l">learned abstractions</div><div class="v">{len(lib_rows) or summary.get('library_stats', {}).get('entries', 0)}</div></div>
 <div class="card"><div class="l">episodic memories</div><div class="v">{memories}</div></div>
 <div class="card"><div class="l">solved traces</div><div class="v">{traces}</div></div>
</div>
<h2>solve rate over self-practice</h2>
<div class="panel">{_svg_line(overall, color='#5fd38d')}</div>
<h2>unlock rate on initially-unsolved tasks</h2>
<div class="panel">{_svg_line(unlock, color='#9ad1ff')}</div>
<h2>learned Python vocabulary</h2>
<div class="panel"><table><tr><th>name</th><th>type</th><th>uses</th><th>definition</th></tr>
{lib_html or '<tr><td colspan=4 class="muted">no abstractions yet</td></tr>'}</table></div>
<h2>recent practice rounds</h2>
<div class="panel"><table><tr><th>#</th><th>family</th><th>depth</th><th>solved</th><th>method</th><th>time</th></tr>
{rows_html or '<tr><td colspan=6 class="muted">no rounds yet</td></tr>'}</table></div>
</div></body></html>"""
    out = Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
