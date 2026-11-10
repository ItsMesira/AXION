# AXION-deep4 — Data-efficiency curve of the learned inverse-table mechanism (confirmatory result)

**Status: CONFIRMATORY DESCRIPTIVE RESULT — 2026-11-10. Executed by the invoker; single machine; runtime unmonitored. Independent-context read-only audit completed 2026-11-10 (provenance PASS; numbers PASS; claim boundary PASS-WITH-CONCERNS; documentation corrections applied below). This is a descriptive curve, not a capability/non-forcedness/guidance/efficiency claim.**
Owner standing approval (context §4/§14) covered this bounded local, network-free, time-capped synthetic run. No threshold exists or
was moved; no confirmatory seed other than 12001–12003 was generated; the run was a single execution of the frozen
pre-registration.

## Frozen artifacts and run provenance

| Item | Value |
|---|---|
| Pre-registration | [`DATAEFF-PRE-REGISTRATION.md`](DATAEFF-PRE-REGISTRATION.md), SHA-256 `5fc44319733cbd7e061a66fce33b7a1ae55b6973a39f015f1bf7483c09a3e8fe` |
| Freeze manifest | [`manifest-dataeff.json`](manifest-dataeff.json), SHA-256 `aba81905062a82454c3be84c35c12e5d10db92b637e60fcb4c3c4e31e2465548`, status `frozen`, 12/12 files matched, pre-registration hash matched |
| Report | [`../dataeff-output/dataeff-20261110T131541Z.json`](../dataeff-output/dataeff-20261110T131541Z.json), SHA-256 `e401c7a18152741acbaac5709fa412554a4fbbcb092cc9c7daf13820647b47a1` |
| Freeze ordering | prereg 13:15:32Z < manifest 13:15:36.9Z < run start 13:15:41.98Z (verified in report timing) |
| Interpreter / cap / output | `/opt/homebrew/bin/python3.14` · frozen cap 900 s (manifest snapshot records 1800 — informational mismatch, run used 900) · `dataeff-output/` · elapsed 263.6 s (3 seeds; all completed) |
| Code hashes | `dataeff_config.py` `8976baee…`, `dataeff_experiment.py` `abd25ee6…` |
| Evidence class | verified local execution (invoker-run); runtime `not_monitored_at_runtime`; independent-context model audit, **not** external/human review |

## Frozen design (recap)

- Task family: the frozen G0c-v2 admissible depth-3 family, reused read-only (100 eval tasks/seed at 480,000 elementary ops/task).
- Training: per seed the system self-solves depth-1 tasks with the frozen bounded composition search (no teacher/oracle/hand-coded
  inverses); inverse tables at N are built from the nested prefix of the first N solved tasks (N = 50, 100, 250, 500, 1000, 2000,
  3000). Training compute is reported separately and is outside the evaluation budget.
- Arms: C0 plain enumeration; C2 hand-coded inversion planner (headroom ceiling, evaluation-only); **C3 learned tables** (primary);
  C4 randomized tables (learning control, same usable-op set/table shape/coverage/cost as C3).
- Confirmatory seeds: 12001–12003 (fresh, disjoint from every prior line).

## Result (pooled over 3 seeds × 100 eval tasks per point)

| N (self-solved depth-1 tasks/seed) | C0 plain | C2 hand-coded | **C3 learned** | C4 randomized | per-seed C3 (12001/12002/12003) | mean outer-op coverage | mean cumulative training ops |
|---:|---:|---:|---:|---:|---|---:|---:|
| 50 | 0.0100 | 1.0000 | **0.0000** | 0.0000 | 0.00 / 0.00 / 0.00 | 0.2407 | 381,344 |
| 100 | 0.0100 | 1.0000 | **0.0000** | 0.0000 | 0.00 / 0.00 / 0.00 | 0.4147 | 742,664 |
| 250 | 0.0100 | 1.0000 | **0.0167** | 0.0000 | 0.01 / 0.04 / 0.00 | 0.7569 | 1,895,944 |
| 500 | 0.0100 | 1.0000 | **0.3433** | 0.0000 | 0.28 / 0.37 / 0.38 | 0.9253 | 3,909,616 |
| 1000 | 0.0100 | 1.0000 | **0.8867** | 0.0000 | 0.93 / 0.89 / 0.84 | 0.9902 | 7,931,392 |
| 2000 | 0.0100 | 1.0000 | **1.0000** | 0.0000 | 1.00 / 1.00 / 1.00 | 0.9996 | 16,165,600 |
| 3000 | 0.0100 | 1.0000 | **1.0000** | 0.0000 | 1.00 / 1.00 / 1.00 | 1.0000 | 24,387,336 |

