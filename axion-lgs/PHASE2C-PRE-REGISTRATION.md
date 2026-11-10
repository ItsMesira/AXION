# AXION-LGS Phase-2C (E2c) — Composition-Only Curriculum Transfer Test: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. This document is frozen before the confirmatory run; after the run it must not be edited (its SHA-256 is recorded in `manifest-phase2c.json` and in the run report). `--dev` harness smokes are non-confirmatory and are recorded in §11.
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** one bounded mechanism screen on the frozen structured-skill family. It is **not** a capability benchmark, not a frontier comparison, and not evidence for "better than Claude/ChatGPT".

---

## 1. Why E2c exists

E2 (seeds 9001–9003) and its replication E2b (seeds 9101–9103) reported PASS: a function-keyed macro library harvested from **self-solved isolated-motif training tasks** transferred to held-out **motif-pair compositions** (C3 1.000 vs plain 0.275, then 1.000 vs 0.300). That result is explicitly narrow, and Part of its narrowness is a **human-designed isolating curriculum**: each training task's target is one isolated motif, which is exactly the reusable sub-skill the eval tasks recombine.

E2c removes that scaffold. The training curriculum contains **only composed train-split tasks** (`op_root(motif_i, motif_j)` over the 43 training motif pairs). The solver is never given an isolated motif as a target. Question: can the same bounded self-supervised expert-iteration mechanism still bootstrap a useful macro library and transfer to held-out motif-pair compositions at an equal budget?

## 2. What changes vs E2 (frozen)

Only two things change:

1. **Curriculum:** training targets are composed tasks from the TRAIN motif-pair split instead of isolated motifs. No isolated-motif task is used anywhere in E2c training.
2. **Seeds:** fresh set 9201, 9202, 9203 (never used in any prior run: 7001–7003 G0, 8001–8003 Phase-1/E1, 9001–9003 E2, 9101–9103 E2b).

Everything else is identical and frozen: the same `structured.py` family (8 human-authored size-2 motifs; 43 train / 21 held-out motif pairs by the modulo-3 rule; 24 visible examples; eval task = 5 internal nodes, depth 3), the same `engine.py` v0.2.2 expert iteration (2 rounds; operator-order prior with pseudocount 1.0; macro library size-2, function-keyed, min count 3, max 8; reuse pass), the same budgets (20,000 created nodes and 2.0 s/task for every condition and for training), the same four conditions C0/C1/C2/C3, and the same G0b/decision thresholds. The frozen E2/E2b files are not modified; E2c lives in new files (`phase2c_config.py`, `phase2c_experiment.py`).

## 3. Stage A — G0b admissibility gate (unchanged)

Run on the 600 frozen held-out-pair eval tasks (3 seeds × 200):
- **hardness:** plain bounded search solve rate **≤ 0.50**;
- **learnability ceiling:** with the **oracle** motif library solve rate **≥ 0.80** (the structure is real and the gate is meaningful; this is a ceiling check, not a learned result).

If either fails → G0b inadmissible: no E2c decision, exit 3, no redesign in the same run.

## 4. Stage B — E2c conditions and decision (frozen)

Train per seed on 200 **composed TRAIN-pair tasks** (indices 0–199, self-solved, 2 expert rounds, equal counted budget), then evaluate on 200 fresh **held-out-pair** tasks per seed (indices 1000–1199) at the same 20,000-node and 2.0 s/task budget, with the same four conditions:

| Condition | Guidance |
|---|---|
| **C0_plain** | default operator order, no macros |
| **C1_prior_only** | learned operator order, no macros |
| **C2_macros_only** | default order, learned macro library |
| **C3_prior_macros** | learned operator order + learned macro library |

Let `C0, C1, C2, C3` be pooled solve rates over 600 eval tasks.
- **PASS:** `C3 − C0 ≥ +0.15` **and** `C3 ≥ oracle_rate − 0.15`.
- **FAIL:** `C3 − C0 ≤ +0.05`.
- **HOLD/inconclusive:** anything else, incomplete run, or sanity/freeze-integrity failure.
- No threshold movement after results; all seeds, macros, and coverage diagnostics reported.

## 5. Pre-registered hypotheses and interpretation

