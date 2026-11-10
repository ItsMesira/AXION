# AXION-deep L1b — Replication of the Learned-Decomposition Result: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Frozen before the replication run; not edited afterwards.
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** a fresh-seed replication of L1; not a new design. Narrow synthetic mechanism check only.

## 1. What is being replicated

L1 (`l1-output/l1-20261110T015813Z.json`, seeds 9601–9603) reported **PASS**: on the G0c-v2 admissible depth-3 family at 480,000 elementary ops/task, plain search 0.0133, brute-force composition 0.0000, hand-coded planner 1.0000, **learned decomposition 1.0000** (inverse tables acquired from 3,000 self-solved depth-1 tasks per seed), and randomized-table control 0.0000; learned gain over plain +0.9867; setup sanity passed (all outer-operator table coverage 1.000, learned-usable operators exactly the six invertible ones).

**Replication question:** does the same code, protocol, and thresholds produce the same qualitative result on a fresh, previously unused seed set?

## 2. Design (identical to L1 except seeds)

- **Seeds:** evaluation 9701, 9702, 9703 (never used in any prior run); training tasks derived per seed, indices 200,000+ as in L1.
- Identical: depth-1 self-solved training (3,000 tasks/seed, 480,000 ops/task, frozen bounded composition search), inverse-table learning (majority tables; usable iff consistent), G0c-v2 degeneracy-filtered depth-3 evaluation (100 tasks/seed), all five arms (C0 plain, C1 brute, C2 handcoded, C3 learned, C4 random tables), equal 480,000-op budget, 24 examples, and the frozen decision rule.
- Runtime difference only: `l1b_replication.py` overrides `l1_config.EVAL_SEEDS` and calls the frozen `l1_experiment.main`; no other code path changes.
- Run: 3 seeds × (3,000 training + 100 eval tasks); estimated ~80 s.

## 3. Frozen decision rule (unchanged from L1)

- Setup sanity must hold: C0 ≤ 0.20, C1 ≤ 0.10, C2 ≥ 0.80, outer-op learned coverage ≥ 0.98 with all outer ops learned-usable; otherwise `setup_not_reproduced` (no decision).
- `gain = C3_learned − C0_plain`: **REPLICATION PASS** iff `gain ≥ +0.30` **and** `C3_learned ≥ 0.50`; **REPLICATION FAIL** iff `gain ≤ +0.10`; else HOLD. No threshold movement; no reclassification.

## 4. Interpretation (pre-registered)

- **PASS** means the L1 learned-decomposition effect reproduces on independent seeds in this synthetic curated family. It supports only the narrow statement that per-operator inverse tables learned from the system's own solved depth-1 tasks enable decomposition on depth-3 tasks where plain search and brute-force composition fail at the frozen budget. It does **not** establish general capability, novelty, efficiency, robustness, or any frontier comparison; the architecture, DSL, motif library, task grammar, and budget remain human-designed; the learned knowledge is a per-operator table.
- **FAIL** means the L1 result did not replicate; no claim may be made from L1 and the direction closes.
- **HOLD** means no claim.

## 5. Run governance and provenance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only). Hard cap 1800 s; output `l1-output/`; single replication run; no retries, network, installs, commits, pushes, or data collection.
- **Authorization:** owner instruction 2026-11-10 ("just do it").
- **Provenance note (disclosed):** the frozen L1 harness records the L1 pre-registration/manifest hashes and does not self-attest this replication document or its runner (same harness limitation as E2b). `manifest-l1b.json` records the runner and this document's SHA-256 and is written before the run; the run report records the L1 artifact hashes and the overridden seeds, so the replication is externally bound by `manifest-l1b.json` plus the unchanged L1 file hashes.
- **Evidence status:** invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.

## 6. Frozen hashes

`manifest-l1b.json` records SHA-256 for this document and `l1b_replication.py`, and re-lists the unchanged frozen L1 files. A mismatch in the L1 files invalidates the run; the runner and document are attested by the pre-run manifest.

## 7. Non-claims

No general capability, novelty, efficiency, robustness, language, assistant-superiority, or frontier claim; no "better than Claude/ChatGPT" claim. Single-machine, invoker-run, runtime unmonitored, not independently reviewed, uncommitted.
