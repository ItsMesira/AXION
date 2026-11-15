# Pre-registration v4 — Equal-Information Guidance Probe

**Status:** frozen before execution.
**Date:** 2026-11-13
**Supersedes:** v1, v2, v3 (all stopped at their own gates; records retained). v4 implements the instrument spec they produced (`RESULTS-2X2-PROBE-2026-11-13.md` §3).
**Disclosure:** v4's design follows only from the three stop diagnoses. No evaluation seed from any version (42001–42003, 44001–44003) has ever been generated or run.

---

## 1. What is different from v1–v3

| Failure of v1–v3 | v4 response |
|---|---|
| Observational dedup collapsed the space | Bigger behaviour space (6-element lists, values 0–99, 5 non-absorbing structural ops, 9 parameterised int ops, chain ≤4, int-chain ≤3, 9 reducers); the *measured* unique-signature count is reported |
| "Uniform" was actually size-ordered breadth-first | **Arm R** = random-order expansion (true unguided baseline). **Arm S** = size-order, reported separately as a strong reference, never as "uniform" |
| No way to know if the instrument could detect guidance at all | **Arm O** = oracle ceiling (ranks by whether the node lies on the target's construction path). The oracle is a *headroom control*, not a learned arm |
| Solve-rate-at-budget is a step function | Primary metric retains solve rate for the verdict, but the gate now requires the oracle to show headroom; evaluations-to-solve among solved tasks is reported alongside |

## 2. Family (fixed)

| Item | Value |
|---|---|
| Lists | length 6, values 0–99 |
| Structural ops (length-preserving, non-absorbing) | `rev, rot1, rot3, swend, swpairs` |
| Reducers | `sum, max, min, len, first, last, count_even, span, headlast` |
| Int ops (parameterised) | `add1, add2, add3, add5, add7, mul2, mul3, neg, abs` |
| List chain bound | 4 |
| Int chain bound | 3 |
| Examples | 6 |
| Target draw | chain k∈{2,3,4}, one reducer, int-chain m∈{1,2,3} ⇒ target size 4–8 |
| Rejection | constant targets; targets already matched by any size-1 expression |

## 3. Arms (5)

| Arm | Priority |
|---|---|
| R | random (seeded per task) — unguided baseline |
| S | size-order 1/(1+size) — strong reference |
| A | hand weights **(100, 5, 8, 2, 5, 1)** over the 6 features, frozen since v1 |
| B | ridge (λ=1.0) on the same 6 features, fitted on its own solved shallow tasks |
| O | oracle: on-construction-path bonus ×100 + size term — ceiling control, knows the target program |

Features (unchanged, 6 dims): f0 exact fraction; f1 type match; f2 multiset Jaccard; f3 sortedness agreement; f4 1−normalised L1 (÷100); f5 1/(1+size).

**B's training:** 60 shallow tasks (k∈{1,2}, m∈{0,1}) seeds 43001–43060, random-order search at 4,000 evals; only solved tasks contribute rows; label = on the construction path. Training cost reported.

## 4. Dev gate (instrument validity, not a hypothesis test)

12 dev tasks (seeds 43001–43012), arms S and O only, budgets {1,500, 3,000, 6,000}.

- Select the budget minimising `|s_S − 0.25|`.
- **Gate (all must hold, else STOP with no evaluation run):**
  1. `0.03 ≤ s_S ≤ 0.45` — size-order leaves room above and below.
  2. `s_O ≥ 0.50` — the oracle shows the instrument can detect guidance.
  3. the frontier is not exhausted at the selected budget (search still had unexpanded nodes) — the space is genuinely larger than the budget.

**If the gate fires: STOP. No fourth redesign. Report the instrument as not yet viable and stop.**

## 5. Evaluation

Seeds 45001–45003 × 32 tasks = **96 task-instances**, all 5 arms on every instance, paired.

**Primary:** solve rate at the selected budget; paired bootstrap 95% CI (2,000 resamples, seed 7) on `Δ(B,A)`, `Δ(B,S)`, `Δ(A,S)`, `Δ(S,R)`.
**Secondary:** median evaluations-to-solve among solved per arm; oracle gap `s_O − max(s_A, s_B)`; per-target-depth breakdown.

**Verdict rules (frozen):**

| Condition | Verdict |
|---|---|
| gate invalid | **no verdict**; report instrument failure |
| `Δ(B,A) ≥ 0` and CI lower > 0 | learned guidance beats equal-information hand-coded |
| CI on `Δ(B,A)` spans 0 | no detectable difference between learned and hand weighting |
| `Δ(B,A) < 0` and CI upper < 0 | hand-coded equal-information beats learned |
| `Δ(B,S) > 0` but `r_B ≤ r_A` | features carry the effect, not the learning |
| `Δ(S,R) ≤ 0` | **ordering does not matter on this family**; no guidance claim of any kind is admissible, whatever A and B show |

## 6. Stop conditions

Wall clock > 900 s → report partial counts. Gate invalid → STOP before evaluation. No threshold movement, no seed reuse, no fifth family in this session.

## 7. Limits

Synthetic; single machine; one DSL; 6 features; one hand weighting; one linear learner; 96 instances; solve rate at one budget per family. The oracle arm is not a learner and is not counted as one. Not evidence about any of the 60 proposed engines; not an AXION-search Stage-4 pre-registration.
