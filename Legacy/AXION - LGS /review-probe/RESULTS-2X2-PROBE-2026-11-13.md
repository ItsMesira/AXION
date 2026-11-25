# Results — Equal-Information Guidance Probe (2×2)

**Date:** 2026-11-13
**Status:** **all three pre-registered versions STOPPED at their own dev gates. No evaluation run was performed. No evaluation seed was ever generated.**
**Evidence class:** `executed_locally_by_reviewer` for the dev passes; `instrument_design_failure` for the outcome; **not evidence about any engine, mechanism, or capability.**

---

## 1. What was executed

| Version | Family | Budgets tried (dev) | Union solve rate | Gate | Outcome |
|---|---|---|---|---|---|
| v1 | 13 primitives, chains ≤4, lists len 4, values 0–9, targets size 2–4 | 700 / 1200 / 2000 | **1.0 / 1.0 / 1.0** | `[0.15, 0.85]` | STOPPED — `output/probe-stopped.json` |
| v2 | 24 primitives incl. absorbing normalisers, chains ≤5, lists len 5, values 0–19, targets size 3–6 | 1500 / 4000 / 8000 | **1.0 / 1.0 / 1.0** | `[0.15, 0.85]` | STOPPED — `output/probe-v2-stopped.json` |
| v3 | non-absorbing permutation ops only, chains ≤4, targets size 4–6 | 1000 / 3000 / 10000 | **0.9 / 1.0 / 1.0** | `[0.15, 0.85]` | STOPPED — `output/probe-v3-stopped.json` |

- Interpreter: `/opt/homebrew/bin/python3.14` (3.14.7), stdlib only. Total wall clock across all three dev passes: **~0.6 s**.
- Dev seeds used: 41001–41005 (v1), 43001–43005 (v2, v3). **Evaluation seeds 42001–42003 and 44001–44003 were never generated, inspected, or run.**
- v3's pre-registration committed in advance: *"If no budget lands in [0.15, 0.85] → STOP … and do not attempt a fourth family."* That rule was honoured. No fourth family was attempted, no threshold was moved, no band was widened.

## 2. What the failure means

**It is a failure of the instrument, not a result about learned guidance.** Three pre-registered stop conditions fired because the probe could not create a regime in which the three arms could differ. Stated plainly: I could not, in three attempts across one session, build the "cheap decisive test" my own review recommended in §10.1.

Three identified causes, in order of importance:

**(a) Observational dedup collapses small DSLs.** Quotienting by behaviour on 6 examples is far more aggressive than it looks. `sort∘sort = sort`, `dedup∘sort = dedup`, `sort∘rev = sortd` — any DSL containing a normaliser has an absorbing element, so the unique-signature space is a few hundred nodes, not the 10⁴–10⁶ the syntax suggests. v3 removed the normalisers and the space grew, but `{rev, rot1, rot2, swap}` generates a small permutation subgroup on 5 elements, so the same collapse recurred at a smaller scale.

**(b) "Uniform" was not uniform.** Arm U was size-ordered best-first — i.e. breadth-first by construction size. On a grammar whose targets are drawn from the *same* size distribution, breadth-first is already a near-optimal heuristic: it reaches every node of size < k before any node of size k. The consequence is a **step function**: solve rate is ~0 below the budget that covers the target's size layer and ~0.9 above it. There is no smooth band to calibrate into, which is exactly what the dev gates reported (0.9 → 1.0 → 1.0).

**(c) Solve rate at a budget is the wrong statistic in this regime.** With a step-function response, a meaningful comparison needs **evaluations-to-solve** (right-censored at the budget), not solved/not-solved at one budget. Censored cost is where guidance differences actually live, and it requires a baseline whose ordering is genuinely uninformative — random expansion order, not size order.

## 3. What a working instrument requires (the spec v4 implemented — see §6)

Recorded so the next attempt starts from the diagnosis instead of repeating it. **This is a specification, not an authorization; v4 needs its own pre-registration.**

1. **Behaviour space ≥ 10⁶ unique signatures.** Lists of length 6–8, values 0–99, ≥6 examples, and **parameterised constants** (`add(k)`, `mul(k)` over a small k-set) — the near-miss regime where a distance feature has something to rank. At least two non-commuting structural ops and no absorbing normalisers.
2. **Non-stratified targets.** Sample target programs from a depth distribution whose mass sits mostly *beyond* what breadth-first reaches at the budget. Calibrate by measuring unique-signature count per size layer first — that number, not intuition, sets the budget.
3. **Three orderings, not two.** (i) random-expansion-order with the same dedup (the true uniform baseline); (ii) size-order (reported as a strong reference, never as "uniform"); (iii) arm A / arm B. Reporting (ii) matters because much of what the literature calls "learned guidance beats baseline" is really "size-order beats random".
4. **Primary metric: evaluations-to-solve, right-censored**, compared by median-with-censoring or a log-rank/hazard comparison; **secondary: solve rate at one fixed tight budget** chosen so that the size-order reference solves <20%.
5. **Acquisition charged**; ≥3 seeds; paired by task instance; ≥100 instances per arm for the censored metric (with 72 instances a 15-point absolute solve-rate difference is only ~80% powered — the earlier design was under-powered for anything smaller).
6. **Pre-declared heterogeneity check:** report per-target-depth breakdown, because a guidance advantage concentrated at one depth is a different finding from a uniform one.

