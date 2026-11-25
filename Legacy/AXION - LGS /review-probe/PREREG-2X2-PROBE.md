# Pre-registration — Equal-Information Guidance Probe (2×2, arms U/A/B)

**Status:** frozen before execution. Any change after the run invalidates the probe.
**Date:** 2026-11-13
**Authority:** owner instruction in-session ("then test it, do it"), under `AGENTS.md` standing approval for bounded local, network-free, time-capped, synthetic experiments (2026-11-10). No spending, no network, no cloud, no data collection.
**Purpose:** test the one claim in `AXION-INDEPENDENT-REVIEW-2026-11-13.md` §10.1 that is cheaply testable — *does a learned ranking of partial programs beat a hand-coded heuristic given exactly the same features, at exactly the same search budget?* This is a **design diagnostic**, not evidence about any AXION mechanism, not a capability result, and not a Stage-4 pre-registration for the AXION-search line.

---

## 0. What is and is not being tested

**Tested:** whether, at matched information and matched evaluation budget, a learned linear ranking of candidate partial programs solves more tasks than a fixed hand-authored weighting of the *same* feature vector, on a family where the ranking can only reorder candidates and cannot add them.

**Not tested:** any of the 60 engines from the three proposals. No library learning, no curriculum, no credit assignment over traces, no e-graph, no hypervectors. The probe isolates guidance quality only.

**Not testable by this design:** whether learned guidance helps *when no hand-coded heuristic is available*. If arm A is unavailable in a domain, B could still be the only option; this probe cannot speak to that.

## 1. Frozen configuration

| Item | Value |
|---|---|
| Interpreter | `/opt/homebrew/bin/python3.14` (3.14.7); script is **stdlib-only** so `python3` (3.9.6) also runs it |
| Domain | lists of 4 ints, values 0–9; outputs are lists or ints |
| DSL | list→list: `sort, rev, dedup, swap`; list→int: `sum, max, min, len, first, last, count_even`; int→int: `add1, mul2, neg` |
| Expression shape | list-op chain (≤4) → one reducer → int-op chain (≤2) |
| Examples per task | 6 input/output pairs |
| Target generator | uniform draw: chain length k∈{1,2}, one reducer, int-chain m∈{0,1}; rejected if it equals any size-1 expression or is constant across examples |
| Target distribution independent of guidance | yes by construction: generator draws before/independently of any scoring, same seeds for all arms |
| Search | best-first, priority = w·f(node); ties broken by insertion order; **evaluation budget per task** |
| Budget counting | one unit per *new observational signature* evaluated (dedup by (type, output-tuple)) |
| Training seeds (arm B only) | 41001–41040 |
| Evaluation seeds | 42001, 42002, 42003 × 24 tasks each = 72 task-instances |
| Feature vector f (6 dims, identical for all arms) | f0 exact-match fraction; f1 output-type match; f2 mean multiset Jaccard; f3 sortedness agreement; f4 1−mean normalised L1; f5 1/(1+size) |
| Arm U (uniform) | w = (0,0,0,0,0,1) — size-ordered best-first |
| Arm A (hand-coded) | w = (100, 5, 8, 2, 5, 1) — fixed **before** any run |
| Arm B (learned) | ridge regression (λ=1.0) over the same f, labels = on the construction path of a solved training task; training performed by the same search with arm U at 4,000 evals on 40 **training** tasks |
| Acquisition charging | arm B's training evaluations are reported and counted in the net-cost column; per-task budget is not adjusted |
| Wall-clock cap | 900 s total; per-run hard stop honoured, reported as cap-hit |
| Output | `review-probe/output/probe-<UTC>.json` |

## 2. Budget selection (one dev-only step, disclosed)

A single dev pass on seeds 41001–41005 selects the per-task budget from {700, 1200, 2000}: pick the value whose **union solve rate across U/A/B on dev tasks** is closest to 0.5. If no value lands in [0.15, 0.85], stop and report the family as non-discriminating. **The selected value is then frozen before evaluation seeds are touched.** Dev tasks are excluded from evaluation.

## 3. Decision rules (frozen; no post-hoc movement)

Let `r_X` be arm X's solve rate over the 72 evaluation task-instances, and `Δ(B,A) = r_B − r_A` with a paired bootstrap 95% CI over task-instances (2,000 resamples).

| Outcome | Verdict |
|---|---|
| `Δ(B,A) ≥ 0` and CI lower bound > 0 | **Learned guidance beats an equal-information hand-coded heuristic.** Report as a positive diagnostic; it would justify carrying learned ranking into the AXION-search v0.2 design. |
| `|Δ(B,A)|` small and CI spans 0 | **No detectable difference.** Learned ranking adds nothing over the same features weighted by hand. |
| `Δ(B,A) < 0` and CI upper bound < 0 | **Hand-coded equal-information heuristic beats learned ranking.** Direct evidence that the learning contributed negatively. |
| `r_B − r_U ≥ 0` with CI > 0 but `r_B ≤ r_A` | **The features carry the effect, not the learning.** This is the review's predicted outcome and the E2d analogue at the guidance level. |
| Any arm's solve rate < 0.02 or > 0.98 on all arms | **Uninformative regime.** Report as such; no claim either way. Do not retune and rerun on the same evaluation seeds. |

## 4. Stop conditions

- Wall clock > 900 s → stop, report partial counts with the cap disclosed.
- Any arm exceeds the per-task budget → bug, abort, report.
- Dev-pass family non-discriminating → stop before evaluation (no evaluation run performed).

## 5. What this probe cannot establish

Synthetic; single machine; one DSL; one feature set; one hand-coded weighting; one linear learner; 72 task-instances. A difference here says something about *this* feature set's learnability, not about symbolic synthesis generally, not about AXION capability, efficiency, novelty, or frontier position. A null result does not refute learning-based guidance; it refutes one instantiation of it at one budget on one family.

## 6. Freeze verification

```
sha256(PREREG-2X2-PROBE.md) = recorded in output JSON at run time
sha256(probe_2x2.py)        = recorded in output JSON at run time
```
