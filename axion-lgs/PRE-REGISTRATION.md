# AXION-LGS — Phase-0b Pre-Registration: G0 Admissibility Gate (v1.1)

**Status:** PREPARED, NOT RUN under this version. One earlier run (v1.0) was INCONCLUSIVE due to harness defects and made no decision; see §10.  
**Prepared:** 2026-11-09 (Asia/Bangkok) by the AXION primary engineering agent.  
**Version:** 1.1 (supersedes v1.0, SHA-256 `7c78470a4222ccdb1e22de2dbcbdc6ed734ee38adf6d0ab7204a460bff828958`).  
**Scope:** this document pre-registers exactly one bounded run — the **G0 admissibility gate** for the AXION-LGS task family. It authorizes no engine run, capability test, or “better than” claim.

---

## 1. Why this gate exists

Prior AXION candidates died the same way: KRΔ had an exact closed-form solution; VPR’s bounded enumerator matched the learned controller at a fraction of the cost; BSRN’s exact oracle scored 1.0000 cheaply while its frozen recovery gates failed. The first question for any search/learning candidate is therefore:

> **Is the task family hard enough for bounded search that a learning result could possibly be meaningful?**

If a bounded enumerator or a trivial rule already solves the tasks, the domain is inadmissible and the engine must not be built. G0 answers this empirically, cheaply, before any learning code exists.

## 2. Domain and generators (human-authored, no external data)

- Value domain: integers modulo **16**; inputs are pairs `(x, y)`; outputs in `[0, 16)`.
- DSL: **12 binary primitives** (`add, sub, mul, xor, and, or, max, min, add_plus_1, sub_plus_3, two_a_plus_b, xor_shift_y`), implemented in `dsl.py`.
- Program space: binary expression trees. Leaves are `X` or `Y`; internal nodes are operator applications.
- Target tasks: exactly **6 internal nodes**, minimum composition depth **5**.
- Task instance: **10 labelled examples** (6 core observations + 4 verification probes, all visible to every solver) drawn uniformly without replacement from the 256 possible input pairs. Success = return a program whose outputs match **all 10** examples exactly.
- Determinism: tasks derived from integer-seeded RNGs from `(seed, task index, salt)`; canonical SHA-256 per task in the report. No network, external data, or learned components.

## 3. Baselines and frozen budgets (v1.1)

All baselines see the same 10 examples and return a candidate program; a program solves a task iff it matches all 10 example outputs (verified by the DSL interpreter).

| Baseline | Definition | Frozen budget |
|---|---|---|
| Trivial hand rule | `X`, `Y`, and all 12 single-operator programs over **all four** leaf pairings `(X,X), (X,Y), (Y,X), (Y,Y)` — 50 candidates | none (fixed candidate list) |
| Uniform random search | uniform program sizes 0–6; uniformly random operator/leaf choices | **2,000 sampled programs/task** |
| Bounded behavioral enumeration | bottom-up enumeration with deduplication by behavior on the 10 visible inputs; leaf targets checked at size 0 | **20,000 created candidate nodes/task** and **2.0 s/task** |

## 4. Gate design (frozen before the run)

- Seeds: **7001, 7002, 7003**.
- Tasks: **200 fresh tasks per seed** → **600 gate tasks**.
- Harness sanity tier: **30 easy tasks** — 15 **depth-0** leaf targets and 15 **depth-1** single-operator targets. The trivial hand rule and bounded enumeration must each solve **≥95%** of this tier (v1.0/v1.1 threshold unchanged; the v1.0 harness could not satisfy it because of two harness defects, now fixed — see §10). This tier validates the harness only, not the domain.
- Counted metrics: per-task solved booleans and enumeration node counts; pooled and per-seed solve rates; wall time.

**Decision rule — PASS (admissible) iff all hold:**
1. run completed (600/600 tasks) within the cap;
2. harness sanity passed;
3. pooled enumeration solve rate **< 0.40**;
4. worst single-seed enumeration solve rate **< 0.50**;
5. pooled random search solve rate **< 0.20**;
6. pooled trivial solve rate **< 0.20**.

Otherwise: **FAIL (inadmissible)** → redesign or stop. Wall-clock cap reached or run interrupted: **INCOMPLETE/INCONCLUSIVE** (no decision); a re-run requires new authorization.

