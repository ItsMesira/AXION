# AXION-deep2 L2b — Fresh-Seed Replication of the Domain-Transfer Result: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Frozen before the replication run; not edited afterwards.
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** fresh-seed replication of L2; not a new design. Narrow synthetic mechanism check only.

## 1. What is being replicated

L2 (`l2-output/l2-20261110T022209Z.json`, seeds 9801–9803) reported **PASS** on the new Z₁₃ domain: at the equal 480,000-elementary-op budget, plain search **0.0000**, brute-force composition **0.0000**, hand-coded ceiling **1.0000**, **learned decomposition 1.0000**, randomized tables **0.0000**; gain +1.0000. The learner acquired first- and second-argument inverse tables from 3,000 self-solved depth-1 tasks per seed and independently identified the eight invertible operators (plus correctly flagged `square` as second-argument-invertible only). Setup sanity passed.

**Replication question:** does the same code, protocol, and frozen thresholds reproduce the same qualitative result on a fresh, previously unused seed set?

## 2. Design (identical to L2 except seeds)

- **Seeds:** 9901, 9902, 9903 (never used in any prior run); training tasks derived per seed, indices 200,000+ as in L2.
- Identical: Z₁₃ domain, 12-operator set, 8-motif library, flipped depth-3 grammar (second-argument inner inversion), 3,000 self-solved depth-1 training tasks/seed at 480,000 ops/task, degeneracy-filtered depth-3 evaluation (100 tasks/seed), all five arms (C0 plain, C1 brute, C2 hand-coded ceiling, C3 learned, C4 random tables), equal 480,000-op budget, and the frozen decision rule.
- Runtime difference only: `l2b_replication.py` overrides `l2_config.EVAL_SEEDS` and calls the frozen `l2_experiment.main`; no other code path changes.
- Run: 3 seeds × (3,000 training + 100 eval tasks); estimated ~100 s.

## 3. Frozen decision rule (unchanged from L2)

- Setup sanity must hold: C0 ≤ 0.20, C1 ≤ 0.10, C2 ≥ 0.80, and for all eight invertible ops both learned tables cover ≥ 0.98 of the 169 pairs and are usable in both directions; otherwise `setup_not_reproduced` (no decision).
- `gain = C3_learned − C0_plain`: **REPLICATION PASS** iff `gain ≥ +0.30` **and** `C3_learned ≥ 0.50`; **REPLICATION FAIL** iff `gain ≤ +0.10`; else HOLD. No threshold movement; no reclassification.

## 4. Interpretation (pre-registered)

- **PASS** means the L2 domain-transfer effect reproduces on independent seeds. It supports only the narrow statement that self-supervised acquisition of decomposition knowledge is not specific to the L1 DSL: the same mechanism works in a genuinely different domain (different modulus, different operator set, new motifs, flipped orientation requiring second-argument inversion). It does **not** establish general capability, novelty, efficiency, robustness, or any frontier comparison; architecture, DSL, motif library, task grammar, and budget remain human-designed; the learned knowledge is a table.
- **FAIL** means the L2 result did not replicate; no claim may be made from L2 and the domain-transfer direction closes.
- **HOLD** means no claim.

## 5. Run governance and provenance

- Interpreter `/opt/homebrew/bin/python3.14` (standard library only). Hard cap 1800 s; output `l2-output/`; single replication run; no retries, network, installs, commits, pushes, or data collection.
- **Authorization:** owner instruction 2026-11-10 ("do it", approving the frozen L2 run; replication was part of the stated post-PASS protocol).
- **Provenance note (disclosed):** the frozen L2 harness records the L2 pre-registration/manifest hashes and does not self-attest this replication document or its runner (same harness limitation as L1b). `manifest-l2b.json` records the runner and this document's SHA-256 and is written before the run; the run report records the L2 artifact hashes and the overridden seeds.
- **Evidence status:** invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.

## 6. Non-claims

No general capability, novelty, efficiency, robustness, language, assistant-superiority, or frontier claim; no "better than Claude/ChatGPT" claim. Single-machine, invoker-run, runtime unmonitored, not independently reviewed, uncommitted.