**Per-seed constants and learned-table diagnostics (pre-registered reporting items §5.3–§5.4):** C0 per-seed rates
0.01 / 0.02 / 0.00; C2 per-seed rates 1.00 / 1.00 / 1.00 (constant across N). At every N the learner recovered exactly
**6 usable and 6 conflicting operators** (12 observed); usable ops = `[0, 1, 3, 8, 9, 11]` (the six first-argument-invertible
ops); table-entry consistency = 6 consistent / 12 observed; per-seed table snapshots are hashed in the raw report.

**Pre-registered descriptive endpoints:** N50 = **1000** (pooled C3 = 0.8867; the smallest frozen-grid N reaching ≥ 0.50);
N90 = **2000** (pooled C3 = 1.0000; the smallest frozen-grid N reaching ≥ 0.90). Empirical transition window ≈ N 500–2000.
No grid point is "not reached". These are descriptive endpoints, not decision rules. (Endpoints independently recomputed from
per-seed rates by the read-only audit.)

**Observations (descriptive):**
- The learned-table mechanism's evaluation utility turns on sharply between N ≈ 500 and N ≈ 2000: C3 goes 0.34 (coverage 0.925) →
  0.89 (coverage 0.990) → 1.00 (coverage ≥ 0.9996). Partial but high coverage (≈0.93) is not sufficient; near-complete outer-op
  coverage coincides with the top of the curve.
- The randomized-table control is 0.0000 at every N; C0 is 0.01 and C2 is 1.00, i.e. the curve's contrast is the frozen
  architecture's, and **C3 − C4** remains the clean learned-content contrast. No non-forcedness claim follows: the family is
  non-forced only against brute-force composition (generation-filter-guaranteed) and the complete-table depth-3 rate is
  architecture-forced (L1/L2 audit correction, ADR-015).
- Training cost to reach N90 (2000 tasks) is ≈ 16.2M elementary ops per seed; N=1000 costs ≈ 7.9M. That is ≈ 2/3 (16.17/24.39) of
  **this run's own N=3000 training cost** (comparison within this run; not a recorded L1 op count). Training compute is outside
  the 480k evaluation budget and must not be compared to it as "efficiency".
- Discrepancy flags: **none material.** C4 = 0 throughout; C3 at N = 3000 = 1.0000 reproduces the L1 run's rate on the same family;
  **no time-cap or incomplete reasons** (C0's `op_cap` reasons — 99/100 at each N — are its designed budget exhaustion, not a
  degraded run); freeze verified; 6/6 sanity checks passed.

## Erratum / audit notes (documentation-level only; frozen artifacts unchanged)

The independent-context read-only audit (2026-11-10) found no overclaim, no numeric discrepancy, and no frozen-artifact issue.
Documentation notes recorded for this record (frozen artifacts were **not** edited):

1. The report's `.claim_boundary.status_note` and `.authorization.note` are frozen dev-scope strings (from
   `dataeff_config.py`/`dataeff_experiment.py`) that literally say "No confirmatory seed is run here, no manifest is written, and
   nothing is frozen by this study". In a confirmatory report this is self-contradictory and an **underclaim**; the frozen strings
   must be read with this results record, which is authoritative for scope. (No frozen file was edited.)
2. Minor metadata: the report's `.artifacts.pre_registration_sha256` is null while `.freeze_integrity.pre_registration_match` is
   true and the manifest binds the prereg hash; the manifest's config snapshot records cap 1800 s while the prereg froze 900 s and
   the run used 900 s. Informational only; no data impact.
3. The audit is **independent-context model review**, not external/human review.

## What this does and does not establish

- **Does (narrowly):** on this frozen synthetic family and mechanism, the learned per-operator inverse tables become sufficient
  for the frozen depth-3 template at about 1,000–2,000 self-solved shallow tasks per seed (descriptive N50 = 1000, N90 = 2000),
  whereas randomized tables never solve and plain search stays ≈ 0.01.
- **Does not:** no non-forcedness (architecture-forced; audit correction applies), no capability, no learned search guidance, no
  transfer, no novelty, no compute-efficiency (training compute is reported separately and is not a benefit), no robustness,
  language, or frontier claim. The curve is a deterministic-pipeline measurement on human-designed synthetic tasks; fresh seeds are
  reruns of a deterministic pipeline, not independent evidence of a contingent effect.

## Evidence paths

`axion-deep4/DATAEFF-PRE-REGISTRATION.md`, `axion-deep4/manifest-dataeff.json`, `axion-deep4/dataeff_config.py`,
`axion-deep4/dataeff_experiment.py`, `dataeff-output/dataeff-20261110T131541Z.json` (confirmatory; SHA-256
`e401c7a1…`), `dataeff-output/dataeff-dev-20261110T131056Z.json` (dev smoke, not evidence), project context §34,
`axion-engine-next/decision.md` ADR-016.