## 5. Redesign rule if G0 fails (bounded, pre-registered)

If G0 FAILS, at most **two** redesign iterations are permitted, in order: (a) target program size 7 (min depth 6); (b) target program size 8 (min depth 7). Each redesign must be re-pre-registered with new frozen hashes before any run; baseline budgets stay fixed. If the second redesign still fails, the AXION-LGS direction stops (no further domain tuning).

## 6. Run governance (requires explicit owner authorization)

- Interpreter: `/opt/homebrew/bin/python3.14` (Python 3.14.7; **standard library only — no numpy**).
- Hard wall-clock cap: **1200 s**, enforced inside the harness; run aborts as INCOMPLETE if reached.
- Output directory: `phase0-output/` (isolated; one JSON report). No other writes.
- Single run only; no retries, no auto-scaling, no network, no installs, no commits/pushes, no data collection.
- The report records interpreter, cap, output dir, timestamps, code hashes, and the decision. Execution status is invoker-run; it is not independent evidence.

## 7. Evidence boundary and non-claims

G0 is an **admissibility test of a synthetic task family**, not a learning result and not evidence about AXION capability. It trains nothing and cannot support any claim of novelty, efficiency, or superiority. It decides only whether Phase 1 (engine build) may proceed.

## 8. Frozen code hashes (v1.1, must match the run report)

| File | SHA-256 |
|---|---|
| `config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `generator.py` | `51a21aa6ff1f3c03ed31a621256529ff2f4bcfee3238d49eadabc9b774b2667c` |
| `baselines.py` | `847a0f5de3317c838163e323a06fe8713700af8437e55684b09dd67be12123e6` |
| `phase0_gate.py` | `0a3d100fba16d2dfaae1e71e15b990dedb57b70857a0d3fead70b21b4d3441f2` |

`manifest.json` records these plus this document's SHA-256. The run report records the same code hashes; a mismatch makes the run invalid.

## 9. Frozen configuration summary

Version 0.1.1; modulus 16; 12-op DSL; 6 internal nodes; min depth 5; 10 visible examples; seeds 7001/7002/7003; 200 tasks/seed; enumeration cap 20,000 nodes and 2.0 s/task; random cap 2,000 samples/task; G0 thresholds 0.40 / 0.50 / 0.20 / 0.20 as in §4.

## 10. Run-1 record (v1.0) and harness-defect log — why v1.1 exists

**Run 1 (2026-11-09T13:35:55Z, v1.0 code) — INCONCLUSIVE, no decision.** Report: `phase0-output/phase0-gate-20261109T133555Z.json`. It completed all 600 gate tasks (pooled enumeration 0.192, random 0.113, trivial 0.057) but the harness sanity tier failed: trivial solved 23/30 (0.767), enumeration 14/30 (0.467), both below the frozen 0.95 sanity requirement. Because the sanity check failed, the pre-registered decision rule made **no admissibility decision**; run-1 main-task rates were not used to alter any threshold.

**Harness defects found (both are harness bugs, not domain evidence):**
- **D1 — enumeration never checked leaf targets.** `enumeration_solve` only compared behaviors of newly created *nodes* against the target, so it could never solve the 15 depth-0 leaf-target sanity tasks. Fixed: leaf behaviors are checked at size 0.
- **D2 — hand rule omitted 3 of 4 leaf pairings.** The v1.0 trivial baseline covered only `(X,Y)`, so it could not solve most depth-1 sanity tasks; the v1.0 pre-registration's own sanity threshold was therefore unsatisfiable. Fixed: the hand rule now covers all four leaf pairings (50 candidates). This makes the baseline *stronger* as a control — conservative for admissibility, since a stronger trivial baseline can only make G0 harder to pass.

**What did NOT change in v1.1:** all G0 thresholds, seed set, task counts, generator, example counts, random/enumeration budgets, decision rule, and redesign rule. The fixes affect only baseline correctness/completeness and therefore cannot be used to loosen the gate.

**Run 1 provenance (v1.0 code hashes):** config.py `22b5605a…`, dsl.py `9b258e85…`, generator.py `51a21aa6…`, baselines.py `10513878…`, phase0_gate.py `0a3d100f…`, this document `7c78470a…`.

A **run 2** under v1.1 requires a new explicit owner authorization (interpreter, cap, output dir). Run 1's report is preserved unchanged.
