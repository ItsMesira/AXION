# AXION-deep L1 — Learned Decomposition from Self-Solved Shallow Tasks: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Frozen before the confirmatory run; not edited afterwards (SHA-256 in `manifest-l1.json` and the run report). Pre-freeze dev smoke used **disjoint dev seeds 8601–8603 only**, never confirmatory seeds 9601–9603.
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** one bounded self-supervised learning experiment on the G0c-v2 admissible depth-3 family. No capability, novelty, efficiency, or frontier claim.

---

## 1. Why L1 exists

G0c-v2 (`axion-deep/G0C2-PRE-REGISTRATION.md`) produced a family where plain bounded search fails (0.013), brute-force composition fails by construction (0.000), and a **hand-coded** inversion decomposition planner succeeds (1.000) at an equal 480,000-elementary-op budget. The remaining question is the project's actual learning question:

> Can decomposition knowledge be **acquired from the system's own solved shallow tasks** and used on depth-3 tasks where plain search and brute-force composition fail — i.e., is the hand-coded planner's knowledge learnable by the system itself?

## 2. Design (frozen)

**Training (self-supervised only).** Per seed: 3,000 **depth-1** tasks `op1(motif_i, motif_j)` (size 5, 24 examples, `op1` uniform over the 12 frozen human-authored DSL ops), indices 200,000+ (disjoint from evaluation tasks). Each is solved by the system's own frozen bounded composition search (`brute_lookup`, one composition round) at 480,000 elementary ops/task. No human labels, no teacher, no oracle answers, no hand-coded inverse formulas are used anywhere in the learned arm. From every solved program's structure (root op, left subprogram, right subprogram) the system harvests per-example triples `(target_value, right_value) -> left_value` and builds per-operator tables `(target, right) -> left` by majority vote. An operator is **learned-usable** iff every observed pair is consistent (no contradictory observations) — this is the invertibility property, discovered from data rather than hand-coded.

**Evaluation.** Per seed: 100 fresh depth-3 tasks from the G0c-v2 family (degeneracy-filtered: brute composition at 2,000,000 ops cannot solve them), 24 examples, same 480,000-op budget for every arm.

## 3. Arms (frozen; identical budget accounting)

| Arm | Mechanism | Role |
|---|---|---|
| **C0_plain** | bounded bottom-up enumeration | baseline |
| **C1_brute_lookup** | iterative exhaustive composition (3 rounds max) | non-forcedness control |
| **C2_handcoded** | hand-coded inversion decomposition | headroom ceiling (domain knowledge, not learned) |
| **C3_learned** | same decomposition architecture, inverse relation from the **learned tables**; only learned-usable operators are tried; predictions verified on examples | **primary** |
| **C4_random_tables** | C3 with the learned tables' predicted values randomized (same keys, same usable ops, same cost) | learning control |

The counted budget is elementary DSL operations; learned-table lookups cost the same 24 ops per inversion attempt as the hand-coded formulas, so the two planners are budget-comparable.

## 4. Frozen setup sanity (no attribution if violated)

- Family admissible on fresh seeds: C0 ≤ 0.20, C1 ≤ 0.10, C2 ≥ 0.80.
- Learned-model sanity: for every outer operator used by the family generator (`{add, sub, xor, add_plus_1, sub_plus_3, xor_shift_y}`), learned coverage of the 256 `(target, right)` pairs ≥ **0.98** and the operator is learned-usable.
- If any check fails → `setup_not_reproduced`, no decision (exit 3).

## 5. Frozen primary decision rule

Let `gain = C3_learned − C0_plain` (pooled over 300 eval tasks), all rates at the identical 480,000-op budget.
- **PASS:** `gain ≥ +0.30` **and** `C3_learned ≥ 0.50`.
- **FAIL:** `gain ≤ +0.10`.
- **HOLD/inconclusive:** otherwise, or incomplete/setup failure.
- No threshold movement after results; no reclassification. Rationale fixed in advance: C0 is expected near 0.01 and C2 is 1.0; a meaningful learned result must reach at least half the ceiling and be far above any chance level, hence the 0.50 floor and +0.30 margin. C4 isolates whether the learned table content (not the architecture) carries the effect.

## 6. Pre-registered hypotheses and interpretation

- **H-learnable:** the learned tables let the system reach PASS. This would show that self-solved shallow experience can supply decomposition knowledge that transfers to depth-3 tasks where plain search and brute-force composition fail — a narrow, non-forced mechanism result in a synthetic curated family. It still would not be general capability, novelty, efficiency, or frontier evidence, and the search architecture remains human-designed.
- **H-not-learnable:** FAIL. Then tabular inverse learning from self-solved shallow tasks is insufficient for this family; the direction closes.
- **HOLD:** no claim.
- The learned knowledge here is deliberately tabular and simple (a per-operator lookup of a 16×16 relation); the result must be described as such, not as "the system learned to reason".

## 7. Run governance and freeze integrity

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy). Hard cap 1800 s; output `l1-output/` (one JSON report); single confirmatory run; no retries, network, installs, commits, pushes, or data collection; no auto-scaling.
- `manifest-l1.json` records SHA-256 for `l1_config.py`, `learned_decomp.py`, `l1_experiment.py`, the unchanged G0c modules `deep_family.py`/`deep_engine.py`/`g0c_filter.py`, the three imported frozen LGS files (`config.py`, `dsl.py`, `structured.py`), and this document; the harness verifies them at runtime (mismatch → `harness_error`, exit 2).
- **Authorization:** owner instruction 2026-11-10 ("just do it") for this bounded local learned-decomposition run.
- **Evidence status:** invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.
- **Hygiene:** the pre-freeze dev smoke ran only on 8601–8603 (disjoint from every prior and confirmatory seed); confirmatory seeds 9601–9603 were never generated or scored before this freeze; fresh seeds chosen before any confirmatory result was seen.

## 8. Frozen hashes

Frozen dependencies (full hashes in `manifest-l1.json`): `axion-lgs/config.py` `f08fe71c…`, `axion-lgs/dsl.py` `9b258e85…`, `axion-lgs/structured.py` `2c79dd4c…`, and the unchanged G0c modules. New L1 files and this document's SHA-256 are recorded at freeze in `manifest-l1.json`; the run report records the same values. No file under `axion-lgs/` or the frozen G0c modules is modified.

## 9. Development-run record (non-confirmatory)

Final `--dev` smoke before freeze: `l1-output/l1-dev-20261110T015714Z.json`, `dev_mode: true`, dev seeds 8601–8603, 20 eval tasks/seed, full 3,000-task training per seed, 21.4 s. Harness health confirmed: training solved 3,000/3,000 depth-1 tasks in ~1.9 s/seed; the learned model's usable operators were exactly the six invertible ones and flagged the six non-invertible ones as conflicting (discovered, not hand-coded); outer-operator coverage was 1.000; arsm: C0 0.0167, C1 0.0000, C2 1.0000, C3 1.0000, C4 0.0000; setup passed. **Dev results are not the confirmatory result and may not be cited as such.** Code and this document were frozen after this smoke; confirmatory seeds were never used in dev.

## 10. Non-claims

No general capability, novelty, efficiency, robustness, language, assistant-superiority, or frontier claim, and no "better than Claude/ChatGPT" claim. The learned model is a per-operator tabular relation learned from self-solved synthetic tasks; the decomposition architecture, the DSL, the motif library, the task grammar, and the evaluation budget are human-designed. Any positive result is narrow, synthetic, single-machine, invoker-run, and not independently reviewed.
