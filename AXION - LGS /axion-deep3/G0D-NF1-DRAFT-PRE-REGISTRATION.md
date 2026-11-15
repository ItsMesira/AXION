# AXION-deep3 — G0d + NF1: draft pre-registration for a genuinely non-forced learned-decomposition test

**Status: DRAFT v0.1 — 2026-11-10. NOT frozen. NOT authorized. No run performed. No implementation written.**
This document is a proposal for owner review. It freezes nothing and authorizes nothing. Any run requires a separately frozen final
pre-registration, a pre-run manifest, and explicit owner authorization naming the interpreter, cap, output directory, and stop conditions.

**Parent records:** project context §32 (`AXION-CURRENT-PLAN-AND-CONTEXT.md`), independent-review record
`review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`, ADR-015 (`axion-engine-next/decision.md`), plan Part 18
(`AXION-NEXT-GENERATION-PLAN.md`), L1/L2 results records (`axion-deep/`, `axion-deep2/`).

---

## 0. Why this draft exists

The 2026-11-10 independent-context review accepted that the L1/L2 1.000 is **architecture-forced**: the family restricted outer
operators to the hand-coded invertible set, the eval-time planner enumerated exactly the family grammar, and the setup gate required
near-complete learned tables before scoring — so a PASS was implied by the setup checks. The review's prescribed remedy was a new
pre-registration with all four of:

- **(a)** an evaluation template that is **not given**;
- **(b)** an outer-operator set that is **not** the hand-coded invertible set;
- **(c)** **no setup gate** that guarantees the solve;
- **(d)** **fresh seeds** — plus explicit owner authorization.

This draft operationalizes (a)–(d) in two stages, in the order the project has used before:

1. **G0d — family admissibility gate (no learning).** Build a family that is hard for plain search, not solvable by brute-force
   composition at the evaluation budget, and solvable by structured/generic search at that budget, **without** the forcedness
   shortcuts above. Measurements only.
2. **NF1 — learned-decomposition test.** If G0d passes, test whether self-supervised inverse-table knowledge provides a
   **discriminating** gain under a generic solver whose success is not guaranteed by the template or by a coverage gate.

Everything below is **proposed**. Numbers marked *(proposed)* are not frozen and must not be used to claim anything until an owner-approved
final pre-registration is hashed and frozen before any confirmatory-seed smoke.

---

## 1. Non-forcedness commitments (audit (a)–(d) → design)

| Audit condition | Draft commitment |
|---|---|
| **(a)** Evaluation template not given | The eval-time solver is a **generic bounded program search** over the frozen grammar. It is **not** given the depth-3 chain template, and no eval-time planner enumerates the family grammar. The family's construction shape is known to the generator only, not to the solver arms. |
| **(b)** Outer-operator set not the hand-coded invertible set | Task generation draws operators from the **full frozen DSL operator set** (12 ops), including non-invertible and conditionally-invertible operators, with no invertibility restriction anywhere in generation or filtering. |
| **(c)** No setup gate that guarantees the solve | Learned tables are scored **as-is**. Coverage/consistency are reported descriptively only; there is **no near-complete-table precondition**, no coverage threshold, and no setup check whose passing implies task success. The prereg must show **C3 can fail** (randomized/partial tables fail, no-table arm fails). |
| **(d)** Fresh seeds + authorization | New, unused seed ranges (§5); dev/confirmatory disjoint; no seeds reused from G0/L1/L2. No run of any kind without explicit owner authorization. |

**Forcedness probes (reported, not PASS criteria):** a *template-given + complete-table* probe (P1) quantifies how much of the family
a human-designed template could still solve; if P1 solves ≥ 0.95 of admitted tasks, the family is still template-forced and must be
regenerated **before** NF1 is registered. A *complete-table-with-generic-search* probe (P2) separates table completeness from the
generic-solver contribution.

---

## 2. Proposed family (G0d), v0.1 sketch

- **Domain / DSL:** reuse the frozen human-authored LGS DSL and 8-motif library **read-only** (12 binary ops over ℤ₁₆, 256 input
  pairs), exactly as the G0c family did, to isolate the non-forcedness question from domain design. *Open owner choice: reuse vs a
  fresh DSL.*
- **Tasks:** depth-3 chain programs `T = op3(op2(op1(m_i, m_j), m_k), m_l)`, 11 internal nodes, depth 5, 24 visible examples.
  Operators are drawn from the full 12-op set; no outer-operator restriction.
- **Generation-time admission filter (applied to every candidate task before admission):**
  1. **Non-degenerate:** the target's full 256-input function is not representable by a program of depth ≤ 2 (rejects collapsed /
     repeated-motif tasks; reuse the G0c-v2 degeneracy lesson).
  2. **Brute-resistant:** brute-force composition at 2,000,000 ops (4× the gate budget) cannot solve the task.
  3. **Structured-solvable:** the hand-coded generic structured-search control (C2, below) solves it at the gate budget. This is a
     headroom requirement for admissibility, not a setup gate for the learned arm.
  4. Deterministic candidate draw (`index*1000+j`, up to 1,000 attempts/task), no per-seed cherry-picking.
- **Budget:** 480,000 elementary DSL ops/task for every arm (20,000 created nodes × 24 examples, as in G0c); 2.0 s/task cap.
- **Scale:** 100 admitted tasks/seed, 3 seeds per stage.

### G0d gate thresholds *(proposed; frozen before the gate run; not movable after)*