## 4. Consequence for the review

`AXION-INDEPENDENT-REVIEW-2026-11-13.md` §10.1 asserted that this measurement is "cheap" and could be done first. **That assertion was too optimistic and is corrected in the review itself.** The recommendation stands — the equal-information 2×2 is still the right next measurement, and nothing here bears on whether learned guidance can beat a hand-coded heuristic — but instantiating it credibly is a day or two of instrument engineering (behaviour-space sizing, non-stratified targets, a genuinely random baseline, censored cost), not an afternoon's script.

One narrower inference is licensed: the control that all 60 proposed engines lack is not only *absent* from their designs, it is **easy to get wrong when attempted**. That is consistent with the review's central finding, and it is not evidence about any particular engine.

## 5. Limits

Synthetic; single machine; three failed instrument designs by one reviewer in one session; zero evaluation data. Nothing here says anything about CEICA, ET-CIB, EB-MDL, library learning, or any other proposed mechanism. The three pre-registrations, the three scripts, and the three stop records are retained unedited so the failure is auditable.

---

## 6. v4 — parked at its gate, plus the measurement that explains all four stops

**v4 was built to the §3 spec** (behaviour space ≈10⁶ nominal, random-order baseline as the true unguided arm, size-order as a separate reference, oracle ceiling, censored-cost reporting, 96 evaluation instances). Pre-registration: `PREREG-2X2-PROBE-V4.md`.

**Bug found and fixed before any evaluation seed was touched.** v4's first run pushed priority scores un-negated into a min-heap, so every guided arm ran *inverted*: arm S was deepest-first and arm O expanded off-path nodes before on-path ones (it returned `s_O = 0.0`, worse than chance). The oracle control is what caught it — an arm that knows the answer and still fails is a bug signature. The fix (negate priorities) is an implementation correction, not a protocol change; no evaluation seed had been generated, so the same frozen protocol was re-run. Both runs are retained for audit: the pre-fix gate record and the corrected one.

**Corrected gate (dev, 12 tasks):**

| Budget | `s_S` (size-order) | `s_O` (oracle) | frontier exhausted |
|---:|---:|---:|---:|
| 1,500 | 0.833 | 1.000 | 0/12 |
| 3,000 | 0.833 | 1.000 | 0/12 |
| 6,000 | 1.000 | 1.000 | 0/12 |

Gate requires `0.03 ≤ s_S ≤ 0.45` and `s_O ≥ 0.50`. **`s_S` is far above the band at every budget → gate invalid → STOP, no evaluation run, no fifth family.** The pre-registration pre-committed to exactly this outcome.

### The measurement that explains the four stops

`diagnose_space.py` (instrument characterisation, dev seeds only, no hypothesis tested, no gate) — 12 dev tasks, sizes {4: 3, 6: 4, 7: 4, 8: 1}, budget 20,000:

| Arm | Solved | Median evaluations to solve |
|---|---:|---:|
| O — oracle | 12/12 | **7** |
| S — size-order (BFS) | 12/12 | **157** |
| R — random order | 12/12 | **1,237** |

Max evaluations to solve under size-order: **3,264**.

**Every ordering solves every task, including size-8 targets, inside ~3×10³ evaluations.** The full spread from "no guidance at all" to "knows the target program" is a factor of ~177 in evaluations (1,237 → 7) — a **search-order constant**, not a difference in what can be solved. There is therefore *no budget* at which a solve-rate comparison between guidance arms can discriminate: below ~3,300 everything is unsolved for everyone at small budgets and solved for everyone at large ones, and the transition is narrow.

**Why this matters beyond the probe.** It is a measured statement about the regime in which the entire library-learning literature operates — DSLs of 10–25 primitives, targets whose minimal programs are 3–10 nodes. In that regime, observational dedup plus size-ordering is already near-exhaustive at 10³ evaluations. Guidance buys a constant factor; it does not buy reachable depth. That is consistent with the review's §7.1 and with this project's own E2d finding, and it is a real caution for any claim of the form "solved depth-8 tasks where enumeration solved 0%": at this scale such a claim is usually about a budget set just below the constant, not about a mechanism.

### What v5 would require

To make the comparison live, targets must sit where size-ordering needs ≫10⁵ evaluations: minimal size ≥ 12–14 with a richer alphabet, or nested recursion. That is 2–3 orders more evaluations per task than this session's instrument, i.e. ~10⁶–10⁷ evaluations/task × 5 arms × 96 instances ≈ 5×10⁸ evaluations ≈ 1.5–5 hours of optimised runtime, plus the engineering to make the incremental signature machinery handle deeper terms. **The review's "an afternoon" was wrong by roughly that factor; "a day or two of instrument engineering plus a multi-hour run" is the honest estimate.**

### Final status of the probe line

Four pre-registered designs, four stops at their own gates, **zero evaluation seeds consumed, zero hypotheses tested**. The line is closed for this session: a fifth family is not authorized by the v4 pre-registration and is not attempted. The instrument spec (v5) is recorded for a future pre-registration. No claim is made for or against learned guidance.
