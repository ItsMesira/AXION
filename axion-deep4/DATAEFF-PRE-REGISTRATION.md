# AXION-deep4 — Data-efficiency curve of the learned inverse-table mechanism (FROZEN pre-registration)

**Status: FROZEN — 2026-11-10, Asia/Bangkok.**
This pre-registration is hash-bound by `axion-deep4/manifest-dataeff.json`, which also binds the harness code and the read-only
frozen dependencies. A confirmatory run is refused unless the manifest verifies (all file hashes and this document's hash match).
No threshold, seed, arm, task family, budget, or endpoint below may be changed after this freeze; deviations must be disclosed in
the results record and do not override the frozen plan.

**Lineage:** this is the "data-efficiency learning curve" option listed in the 2026-11-10 review correction
(`review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`, ADR-015, project context §32) and re-queued after the G0d non-forced design
line was paused (`axion-deep3/G0D-V{1,2}-DEV-PILOT-NOTES.md`). It is a **descriptive** study of the existing L1 learned inverse-table
mechanism; it explicitly makes no non-forcedness claim and no capability/guidance/novelty/efficiency claim.

---

## 1. Question (frozen)

For the frozen L1 mechanism — per-operator `(target, right) → left` inverse tables learned from the system's own solved depth-1
tasks, applied by the frozen decomposition template/family — how do (i) depth-3 evaluation solve rate and (ii) learned-table
coverage/consistency vary with **N**, the number of self-solved depth-1 training tasks per seed, at fixed evaluation budget?

This is a measurement, not a hypothesis test. The pre-registered reporting plan is in §5; there is no PASS/FAIL/HOLD decision rule.

## 2. Frozen design

| Item | Frozen value |
|---|---|
| Task family | the frozen G0c-v2 admissible depth-3 family, reused read-only: `axion-deep/deep_family.py`, `axion-deep/g0c_filter.py`, `axion-deep/g0c2_config.py`; 100 degeneracy-filtered eval tasks/seed |
| Evaluation budget | 480,000 elementary DSL ops/task, all arms (20,000 created nodes × 24 examples), same convention as G0c-v2/L1 |
| Training data | per seed, the system self-solves depth-1 tasks `learned_decomp.make_depth1_task(seed, 200_000 + i)`, i = 0 … 2,999, using the frozen bounded composition search (480,000 ops/task, 2.0 s/task, no teacher/oracle/hand-coded inverses) |
| Training-count sweep | N ∈ {50, 100, 250, 500, 1000, 2000, 3000}; tables for N are built from the nested prefix of the first N self-solved tasks (vote aggregation; prefix model is bit-identical to self-solving exactly N tasks) |
| Seeds | dev 11901–11903; **confirmatory 12001–12003** (fresh; never used in any prior line); disjoint from all prior seed blocks and from each other (checked at runtime) |
| Arms | C0 plain bounded enumeration; C2 hand-coded inversion planner (headroom ceiling, evaluation-only); **C3 learned tables @ N (primary)**; C4 randomized tables @ N (learning control: same usable-op set/table shape/coverage/cost as C3, randomized predicted values, deterministic RNG) |
| Budgets/accounting | C3/C4 use the frozen L1 planner accounting (768-entry level-1 table build 18,432 ops; 24 ops per table application; `program_size × 24` per candidate verification); training compute is reported separately and is outside the 480k eval budget; motif atom behaviors uncharged for every arm (E2/G0c convention) |
| Runtime | single internal wall-clock deadline from run start; confirmatory cap **900 s**; output directory `dataeff-output/`; interpreter recorded in the report |
| Determinism | same command must reproduce the payload except timestamps/timing; eval-task, training-task, learned-table and randomized-table snapshot hashes are recorded |

**Reused frozen values are checked at runtime** (`frozen_alignment`): if any imported frozen module's key values or the frozen
dependency hashes drift, the run is a harness error (exit 2), never a result.

## 3. Dev smoke disclosure (pre-freeze; NOT evidence)

Dev smoke was run on **dev seed 11901 only**, reduced N subset {50, 500, 3000}, `--dev-mode`, cap 300 s
(report `dataeff-output/dataeff-dev-20261110T131056Z.json`, plus a determinism rerun). Results (dev-only, not evidence):

| N | C0 | C2 | C3 | C4 | mean outer coverage |
|---:|---:|---:|---:|---:|---:|
| 50 | 0.01 | 1.00 | 0.00 | 0.00 | 0.279 |
| 500 | 0.01 | 1.00 | 0.22 | 0.00 | 0.925 |
| 3000 | 0.01 | 1.00 | 1.00 | 0.00 | 1.000 |

A dev-only in-process probe of the full 7-N grid on seed 11901 (not a report) gave C3 ≈ 0 / 0 / 0 / 0.22 / 0.85 / 0.98 / 1.00 and
coverage 0.28 → 1.00. Dev outcomes are disclosed and **cannot move thresholds, N grid, seeds, or analysis** (none are thresholds
here; the reporting plan is frozen regardless of dev outcomes). The confirmatory run must use all three confirmatory seeds and the
full 7-N grid exactly as frozen.

**Freeze-hardening note:** after the dev smoke, the harness was patched only so the freeze manifest binds this pre-registration's
SHA-256 and a confirmatory run refuses on prereg mismatch. The measurement code paths (family, arms, learner, budgets) were not
changed.

## 4. Execution protocol

1. This document and `axion-deep4/manifest-dataeff.json` are frozen before any confirmatory-seed data is generated or scored.
2. The confirmatory run is a single execution on seeds 12001–12003, full 7-N grid, cap 900 s, output `dataeff-output/`, under the
   owner standing approval recorded in project context §4/§14 (bounded local, network-free, time-capped synthetic research;
   interpreter, cap, output directory, and stop conditions recorded in the report).
3. The run verifies the freeze (manifest + prereg hashes) before touching confirmatory seeds; a mismatch voids the run.
4. No threshold movement, no post-hoc N or seed changes, no selective reporting. If the run is incomplete (deadline), an extension
   is a new pre-registration, not a rerun of this one.
5. Results are recorded in `axion-deep4/DATAEFF-RESULTS-<date>.md` with the raw report paths and hashes.

## 5. Frozen analysis / reporting plan

Report, per N and pooled across seeds:

1. **Primary curve:** pooled C3 solve rate vs N; per-seed C3 rates (all three seeds shown, no best-seed selection).
2. **Corrected learned-content contrast:** pooled C3 − C4 vs N (the clean contrast per the L1/L2 audit; C4 is the learning control).
3. **Coverage/consistency:** mean usable-outer-operator coverage, usable/conflicting op counts, table-entry consistency vs N.
4. **C0/C2 constants:** per-seed C0 and C2 rates (budget-independent) for context.
5. **Cost:** cumulative training ops for the nested prefix at each N (descriptive only; training compute is outside the eval budget).
6. **Descriptive endpoints (no decision rule):** N50 = smallest N in the frozen grid with pooled C3 ≥ 0.50; N90 = smallest N with
   pooled C3 ≥ 0.90. If no grid point reaches an endpoint, report "not reached". Also report the empirical transition window.
7. **Discrepancy flags (report-only):** if C4 > 0 at any N, if N=3000 C3 < 0.90 (would fail to reproduce the L1 run's rate on the
   same family), or if any arm reports a time-cap/incomplete reason, report it verbatim; these are reported, not used to adjust the
   plan.

**Interpretation boundary:** the curve describes this frozen mechanism on this frozen human-designed synthetic family. It is a
deterministic-pipeline measurement; fresh seeds are reruns of a deterministic pipeline, not independent evidence of a contingent
effect. No non-forcedness, capability, learned-guidance, novelty, efficiency, robustness, language, or frontier claim is made or
implied. A steep curve is not evidence of a novel learning algorithm; a flat curve would be a negative descriptive result.

## 6. Owner authorization record

- Owner standing approval (2026-11-10): bounded local, network-free, time-capped synthetic experiments proceed without per-item
  approval; destructive/dangerous actions, spending, paid APIs/cloud/GPU, data collection/upload, large-scale training, and public
  release remain outside it (context §4, §14 `owner_standing_approval`).
- Run parameters to be recorded in the report: interpreter (`/opt/homebrew/bin/python3.14`), cap (900 s), output directory
  (`dataeff-output/`), stop conditions (deadline → incomplete/exit 3; freeze mismatch → refused/exit 2; harness error → exit 2).

## 7. Non-claims

No non-forcedness claim: the L1 audit correction remains authoritative — the family is non-forced only against brute-force
composition (generation-filter-guaranteed), and the complete-table depth-3 solve rate is architecture-forced. No capability,
learned-guidance, novelty, efficiency, robustness, language, or frontier claim. No PASS/FAIL/HOLD rule is defined; no threshold
exists or is moved. The dev smoke is not confirmatory evidence and cannot be promoted to one.