- **H-bootstrap (tested by the frozen decision rule):** composition-only self-training solves enough train tasks that the extracted library transfers, giving PASS. A PASS would show the *isolating curriculum is not required* in this family — still a narrow synthetic mechanism result, not capability, novelty, efficiency, or frontier evidence.
- **H-curriculum-needed:** the composition-only curriculum cannot bootstrap the library (gain ≤ 0.05 → FAIL). This would be an informative negative: it would indicate the human-designed easy curriculum is **load-bearing** for the E2 result, which narrows the E2 claim further (E2's transfer would then be attributable to a human-designed curriculum that directly exposes each reusable sub-skill).
- **HOLD:** no claim; any redesign requires a new pre-registration before execution.
- Both outcomes are acceptable and, by design, informative. No result may be re-labelled after seeing data.

## 6. Pre-registered diagnostics (reported, never decision-relevant)

Computed **after training only**; the solver never sees motif definitions and the diagnostics never feed back into guidance:
- per-seed **motif coverage**: which of the 8 latent motif functions the learned macro library recovers by full 256-input function identity, plus learned macros matching no motif;
- per-seed and pooled training solved counts (`solved_program_count`, per-round `round_solved`), learned operator order, and macro reprs;
- pooled coverage across seeds.

These diagnostics may *explain* a PASS/FAIL/HOLD (e.g. low C3 with coverage 8/8 points at transfer/search, not acquisition) but must not be used to change the decision or thresholds. No post-hoc subgroup or threshold analysis is permitted.

## 7. Run governance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy).
- Hard wall-clock cap **1800 s** (internal; external watchdog 1860 s if used); output `phase2c-output/` (one JSON report; no other writes).
- Single confirmatory run; no retries, network, installs, commits, pushes, or data collection. No auto-scaling.
- Runtime integrity: before the run, `manifest-phase2c.json` records the SHA-256 of every required frozen dependency and of this document and the E2c files; the harness verifies them at runtime and the report records the result. A mismatch invalidates the run (`harness_error`, exit 2).
- **Conditional execution:** E2c is built on the E2 family. The confirmatory run proceeds only after the concurrent independent-context audits of E2/E2b return no fatal validity finding; if a fatal finding is returned, the run is cancelled before execution and reported as cancelled (not as a result).
- **Authorization:** owner instruction of 2026-11-10 ("do it") in response to the Lead's listed next steps (designated independent review/replication of E2+E2b; pre-register and run a harder transfer test). Execution status is invoker-run, not independently reviewed, runtime unmonitored.

## 8. Frozen dependency hashes (must match the run report)

These are the frozen files E2c imports; they must be identical to the E2/E2b freeze:

| File | SHA-256 |
|---|---|
| `config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `generator.py` | `51a21aa6ff1f3c03ed31a621256529ff2f4bcfee3238d49eadabc9b774b2667c` |
| `baselines.py` | `847a0f5de3317c838163e323a06fe8713700af8437e55684b09dd67be12123e6` |
| `engine.py` | `8f879b915def24ff7e5243ccf0953777a1763127b1ac3a5e20e27a50a42f0785` |
| `structured.py` | `2c79dd4c0517ba24b491e8ccab658463e44a64be597fb9aa205103af20d4b01c` |

New E2c file hashes (`phase2c_config.py`, `phase2c_experiment.py`) and this document's SHA-256 are recorded at freeze in `manifest-phase2c.json`; the run report records the same values. A mismatch invalidates the run.

## 9. Metadata correction (reporting only; no protocol change)

The E2/E2b reports recorded `config.family.example_count = 10` (`config.py`'s `EXAMPLE_COUNT`) even though the structured family uses 24 examples (`structured.EXAMPLE_COUNT_STRUCTURED`), which their sanity check verified and their computation always used. E2c records the correct 24. This is a reporting correction only: no threshold, budget, task, or decision code changes.

## 10. Non-claims

No general capability, novelty, efficiency, language, assistant-superiority, or "better than Claude/ChatGPT" claim. Even a PASS would show only that, in this synthetic curated family, self-solved *composed* training tasks can yield a macro library that transfers to held-out compositions at this budget. Any such result needs independent replication and the project's designated independent review before even a narrow claim is drafted. A FAIL is equally narrow and equally informative.

## 11. Development-run record (non-confirmatory)

One final `--dev` harness smoke was run before freeze: `phase2c-output/phase2c-g0b-e2c-20261110T000430Z.json` (`dev_mode: true`; dev uses 20 eval tasks/seed and 8,000-node dev budget, so it is **not** the confirmatory E2c result and may not be cited as such). It confirmed the harness end-to-end: sanity checks passed, freeze-integrity correctly reported "manifest absent" (allowed only for dev), G0b passed (plain 0.250 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80), and the composition-only curriculum produced a first non-trivial but incomplete learned library: E2c HOLD in dev (C0 0.250, C1 0.250, C2 0.3667, C3 0.3667, gain +0.1167; pooled motif coverage 4/8; 1–3 learned macros per seed). These dev numbers are diagnostics of harness health only; the confirmatory run uses the full frozen budgets and 200 eval tasks/seed. Code and this document were frozen after this smoke.
