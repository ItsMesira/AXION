# Pre-registration v3 — Equal-Information Guidance Probe (non-collapsing family)

**Status:** frozen before execution.
**Date:** 2026-11-13
**Supersedes:** v1 and v2 (both retained, both stopped at their own dev gates with union solve rate 1.0 — see `output/probe-stopped.json`, `output/probe-v2-stopped.json`).

**Disclosure of instrument development.** v1 and v2 were not hypotheses that failed; they were *instruments that could not measure*. Observational dedup collapses a DSL containing absorbing normalisers (`sort∘sort = sort`, `dedup∘sort = dedup`, `sort∘rev = sortd`), leaving a unique-signature space of a few hundred nodes that any arm exhausts inside the smallest budget. v3 removes the absorbing normalisers so the reachable behaviour space is ~10⁵ and the budget bites. This redesign used **dev seeds and dev seeds only**; no evaluation seed (42001–42003, 44001–44003) has ever been generated or run.

**One free parameter:** the per-task budget, selected on dev by a pre-registered rule. The family, the target depth class, the features, the arms, the metric and the decision rules are fixed below and are not selected.

---

## 1. Family (fixed)

| Item | Value |
|---|---|
| Lists | length 5, values 0–19 |
| List ops (**non-absorbing only**) | `rev, rot1, rot2, swap` |
| Reducers | `sum, max, min, len, first, last, count_even, span, headlast` |
| Int ops | `add1, add2, add3, add5, mul2, mul3, neg, abs` |
| List chain bound | 4 |
| Int chain bound | 3 |
| Examples | 6 |
| **Target draw (fixed)** | list-chain k∈{2,3}, one reducer, int-chain m∈{1,2} ⇒ target size 4–6 |
| Rejection | constant targets; targets matched by any size-1 expression |

Nominal behaviour space ≈ 10⁵ unique signatures; a size-5/6 target requires the search to reach deep nodes, so ordering matters and BFS cannot simply exhaust the space.

## 2. Arms (identical to v1/v2)

| Arm | Weights over the same 6 features |
|---|---|
| U | (0,0,0,0,0,1) — size-ordered best-first |
| A | (100, 5, 8, 2, 5, 1) — hand-coded, frozen since v1 |
| B | ridge (λ=1.0) fitted on its own solved shallow tasks |

Features (unchanged): f0 exact fraction, f1 type match, f2 multiset Jaccard, f3 sortedness agreement, f4 1−normalised L1, f5 1/(1+size).

**Arm B training:** 60 tasks from a shallower generator (k∈{1,2}, m∈{0,1}) at 6,000 evals with arm U; only solved tasks contribute rows; label = on the construction path. Seeds 43001–43060. Training evaluations are reported and counted.

## 3. The one selected parameter

Dev pass: seeds 43001–43005, 2 tasks each (10 tasks), arms U and A only. For each budget in {1,000, 3,000, 10,000} compute the union solve rate. Select the budget whose union rate is closest to 0.5.

- If no budget lands in **[0.15, 0.85]** → **STOP**, report the instrument as uncalibratable, perform no evaluation run, and do not attempt a fourth family. That outcome is itself the result.

## 4. Evaluation

Seeds 44001–44003 × 24 tasks = 72 task-instances; all three arms on every instance; paired comparison.

**Primary metric:** solve rate at the selected budget.
**Secondary (reported, not used for the verdict):** median evaluations among solved tasks per arm; total evaluations.

**Decision rules (frozen, identical to v1/v2):**

| Outcome | Verdict |
|---|---|
| `Δ(B,A) ≥ 0`, bootstrap 95% CI lower > 0 | learned guidance beats equal-information hand-coded heuristic |
| CI spans 0 | no detectable difference |
| `Δ(B,A) < 0`, CI upper < 0 | hand-coded beats learned |
| `Δ(B,U) > 0` but `r_B ≤ r_A` | features carry the effect, not the learning |

Bootstrap: 2,000 resamples over task-instances, seed 7. No retuning after evaluation.

## 5. Stop conditions

Wall clock > 900 s → report partial counts. Dev gate outside band → STOP, no evaluation. No fourth family.

## 6. Limits

Synthetic; one machine; one DSL; one feature set; one hand weighting; one linear learner; 72 task-instances. Measures whether *these features* are learnable into a ranking that beats a hand weighting of the same features at equal budget. Not evidence about any of the 60 proposed engines; not a capability, efficiency, or novelty claim; not an AXION-search Stage-4 pre-registration.
