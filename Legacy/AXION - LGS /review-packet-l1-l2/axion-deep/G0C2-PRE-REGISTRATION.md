# AXION G0c-v2 — Degeneracy-Filtered Deep-Composition Admissibility Gate: Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Frozen before the confirmatory run; not edited afterwards (SHA-256 in `manifest-g0c2.json` and the run report). Pre-freeze dev smoke used **disjoint dev seeds 8501–8503 only**, never confirmatory seeds 9501–9503.
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** a domain-admissibility measurement, not a learning experiment and not a capability result.

---

## 1. Why v2 exists: G0c-v1 failed its frozen non-forcedness arm

G0c-v1 (`axion-deep/G0C-PRE-REGISTRATION.md`; report `g0c-output/g0c-gate-20261110T014520Z.json`) ran on seeds 9401–9403 with the three arms at 480,000 elementary ops/task. Result: **plain 0.0467 ✅ (≤ 0.20), inversion planner 1.0000 ✅ (≥ 0.80), brute-force composition lookup 0.1233 ❌ (needs ≤ 0.10) → GATE FAILED.**

A declared **post-failure diagnostic** (not used to move any threshold) established the cause: all 37 brute-lookup solves were **true functional degeneracies** — the target's full 256-input function was equal to a size-5 or size-8 program, because repeated or cancelling adjacent motifs collapsed the composition (e.g. `xor(m,m) = 0`, `sub(m,m) = 0`; 75.7% of solved tasks had at least one adjacent repeated motif; 32.3% of all generated tasks did). The brute arm legitimately found those smaller programs. This is a **generator defect**, not evidence that the family's learned structure is forced: the E2d failure mode (exhaustive lookup of the learned library) did **not** occur — the brute arm reached only *collapsed/small* targets, never the genuine depth-3 targets.

## 2. The single correction (frozen)

G0c-v2 keeps the family, arms, budget, thresholds, and decision rule **identical to v1**, and adds exactly one **generation-time degeneracy filter**:

> A candidate task is admissible iff the brute-force composition arm at **2,000,000 elementary ops** (4× the gate budget) cannot solve it.

Candidate tasks are drawn deterministically: for logical task `index`, candidate `j` is `deep_family.make_deep_task(seed, index * 1000 + j)`; the first admissible candidate is used, up to 1,000 attempts (else harness error). The filter is applied identically to all arms via the shared task list; filtered-out candidates are never scored.

**Rationale (declared before the run):** a task whose 256-input function is realizable by a small program cannot legitimately distinguish guidance mechanisms, and the E2d lesson requires the gate's non-forcedness arm to be able to fail *for the right reason*. Because the gate's brute arm (480,000 ops) is a strict subset of the filter search (2,000,000 ops, same deterministic algorithm), every admitted task has brute-arm solve rate **0 by construction**; the filter therefore guarantees the non-forcedness arm cannot pass through degeneracies. The plain-search hardness arm and the planner headroom arm remain genuine measurements.

**This is a family-design correction, not threshold movement.** No gate threshold changes (0.20 / 0.80 / 0.10); no prior report is reclassified. Fresh seeds are used (9501–9503); v1 seeds (9401–9403) are not reused.

## 3. Family (unchanged from v1)

- Frozen human-authored DSL (12 binary ops over ℤ₁₆) and the frozen human-authored 8 size-2 motif library imported read-only from `axion-lgs/` (hashes recorded); no external data, pretrained components, or teacher.
- Admitted task program (11 internal nodes, depth 5, 24 visible labelled examples):
  `T = op3(op2(op1(motif_i, motif_j), motif_k), motif_l)`
  with `op1` any of 12 ops, `op2`/`op3` from the six first-argument-invertible ops `{add, sub, xor, add_plus_1, sub_plus_3, xor_shift_y}`, motifs drawn from the 8-motif library, and the degeneracy filter of §2 applied.
- Confirmatory seeds 9501–9503; 100 admitted tasks per seed.

