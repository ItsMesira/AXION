# AXION

**Status: BSRN-Joint retired as lead (2026-11-09); AXION-LGS was the active narrow line (2026-11-09 → 2026-11-10) and is now stopped by its own K10 rule. A new AXION-deep line (2026-11-10) has passed its G0c admissibility gate for a depth-3 composition family (plain search 0.013, brute composition 0.000, hand-coded decomposition planner 1.000 at equal 480k-op budget); its follow-up learned-decomposition test **L1** then passed and replicated: per-operator inverse tables learned from the system's own solved shallow tasks reached **1.000** on depth-3 tasks where plain search (0.013) and brute composition (0.000) fail, matching the hand-coded ceiling, with a randomized-table control at 0.000. A 2026-11-10 independent-context review narrowed the L1/L2 claims to an **architecture-forced tabular-mechanism demonstration**: non-forcedness holds only against brute composition (filter-guaranteed), and L2 is a mechanism re-instantiation, not knowledge transfer; the clean learned-content contrast is C3−C4 = +1.000. It remains narrow, synthetic, tabular per-operator knowledge — not a capability or frontier claim. The BSRN screen ran once and its frozen verdict was `FAIL`, localized to C5/H5 primitive recovery. The LGS structured-skill screen E2/E2b passed (+0.725 / +0.700), but a 2026-11-10 independent-context audit narrowed that to a mechanism demonstration (the 1.000 is structurally forced once the latent motifs are recovered); the pre-registered composition-only follow-up E2c returned HOLD (gain +0.0867, coverage 4/8); and the pre-registered reuse-pass ablation E2d resolved `reuse_composition_only` — with the exhaustive composition pass disabled, learned macros + prior give +0.0000 gain (C0=C1=C2=C3=0.3233) while the reuse-ON reference is 1.000, so E2's effect is the composition table, not learned search guidance. The LGS engine-search line therefore meets its own K10 stop/pivot rule and is stopped pending owner decision. All results are local, invoker-run, committed locally and pushed to `origin/main` (2026-11-10), and runtime `not_monitored_at_runtime`; L1/L2 had independent-context model review, not external/human review. A follow-up genuinely non-forced test (**AXION-deep3**) was pursued through three dev-only admissibility designs; all were rejected (v1 template-forced; v2 insufficient headroom and structural checks; v3 structural root-operator bias), and the G0d design line is closed for the tabular mechanism (ADR-017). A descriptive data-efficiency curve (**AXION-deep4**, confirmatory, 2026-11-10) then measured the learned-table mechanism's sample requirement: pooled learned solve rate 0.34 at N=500 → 0.89 at N=1000 → 1.00 at N=2000 self-solved depth-1 tasks/seed (randomized-table control 0.000 throughout; descriptive endpoints N50=1000, N90=2000). Nothing here is a capability, efficiency, or frontier claim.**

