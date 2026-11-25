# AXION G0c — Deep-Composition Family Admissibility Gate: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Frozen before the confirmatory run; after the run this document must not be edited (SHA-256 recorded in `manifest-g0c.json` and the run report). The pre-freeze dev smoke used **disjoint dev seeds 8401–8403 only**, never the confirmatory seeds 9401–9403 (§10).
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** a domain-admissibility measurement, not a learning experiment and not a capability result. No capability, novelty, efficiency, or frontier claim.

---

## 1. Why G0c exists

E2d (context §27) showed that the previous structured-skill line's apparent gain was entirely the engine's exhaustive reuse-pass composition table; with the reuse pass disabled, learned macros and the operator prior gave exactly +0.0000. Any future "learning guides search" test therefore needs a task family where:

1. plain bounded search is weak (**hardness**),
2. brute-force composition lookup at the same budget is also weak (**non-forcedness** — the E2d lesson), and
3. a structured decomposition solver exists that can solve the family at that budget (**guidance headroom** — otherwise the family is just impossible).

G0c measures exactly these three properties on a new depth-3 composition family. A **pass** only certifies that the family is admissible for a future, separately pre-registered guidance-learning experiment; **no learning run is part of G0c**.

## 2. Family (human-authored; frozen)

- Frozen human-authored DSL (12 binary ops over ℤ₁₆) and the frozen human-authored 8-motif library imported read-only from `axion-lgs/` (hashes recorded). No external data, no pretrained components, no teacher.
- Task program (11 internal nodes, depth 5, 24 visible labelled examples):
  `T = op3(op2(op1(motif_i, motif_j), motif_k), motif_l)`
  where `op1` ranges over all 12 ops, `op2` and `op3` over the six ops invertible in their first argument `{add, sub, xor, add_plus_1, sub_plus_3, xor_shift_y}` and the four motifs are drawn from the 8-motif library.
- The op restriction is declared human design intended to give a hand-coded decomposition planner a fair route; it is part of the frozen family definition, not a result.
- Fresh confirmatory seeds 9401–9403; 100 fresh eval tasks per seed (no train/eval split in a gate run — the gate measures difficulty properties only).

## 3. Arms (frozen; equal counted budget)

All arms receive the same counted budget: **480,000 elementary DSL operations per task** (= 20,000 created nodes × 24 examples, the E2 budget expressed as primitive operations), and a 2.0 s/task wall-clock cap. Library-atom behaviors (the 8 motifs, plus the two leaves) are pre-computed for every arm without charge — the same convention E2 used for macro atoms; this is declared and identical across arms. No arm receives the target program.

| Arm | Mechanism | Gate role |
|---|---|---|
| **A. plain_enumeration** | bounded bottom-up enumeration up to program size 11, no macro library, no reuse pass | hardness |
| **B. brute_lookup** | iterative exhaustive composition: each round composes every known behavior with every atom (3 rounds max) | non-forcedness (E2d-style lookup) |
| **C. inversion_planner** | hand-coded decomposition: guesses the outer two (op, motif) pairs, inverts the two first-argument-invertible outer ops to derive required sub-behaviors, looks the deepest sub-skill up in a 768-entry level-1 composition table, verifies the assembled program on the 24 examples | guidance headroom |

## 4. Frozen gate rule

Let the pooled solve rates over 300 tasks be `plain`, `brute`, `planner`.
- **Gate PASS** iff `plain ≤ 0.20` **and** `planner ≥ 0.80` **and** `brute ≤ 0.10`.
- **Gate FAIL** otherwise.
- **INCONCLUSIVE** on sanity/timeout/freeze-integrity failure.
- No threshold movement after results; no reclassification.

A PASS means only: "this family is hard for plain search, not solvable by brute-force composition at the frozen budget, and solvable by structured decomposition at that budget — therefore admissible for a future guidance-learning test." A FAIL closes this direction before any learning run.

## 5. Pre-registered hypotheses and interpretation

- **H-admissible:** all three gate arms hold → the family can be used for a separate guidance-learning pre-registration.
- **Not admissible:** if plain solves too often, the family is too easy; if brute lookup solves too often, the family is forced (E2d failure mode returns); if the planner cannot solve it, no cheap headroom exists and a learning test would have no achievable target. Each failure is informative and closes the direction.
- No learning result is produced or claimed by G0c itself.

## 6. Run governance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy).
- Hard wall-clock cap **1800 s**; output `g0c-output/` (one JSON report; no other writes). Single confirmatory run; no retries, network, installs, commits, pushes, or data collection; no auto-scaling.
- Runtime integrity: `manifest-g0c.json` records SHA-256 for the four new G0c files, the three imported frozen LGS files (`config.py`, `dsl.py`, `structured.py`), and this document; the harness verifies them at runtime (mismatch → `harness_error`, exit 2).
- **Authorization:** owner instruction 2026-11-10 ("go") for the bounded local G0c gate run described in the Lead's message.
- **Evidence status:** invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.

## 7. Frozen hashes

Frozen LGS dependencies imported read-only:

| File | SHA-256 |
|---|---|
| `axion-lgs/config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `axion-lgs/dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `axion-lgs/structured.py` | `2c79dd4c0517ba24b491e8ccab658463e44a64be597fb9aa205103af20d4b01c` |

New G0c files (`g0c_config.py`, `deep_family.py`, `deep_engine.py`, `g0c_gate.py`) and this document's SHA-256 are recorded at freeze in `manifest-g0c.json`; the run report records the same values. A mismatch invalidates the run. No file under `axion-lgs/` is modified.

## 8. Claim hygiene

- No capability, novelty, efficiency, language, assistant-superiority, or "better than Claude/ChatGPT" claim.
- G0c is a three-arm difficulty measurement, not a learning experiment; its only output is admissibility of a task family.
- No threshold movement, no scaling, no reclassification of outcomes.

## 9. Development-run record (non-confirmatory)

Final `--dev` smoke before freeze: `g0c-output/g0c-gate-dev-20261110T014447Z.json`, `dev_mode: true`, dev seeds 8401–8403, 20 tasks/seed, 3.9 s. It confirmed harness health and arm separation: plain 0.0167, brute lookup 0.0500, planner 1.0000; all three frozen checks true; sanity passed. **Dev results are not the confirmatory result and may not be cited as such.** The confirmatory seed set was never used in dev; code and this document were frozen after the smoke.

## 10. Non-claims

No claim about learning, guidance, capability, novelty, efficiency, robustness, or frontiers. A pass is a permission to propose one bounded learning experiment; a fail ends this direction.
