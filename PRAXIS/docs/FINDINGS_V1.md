# PRAXIS V1.0 — findings (3 seeds, fixed held-out split)

Release evidence for PRAXIS 1.0.0. Protocol: trained **only** on depth-1/2
compositions of 3 task families; evaluated on a **fixed** held-out split of 36
tasks (3 families × depths 1–4 × 3 tasks), identical for every training seed.
140 self-practice rounds per run, 3 seeds. Hidden unit tests are never shown to
the solver. Initial evaluation runs before any learning (empty library/memory,
uniform prior).

Raw JSON: `runs/exp_v3/<arm>_seed{0,1,2}/`; tables: [RESULTS_V1.md](RESULTS_V1.md);
plots: `docs/figures_v1/`.

## Headline (mean over 3 seeds)

| arm | initial | final | Δ | initially-failed now solved |
|---|---|---|---|---|
| **full** (library+memory+prior+curriculum+dreams) | 0.611 | **0.935** | **+0.324** | **38/42 (90%)** |
| no dreams | 0.611 | 0.861 | +0.250 | 33/42 (79%) |
| no library | 0.611 | 0.648 | +0.037 | 5/42 (12%) |
| frozen | 0.611 | 0.611 | 0.000 | 0/42 (0%) |

The library is the decisive mechanism; without it the system barely improves.
A frozen solver of the same capability never improves.

## Compositional depth extrapolation (only depth ≤ 2 practised)

| depth | full | no_dream | no_library | frozen |
|---|---|---|---|---|
| 1 | 0.96 → **1.00** | 0.96→0.96 | 0.96→0.96 | 0.89→0.89 |
| 2 | 0.56 → **0.93** | 0.56→0.85 | 0.56→0.56 | 0.56→0.56 |
| **3** | 0.67 → **0.96** | 0.67→0.93 | 0.67→0.67 | 0.67→0.67 |
| **4** | 0.33 → **0.85** | 0.33→0.70 | 0.33→0.41 | 0.33→0.33 |

Depths 3–4 were **never practised**; the full system more than doubles its
depth-4 solve rate (9/27 → 23/27). This is compounding abstraction: ~20 learned
Python functions, including macros over macros, make deep programs short enough
for the budgeted composer.

## Dreams: updated, still cautious

With the fixed split, self-generated tasks now show a positive mean effect:
0.935 vs 0.861 (+7.4 points) and 38 vs 33 unlocks. Per-seed finals:
full [0.972, 0.917, 0.917], no_dream [0.889, 0.944, 0.750]. The distributions
overlap, so this is encouraging rather than conclusive at 3 seeds.

## Transformer foil (same self-generated traces)

Trained from scratch on exactly the 70 traces the PRAXIS learner generated,
sampled 32 programs per task, executed them:

| system | overall | depth 1 | depth 2 | depth 3 | train wall | eval wall |
|---|---|---|---|---|---|---|
| PRAXIS | **0.963** | 9/9 | 8/9 | 9/9 | 63 s (search) | 10.5 s |
| transformer (128k params) | 0.185 | 3/9 | 1/9 | 1/9 | 0.25 s | 1.3 s |

Caveat: PRAXIS spends far more wall clock. This is a same-data structural
comparison, not a compute-normalised claim.

## New in V1.0 (all measured end-to-end)

* **Natural language → code**: 32 supported English patterns; `praxis ask`
  parses, generates examples, synthesizes, writes a real `.py` file, pytest-verifies.
* **Code repair**: `praxis fix` localizes the failing function from pytest +
  assert examples, synthesizes a replacement, rewrites the file, reruns tests.
  Demo: buggy `double(x)=x+1` → repaired to `x+x`, 1 failure → 0.
* **Persistent learner**: `praxis learn --state DIR` / `resume` restores
  library, memory, prior and traces; state is self-contained.
* **Daemon**: `praxis daemon` practises in the background, checkpointing.
* **Dashboard**: `praxis dashboard` emits a self-contained HTML view of the
  learning curve, unlock rate, library and learned Python vocabulary.

## Performance on this machine

* 140-round learning run with 4 evaluations: 100–185 s per seed/arm.
* DSL enumeration: ~250–400k candidates/s per M5 core.
* HDC recall: ~1.3 ms median at 10k entries.
* Neural prior: 11k params, <1 s fit on tens of traces (Metal).
* Test suite: 48+ tests, full run <30 s.

## Threats to validity

1. 3 seeds and a 36-task eval split; differences under ~0.05 are unresolved.
2. The fixed split's depth-3 tasks were easier at initial eval (0.67) than an
   earlier iid split (0.44); split-to-split variance is real. V2 evidence on a
   different split is kept in [FINDINGS_V2.md](FINDINGS_V2.md).
3. Synthetic compositional distribution; curated real tasks are small.
4. Transformer foil is small (128k params) and same-data only.
5. Depth-4 is 85% on this split, not solved in general; search stays budgeted.
6. Dreams benefit overlaps seed variance.