**Current direction (owner decision, 2026-11-10; updated 2026-11-11):** the project follows the [`axion-search/`](axion-search/PROGRAM-PROTOCOL.md) five-stage mechanism-discovery gate. Stage 1 is complete (M1: distance-conditioned learned on-path value ranking driving a generic construction searcher). The Stage-2 v0.1 headroom proof (`9ce5bac`) was then **killed by its own independent Stage-3 review** (FATAL A1: the guided solver's realized action set was atom-extension-only — the family grammar in policy clothing), so the gate worked before any compute was spent ([`ADVERSARIAL-REVIEW.md`](axion-search/ADVERSARIAL-REVIEW.md); designer response [`DESIGNER-RESPONSE.md`](axion-search/DESIGNER-RESPONSE.md)). The owner accepted the constructed-label self-supervision regime and authorized **exactly one bounded Stage-2 v0.2 redesign**; that redesign is now drafted ([`axion-search/HEADROOM-PROOF-V0.2.md`](axion-search/HEADROOM-PROOF-V0.2.md), committed `2c23512`, analysis only, no runs) and a **fresh independent Stage-3 review is in progress**. **No experiment for this line has been run**, and none is authorized until v0.2 survives a fresh independent review, the single dev-only diagnostic probe, a frozen pre-registration, and the Stage-5 independent design review — the next experiment must earn its positive result.

AXION is a research effort to build a **from-scratch learning engine** that acquires and reuses
capabilities across task families with less compute than conventional approaches. This repository
contains local research artifacts: the retired **BSRN-Joint / AMSR-Joint** screen
(`axion-engine-next/`; bilinear vs additive modular skill routing) with its frozen protocol,
strict evaluator, null results template, and design notes; the closed **AXION-LGS** line
(`axion-lgs/`; bounded library-growing search over a small human-authored DSL); and the new
**AXION-deep / AXION-deep2** lines (G0c admissibility plus L1/L1b and L2/L2b learned-decomposition
runs), all with their frozen pre-registrations, manifests, and run reports.

The screening package has now been executed once in a bounded local run (26 s wall, fixed seeds,
frozen thresholds). No trained model or checkpoint is included in this repository; the run's payload is tracked here. The protocol, thresholds, and schema were frozen before the run and
were not changed afterwards; `run-results.json` remains the null `not_run` template. An identical rerun reproduced the numeric payload exactly, and a
same-artifact audit reconfirmed the verdict; neither is the project's designated external
independent review.

## Screen at a glance

| Item | Value |
|---|---|
| Domain | Modular arithmetic over $\mathbb{Z}_8$ ($V = 8$) |
| Primitives | $K = 6$ binary operations ($P_0 \dots P_5$) |
| Task families | F1 left fold, F2 right branch, F3 diamond, F4 recurrent feedback |
| Supervision | Final output labels only; intermediate states are latent and marginalized |
| Pair split | 24 training pairs, 12 held-out pairs (modulo-3 sum rule) |
| Phase 1 | 400 Adam updates on 96 examples × 24 pairs × active families, batch 64 |
| Phase 2 | Freeze skill bank; 120 support-only updates on each of 48 held-out tasks |
| Seeds | 101, 102, 103 |
| Protocol version | `axion-bsrn-screen/0.2-learning` |
| Framing | **Matched schedule, not matched compute.** Equal step counts do not imply equal FLOPs, memory traffic, or wall-clock time. |
| Verdict | Checked-in template: `NOT_RUN`. First local run (committed locally 2026-11-10 and pushed to `origin/main`): **`FAIL`** — C5/H5 primitive recovery; all other gates passed |
| Disposition | **BSRN-Joint retired as lead candidate (2026-11-09)**; retained as exploratory evidence. No scaling; frozen thresholds unchanged |

The research question is deliberately narrow: *can a bank of bilinear skill tables acquire and
compose primitive operations across held-out operator pairs under a matched optimization schedule
more effectively than an information-matched additive-logit bank?* Nothing here tests language,
general intelligence, or compute efficiency.

## AXION-LGS (closed line, 2026-11-09 → 2026-11-10)

Bounded, self-supervised library-growing search: a 12-primitive binary DSL over ℤ₁₆, a verifier-grounded
expert-iteration loop that harvests function-keyed reusable macros from its own solved tasks, and a
reuse pass that composes known abstractions. No neural networks, no pretrained weights, no teacher,
no external API; standard library only, fixed node/time budgets.

| Step | Frozen question / rule | Executed result |
|---|---|---|
| G0 admissibility (random depth-6 programs) | enumeration ≤ 0.40, random ≤ 0.20, trivial ≤ 0.20 | **PASS** (enumeration 0.227) |
| E1 (random family) | learned prior+macros ≥ +0.03 over plain | **FAIL** (+0.0017) — family hard but not learnable |
| G0b (structured motif family) | plain ≤ 0.50 **and** oracle-motif ceiling ≥ 0.80 | **PASS** (0.275 / 1.000) |
| E2 (isolated-motif curriculum, seeds 9001–9003) | C3−C0 ≥ +0.15 and C3 ≥ oracle−0.15 | **PASS**: C0 0.275 → C2/C3 1.000 (+0.725) |
| E2b (fresh seeds 9101–9103) | same rule | **PASS**: C0 0.300 → 1.000 (+0.700) |
| E2c (composition-only curriculum, seeds 9201–9203) | same rule | **HOLD**: C0 0.290 → C3 0.3767 (+0.0867); 4/8 motifs recovered |
| E2d (reuse-pass ablation, seeds 9301–9303) | with reuse pass OFF, learned macros C2 − plain C0 ≥ +0.15 | **`reuse_composition_only`**: C0=C1=C2=C3 0.3233 (+0.0000); reuse-ON reference 1.000 (+0.6767) |

**What the audit changed (2026-11-10):** three fresh-context reviewers (read-only validity audit,
read-only freeze/metrics audit, isolated same-machine re-execution) found no leakage or fatal defect,
reproduced the hash chain/thresholds/decision arithmetic, and re-executed E2b exactly. But they also
showed the E2 1.000 is **structurally forced** once the eight latent motif functions are recovered
(the reuse pass composes atom pairs — exactly the eval grammar), so E2 is a **mechanism
demonstration, not a discriminating transfer test**, and its oracle-gap clause is vacuous. E2c was the first pre-registered discriminating follow-up: removing the human-designed isolating
curriculum recovered only half the library and landed in the pre-registered HOLD band, so the
isolating curriculum is partially load-bearing. E2d then removed the exhaustive composition shortcut
itself: with the reuse pass OFF, learned macros and the learned operator prior gave exactly **zero**
gain over plain search, while the same learned library with the reuse pass ON solved 1.000. The
reported E2 gain is therefore the composition table, not learned search guidance.

**Boundary:** these are narrow synthetic mechanism results under human-authored motifs, and the line
is stopped by its own K10 rule. They are not evidence of uncurated discovery, uncertainty-bearing
transfer, learned search guidance, robustness, efficiency, novelty, general capability, or any
frontier comparison, and they do **not** support a “better than Claude/ChatGPT” claim. External/human
independent review remains absent; everything is single-machine, invoker-run, runtime-unmonitored,
and committed locally and pushed to `origin/main` (2026-11-10). No thresholds were moved. The line is stopped pending an explicit owner decision,
and no further LGS run is authorized.

## AXION-deep (new line, 2026-11-10): admissible deep-composition family

After E2d showed the old line's gain was a composition table rather than learned guidance, this line builds the regime needed for a *fair* guidance test: tasks hard for plain search, useless for brute-force composition at the budget, but solvable by structured decomposition.

| Gate | Family | Result |
|---|---|---|
| G0c-v1 (seeds 9401–9403) | depth-3 motif chains, 11 nodes, 24 examples, 480k elementary ops/task | **FAILED** non-forcedness: brute lookup 0.1233 > 0.10; plain 0.047; planner 1.000 |
| G0c-v2 (fresh seeds 9501–9503) | same, plus one pre-registered generation-time degeneracy filter (reject tasks brute-solvable at 4× budget); thresholds unchanged | **PASSED**: plain 0.013, brute 0.000, planner 1.000; 42/342 candidates rejected as degenerate (12.3%) |

The v1 failure was a generator defect (target functions collapsed to size-5/8 programs when motifs repeated or cancelled), diagnosed before the correction; v2 removes exactly those tasks and keeps every threshold and arm identical. This is an **admissibility result only** — no learning, guidance, capability, novelty, efficiency, robustness, or frontier claim. The hand-coded inversion planner is a headroom ceiling, not a learned result. The next step would be a separately pre-registered learned-guidance test; no such run is authorized.

### L1: learned decomposition, reproduced (2026-11-10)

On the G0c-v2 family, the hand-coded planner's knowledge was replaced with **learned** per-operator tables:

| Arm (equal 480k-op budget) | L1 (seeds 9601–9603) | L1b replication (9701–9703) |
|---|---|---|
| plain bounded search | 0.0133 | 0.0100 |
| brute-force composition | 0.0000 | 0.0000 |
| hand-coded decomposition planner | 1.0000 | 1.0000 |
| **learned decomposition (3,000 self-solved depth-1 tasks/seed)** | **1.0000** | **1.0000** |
| randomized learned tables (control) | 0.0000 | 0.0000 |

The learner acquired per-operator `(target, right) → left` tables from its own solved shallow tasks and **discovered invertibility from data** (usable operators were exactly the six first-argument-invertible ones; the six non-invertible ones were flagged contradictory). This is depth extrapolation with a randomized-table control, replicated on fresh seeds. A 2026-11-10 independent-context review narrowed the result to an **architecture-forced tabular-mechanism demonstration** — non-forcedness holds only against brute composition — so it is not a general or guidance claim. It remains narrow: human-designed decomposition architecture, level-1 table, DSL, motif library, task grammar, and budget; the learned knowledge is a 16×16 per-operator lookup of a simple algebraic relation; synthetic, single-machine, invoker-run, runtime-unmonitored, committed locally and pushed to `origin/main` (2026-11-10). No capability, novelty, efficiency, robustness, language, or frontier claim.

### L2: mechanism re-instantiation in a new synthetic domain (2026-11-10)

To test whether the L1 result was specific to its designed DSL, the same mechanism was re-instantiated in a different synthetic domain: **Z₁₃ arithmetic**, 12 new affine/multiplicative operators (none of L1's ops), a new 8-motif library, and a flipped composition orientation requiring **second-argument** inversion.

| Arm (equal 480k-op budget) | L2 (seeds 9801–9803) | L2b replication (fresh 9901–9903) |
|---|---|---|
| plain bounded search | 0.0000 | 0.0000 |
| brute-force composition | 0.0000 | 0.0000 |
| hand-coded decomposition planner (ceiling) | 1.0000 | 1.0000 |
| **learned decomposition (self-solved shallow tasks)** | **1.0000** | **1.0000** |
| randomized learned tables (control) | 0.0000 | 0.0000 |

The learner again discovered per-argument invertibility from its own data (first-argument usable = exactly the eight invertible ops; second-argument usable = those eight plus `square`, correctly second-argument-only invertible). The review corrected the interpretation: this is a **mechanism re-instantiation** in a different synthetic domain of the same algebraic class — tables are re-learned from scratch, so no learned knowledge transfers between L1 and L2 — and the result is architecture-forced like L1. Limits are unchanged: human-designed architecture/domains/grammars/budgets, tabular per-operator knowledge, synthetic, single-machine, invoker-run, runtime-unmonitored, committed locally and pushed to `origin/main` (2026-11-10). No capability, novelty, efficiency, robustness, language, or frontier claim.

**Audit correction (2026-11-10):** an independent-context review narrowed the L1/L2 claims. The 1.000 is **architecture-forced** (the family restricts outer ops to the hand-coded invertible set, the eval-time template mirrors the family grammar, and the setup gate requires near-complete tables; L1's hand-coded and learned arms had identical mean op counts). Non-forcedness holds only against brute composition (filter-guaranteed). L2 is a **mechanism re-instantiation** in a different synthetic domain of the same algebraic class — tables re-learned, no knowledge transfer. The clean learned-content contrast is C3−C4 = +1.000, and fresh-seed reruns are deterministic-pipeline reruns. No learned search guidance, transfer, capability, or frontier claim is supported.

## AXION-deep3 — a genuinely non-forced test (design phase, 2026-11-10)

The 2026-11-10 review said that a *stronger* claim needs a new pre-registration satisfying four conditions: **(a)** an
evaluation template that is not given, **(b)** an outer-operator set that is not the hand-coded invertible set, **(c)** no setup
gate that guarantees the solve, and **(d)** fresh seeds. AXION-deep3 is that attempt, in two stages: a **G0d** family-admissibility
gate (measurements only) followed by an **NF1** learned-decomposition test (not yet registered).

This is a *forcedness audit*, and it is intentionally hard to pass. Two admissibility designs were built and piloted **on dev seeds
only** — never confirmatory seeds:

| Design | Dev pilot (3 seeds × 20 tasks) | Why it was rejected |
|---|---|---|
| **G0d v1** — fixed depth-3 chain, full 12-op draws, admit only tasks the generic structured solver solves at the gate budget | C0 plain 0.00 · C1 brute 0.00 · C2 structured 1.00 (filter-guaranteed) · **P1 template probe 0.983** | Template still fits (P1 ≥ 0.95), and the admission filter quietly re-imposed the invertible-outer-operator restriction (admitted op3 first-invertible fraction **1.00**) — condition (b) fails in effect |
| **G0d v2** — variable-shape family (5 binary-tree shapes), 4×-budget admission | C0 0.00 · C1 0.00 · **C2@gate 0.633 (< 0.80)** · P1 0.467 (< 0.95) · **non-first-invertible root 0.233 (< 0.25)** | Template dominance is broken, but the equal-budget headroom is missing (tasks admitted at 4× budget are not reachable at the gate budget) and structural non-forcedness is short; new risk: example-level shallow representations are not caught by the degeneracy filters |
| **G0d v3** — equal-depth shapes, 2×-budget admission, invertibility-aware solver scheduling, shallow probe | C0 0.00 · C1 0.00 · **C2@gate 0.80** (pass, marginal) · P1 0.467 (pass) · all 12 ops and all 4 shapes present, depth homogeneous · **non-first-invertible root 0.183 (< 0.25)** | Only structural root-operator diversity fails: all four equal-depth shapes force a root+middle decomposition, so truly non-invertible ops (mul/and/or/max/min) have no generic structured route; the residual shallow/alternative-representation channel is too weak to count |

**Status: design line closed (2026-11-10).** Three dev-only admissibility designs were rejected: v1 was template-forced, v2 lacked
equal-budget headroom, and v3 — which passed 6 of 7 checks, including marginal C2@gate = 0.80 and P1 = 0.467 — still could not
satisfy the structural condition that outer operators not be *effectively* restricted to invertible ones. **No pre-registration was
frozen, no confirmatory seeds (11201–11203) were run, no NF1 learning arm exists, and no threshold was moved.** All three pilots are
recorded as a **negative design finding** in [`G0D-V1-DEV-PILOT-NOTES.md`](axion-deep3/G0D-V1-DEV-PILOT-NOTES.md),
[`G0D-V2-DEV-PILOT-NOTES.md`](axion-deep3/G0D-V2-DEV-PILOT-NOTES.md) and
[`G0D-V3-DEV-PILOT-NOTES.md`](axion-deep3/G0D-V3-DEV-PILOT-NOTES.md). The blocker is mechanistic: an inverse-table mechanism's
structured headroom depends on operator invertibility, so it cannot admit a meaningful share of truly non-invertible root operators
without falling back on shallow/alternative representations. Reopening the non-forced line requires a **different mechanism proposal**
whose headroom does not depend on invertibility, or an explicit owner decision to change the family spec/thresholds before any
freeze with the bias disclosed. The completed descriptive AXION-deep4 data-efficiency study above is the cheaper,
non-forcedness-free fallback.

## AXION-deep4 — data-efficiency curve (2026-11-10, descriptive)

After the genuinely non-forced design was paused, the next pre-registered step was a cheaper, purely descriptive question: **how
much self-solved experience does the existing learned-table mechanism need?** The frozen L1 mechanism was reused unchanged (the
G0c-v2 family read-only, 480,000-op evaluation budget), trained on N self-solved depth-1 tasks per seed, on fresh confirmatory
seeds 12001–12003; the pre-registration and freeze manifest were verified (12/12 hashes) before the single confirmatory run.

| N (self-solved depth-1 tasks/seed) | C0 plain | C2 hand-coded | **C3 learned** | C4 randomized | mean outer-op coverage |
|---:|---:|---:|---:|---:|---:|
| 50 | 0.010 | 1.000 | 0.000 | 0.000 | 0.24 |
| 250 | 0.010 | 1.000 | 0.017 | 0.000 | 0.76 |
| 500 | 0.010 | 1.000 | 0.343 | 0.000 | 0.93 |
| **1000** | 0.010 | 1.000 | **0.887** | 0.000 | 0.99 |
| **2000** | 0.010 | 1.000 | **1.000** | 0.000 | 1.00 |
| 3000 | 0.010 | 1.000 | 1.000 | 0.000 | 1.00 |

**Descriptive endpoints:** N50 = **1000** tasks/seed and N90 = **2000** tasks/seed (pooled learned solve rate ≥ 0.50 / ≥ 0.90).
Training cost to reach N90 is ≈ 16.2M elementary ops per seed (≈ 2/3 of the L1 3000-task training cost); that training compute is
outside the 480k evaluation budget and is **not** presented as efficiency.

**Boundary:** descriptive result only. No non-forcedness, capability, learned-guidance, transfer, novelty, or compute-efficiency
claim. The L1/L2 audit correction still applies: the complete-table depth-3 solve rate is architecture-forced; non-forcedness
holds only against brute composition; the randomized-table control is the clean learned-content contrast. Full record:
[`axion-deep4/DATAEFF-RESULTS-2026-11-10.md`](axion-deep4/DATAEFF-RESULTS-2026-11-10.md), pre-registration
[`axion-deep4/DATAEFF-PRE-REGISTRATION.md`](axion-deep4/DATAEFF-PRE-REGISTRATION.md).

An independent-context read-only audit (2026-11-10) reproduced the freeze hashes, the pooled/per-seed numbers and the N50/N90
endpoints, and found no overclaim (provenance PASS; claim boundary PASS-WITH-CONCERNS). It flagged only documentation metadata
(frozen dev-scope strings in the report and a few missing reporting items), corrected in the results record; this is
**independent-context model review, not external/human review**, and no rerun was needed.

## New direction (owner decision, 2026-11-10): five-stage mechanism discovery

The owner adopted Option 1 from the feasibility memo. The project question is now **not** "can we beat Claude/ChatGPT?" but
**"can we discover a genuinely new learning mechanism that demonstrates non-forced capability under controlled conditions?"**
Work moves through five gated stages; **no confirmatory experiment runs until the design survives scrutiny** (one bounded dev-only
learnability probe is permitted during the Stage-2 proof as a design diagnostic, not evidence):

| Stage | Deliverable | Gate | Status |
|---|---|---|---|
| 1. Mechanism-class proposal | [`axion-search/MECHANISM-CLASS-PROPOSAL.md`](axion-search/MECHANISM-CLASS-PROPOSAL.md) | ranked candidate classes + Stage-2 proof obligations | **complete (v0.2)** — independent scout integrated; **M1 distance-conditioned on-path ranking** chosen as primary; M3-B1 component, M2/M4 controls |
| 2. Headroom proof | [`axion-search/HEADROOM-PROOF.md`](axion-search/HEADROOM-PROOF.md) (v0.1, killed) → [`axion-search/HEADROOM-PROOF-V0.2.md`](axion-search/HEADROOM-PROOF-V0.2.md) | mathematical room to succeed under audit conditions (template not given, no hand-coded invertible set, no solve-guaranteeing setup gate, fresh seeds) | **v0.1 rejected at Stage-3 review (FATAL A1, ADR-018); v0.2 drafted (`2c23512`, analysis only, no runs) — generic any-two-state action, mixed-shape family, shell S2 policy; fresh independent review in progress** |
| 3. Adversarial review | [`axion-search/ADVERSARIAL-REVIEW.md`](axion-search/ADVERSARIAL-REVIEW.md) + [`DESIGNER-RESPONSE.md`](axion-search/DESIGNER-RESPONSE.md) (v0.1) → `ADVERSARIAL-REVIEW-V0.2.md` (pending) | independent-context reviewer tries to break forcedness/leakage/benchmark exploitation | **v0.1 review complete** — `DOES-NOT-SURVIVE`; designer accepted FATAL A1 + all 15 material findings; **fresh v0.2 review in progress (2026-11-11)** |
| 4. Pre-registration | `axion-search/<MECH>-PRE-REGISTRATION.md` + freeze manifest | hypotheses, metrics, controls, rejection criteria frozen and hash-bound | pending |
| 5. Execution | single confirmatory run | only after **independent design review**; one run exactly as frozen | blocked |

The full rules are in [`axion-search/PROGRAM-PROTOCOL.md`](axion-search/PROGRAM-PROTOCOL.md). The owner's hard requirement is
explicit: **the next experiment must earn its positive result** — no more impressive numbers that fail to establish the intended
mechanism (the BSRN/LGS/L1-L2 lesson). External/human review of the earlier packet remains a separate, still-open step.

## What's next (2026-11-11)

1. **Stage 1 complete (v0.2)** — independent scout integrated; **M1 distance-conditioned on-path ranking** over a generic construction
   searcher is the primary mechanism class (invertibility-free, self-imitation from own solved shallow tasks). M3-B1 is a
   component/ablation; M2 and M4 are controls only. The scout's honest forecast is recorded: best of a weak candidate set; a clean
   negative on depth-3/4 is plausible and cheap.
2. **Stage 2 v0.1 — completed, then killed by its own Stage-3 review (2026-11-11).** The headroom proof (`9ce5bac`) is
   retained as a negative artifact. Its counting/accounting core was independently verified (plain strict-order unattainability
   202,800 constructions = 10.1× the budget; 134,400 = 6.7× canonicalized; batch-oracle cost 8.4%/9.6%; 78 batches; corrected random
   floors ≈10⁻³–10⁻⁴), but the guided solver's realized action set was atom-extension-only — the depth-homogeneous family's own
   composition step — so the absolute headroom and oracle completeness were template-conditioned, contradicting the Stage-1
   generic-solver requirement (FATAL A1). The required template probe was missing; 15 material defects were recorded (plain-as-control,
   C3 augmentation provenance/shape bias, probe fit leakage/dynamic-rank optimism/marginal joint gate, ST4 contradiction, C4/B_inv
   count off 2× = ≈213k ops ≈44.4%, AC5 enforceability, hidden k, underspecified family, probe cap ≈1,240 s > 900 s).
3. **Owner decision (2026-11-11): constructed-label self-supervision accepted; one bounded v0.2 redesign authorized.** v0.2 scope:
   mixed-shape non-comb-closed family (5 depth-3 + 14 depth-4 Catalan shapes), a genuinely generic any-two-state construction action
   for every arm, a declared shell policy (not a restricted action set), a specified P1 template probe (expected ≈0 at budget),
   corrected B_inv/F4, hash-bound feature annex + surrogate audit, operational ρ instead of hidden k, frozen one-shot probe
   statistics, and the generic-action headroom re-derivation (oracle 1,202–1,203 constructions = 6.0% of budget; chain-like shell
   Σr ≤ 78; probe ≈470 s < 900 s cap). It must pass a **fresh independent Stage-3 review** before the probe; the probe is a one-shot
   dev-only diagnostic (dev seeds 13001–13003; cap-hit = STOP; not evidence; cannot move thresholds). A fresh-review FATAL or probe
   STOP ends M1 with a documented negative design result — no further redesign.
4. **Gates still ahead:** Stage 4 frozen pre-registration → Stage 5 independent design review → at most one confirmatory run.
   Nothing is authorized ahead of the gates. The designer's honest odds for v0.2 are lower: fresh-review survival ≈35–45%, probe
   proceed ≈10–25%, eventual non-forced positive ≈3–10%.
5. **Separate, owner-dependent items**: designated external/human review of the L1/L2 packet and deep4 curve (the package is ready;
   an outside reviewer has to be designated); formal LGS K10 disposition; publish local commits when ready.

The 35% meter will move only if this new line eventually produces a non-forced mechanism result (+20) and external review (+15). It
is claim-readiness, not a success probability, and it can stay where it is if the design does not survive.

## Is the overall goal feasible? (2026-11-10)

A candid answer, separated by claim level:

| Goal level | Feasible under current rules? | Why |
|---|---|---|
| "Better than Claude/ChatGPT" overall | **No** | frontier pretraining is ~10²⁵ FLOPs vs ~10¹⁸–10¹⁹ for a CPU-year (6–7 orders of magnitude before the data gap), and no-spend/no-GPU/no-data-collection constraints remain in force |
| General capability (language/agent) | **No** | same compute, data, and evaluation-access constraints |
| Narrow mechanism claim on synthetic/procedural tasks at matched budget | **Possible in principle, unproven** | every positive signal so far is architecture-forced, exact search, or a forced composition; no genuinely non-forced positive result exists yet |
| Non-forced learned guidance / transfer | **Open** | needs a new mechanism class; the inverse-table route is closed for this program (ADR-017) |

The full memo — evidence ledger, what would make the narrow goal possible, and the three explicit decisions (pursue narrow
mechanism science / change the constraints / close with a lessons memo) — is
[`FEASIBILITY-ASSESSMENT-2026-11-10.md`](FEASIBILITY-ASSESSMENT-2026-11-10.md). The 35% meter tracks **claim-readiness**, not the
probability that the program succeeds.

## Models

| Key | Kind | Role |
|---|---|---|
| `BSRN_Joint` | Learned | Primary candidate: shared bilinear skill tables + soft routing + soft topology mixture |
| `AMSR_Joint` | Learned | Primary baseline: additive-logit skill tables with the same routing/supervision schedule |
| `BSRN_Oracle_DAG` | Learned | Control: same BSRN skill bank, true family template fixed, routing only |
| `Exact_Symbolic_Oracle` | Non-learned | Reference: enumerates all 4 × 6 × 6 = 144 candidate programs against support labels |

The old `MT_MLP` / `MT_Transformer` keys were removed: they were identical untrained linear
readouts, not MLP/Transformer baselines. They appear only as `removed_models` provenance.

## Repository layout

### Engine package (`axion-engine-next/`)

| Path | Purpose |
|---|---|
| [`prototype.py`](axion-engine-next/prototype.py) | Implemented BSRN/AMSR screen with real Phase 1/Phase 2 optimizer updates, oracle-DAG control, exact symbolic reference, and `--holdout-f4` |
| [`evaluate_results.py`](axion-engine-next/evaluate_results.py) | Strict schema/config/threshold validator and PASS/HOLD/FAIL gate evaluator (standard library only) |
| [`run-results.json`](axion-engine-next/run-results.json) | Null `not_run` results template (no seeds, no aggregate, no data) |
| [`benchmark-protocol.md`](axion-engine-next/benchmark-protocol.md) | Pre-run protocol: task definitions, frozen thresholds, output schema, governance |
| [`engine-design.md`](axion-engine-next/engine-design.md) | Architecture and mathematical formulation |
| [`decision.md`](axion-engine-next/decision.md) | Architectural decision records (ADR-001 … ADR-015) |
| [`prior-art.md`](axion-engine-next/prior-art.md) | Scholarly positioning against NTNs, routing networks, MoE, and program synthesis |
| [`limitations.md`](axion-engine-next/limitations.md) | Scale, structural-prior, compute, and unmonitored-runtime disclosures |
| [`IMPLEMENTATION-NOTES.md`](axion-engine-next/IMPLEMENTATION-NOTES.md) | Implementation, schedule parity, static reconciliation notes, and blockers |

All project documentation, pre-registrations, manifests, results records, raw run reports, and review
packets are tracked in this repository; only local-machine noise (`.DS_Store`, `__pycache__/`,
`*.pyc`) is ignored. The full local snapshot was committed on 2026-11-10 (`5b42abd`) and has **not**
been pushed to any remote; see [`.gitignore`](.gitignore).

## Running (authorized runs only)

Execution of this package requires explicit project authorization naming the interpreter, a runtime
cap, and an output destination. The commands below document the intended interface once a run is
authorized:

```bash
# Requires Python 3 with numpy. No dependency manifest or install step is provided.
python3 axion-engine-next/prototype.py --output path/to/new-run.json

# Validate/evaluate a results payload against the frozen protocol.
python3 axion-engine-next/evaluate_results.py --input path/to/new-run.json --format text
```

Useful flags:

- `--holdout-f4` — exclude F4 from Phase 1 while keeping it in the Phase 2 template menu
  (tests adaptation to a known-but-untrained template, not unknown-topology discovery).
- `--overwrite` — the prototype refuses to overwrite an existing output path by default.
- `--seeds` / `--allow-partial-seeds` — non-protocol seed lists are a development escape hatch
  only; their payloads are marked incomplete and rejected by the evaluator.
- `--format json` on the evaluator — machine-readable verdict and gate details.

Evaluating the checked-in `run-results.json` template returns `NOT_RUN`; it cannot produce a
PASS/HOLD/FAIL verdict because the template carries no data (the executed payload is committed
locally at `5b42abd` and is not part of the template).

## Status and evidence discipline

| Artifact | Status |
|---|---|
| [`prototype.py`](axion-engine-next/prototype.py) | Implemented; executed once in the bounded local screen run (invoker-run, not independently reviewed) |
| [`evaluate_results.py`](axion-engine-next/evaluate_results.py) | Implemented; validated the executed payload; thresholds unchanged |
| [`benchmark-protocol.md`](axion-engine-next/benchmark-protocol.md) | Pre-run specification; thresholds frozen before and after the run |
| [`run-results.json`](axion-engine-next/run-results.json) | Null template (`execution_status: not_run`); not overwritten by the run |
| Empirical results | One bounded local run (committed locally 2026-11-10 and pushed to `origin/main`, `executed_by_invoker_not_independently_reviewed`); runtime `not_monitored_at_runtime` |
| Repository state | Local snapshot committed 2026-11-10 (`5b42abd` + handoff commits; branch `main`). The owner publishes to `origin/main` as they choose; audit the current remote with `git ls-remote`, and note that local commits may be unpushed. See context §14 `repository_state`. |
| [`axion-lgs/`](axion-lgs/) | Closed line (K10 stop pending owner decision): frozen pre-registrations, manifests, engine, and executed G0/E1/E2/E2b/E2c/E2d runs (committed locally 2026-11-10 and pushed to `origin/main`, invoker-run) |
| [`axion-deep/`](axion-deep/) | Current line: G0c/G0c2 admissibility and executed L1/L1b learned-decomposition runs (committed locally 2026-11-10 and pushed to `origin/main`, invoker-run; review-corrected to architecture-forced) |
| [`axion-deep2/`](axion-deep2/) | Same mechanism re-instantiated in a Z₁₃ domain; executed L2/L2b runs (committed locally 2026-11-10 and pushed to `origin/main`, invoker-run; review-corrected: re-instantiation, not transfer) |
| [`review-packet-l1-l2/`](review-packet-l1-l2/) | Independent-context review packet v2 for L1/L1b + L2/L2b (audit record + bundle); external/human review still absent |
| [`axion-deep3/`](axion-deep3/) | Non-forced test design **closed**: G0d harness + three dev-only pilots (v1/v2/v3 rejected on forcedness/headroom/structural checks); no frozen pre-registration, no confirmatory run, no claim |
| [`g0d-output/`](g0d-output/) | Dev-only G0d pilot reports (`dev_mode: true`) — design diagnostics, not gate evidence |
| [`axion-deep4/`](axion-deep4/) | Descriptive data-efficiency curve: frozen pre-registration + manifest + confirmatory run on fresh seeds 12001–12003; no claim change |
| [`dataeff-output/`](dataeff-output/) | Confirmatory curve report (`dataeff-20261110T131541Z.json`); dev-smoke reports are not evidence |
| LGS empirical results | E2/E2b PASS narrowed by audit to a mechanism demonstration; E2c HOLD; E2d `reuse_composition_only` (learned guidance gives +0.0000 without the reuse pass); line stopped by K10 pending owner decision; thresholds unmoved; external/human independent review absent |

Static review found and fixed implementation issues (a Phase-1 backward-callback arity mismatch
in `prototype.py` and a missing held-out index/pair binding in `evaluate_results.py`); a bounded
preflight and one bounded three-seed run then executed. That single run is not independent
validation. See
[IMPLEMENTATION-NOTES.md](axion-engine-next/IMPLEMENTATION-NOTES.md) for the executed results and
remaining unknowns. All runtime declarations are `not_monitored_at_runtime`: a configured policy
flag is not runtime monitoring.

## What this is not

- Not evidence of compute efficiency, novelty, or superiority to existing systems.
- Not a language model, agent, product, or general-capability claim.
- Not a validated result: one bounded local run exists, but convergence, stability, and
  general-capability behavior beyond that run remain unverified.
- Not a scalable architecture as implemented: dense tables cost $O(KV^3)$ and do not scale to
  natural-language vocabularies without a fundamentally different parameterization.
- Not a demonstration of transfer under uncertainty: the E2 1.000 is structurally forced once the
  latent motifs are recovered, and the pre-registered composition-only E2c test returned HOLD.
- Not a non-forced or transfer result: the L1/L2 1.000 is architecture-forced, and L2
  re-instantiates the mechanism rather than transferring learned knowledge.
- Not yet a non-forced result: the AXION-deep3 non-forced test is in design phase; two
  admissibility designs were rejected by dev-only pilots, and no confirmatory run exists.
- Not an efficiency result: the AXION-deep4 curve is descriptive; training compute is
  reported separately and no compute-efficiency claim follows.

## Constraints

- The engine must start from random initialization and be trained from scratch. No pretrained
  foundation weights, distillation, external assistant APIs, teacher answers, or model-powered
  retrieval may be counted as AXION capability.
- Initial training data must be human-authored with source-level provenance; this screen uses
  synthetic data only.
- No paid compute, paid benchmarks, data collection/upload, or large-scale training without separate
  explicit project authorization naming scope, provider, cost, duration, and stop conditions.
- The comparison is framed as matched schedule; it makes no compute-to-capability claim.

## Documentation entry points

1. [benchmark-protocol.md](axion-engine-next/benchmark-protocol.md) — what is being tested and the frozen decision rules.
2. [IMPLEMENTATION-NOTES.md](axion-engine-next/IMPLEMENTATION-NOTES.md) — what the implementation
   actually does and what remains unverified.
3. [engine-design.md](axion-engine-next/engine-design.md) — how BSRN/AMSR are formulated.
4. [limitations.md](axion-engine-next/limitations.md) — what the screen cannot establish.
5. Local LGS/deep records (tracked `.md` files): `axion-lgs/PHASE2-PRE-REGISTRATION.md`,
   `axion-lgs/PHASE2B-REPLICATION-PRE-REGISTRATION.md`, `axion-lgs/PHASE2C-PRE-REGISTRATION.md`,
   `axion-lgs/PHASE2D-PRE-REGISTRATION.md`, `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`,
   `axion-deep/L1-PRE-REGISTRATION.md`, `axion-deep2/L2-PRE-REGISTRATION.md`,
   `review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`,
   `axion-deep3/G0D-V1-DEV-PILOT-NOTES.md`, `axion-deep3/G0D-V2-DEV-PILOT-NOTES.md`,
   `axion-deep3/G0D-V3-DEV-PILOT-NOTES.md`,
   `axion-deep4/DATAEFF-PRE-REGISTRATION.md`, `axion-deep4/DATAEFF-RESULTS-2026-11-10.md`,
   `axion-search/PROGRAM-PROTOCOL.md`, `axion-search/MECHANISM-CLASS-PROPOSAL.md`,
   `axion-search/HEADROOM-PROOF.md`, `axion-search/ADVERSARIAL-REVIEW.md`, `axion-search/DESIGNER-RESPONSE.md`,
   `axion-search/HEADROOM-PROOF-V0.2.md`, `axion-engine-next/decision.md` (ADR-008–ADR-018), and project context §25–§37.

---

<br>

<div align="center">

### ◈ Program progress

`=================================================> 35% DONE`

`█████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 35%`

<sub>milestone-weighted research progress · updated 2026-11-11 · **not** capability evidence</sub>

</div>

| # | Programme milestone | Weight | Done | State |
|:--:|---|--:|--:|---|
| 1 | Foundations — constraints, principles, evidence discipline, reproducible handoff | 8 | 8 | ✅ complete |
| 2 | Candidate screening — KRΔ/VPR retired, BSRN retired (frozen FAIL), LGS closed by K10 | 10 | 10 | ✅ closed |
| 3 | Admissible deep family + learned-decomposition demonstration — G0c-v2, L1/L1b, L2/L2b | 10 | 10 | ✅ executed · claims narrowed |
| 4 | Independent-context model review + claim correction — packet v2, ADR-015, context §32 | 7 | 7 | ✅ complete |
| 5 | Designated external/human independent review | 15 | 0 | ⏳ not started · owner designates reviewer |
| 6 | Genuinely non-forced validation — evaluation template not given, non-hand-coded outer ops, no solve-guaranteeing setup | 20 | 0 | ⛔ closed for tabular mechanism · new mechanism-class line (five-stage gate): Stage-2 v0.1 rejected at independent Stage-3 review (template-conditioned solver); v0.2 drafted, fresh independent review in progress; no runs |
| 7 | Learned guidance / transfer evidence | 10 | 0 | ⛔ no supporting signal — E2d: +0.0000 without the reuse pass |
| 8 | Capability or efficiency claim at a matched budget | 10 | 0 | ⛔ none supported by current evidence |
| 9 | Scale-up / frontier comparison | 5 | 0 | ⛔ not authorized |
| 10 | Robustness and independent replication | 5 | 0 | ⛔ single machine, invoker-run, runtime unmonitored |
| | **Total** | **100** | **35** | **35% Done** |

**Why 35%?** The meter is deliberately weighted toward the *unproven and unauthorized* parts: 65 of the 100 points sit behind the
designated external/human review (15), genuinely non-forced validation (20), learned-guidance/transfer evidence (10), a supported
capability or efficiency claim (10), scale-up (5), and robustness/independent replication (5). Screens, negative results, and
descriptive studies (such as AXION-deep4) add real knowledge but do not move those points; only evidenced milestones do. This is a
**claim-readiness meter, not an effort or code-completeness meter**.

<sub>The `??` placeholder resolves through this ledger: **35 / 100** weighted points. Progress counts documented programme milestones — not capability, novelty, or efficiency. The meter moves only when a weighted row is evidenced, and an independent-context model review does **not** satisfy the external/human-review row.</sub>

<sub>**Next waypoints:** external/human review **+15** → genuinely non-forced validation **+20** → learned guidance/transfer evidence **+10**. The non-forced design is closed for the tabular mechanism; reopening is now the new mechanism-class line (`axion-search/`, five-stage gate — no runs until the design survives headroom proof, adversarial review, and independent design review). A descriptive data-efficiency curve (**AXION-deep4**) is complete outside this ledger (N50 = 1000, N90 = 2000 tasks/seed; randomized control 0.000 throughout); it moves no milestone points and changes no claim.</sub>
