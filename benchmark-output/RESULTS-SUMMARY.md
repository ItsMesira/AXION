# AXION BSRN/AMSR — first bounded screening run (2026-11-09)

**Evidence class:** verified local execution, **invoker-run**; a same-machine determinism rerun and a
same-artifact cross-check were performed afterwards, but neither is the project's designated
external independent review.
**Status:** `executed_by_invoker_not_independently_reviewed`; runtime monitoring: `not_monitored_at_runtime`.
**Thresholds:** frozen before the run; none changed after seeing results.
**Disposition (2026-11-09):** the owner retired BSRN-Joint as lead candidate (ADR-007); this run is
retained as exploratory evidence, not a lead claim. No thresholds changed; no scaling.
**Scope:** single bounded three-seed run of the synthetic screening protocol. No compute-efficiency, novelty, language, or assistant-comparison claim.

## Run details

| Item | Value |
|---|---|
| Payload | `benchmark-output/screen-20261109T081359Z.json` |
| Evaluator verdict | `benchmark-output/screen-20261109T081359Z-evaluation.json` |
| Metadata | `benchmark-output/run-metadata-20261109T081359Z.json` |
| Interpreter | `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), macOS arm64 |
| Command | `python3 axion-engine-next/prototype.py --output benchmark-output/screen-20261109T081359Z.json`, then `evaluate_results.py --input … --format json` |
| Hard cap / result | 600 s cap, **not hit**; wall duration **26 s** (Phase 1 ≈ 1.64 s, Phase 2 learned models ≈ 23.5 s) |
| Seeds | 101, 102, 103 (all present) |
| Exit codes | benchmark 0, evaluator 0 |

## Protocol verdict: **FAIL**

FAIL is determined by the frozen rules: PASS requires all C1–C7; HOLD requires all H1–H5. The run passes every gate except **C5** and **H5** (primitive recovery).

| Gate | Result | Basis |
|---|---|---|
| C1 mean/min seed accuracy | PASS | BSRN mean 0.9095, min seed 0.8621 (≥0.85) |
| C2 per-family mean/min accuracy | PASS | all families ≥0.78 |
| C3 margin over AMSR | PASS | mean 0.5583 (≥0.10); per-seed 0.5137 / 0.4985 / 0.6626 (>0) |
| C4 per-family margin | PASS | F1 0.5946, F2 0.5794, F3 0.6339, F4 0.4251 (≥0.05) |
| **C5 primitive recovery** | **FAIL** | fraction mean 0.7778 (<0.90), min seed 0.6667 (<0.833), entry accuracy mean 0.9175 (<0.95) |
| C6 symbolic-oracle gap | PASS | gap 0.0905 (≤0.15) |
| C7 oracle-DAG consistency | PASS | oracle-DAG − BSRN = −0.00027 (≥−0.02) |
| H1–H4 | PASS | — |
| **H5 primitive recovery** | **FAIL** | fraction mean 0.7778 (<0.78; realizable cutoff 15/18 = 0.8333) |

## Headline metrics

| Model | Query mean | Min seed | Max seed |
|---|---|---|---|
| `BSRN_Joint` | 0.9095 | 0.8621 | 1.0000 |
| `AMSR_Joint` | 0.3512 | 0.3374 | 0.3636 |
| `BSRN_Oracle_DAG` | 0.9092 | 0.8540 | 1.0000 |
| `Exact_Symbolic_Oracle` | 1.0000 | 1.0000 | 1.0000 |

Primitive recovery (BSRN): matched tables per seed **4 / 4 / 6** → **14 of 18 slots** (mean 0.7778).
AMSR recovery: 1 / 1 / 1 matched.

Phase 1 final train loss: BSRN 0.3379 / 0.2974 / 0.0277; AMSR 1.4258 / 1.4880 / 1.6670.

## Verification after the run

- **Determinism rerun** (`benchmark-output/repro-20261109T101508Z/`, 28 s, exit 0): numeric payload identical
  to the canonical run after stripping only `generated_at_utc` and descriptive wall-clock fields (0 differing
  fields); evaluator JSON byte-identical; verdict still FAIL. Same-machine determinism only.
- **Same-artifact audit** (`benchmark-output/audit-20261109T102344Z.json`, read-only): independently recomputed
  all 17 frozen thresholds from protocol §6 and the evaluator source, reconfirmed every gate and the FAIL
  verdict, and found no material numerical or schema discrepancy. Low/info findings: rerun cap wording
  (300 s vs 600 s, no output effect — corrected in the implementation notes); pre-run status text intentionally
  preserved in the executed prototype docstring and frozen protocol header; and the exact oracle's
  `selected_*` labels are not unique on 3/48 tasks per seed (all 9 cases are function-equivalent over all 512
  input triples, accuracy 1.0).
- **Not established:** this audit is a same-artifact cross-check by another agent instance, not an independent
  reimplementation and not the designated external review. Provenance metadata is self-attested; runtime was
  unmonitored; the payload contains no raw triples; determinism is same-machine only.

## Interpretation (screening only)

- **All capability, margin, oracle-gap, and oracle-DAG gates passed.** BSRN substantially outperformed the matched additive baseline on this synthetic task and landed within 0.09 of the exact symbolic oracle mean.
- **The FAIL is localized to primitive-table recovery**: the skill bank recovered exact tables in 4/6 slots on seeds 101–102 and 6/6 on seed 103. Under the frozen protocol that is insufficient for PASS (needs 17/18 slots for the mean gate) and for HOLD (needs 15/18; achieved 14/18).
- This is a capability/recovery dissociation: high held-out accuracy was achieved without exact one-to-one table recovery in two seeds. That is a finding about the pre-registered metric, not permission to relax it post hoc. Thresholds must not be changed after seeing this result.
- N=3 seeds. No statistical-significance, convergence-robustness, compute-efficiency, or general-capability claim is supported.
- The exact symbolic oracle measured 1.0000 query accuracy on all seeds in this run (previously unmeasured); it remains a non-learned reference, not a learned competitor.
- AMSR's Phase 1 loss stayed high (≈1.4–1.7); this is the protocol's chosen information-matched additive baseline, not evidence of a general additive-vs-bilinear law.

## Disposition and next step

**Disposition (2026-11-09):** owner retired BSRN-Joint as lead candidate (ADR-007); this run is retained as
exploratory evidence. No thresholds were changed and no scaling follows.

Next directions are drafted in the project context §24.4 for owner choice: (1) next-mechanism planning;
(2) protocol/benchmark v0.3 improvements; (3) optional pre-registered robustness replication (new seeds /
`--holdout-f4`, needs separate run authorization); (4) stop and write up. External independent review of
this archived run is optional and cannot overturn the registered FAIL.
