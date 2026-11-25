# AXION-LGS Phase-2D (E2d) — Reuse-Pass Ablation / Guidance Attribution: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. This document is frozen before the confirmatory run; after the run it must not be edited (its SHA-256 is recorded in `manifest-phase2d.json` and in the run report). The pre-freeze development smoke used **disjoint dev seeds 8301–8303 only**, never the confirmatory seeds 9301–9303 (§11).
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** one bounded mechanism-attribution run on the frozen structured-skill family. It is **not** a capability benchmark, not a frontier comparison, and not evidence for "better than Claude/ChatGPT".

---

## 1. Why E2d exists

E2/E2b reported a large gain from a learned function-keyed macro library on the structured motif family (C2/C3 = 1.000 vs plain 0.275/0.300). The 2026-11-10 independent-context audit (`axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`, context §26) showed that this gain is **structurally forced by the engine's reuse pass**: once the library contains the 8 latent motif functions, the pass exhaustively composes atom pairs, which is exactly the eval-task grammar `op_root(motif_i, motif_j)`. That makes E2 a mechanism demonstration, not a test of whether learned abstractions *guide* search.

E2d asks the line's central mechanistic question directly:

> Do learned abstractions measurably improve generic bounded search **when the exhaustive reuse shortcut is disabled** — or is the entire E2 gain attributable to the composition table that the reuse pass builds?

## 2. Design (frozen)

Same `structured.py` family, same human-authored motif library, same isolated-motif self-solved curriculum, same frozen `engine.py` v0.2.2 **for training**, same budgets (20,000 created nodes and 2.0 s/task), same 2 expert rounds and macro parameters, same 24 examples, same 43/21 motif-pair split, same 3-seed style, fresh confirmatory seeds **9301, 9302, 9303**. Only the **evaluation search variant** differs: the ablation engine (`phase2d_engine.py`) is a faithful re-implementation of the frozen enumeration whose only declared behavioural difference is an on/off **reuse pass** (plus outcome labels used for reporting only).

- **Training (per seed):** 200 self-solved isolated-motif tasks, frozen full engine (reuse pass ON, identical to E2). Learned state = operator-order prior + function-keyed macro library (size 2, min count 3, max 8).
- **Evaluation:** 200 fresh held-out motif-pair tasks per seed (indices 1000–1199), equal counted budget for every condition.
- **Pre-registered setup sanity (must hold, else no attribution):**
  - every seed recovers **≥ 7/8** motif functions and pooled coverage is **8/8**;
  - the reference condition C4 (learned macros, reuse ON) solves **≥ 0.80**, reproducing the E2-style mechanism on fresh seeds;
  - the ablation engine with reuse ON is **outcome-identical** (solved count) to the frozen engine on a 20-task probe per seed. A mismatch is a harness error, not a result.

## 3. Conditions (frozen)

| Condition | Operator order | Macro library | Reuse pass |
|---|---|---|---|
| **C0_plain_no_reuse** | default | none | OFF |
| **C1_prior_no_reuse** | learned | none | OFF |
| **C2_macros_no_reuse** (primary) | default | learned | OFF |
| **C3_prior_macros_no_reuse** | learned | learned | OFF |
| **C4_reference_table** | default | learned | ON (E2 reference) |

## 4. Primary decision rule (frozen)

Let `gain = C2_macros_no_reuse − C0_plain_no_reuse` (pooled over 600 eval tasks).
- **guidance_positive:** `gain ≥ +0.15`. Learned abstractions measurably improve bounded search without the exhaustive composition shortcut.
- **reuse_composition_only:** `gain ≤ +0.05`. The E2 gain is attributable to the exhaustive reuse pass (the composition table); learned abstractions do **not** measurably guide generic search in this design.
- **ambiguous/HOLD:** anything else. No claim; any redesign needs a new pre-registration.

No threshold movement after results. C1/C3 and the C4 reference are reported for attribution but are not decision conditions; `C4 − C2` is reported as the reuse-pass contribution (descriptive).

## 5. Pre-registered hypotheses and interpretation

