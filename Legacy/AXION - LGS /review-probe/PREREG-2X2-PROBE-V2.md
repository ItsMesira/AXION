# Pre-registration v2 — Equal-Information Guidance Probe (larger family)

**Status:** frozen before execution.
**Date:** 2026-11-13
**Supersedes:** `PREREG-2X2-PROBE.md` (v1). **v1 is not deleted and not edited.** Its dev gate fired correctly — union solve rate 1.0 at every candidate budget (700/1200/2000), family non-discriminating — and v1's own rule stopped the probe before any evaluation seed was touched. Output: `output/probe-stopped.json`.

**Disclosure:** v2's family was designed using only the v1 *dev* gate result. No evaluation seed (42001–42003) has been generated, inspected, or run by either version. This is a new pre-registration on a new family — not a re-run of v1 and not a threshold move.

**Purpose unchanged:** does a learned linear ranking of candidate partial programs beat a hand-coded weighting of the *same* features at the *same* budget?

---

## 1. Why v1 failed, and what changed

v1's DSL had 13 primitives and a chain bound of 4, but observational dedup is aggressive (`sort∘sort = sort`, `rev∘rev = id`, `dedup∘sort = dedup`, …). The unique-signature space was a few hundred nodes, so every arm exhausted it well inside 700 evaluations and every task was solved by at least one arm. A family where the union solve rate is 1.0 cannot measure guidance quality.

v2 enlarges the *unique-behaviour* space rather than the syntactic space, by adding parameterised constants (the regime where a near-miss differs by one unit — precisely where a distance feature should pay off).

| Item | v1 | v2 |
|---|---|---|
| List length | 4 | 5 |
| Value range | 0–9 | 0–19 |
| List ops | 4 | 7 (`sort, sortd, rev, dedup, rot1, rot2, swap`) |
| Reducers | 7 | 9 (`sum, max, min, len, first, last, count_even, span, headlast`) |
| Int ops | 3 | 8 (`add1, add2, add3, add5, mul2, mul3, neg, abs`) |
| List chain bound | 4 | 5 |
| Int chain bound | 2 | 3 |
| Target draw | k∈{1,2}, m∈{0,1} | k∈{1,2,3}, m∈{1,2} |
| Candidate budgets | 700/1200/2000 | 1500/4000/8000 |

## 2. Frozen configuration (everything not listed is identical to v1)

| Item | Value |
|---|---|
| Interpreter | `/opt/homebrew/bin/python3.14` (3.14.7), stdlib-only |
| Examples per task | 6 |
| Features | identical 6-vector: f0 exact fraction, f1 type match, f2 multiset Jaccard, f3 sortedness agreement, f4 1−normalised L1, f5 1/(1+size) |
| Arm U | w = (0,0,0,0,0,1) |
| Arm A | w = (100, 5, 8, 2, 5, 1) — **the same frozen weights as v1**, unchanged |
| Arm B | ridge (λ=1.0) over the same 6 features |
| B's training data | 60 tasks from a **shallower** generator (k∈{1,2}, m∈{0,1}) at 6,000 evals with arm U; only *solved* tasks contribute rows; label = on the construction path. This is the "trained only on its own solved shallower tasks" regime. |
| Training seeds | 43001–43060 |
| Evaluation seeds | 44001, 44002, 44003 × 24 tasks = 72 task-instances |
| Budget selection | one dev pass on seeds 43001–43005 (arms U and A only), pick from {1500,4000,8000} the budget whose union solve rate is closest to 0.5; must land in [0.15,0.85] or STOP |
| Wall-clock cap | 900 s |
| Output | `review-probe/output/probe-v2-<UTC>.json` |

## 3. Decision rules (frozen)

Identical to v1 §3, on `Δ(B,A)`, `Δ(B,U)`, `Δ(A,U)` with paired bootstrap 95% CIs (2,000 resamples, seed 7):

| Outcome | Verdict |
|---|---|
| `Δ(B,A) ≥ 0`, CI lower > 0 | learned guidance beats equal-information hand-coded heuristic |
| CI spans 0 | no detectable difference |
| `Δ(B,A) < 0`, CI upper < 0 | hand-coded beats learned |
| `Δ(B,U) > 0` but `r_B ≤ r_A` | the features carry the effect, not the learning |
| all arms < 0.02 or > 0.98 | uninformative; no claim |

## 4. Stop conditions

Wall clock > 900 s → report partial counts. Dev gate outside [0.15,0.85] → STOP before evaluation. No retuning on evaluation seeds under any outcome.

## 5. Limits (unchanged and important)

Synthetic, one machine, one DSL, one feature set, one hand-coded weighting, one linear learner, 72 task-instances. This measures *whether these features are learnable into a ranking that beats a hand weighting of the same features*. It is not evidence about any of the 60 proposed engines, not a capability claim, and not a Stage-4 pre-registration for AXION-search.