| Arm | Requirement |
|---|---|
| plain generic bounded search (C0) | ≤ 0.20 |
| brute-force composition at gate budget (C1) | ≤ 0.10 (filter-guaranteed at 4× budget) |
| hand-coded generic structured search (C2) | ≥ 0.80 |
| template-given complete-table probe (P1) | report; if ≥ 0.95, family is template-forced → regenerate |

G0d PASS ⇒ family admissible for a separately registered NF1 test. G0d FAIL ⇒ family redesign; **no threshold movement, no
reclassification**.

---

## 3. Proposed NF1 test (conditional on G0d PASS)

### Arms (equal 480k-op eval budget)

- **C0** plain generic bounded search (no inverse tables; no template).
- **C1** brute-force composition (control).
- **C2** hand-coded exact inverse tables + generic search (headroom ceiling; evaluation-only, never in training).
- **C3** **learned** inverse tables + generic search (primary). Tables harvested only from the system's own solved depth-1 tasks;
  no teacher, labels, oracle answers, or hand-coded inverses in the learned arm.
- **C4** randomized inverse tables + generic search (learning control).
- **C5** learned tables with the learned-content ablated (e.g., table entries shuffled within the learned usable set) — secondary
  control, added only if cheap.

### Learned arm setup (no setup gate)

- Per seed, 3,000 depth-1 tasks self-solved with the frozen bounded search; per-operator `(target, right) → left` tables harvested
  from solved structures; operator usable iff observed pairs are consistent.
- **Coverage and consistency are reported, not gated.** No near-complete-coverage precondition: the learned arm may run with partial
  or imperfect tables, and may fail. This is the point of the test.

### Eval-time solver (template not given)

- Generic bounded program search over the frozen grammar (depth-limited, budget-counted), with inverse-table-derived moves used only
  as ordering/pruning hints when the table is consistent.
- No arm receives the depth-3 chain template; no arm enumerates the family grammar as a planner.

### NF1 decision rule *(proposed; frozen before the NF1 run)*

- **PASS** iff `C3 − C4 ≥ +0.30` **and** `C3 ≥ 0.50` **and** `C3 − C0 ≥ +0.20`.
- **FAIL** iff `C3 − C4 ≤ +0.10`.
- Otherwise **HOLD**. No post-hoc threshold movement; HOLD is not reclassified.
- **Setup sanity (must pass or the run is void):** C2 ≥ 0.80, C0 ≤ 0.20, C1 ≤ 0.10, equal counted budgets, freeze checks, hash match.
- **Replication:** one fresh-seed replication only after PASS (separately pre-registered before its run).

### Forcedness diagnostics (reported, not decision rules)

- P1 template-given + complete tables; P2 complete tables + generic search; coverage/consistency histograms; per-task margin;
  fraction of admitted tasks whose solution needs a non-invertible outer choice (the "generic-search load").
- If P1 ≥ 0.95, the whole family is rejected upstream in G0d — NF1 is not registered.

### What would close the direction

- NF1 FAIL, or PASS contradicted by replication, or P1 ≥ 0.95 (family still forced after redesign) ⇒ close the deep-composition
  learned-decomposition direction and record a negative result. No scale-up, no threshold movement.

---

## 4. Proposed seeds (fresh; non-overlapping)

| Stage | Dev seeds | Confirmatory seeds | Replication seeds |
|---|---|---|---|
| G0d | 11101–11103 | 11201–11203 | n/a |
| NF1 | 11301–11303 (smoke only, disclosed) | 11401–11403 | 11501–11503 (only after PASS) |

Dev/confirmatory/replication sets are disjoint; none of these seeds appears in G0/G0c/L1/L2 or their dev reports.

---

## 5. Freeze, authorization, and execution protocol

1. **Owner review of this draft** (decisions in §6). Revise into a final pre-registration; no code for the confirmatory harness is
   written before the final pre-registration is frozen.
2. **Freeze:** pre-registration + manifest (SHA-256) + harness code hashes frozen before any smoke that touches confirmatory seeds.
3. **Dev smoke:** only on declared dev seeds, isolated output directory, network-free, time-capped; dev outcomes are disclosed and
   cannot move thresholds.
4. **Explicit owner authorization for each run**, naming interpreter, cap, output directory, and stop conditions. A passed gate is
   not authorization.
5. **Confirmatory run once**, exactly as frozen; a runtime freeze check (files + prereg hashes) must pass or the run is void.
6. **Replication only after PASS**, under its own frozen replication registration.
7. **No scaling, no threshold movement, no HOLD/FAIL-to-PASS reclassification.** All artifacts, raw reports, and hashes are recorded;
   external/human review remains absent unless separately arranged.

---

## 6. Owner decisions requested

1. **LGS K10 disposition** (still pending): formally stop the LGS engine-search line, or narrow it to a documented mechanism niche.
2. **Direction:** approve drafting this non-forced G0d/NF1 line (this document), or choose one of the cheaper alternatives on the
   current family (data-efficiency curve, depth-4 extrapolation, fewer visible examples, third less-structured domain) — each would
   need its own pre-registration + authorization.
3. **Open design choices to settle before freeze:** reuse the LGS DSL vs a fresh DSL; 3 seeds vs more; gate/NF1 budgets; whether to
   include the C5 ablation; acceptable wall-clock cap.
4. **Run authorization (later, separate):** no run is authorized by this draft. When ready, name interpreter, cap, output directory,
   and stop conditions.

---

## 7. Non-claims

This is a draft. It makes no claim about learning, guidance, transfer, capability, novelty, efficiency, robustness, language, or
frontier performance. No experiment has been run for it. It does not alter any frozen artifact, threshold, or prior result, and it
does not authorize execution.