- **H-guidance:** learned macros (+ prior) as search atoms improve generic bounded enumeration at equal budget → `guidance_positive`. A positive result would show the LGS "learning guides search" hypothesis has content beyond the composition lookup, still only in this synthetic family and still not a capability/novelty/efficiency/frontier claim.
- **H-composition-only:** no measurable guidance effect → `reuse_composition_only`. This would mean E2's gain is fully explained by the exhaustive atom-pair composition step, and that the "self-learning" contribution in this design is limited to **library acquisition** (recovering reusable motifs from self-solved tasks); the guidance hypothesis of the LGS line would have failed again (cf. E1), now on the structured family and with the reuse shortcut removed.
- Both outcomes are informative; neither may be re-labelled after seeing data. A HOLD means no claim.

## 6. Pre-registered diagnostics (reported, never decision-relevant)

- Outcome attribution per condition: `solved_atom` / `solved_reuse` / `solved_enum` / `node_cap` / `time_cap` / `exhausted`.
- Learned macro coverage by full 256-input function identity per seed and pooled.
- Reference C4 rate and the C4 − C2 difference (descriptive reuse-pass contribution).
- Training solved counts, learned operator order, macro reprs.

## 7. Run governance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy).
- Hard wall-clock cap **1800 s** (internal; external watchdog 1860 s if used); output `phase2d-output/` (one JSON report; no other writes).
- Single confirmatory run; no retries, network, installs, commits, pushes, or data collection. No auto-scaling.
- Runtime integrity: `manifest-phase2d.json` records the SHA-256 of every required file and of this document; the harness verifies them at runtime; a mismatch invalidates the run (`harness_error`, exit 2).
- **Authorization:** owner instruction of 2026-11-10 ("continue") following the Lead's reported next step — one genuinely non-forced pre-registration frozen before any dev smoke on its confirmatory seeds. Execution is invoker-run, not independently reviewed, runtime unmonitored.
- **Evidence status:** same-machine, invoker-run; independent-context audits exist only for E2/E2b, not for E2d; no external/human review.

## 8. Frozen dependency hashes (must match the run report)

Frozen files E2d imports and re-verifies against E2/E2b:

| File | SHA-256 |
|---|---|
| `config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `generator.py` | `51a21aa6ff1f3c03ed31a621256529ff2f4bcfee3238d49eadabc9b774b2667c` |
| `baselines.py` | `847a0f5de3317c838163e323a06fe8713700af8437e55684b09dd67be12123e6` |
| `engine.py` | `8f879b915def24ff7e5243ccf0953777a1763127b1ac3a5e20e27a50a42f0785` |
| `structured.py` | `2c79dd4c0517ba24b491e8ccab658463e44a64be597fb9aa205103af20d4b01c` |

New E2d files (`phase2d_config.py`, `phase2d_engine.py`, `phase2d_experiment.py`) and this document's SHA-256 are recorded at freeze in `manifest-phase2d.json`; the run report records the same values. A mismatch invalidates the run. The frozen E2/E2b/E2c files are not modified.

## 9. Pre-registration hygiene (relative to the audit's E2 criticism)

- The development smoke was run **only on dev seeds 8301–8303**, which are disjoint from the confirmatory seeds 9301–9303 and from every prior run's seeds; no confirmatory seed was generated, scored, or inspected before this freeze.
- The pre-registration was frozen before the confirmatory run; the run report records and verifies this document's hash plus a per-file freeze check.
- Fresh seeds were chosen before any result was seen.

## 10. Non-claims

No general capability, novelty, efficiency, language, assistant-superiority, or "better than Claude/ChatGPT" claim. Even `guidance_positive` would show only that, in this synthetic curated family, learned abstractions guide bounded search better than plain search at an equal node/time budget without the exhaustive composition shortcut. `reuse_composition_only` is equally narrow and equally informative. Neither warrants scaling.

## 11. Development-run record (non-confirmatory)

Final `--dev` harness smoke before freeze: `phase2d-output/phase2d-dev-20261110T003447Z.json`, `dev_mode: true`, seeds 8301–8303, 22.0 s, 8,000-node/20-task dev budget. It confirmed end-to-end harness health: sanity passed; G0b passed (plain 0.300, oracle ceiling 1.000); setup sanity passed (8/8 motif coverage, reference C4 = 1.000); the reuse-ON ablation engine was outcome-identical to the frozen engine; and the dev-budget guidance gain was +0.0000 (C0/C1/C2/C3 all 0.300, C4 1.000). **Dev results are not the confirmatory result and may not be cited as such.** Code and this document were frozen after this smoke; the confirmatory seed set was never used in dev.
