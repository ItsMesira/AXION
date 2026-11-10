# AXION-deep3 — G0d v2 dev pilot: variable shapes break template-forcedness but headroom and structural checks fail

**Status: DEV PILOT NOTES — 2026-11-10. No confirmatory seeds run. No pre-registration frozen. No result claim.**
Owner standing approval (context §4) covers these bounded local synthetic dev pilots; spending/cloud/data/upload/public-release
remain outside it. This note is a dev-scope negative design finding, not evidence about learning, guidance, or capability.

## What was built (v2; v1 code kept and re-verified)

- `axion-deep3/g0d_config.py` — `FAMILY_VERSION` switch (default `G0d-v2`), 5 full-binary-tree shapes over 4 motif leaves / 3 ops,
  C2 filter tier 1,920,000 ops (4× gate), structural thresholds, version-aware report prefixes.
- `axion-deep3/g0d_engine.py` — code-generated exact first- and second-argument inverse tables (no hardcoded op lists) + generic
  template-free tree search C2 (M1 atom-peel, M2 one-level guess + inverse, M3 bounded guess-and-check for non-invertible
  positions); P1 fixed left-comb template + complete tables.
- `axion-deep3/g0d_family.py` — v2 variable-shape generator over the full 12-op set (uniform), admission = degeneracy + C2@4× tier +
  brute@2M; v1 generator kept verbatim (v1 rerun reproduces the committed v1 task hashes 60/60).
- `axion-deep3/g0d_gate.py` — v2 structural checks (i)–(vii), per-shape arm rates, version-aware report path; v1 decision path kept.

Canonical report: `g0d-output/g0d-v2-gate-dev-20261110T123812Z.json` (dev_mode true; identical payload across 3 repeats; 80.0 s < 300 s
cap; 10/10 sanity checks).

## Dev pilot result (dev seeds 11101–11103, 20 tasks/seed, 60 admitted from 147 draws)

| Arm | Dev solve rate | Gate requirement | Status |
|---|---:|---:|---|
| C0 plain generic search | 0.0000 | ≤ 0.20 | pass |
| C1 brute composition | 0.0000 | ≤ 0.10 | pass |
| C2 generic structured search @ gate budget | **0.6333** | ≥ 0.80 | **FAIL** |
| P1 fixed-chain template + complete tables | 0.4667 | < 0.95 | pass (template dominance broken) |

Structural checks: (ii) all 12 ops at composition positions ✅; (iii) all 5 shapes present ✅; (iv) P1 < 0.95 ✅;
**(i) non-first-invertible root fraction 0.2333 < 0.25 ❌**; (vi)/(vii) C0/C1 ✅. Per-seed C2@gate: 0.45 / 0.70 / 0.75.
Admitted/draw 40.8%; filter rejections: degenerate 16 (DSL 5, compound 11), C2@4×-unsolvable 71, brute-solvable 0.

## Why it fails (mechanism, not threshold tuning)

- **Headroom:** the 4×-tier admission filter admits balanced-shape tasks with non-invertible roots that only M3 guess-and-check can
  solve from scratch (~1.1M ops); at the gate budget the M2/M1 sweep consumes budget first, so measured C2@gate = 0.633. Admitting
  at 4× while requiring gate-budget-0.80 for heterogeneous shapes is inconsistent with a fair generic search.
- **Structural (i):** C2 has no generic route to non-invertible roots at split (2,0)/(0,2) for comb/mixed shapes, so those tasks
  never pass the 4×-tier filter; non-invertible roots enter only via balanced shape and op 10 → 0.233 < 0.25.
- **New forcedness/leakage risk recorded:** 27/38 C2@gate solves are depth-4 (balanced-like) programs; one admitted task's 24-example
  behavior was matched by a size-7 alternative program. The pre-registered degeneracy filters (full-domain DSL depth ≤2; brute@2M on
  the atom grammar) do **not** catch example-level shallow representations, so part of the admitted set is effectively shallower than
  the intended depth-3 structure. Balanced shape has DSL program-depth 4 vs 5 for the other shapes ("depth-3" is not
  depth-homogeneous), which also eases it.

## Consequences

- G0d-v2 is **not** an admissible non-forced family and must not be pre-registered or run on confirmatory seeds. The v1 path remains
  re-runnable (back-compatible hashes); both v1 and v2 reports are dev-only.
- If a v3 is attempted it must fix at least: (a) a non-forcedness filter that catches example-level shallow representations;
  (b) equal-depth shapes (drop the depth-4 balanced shape, or normalize depth); (c) a headroom rule that does not admit tasks the
  gate-budget solver cannot reach. Else stop the non-forced line and record the negative design result.

## Protocol status

No confirmatory seeds (11201–11203) run; no manifest written; no pre-registration frozen; no NF1 learning arm run; no frozen artifact,
threshold, or prior result edited; no threshold moved after seeing results. Frozen dependencies (`axion-lgs/`, `axion-deep/`) untouched.