## 4. Arms, budget, decision rule (unchanged from v1)

Equal counted budget for every arm: **480,000 elementary DSL operations per task** (= 20,000 created nodes × 24 examples) and a 2.0 s/task wall-clock cap. Library-atom behaviors are pre-computed for every arm without charge (same convention as E2 macro atoms; declared and identical across arms). No arm receives the target program.

| Arm | Mechanism | Gate role | Frozen threshold |
|---|---|---|---|
| A. plain_enumeration | bounded bottom-up enumeration to size 11, no macros, no reuse | hardness | `≤ 0.20` |
| B. brute_lookup | iterative exhaustive composition (known × atom), 3 rounds max | non-forcedness | `≤ 0.10` |
| C. inversion_planner | hand-coded decomposition with first-argument inversions + 768-entry level-1 table + verification | guidance headroom | `≥ 0.80` |

**PASS** iff all three hold; **FAIL** otherwise; **INCONCLUSIVE** on sanity/timeout/freeze-integrity failure. No threshold movement; no reclassification. A PASS means only "family admissible for a future, separately pre-registered guidance-learning test". A FAIL closes this direction before any learning run.

## 5. Pre-registered hypotheses

- **H-admissible:** plain search stays hard, brute composition cannot reach admitted targets at budget (guaranteed by the filter), and a structured decomposition solver succeeds → the family is admissible for a guidance-learning test.
- **Not admissible:** if plain solves too many admitted tasks, the family is too easy; if the planner fails, no cheap headroom exists. (The non-forcedness arm is guaranteed 0 by the filter; it is still measured and reported as a check on the implementation.)
- No learning result is produced or claimed.

## 6. Run governance and freeze integrity

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy). Hard cap 1800 s; output `g0c2-output/` (one JSON report); single confirmatory run; no retries, network, installs, commits, pushes, or data collection; no auto-scaling.
- `manifest-g0c2.json` records SHA-256 for `g0c2_config.py`, `g0c_filter.py`, `g0c2_gate.py`, the unchanged v1 modules `deep_family.py`/`deep_engine.py`, the three imported frozen LGS files (`config.py`, `dsl.py`, `structured.py`), and this document; the harness verifies them at runtime (mismatch → `harness_error`, exit 2).
- **Authorization:** owner instruction 2026-11-10 ("go") for the bounded local G0c gate work; G0c-v2 is the pre-registered family correction after the documented v1 non-forcedness failure.
- **Evidence status:** invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.
- **Hygiene:** dev smoke ran only on 8501–8503 (disjoint from every prior and confirmatory seed); confirmatory seeds 9501–9503 were never generated or scored before this freeze.

## 7. Frozen hashes

Frozen LGS dependencies imported read-only: `axion-lgs/config.py` `f08fe71c…`, `axion-lgs/dsl.py` `9b258e85…`, `axion-lgs/structured.py` `2c79dd4c…` (full hashes in the manifest). New v2 files (`g0c2_config.py`, `g0c_filter.py`, `g0c2_gate.py`) and this document's SHA-256 are recorded at freeze in `manifest-g0c2.json`; the run report records the same values. No file under `axion-lgs/` is modified.

## 8. Development-run record (non-confirmatory)

Final `--dev` smoke before freeze: `g0c2-output/g0c2-gate-dev-20261110T014743Z.json`, `dev_mode: true`, dev seeds 8501–8503, 20 admitted tasks/seed, 16.8 s. Harness health confirmed: sanity passed; filter applied; arms separated (plain 0.0333, brute 0.0000, planner 1.0000); all three frozen checks true. **Dev results are not the confirmatory result and may not be cited as such.** Code and this document were frozen after this smoke; confirmatory seeds were never used in dev.

## 9. Non-claims

No learning, guidance, capability, novelty, efficiency, robustness, or frontier claim. A pass is permission to propose one bounded learning experiment with its own pre-registration; a fail closes the direction. The project-level "better than Claude/ChatGPT" objective remains `not_run` under the no-spend/no-API rules.
