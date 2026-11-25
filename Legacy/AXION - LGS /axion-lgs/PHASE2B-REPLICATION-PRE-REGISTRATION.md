# AXION-LGS E2b — Replication Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these hashes. This is a replication of the confirmatory E2 result on fresh seeds; it is not a new experiment design.  
**Prepared:** 2026-11-09 (Asia/Bangkok) by the AXION primary engineering agent.

---

## 1. What is being replicated

Confirmatory **E2 PASS** (`phase2-output/phase2-g0b-e2-20261109T141741Z.json`, 2026-11-09T14:17:41Z): on the structured-skill family, 3 seeds × 200 held-out motif-pair tasks at the frozen 20k-node budget gave C0 plain **0.275**, C1 prior-only 0.275, C2 macros-only **1.000**, C3 prior+macros **1.000**; gain **+0.725**; G0b passed (hardness 0.275 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80); all frozen code hashes matched.

**Replication question:** does the same mechanism/config produce the same qualitative result on a fresh, previously unused seed set?

## 2. Design (identical to E2 except seeds)

- **Seeds:** 9101, 9102, 9103 (never used in any prior Phase-0/1/2 run).
- Identical: structured-skill family (8 human-authored motifs; training = isolated motif tasks, 24 examples; eval = held-out motif-pair compositions, 5 internal nodes), same generator code, same engine revision (`engine.py` v0.2.2), same conditions C0/C1/C2/C3, same budgets (20,000 created nodes, 2.0 s/task), same expert iteration (2 rounds; macros size 2, function-keyed, min count 3, max 8), same operator-prior pseudocount 1.0.
- The only runtime difference is a small replication runner (`phase2_replication.py`) that overrides the seed tuple; it does not alter any other parameter, code path, threshold, or budget.
- Run: 3 seeds × 200 training tasks + 3 × 200 eval tasks; G0b stage A then E2 stage B, exactly as in E2.

## 3. Frozen decision rule (unchanged from E2)

- **G0b must pass:** plain bounded search on the 600 eval tasks ≤ 0.50; oracle-motif-library ceiling ≥ 0.80. Otherwise the replication is inadmissible/inconclusive.
- Let `C0, C1, C2, C3` be pooled eval solve rates:
  - **REPLICATION PASS:** `C3 - C0 >= +0.15` and `C3 >= oracle_rate - 0.15`.
  - **REPLICATION FAIL:** `C3 - C0 <= +0.05`.
  - **HOLD/inconclusive:** otherwise, or incomplete/sanity failure.
- No threshold movement after results. All seeds reported.

## 4. Interpretation (pre-registered)

- **PASS** means the E2 mechanism effect reproduces on independent seeds in this synthetic, curated-curriculum family. It supports only the narrow statement that self-solved easy tasks yield reusable macros that transfer to held-out compositions; it does **not** establish general capability, novelty, efficiency, or any frontier comparison, and no “better than Claude/ChatGPT” claim may be made. Independent external review is still absent.
- **FAIL** means the confirmatory E2 result did not replicate; no claim may be made from E2 and the line is closed pending redesign.
- **HOLD** means no claim.

## 5. Run governance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only).
- Hard cap **1800 s** (internal; external watchdog 1860 s); output `phase2-output/` (one JSON report).
- Single run; no retries, network, installs, commits, pushes, or data collection.
- **Authorization:** owner standing instruction of 2026-11-09 ("do it then") covering the pre-registered Phase-0/1/2/replication chain. Execution is invoker-run, not independent; runtime unmonitored.

## 6. Frozen hashes

Core protocol/engine/family hashes are identical to `manifest-phase2.json` §files (config, dsl, generator, baselines, engine, structured, phase2_config, phase2_experiment). Additionally:

| File | SHA-256 |
|---|---|
| `phase2_replication.py` | see `manifest-phase2b.json` (recorded at freeze) |
| this document | see `manifest-phase2b.json` (recorded at freeze) |

`manifest-phase2b.json` records all frozen hashes plus the E2 result being replicated. The run report records the same code hashes; a mismatch invalidates the replication.

## 7. Non-claims

No capability benchmark, no frontier comparison, no novelty/efficiency claim, no “better than Claude/ChatGPT” claim. A replication PASS is a narrow robustness signal on a curated synthetic family and would still require the project's designated independent review before any broader statement.
