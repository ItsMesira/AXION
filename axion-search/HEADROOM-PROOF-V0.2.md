# AXION-search — Stage-2 headroom proof v0.2 (M1: level-conditioned on-path ranking)

**Status: DRAFT Stage-2 v0.2, 2026-11-11. Analysis only — no code, no runs, no probe, no task generation; no git commands.** This
is a new artifact, not an edit of v0.1. Companion: `axion-search/HEADROOM-PROOF.md` v0.1 (kept as the Stage-3 negative record),
`axion-search/ADVERSARIAL-REVIEW.md`, `axion-search/DESIGNER-RESPONSE.md`, `MECHANISM-CLASS-PROPOSAL.md` v0.2, `PROGRAM-PROTOCOL.md`.
Line references: `P:nn` v0.1, `R:nn` review, `RESP:nn` designer response. Evidence class **[J]** unless tagged `[OI]` (owner
instruction conveyed by the Lead). No capability, novelty, efficiency, or learning claim follows.

## 0. What changed, what is retracted
- v0.1 is recorded as `DOES-NOT-SURVIVE` (A1 accepted). This document is the authorized one bounded redesign: every arm runs a
  genuinely generic any-two-state action set; the shell is a declared policy heuristic, not an action-set restriction.
- **Retracted from v0.1/RESP and replaced (kept as the honest record):**
  | # | Retracted statement | Reason | Replaced by |
  |---|---|---|---|
  | T1 | batch macro `E(s)` as the guided action (`P:40–42`) | atom-extension-only; A1 FATAL | generic single-construction action set (§1.3); shell S2 policy (§1.4) |
  | T2 | batch oracle 1,680/1,920 con = 8.4/9.6% (`P:76–77`) | macro removed | generic-action oracle 1,202/1,203 con = 28,848/28,872 ops = **6.0%** (§2.2) |
  | T3 | "Σr ≤ 78" and "balanced 13,680 con ≈68%" (RESP §3.1/§3.3) | K=10 probes cannot realize Σr≤78; two conflicting cost models; stage 2 unfunded | ONE schedule S2: **chain bound Σr ≤ 62**; balanced affordability **163/840**; exact spend 19,992 con (§1.4, §2.3) |
  | T4 | B_inv 121k ops / 25% (`P:89–91`) | off by 2× (240 combos, not 120) | **213,120 ops ≈ 44.4%**; chain-like subset ≈18% (§6.4) |
  | T5 | "Σr=78 ⇒ equality at 480,000" (v0.1 boundary) | no integer equality; bound 78.33 | no such bound in v0.2; correction note only: Σr=78 would be 19,920 con = 478,080 ops (§2.3) |
  | T6 | probe cap ≈4.2B ops / ≈1,240 s (`P:157–158`) | over 900 s | fit ≈1.6B ≈470 s + simulation ≈84 s ≈554 s (throughput 3.4M counted ops/s; fallbacks §5) |
  | T7 | hidden `k` = distance to root (`P:46`) | leaks task depth; AC6 | operational **ρ = outer-probe index**, known to the policy; mechanism renamed **level-conditioned** (§4) |
  | T8 | marginal probe gates and 0.50 depth-4 gate (`P:162–164`) | marginal ≠ joint; 0.50³<0.20 | one joint **predicted β** statistic under simulated S2; no marginal gates (§5) |
  | T9 | plain = primary control rate 0 (`P:43`) | hardness bound, not fair control | plain relabeled **strict-order hardness bound**; random-priority shell = primary control (§1.6) |
  | T10 | "unused by any prior line" seeds (`P:155`) | 13001/13002 appear as candidate_index | "not used as seeds" (§5) |

## 1. Formal setting
### 1.1 Family (mixed-shape, non-comb-closed; frozen generator)
Target behavior t = (t_1..t_24) on 24 visible input pairs from Z16². Programs are binary trees whose leaves are atom-library
elements; solve = exact behavior match on the 24 examples. Shapes drawn uniformly from **all 5 depth-3 Catalan shapes over 4 atoms**
((((a,b),c),d) left comb; ((a,(b,c)),d) mixed-left; ((a,b),(c,d)) balanced; (a,((b,c),d)) mixed-right; (a,(b,(c,d))) right comb) and
**all 14 depth-4 Catalan shapes over 5 atoms** (root splits (1,4): 5 shapes; (2,3): 2; (3,2): 2; (4,1): 5). So 12/19 shapes are
chain-like (every composition combines a composite with one atom), 1/19 is depth-3 balanced (root = composite+composite), 6/19 are
depth-4 mixed (at least one composite+composite composition). Ops drawn uniformly from all 12 at every internal node; atoms uniformly
from the 10-element library. The family is non-comb-closed: the shell (§1.4) is *not* complete on it by construction (capability set
§2.3), and the oracle solves shapes the shell cannot build.
### 1.2 Atom library and examples (frozen human-authored LGS provenance)
Atoms A = 8 size-2 motifs + X + Y (|A| = 10); definitions listed in §6.2 (provenance: `axion-lgs/structured.py`, human-authored,
read-only). Atom behaviors are background knowledge, identical for every arm (AC2). Example pairs: per (seed,index), a deterministic
draw of 24 distinct pairs from Z16² (procedure in §6.3); target values computed by the frozen interpreter.
### 1.3 Generic action set and the solver (every arm)
Pool S of paid states; a state is a behavior vector b ∈ Z16^24 on the 24 examples. **The only action, for every arm, is one generic
construction: choose ANY two paid states (s1, s2) and ANY op, pay 24 ops (1 primitive × 24 examples), and add b to S if novel
(dedupe by exact 24-example behavior).** Success when a paid construction's behavior equals t. Budget: N = 20,000 constructions =
480,000 elementary ops per task. Phase A (shared, paid): all ordered atom pairs × 12 ops = 1,200 constructions = 28,800 ops
(pool after phase A: 10 atoms + L₁ ≈ 840 distinct level-1 behaviors = 850 states).
### 1.4 The frozen shell S2 (ONE coherent policy schedule; resolves T3)
Every guided arm uses the same shell; arms differ **only** in the ranking scorer (V, random priority, shuffled/ablated V, hand-coded
heuristic, lookup). The shell is a policy over the generic action set of §1.3 — it chooses *which* constructions to pay; it never
restricts what may be paid.
- **Stage 1 — atom-block probes, cap K₁ = 62 probes.** Repeat: rank the pool states not yet atom-block-probed with the arm's scorer;
  choose the top state s; pay the atom block `E(s) = {op(s,a), op(a,s) : a ∈ A, op ∈ 12}` = 240 generic constructions (5,760 ops); stop
  on match; mark s probed. Spend: 62 × 240 = **14,880 constructions = 357,120 ops**. **Why K₁ = 62 (the old Σr ≤ 78 is not
  reachable with a material stage 2):** post-phase-A budget = 18,800 constructions; a *material* stage 2 must reserve ≥1,000
  constructions, so K₁ ≤ floor((18,800 − 1,000)/240) = 74; with the declared 20 % reservation (3,912 constructions = 3,744 + 168),
  K₁ = floor((18,800 − 3,912)/240) = **62**. v0.1/response's Σr ≤ 78 would leave ≤80 constructions (≈3 partners) for stage 2 — not a
  material composite stage — and is withdrawn (T3).
- **Stage 2 — composite-partner sweep, cap C₂ = 156 partners.** If unsolved: re-rank ALL pool states; choose the top state s (it may
  be a stage-1-probed state — the constructions differ); for p ranging over the **840 phase-A level-1 behaviors in phase-A creation
  order**, pay `op(s,p)` and `op(p,s)` for all 12 ops = 24 generic constructions per partner (576 ops); stop on match. Spend:
  156 × 24 = **3,744 constructions = 89,856 ops**. On balanced depth-3 targets this block pays exactly the composite+composite
  (level-1 + level-1) constructions that build the root.
- **Stage 3 — continuation, cap C₃ = 7 partners.** Continue the same sweep at partner positions 157–163; stop on match. Spend:
  7 × 24 = **168 constructions = 4,032 ops**.
- **Total maximum spend = 1,200 + 14,880 + 3,744 + 168 = 19,992 constructions = 479,808 ops**; 8 constructions (192 ops) are
  hard-cap unused (no integer boundary claim). Success stops the shell early; unused budget is not reassigned.
- **Why this is not a restricted action set (A1):** every paid step is a generic `(s1,s2,op)` construction; stage 2/3 pay
  composite+composite constructions and receive ≈20 % of the post-phase-A budget (3,912/18,800 constructions) on every unsolved task;
  the family is non-comb-closed and the shell is incomplete on 6/19 shapes (§2.3); the P1 template probe fails (§3). The shell is a
  declared instance of `PROTO:41–42`'s "generic solver definition (no family template, no grammar-enumerating planner)"; the ranking
  is the learned content.
### 1.5 Costing and accounting contract (freeze in Stage 4)
AC1: 1 op = one primitive applied to one visible example; 1 construction = 24 ops, paid before any behavior of that construction is
observed; per-example lazy screening excluded identically. AC2: atom behaviors background knowledge (240 ops/task), identical all arms.
AC3: equal action set, budget, phase A, shell for all arms; CPU time reported; no wall-clock shortcut. AC4: training compute outside
the 480k eval budget, reported, matched across learned / shuffled / ablated / augmentation controls. AC5: no eval-time
interpreter/verifier calls outside counted constructions; features are exact scalar functions of paid behavior vectors, t, op/atom
identity, size and ρ (annex §6.5); **applying the DSL operator table to construct or estimate an unpaid construction's behavior counts
as a construction and must be paid**; a feature-surrogate audit (§6.5) checks the frozen feature map cannot predict unpaid behavior.
AC6: equal information — same atoms, same 24 examples, no hidden program/shape/depth/index/seed; ρ is search-derived (§4.2).
AC7: per-task wall caps are harness safety only; time-capped tasks reported and handled identically.
### 1.6 Arms (all equal budget/information; shell identical except scorer)
plain (strict size-ordered constructions — **hardness bound only, not primary control**); **random-priority shell (primary
no-ranking control)**; macro-only ablation (stage 1 only; stage 2/3 disabled); plain-batch ablation (size-ordered except a declared
stage-2 block); shuffled-label V; feature-ablated V; exact hand-coded heuristic (formula frozen in §6.5: rank by per-example
equality count with novelty tie-break); learned V (level-conditioned on-path ranking); lookup control (rank by training-behavior
match); oracle (full-information path order; evaluation-only ceiling); template probe P1 (shape-aware, no ranking); B_inv unique and
branching variants; coverage diagnostic O.

## 2. Counting headroom lemmas
### 2.1 Lemma 1 (plain hardness bound) — verified arithmetic, family-shape independent
Levels are atom-level construction counts; phase A creates size 1. Level 1: 1,200 constructions = 28,800 ops; distinct L₁ ≈ 840
(8 commutative ops × 55 unordered atom pairs + 4 non-commutative × 100). Level 2: (10·L₁ + L₁·10)·12 = **201,600 constructions =
4,838,400 ops**; cumulative = **202,800 = 10.14× the 20,000 budget**. Robustness: commutativity pre-canonicalization ⇒ level-2
134,400 (3,225,600 ops), cumulative 135,600 = **6.78×**; syntactic counting ⇒ 288,000, worse; full-domain dedupe costs 256
ops/construction and only increases cost. Every depth-3/4 target has construction size 3/4, so a strict size-ordered searcher must
complete level 2 before paying any size-3 construction; with F2 (§6.4) excluding size-≤2 representations, **plain = 0 (derived)**.
Assumptions disclosed: L₁ = 840 assumes no accidental collisions; the plain=0 conclusion requires L₁ ≥ 79 (since 1,200+240L₁ > 20,000
iff L₁ > 78.3); the ≥4× margin (G1) requires L₁ ≥ 329. L₁ is measured on dev and reported (§6.6).
### 2.2 Lemma 2 (generic-action oracle cost) — derived
The oracle pays the hidden path's constructions directly (no shell): phase A + (L−1) constructions, L = target depth ⇒ depth-3:
1,200+2 = **1,202 constructions = 28,848 ops = 6.01 %**; depth-4: 1,200+3 = **1,203 = 28,872 ops = 6.02 %**; depth-3 balanced:
1,200+1 = 1,201 (6.00 %). This replaces v0.1's batch oracle 8.4/9.6 % (T2) and is *cheaper*: the generic action set does not make the
oracle infeasible. Headroom gap: plain hardness bound 0 vs oracle 1.0 at ≈6 % of budget — ordering information, not compute.
### 2.3 Lemma 3 (shell S2 cost model; one coherent model)
- **Chain-like shapes (12/19)**: the on-path constructions are atom extensions, found by stage-1 probes. Cost = 240·Σ r_l, where r_l
  is the number of stage-1 probes paid until the l-th on-path state is probed (including the successful probe). Stage-1 cap K₁ = 62 ⇒
  **success iff Σ r_l ≤ 62** (L−1 = 2 probes depth-3, 3 probes depth-4). Random-priority floor (uniform-rank sums, conservative):
  depth-3 P ≈ 2.6×10⁻³; depth-4 P ≈ 5.9×10⁻⁵ (see §2.4 pooling).
- **Balanced depth-3 (1/19)**: stage 1 cannot build the root (needs composite+composite). Stage 2/3 affordability = 163/840 =
  **0.194** canonical partner positions; success iff the stage-2 top state is one of the root's two level-1 children **and** the other
  child's phase-A canonical position ≤ 163. Expected random floor ≈ (2/850)·0.194 ≈ 4.6×10⁻⁴.
- **Depth-4 mixed shapes (6/19)**: the shell cannot build a node whose needed children are outside its partner list (level-1 phase-A
  behaviors) after stage 1 ends; a subset may be solvable when the root is `op(level-2 child, level-1 child)` and the level-1 child is
  within 163 positions — the probe simulation (§5) measures per shape. Conservative analytic treatment below assumes 0 for all 6;
  the probe's per-shape report is authoritative for predicted β.
- **Total spend is fixed: 19,992 constructions = 479,808 ops** (1,200 + 14,880 + 3,744 + 168); 8 constructions unused. There is no
  second cost model; v0.1's "Σr ≤ 78" and response's 13,680-con balanced figure are withdrawn (T3). Correction note only: the old
  Σr=78 boundary would have been 19,920 constructions = 478,080 ops (no integer equality; 78.33 bound) — not used in v0.2.
- **Capability set** (declared): chain-like (12/19) + depth-3 balanced (1/19, conditional) + a simulation-determined subset of
  depth-4 mixed (≤6/19). Analytic requirement below uses the conservative 13/19 ceiling (0.684); the probe reports the measured set.
### 2.4 Lemma 4 (joint predicted-β requirement; no marginal gates)
Define predicted β = the fraction of dev tasks on which the frozen S2 cost model succeeds under the arm's measured rankings (simulated,
§5): chain-like iff Σ r_l ≤ 62; balanced/mixed per §2.3. Under the conservative capability set (chain-like 12/19, balanced 1/19,
depth-4 mixed ≈0):
**predicted β ≈ (4/19)·P₃ + (8/19)·P₄ + (1/19)·P_bal**, where P₃/P₄ are the chain-like joint rates (depth-3/4) and
P_bal ≤ p₁·0.194 (p₁ = probability the stage-2 top state is a root child). With P₃=P₄=P and P_bal ≈ 0.02: **β = 0.25 (probe gate)
requires P ≈ 0.39; β = 0.20 (confirmatory target) requires P ≈ 0.31.** Random floors are 2.6×10⁻³ (P₃) and 5.9×10⁻⁵ (P₄): the probe
gate calls for a **≈150×–6,600× lift** over random ranking; pooled random floor ≈6×10⁻⁴ (conservative upper bound; <1 %, G3). This is
the honest demand.
- Lemma 3's cost bound is a *capability/likelihood* statement, not a guarantee: it depends on V's rank distribution measured by the
  probe. No marginal-only statistics are used anywhere (A6 fixed).

## 3. Headroom non-vacuity, template probe, and what is *not* claimed
- **P1 template probe (shape-aware, no ranking; required, measured):** the probe is told the target's shape/grammar (chain
  orientation; or balanced root split) and uses a deterministic lexicographic no-ranking order over generic constructions. Derived
  cost: chain-like level-2 enumeration = 840 level-1 behaviors × 10 atoms × 12 ops = **100,800 constructions = 5.04× budget**;
  balanced level-1 pair enumeration = 840×839 ordered pairs × 12 ops ≈ **8.47M constructions = 423× budget** (≈4.23M = 211× with one
  orientation canonicalized). Expected P1 rate at budget ≈ 0. **Pre-declared: P1 measured ≥ 0.95 ⇒ STOP/rescope.** The measured P1 is
  reported.
- **A probe that supplies the on-path ranking is the oracle ceiling, not a forcedness probe.** H3 = oracle = path order (§2.2). H1
  (root-operator hint) and H2 (root operator + outer atom hint) do not reduce the shell's expansion choice and are expected ≈
  plain/random; they are Stage-4/5 measured diagnostics only, not Stage-2 gates (evidence tag corrected, A16).
- **What v0.2 does not claim:** that the shell is complete; that the family is easy for a generic solver; that the learned rate is
  architecture-independent. The shell is a declared heuristic policy; the learned-vs-random contrast at equal shell/budget is the
  attributed result, and the absolute rate is shell-dependent (claim boundary).

## 4. Learnability premise (C3) — constructed-label self-supervision `[OI]`
### 4.1 Owner acceptance (verbatim, conveyed by the Lead)
> "Owner decision (2026-11-11): the constructed-label self-supervision regime is ACCEPTED for this line, and one bounded Stage-2
> v0.2 redesign is authorized."
**Exact scope recorded:** synthetic tasks constructed by the system from its **own solved depth-2 programs** plus the human-authored
DSL/atoms; labels known by construction (the program is built, so the solution path is known; **no search, no teacher, no oracle
answers, no external data, no pretrained weights**); derived from **training seeds only**, never from evaluation/confirmatory tasks;
**both orientations at every level** (all chain-like shapes and both-side attachments for mixed shapes); disclosed as
*constructed-label*, not as self-search-traced supervision; cannot be cited as evidence of learning.
### 4.2 What is learned: V(b(s), t, ρ), level-conditioned on-path ranking
V is a declared small model (linear/logistic ranker; optional 2-layer MLP of bounded width; std-lib SGD; no pretrained weights) over a
hash-bound feature annex (§6.5): comparisons of the paid behavior b(s) with t (per-example equality count, Hamming match, histogram-bin
agreement), behavior summaries (entropy, distinct values, constant/injective flags), novelty (min Hamming distance to other paid
behaviors), size, root op, atom indicator, and **ρ**. **ρ = outer-probe index** (number of stage-1 probes already paid; known to the
policy from its own search state; stage 2/3 use the value at transition). ρ is leak-free (no hidden depth); the mechanism is renamed
**level-conditioned on-path ranking** and v0.1's "distance-conditioned" name is withdrawn (A10 fixed).
### 4.3 Training signal and the depth ladder
Depth-1 self-solves (≈3,000/seed; ≤28,800 ops each) and depth-2 self-solves (≈150/seed; cap 4.8M ops = 10× eval; expected 2.4M ops,
≈97–99 % solved) give traced on-path labels with ρ = probe index at which the state entered the trace. Constructed-label augmentation
(§4.1) supplies composite k = 2/3-style labels: from each solved depth-2 program P2 (known construction) and atoms, generate
T = op(P2,m), op(m,P2) and depth-4 T = op(op(P2,m),m′), op(m′,op(P2,m)), op(op(m,P2),m′), op(m′,op(m,P2)); all on-path states and ρ
are known by construction (≈3,000 tasks/seed; ≈29k ops/task to materialize the level-1 pool for labels). Transfer crux stated
plainly: the shallow curriculum alone has **no composite ρ=2 labels**; the augmentation exists to supply them; whether V's ranking
transfers to the confirmatory mixed family is **untested** — the §5 probe is the cheap gate, and a probe STOP ends M1.

## 5. Bounded one-shot dev-only signal-feasibility probe (SPECIFIED — NOT RUN)
### 5.1 Purpose and scope
Test the §4 premise: does V rank on-path states well enough for the frozen S2 cost model to reach predicted β ≥ 0.25? One probe; dev
seeds **13001–13003** ("not used as seeds" by any prior line; 13001/13002 appear only as `candidate_index` in `g0d-output`);
confirmatory range (proposed 13101–13103) reserved and untouched; no confirmatory/eval seeds generated or scored. Interpreter
`/opt/homebrew/bin/python3.14` (3.14.7, stdlib only); output `axion-search/dev-probe-output/` (new dir; one JSON + one markdown);
network-free; no retries; wall cap **900 s**; **cap-hit = STOP**; evidence class `dev_diagnostic_not_evidence`; cannot be cited as a
learning result, cannot move any threshold, cannot become a pre-registration outcome.
### 5.2 Fit data (shallower-only; A4 fixed)
Fit V only on dev depth-1/2 self-solves + constructed-label augmentation (§4.3) with a task-index fit/holdout split; hyperparameters
frozen before the probe. Dev depth-3/4 instances are **measurement-only** — never in training, features, or hyperparameter selection.
### 5.3 Measurement: joint predicted β under the frozen S2 (A5/A6 fixed; lead-mandated)
- Data: 3 dev seeds × 60 admissible mixed dev tasks (30 depth-3 + 30 depth-4; F1/F2/F5 admitted for the diagnostic; F3/F4 skipped in
  the probe because their solve-rate checks belong to Stage 4/5 — disclosed proxy).
- For each task: build the phase-A pool; run a deterministic simulation of S2 with V as scorer, using the dev task's known target to
  detect matches (dev compute, diagnostic only). Record success/failure and the dynamic rank distributions of the on-path states
  (Σ r_l measured in the actually-grown pools, not a canonical trajectory).
- **predicted β = fraction of dev tasks where simulated S2 succeeds**, reported per depth, per shape, per seed, and pooled. Also
  computed identically for: random-priority shell, shuffled-label V, feature-ablated V, hand-coded heuristic (§6.5 formula), lookup
  control; plus coverage O (§7).
- Joint statistic only (same tasks, same simulation); depth-4 is carried by the same joint statistic (L = 3); **no marginal-only gate
  and no separate 0.50 depth-4 threshold** (A6 fixed).
### 5.4 Pre-declared probe decision (one-shot, no HOLD, no redesign, no re-probe)
**PROCEED iff all of:** pooled predicted β(V) ≥ **0.25**; per-seed predicted β(V) ≥ **0.15** for all three dev seeds;
β(V) − β(hand-coded heuristic) ≥ **0.10**; β(V) − β(lookup control) ≥ **0.10**; random-priority predicted β < **0.01**;
coverage O < **0.90**; cap not hit. **STOP otherwise.** The decision rule, β = 0.20 confirmatory target, n, frozen data list,
heuristic formula, per-seed/CI/pooling/multiplicity/power rules (below) are fixed in this artifact **before** the probe; the probe
cannot move any threshold; a STOP is a documented negative design result and no v0.3 follows.
### 5.5 Cap, data, throughput assumption, fallback
- Fit: 3 × (3,000 × 28,800 + 150 × 2.4M + ≈3,000 × 29k) ≈ **1.6B counted ops ≈ 470 s** at the prior L1 throughput of ≈3.4M counted
  ops/s. Simulation: 180 tasks × ≤479,808 ops ≈ 86M ops ≈ 25 s; dev-task admission F1/F2/F5 ≈ 180 × ≈5.2M ≈ 0.94G ≈ 276 s. Total
  ≈ **770 s < 900 s** (tight).
- Fallback if measured throughput < 3.0M ops/s: pre-declared reduced variant (depth-2 self-solves 100/seed, augmentation 2,000/seed,
  dev tasks 120) ⇒ ≈600 s; or the owner may pre-declare a 1,800 s cap before the run. No run is authorized by this document.
### 5.6 Statistical rules frozen before the probe (A14 fixed)
n = 3 dev seeds × 60 measured tasks (probe); confirmatory n = 3 seeds × 200 tasks (100 depth-3 + 100 depth-4), admitted and
materialized (see §6.7). Per-seed minimum for PASS ≥ 0.10 in ≥ 2/3 seeds; Wilson 95 % lower bound for pooled learned rate ≥ 0.17
when the point estimate is 0.20 (600 tasks; expected 120 solves; power for a 0.20 vs ≈0.02 effect > 0.99); single primary test
(pooled learned vs shuffled), no multiplicity correction for secondaries; all seeds and arms reported regardless of outcome.

## 6. Family, generator, and filter annex (hash-bound in Stage 4)
### 6.1 Op table (12, frozen human-authored)
`add, sub, mul, xor, and, or, max, min, add_plus_1, sub_plus_3, two_a_plus_b, xor_shift_y` over Z16 (provenance:
`axion-lgs/dsl.py`, human-authored, read-only). 8 commutative / 4 non-commutative; 6 always-first-invertible; no hand-coded inverse
tables are used by any learned arm.
### 6.2 Motif library (8, frozen human-authored)
`add(add1(X,X),X)`, `add(add1(X,X),Y)`, `add(add1(X,Y),Y)`, `add(add1(Y,Y),Y)`, `add(and(X,Y),X)`, `add(and(X,Y),Y)`,
`add(max(X,Y),X)`, `add(max(X,Y),Y)` (provenance `axion-lgs/structured.py`).
### 6.3 Deterministic task draw
task = (seed, index, depth, shape, atoms, ops, example pairs). Deterministic PRNG (Python `random.Random`): structural rng =
`random.Random((seed·1_000_003) ^ (index·9_176) ^ 0x57A2)` selects shape uniformly from the 5 or 14 Catalan shapes, atoms uniformly
with replacement (4 or 5), ops uniformly; data rng = `random.Random((seed·1_000_003) ^ (index·9_176) ^ 0x57DA)` draws 24 example
pairs without replacement via `rng.sample(pairs, 24)` from the 256 Z16² pairs; target values by the frozen interpreter. Candidate
draw = index·1000 + attempt, up to 1,000 attempts/task; no cherry-picking; admission yield and shape/op mix reported.
### 6.4 Filters F1–F5 (generation-time, uncharged to arms; algorithms and budgets)
- **F1 full-domain non-degeneracy:** target's full 256-input behavior ≠ full-domain behavior of any atom-level program with ≤1
  composition (1,200 programs × 256 ops = **307,200 ops/candidate**). Catches constant/single-op targets.
- **F2 24-example shallow representation:** no atom-level program with ≤2 compositions matches t on the 24 examples (complete:
  201,600 size-2 constructions × 24 ops = **4,838,400 ops/candidate**). Rejects all 24-example-representable shallow targets,
  including collapsed chains.
- **F3 brute-composition resistance:** the defined brute arm (iterative known × atom composition, ≤3 rounds, all 12 ops) at **4× gate
  budget = 1,920,000 ops** must not solve (G0c-v2 practice).
- **F4 generic-inversion resistance:** the declared **B_inv** baseline at 4× budget (1,920,000 ops) must not solve. B_inv
  (unique-preimage, two-level, both orientations): per level, 12 ops × 10 atoms × 2 orientations = 240 combos × 384 ops = **92,160
  ops/level**; two levels + phase A = **213,120 ops ≈ 44.4 %** of the gate budget (T4); applies only where the composition has a
  known atom partner, i.e. the chain-like subset (expected ≈29 % of chain-like ≈ **18 % of the mixed family**).
  **Branching/ambiguous-preimage B_inv variant (required evaluated arm):** where per-example preimage sets are non-singleton, branch
  breadth-first over partial child behaviors with a pre-declared cap of **1,024 live partial assignments**, depth ≤ 2 levels, and the
  same 4× budget (1,920,000 ops); combos exceeding the cap are declared unsolved by this baseline. F4 uses this branching variant.
- **F5 grammar hygiene:** generation-time structural rules: reject a node whose two children are the same atom (adjacent repeat);
  reject any target whose admitted full function is independent of one of its inputs (computed on the 256-pair domain); reject
  programs whose full-domain function equals that of a strictly smaller atom-level program (the F1 reading). Cost O(program size +
  256·atoms). There is no open-ended "cancellation list"; these exact rules are frozen in the Stage-4 annex.
- **Residual risk (disclosed):** F2 is exact only for size ≤2; size-3/4 example-level representations are not exhaustively excluded;
  F3/F4 mitigate; measured plain/random rates (S1/S2) are the check; if they exceed bounds the family is redesigned, not admitted.
### 6.5 Feature annex and surrogate rule (AC5; A9 fixed)
Hash-bound list (name, formula, inputs) frozen in Stage 4. Exact primitive features (b = b(s), t = target, length 24): `eq = Σ_i
1[b_i=t_i]`; `ham = Σ_i min(|b_i−t_i|, 16−|b_i−t_i|)`; `histL1 = ½Σ_v |H_b(v)−H_t(v)|` (normalized counts); `ent = −Σ_v p_v log p_v` of
b; `distinct = |{b_i}|`; `const = 1[distinct=1]`; `injective = 1[distinct=24]`; `novel = min Hamming(b, b') over other paid b'`;
`size` (constructions in s); `root_op` (12-way one-hot); `atom = 1[s ∈ A]`; `ρ` (outer-probe index). Each numeric feature additionally
has a declared 10-bin quantized form; the frozen list is the Cartesian set of these 13 names × {raw, quantized} minus declared
redundancies (30–40 entries), formulas and inputs bound by hash. **Prohibited:** applying any op of the DSL table to behavior vectors,
enumerating Z16 value preimages, or any computation whose output estimates an unpaid construction's behavior. **Hand-coded heuristic
H (frozen):** score(s) = `eq(s) − 0.01·novel(s)`, ties broken by phase-A insertion order; no learning, no ρ. **Feature-surrogate
audit:** on held-out dev data, fit a predictor from the frozen feature map to unpaid-construction behavior; if its accuracy exceeds a
pre-declared threshold (e.g. 0.5 on 24-example equality), the feature set is rejected. Static code check: imported op table may only
be used in the paid-construction path (`proto`); audit item in Stage-4 freeze.
### 6.6 Dedupe/collision handling and measured assumptions
Pool dedupe by exact 24-example behavior; a construction that duplicates a seen behavior is paid but not added. L₁ = 840 assumes no
accidental collisions; **measured L₁ is reported on dev**. If L₁ < 79 the plain=0 derivation fails; if L₁ < 329 the G1 ≥4× margin
fails → STOP/redesign. Level-2 cost scales linearly with L₁; measured collision counts per level reported.
### 6.7 Task-set materialization (operational note)
Generation-time filtering costs ≈9M ops/candidate; materializing 600 confirmatory tasks (≈2 attempts each) is ≈11G counted ops
(≈54 min at 3.4M ops/s), so the admitted confirmatory task set is **materialized once in a bounded deterministic generation step,
hash-frozen into the Stage-4 manifest, producing no solve rates and charged to no arm**. If the owner/protocol disallow a
pre-generation step, fallback: 3 seeds × 60 tasks and a declared extended cap; recorded before freeze.

## 7. Attribution vs coverage (A3/behavioral-overlap; unchanged structure, updated)
Behavioral-overlap metric **O**: for each task, evaluate every training program (shallow solutions + augmented programs) on that task's
24 example pairs (training-side CPU, uncharged, declared); O = fraction of tasks whose on-path L₁*/L₂* behaviors both appear among
training-program behaviors. Controls: (i) **lookup control** (rank by "behavior appeared in training", no V) with its predicted β
reported; (ii) smaller-training-set curve N_train ∈ {100, 500, 1,500, 3,000+}; (iii) held-out-composition curriculum (train shallow
programs restricted to a declared op-pair/atom subset disjoint from a pre-declared eval subset; Stage 4 freezes it); (iv) per-task
learned rate stratified by O. **Uninterpretable (pre-declared):** O ≥ 0.90; learned ≈ lookup; gain only in O=1 tasks; gain vanishes
under held-out composition ⇒ no learning-mechanism claim.

## 8. Forcedness / leakage ledger (updated; A1-, constructed-label-, probe-fit-, ρ-rows added)
| # | Shortcut | Excluded or bounded | Residual risk |
|---|---|---|---|
| 1 | Shell as template / A1-by-another-name | Generic action set (§1.3); shell pays composite+composite in stage 2/3 with ≈20 % of post-phase-A budget on every unsolved task (§1.4); family non-comb-closed; shell incomplete on 6/19 shapes (§2.3); P1 fails (§3) | The absolute rate is carried by chain-like shapes (12/19); a fresh reviewer may call the shell's stage-1 concentration MATERIAL/FATAL. Quantified, not dismissed: §11. |
| 2 | Template probe P1 | Specified (§3): shape-aware/no-ranking, expected 0 (5.04×/211–423× budget), threshold ≥0.95 ⇒ STOP; measured report | Shape hints beyond grammar would turn P1 into the oracle; probe definition frozen. |
| 3 | Setup/coverage gate | None; learned state scored as-is; shuffled/random arms may fail | Threshold-free design relies on measured controls. |
| 4 | Filter-guaranteed headroom | F1–F5 are mechanism-agnostic (use fixed declared baselines incl. branching B_inv), never consult the learned arm; plain/random/oracle measured; oracle not in admission | Filter design can bias the family; per-op/shape yield reported. |
| 5 | Example-level shallow representations | F2 exact size ≤2; size-3/4 channel incomplete and disclosed | G0d-v2 residual; S1/S2 measured rates are the check. |
| 6 | Seed reuse | dev 13001–13003 "not used as seeds"; confirmatory 13101–13103 reserved; no prior-line seeds | Ranges recorded before any run (Stage 4). |
| 7 | Target leakage / probe-fit leakage | AC6; no hidden program/shape/depth/index/seed; ρ search-derived; probe generator labels measurement-only; dev depth-3/4 instances measurement-only (never in fit, features, or HP selection) | Code-path audit in Stage 3/4. |
| 8 | Surrogate evaluation | AC5 feature annex + feature-surrogate audit + static check (§6.5); op table only in paid path | Audit-based enforceability is a limitation; Stage-4 freeze item. |
| 9 | Invertibility-confounded gain | Per-op/subset reporting; branching B_inv arm; F4; chain-like-subset disclosure (§6.4) | Branching cap 1,024 bounds but does not eliminate ambiguous-preimage shortcuts. |
| 10 | Constructed-label augmentation | Owner acceptance [OI] verbatim + exact scope (§4.1); both orientations; training-seed only; never eval; O/lookup reported; STOP-8 disjunction (no acceptance ⇒ STOP; acceptance now on record) | Distribution differs from self-search traces; transfer unproven — this is the C3 crux and the probe's job. |
| 11 | Mixed-shape generator bias | All 5+14 Catalan shapes uniform; per-shape reporting; capability set declared (13/19 conservative) | A reviewer may argue the shell/family pairing still concentrates the rate (row 1). |
| 12 | Compute/information mismatch | AC3/AC4; equal budgets/atoms/shell; training compute matched across learned/shuffled/ablated/augmentation controls; CPU reported | Training self-solve and augmentation compute outside eval budget, declared. |
| 13 | Training/eval behavioral overlap | §7 O + lookup/size-curve/held-out-composition controls | Fresh seeds/indices alone insufficient (audit correction). |
| 14 | Multiple comparisons / harking | One confirmatory run; thresholds frozen; all arms reported; one-shot probe; no HOLD→PASS | — |
| 15 | Probe-to-threshold leakage | Decision rule, β, n, data list, heuristic formula fixed in this artifact before probe; probe cannot move thresholds | Reviewer must confirm the freeze ordering. |
| 16 | Hidden `k`/depth leak | Replaced by operational ρ (§4.2); mechanism renamed level-conditioned; depth never passed | ρ is a proxy for level; transfer is the probe's question. |
| 17 | Plain strawman | Plain labeled strict-order hardness bound, not primary control; random-priority shell is primary (§1.6) | — |

## 9. Stop rules (split; each with measurement stage)
### 9.1 Stage-2 gate rules (fire from arithmetic or probe ranking statistics; no solve rates)
- **G0 (definitions):** any frozen definition/lemma refuted by arithmetic, or by probe *rank* statistics (not solve rates) ⇒
  STOP/redesign; no Stage-4 freeze. ("Any lemma refuted" restricted to frozen definitions, A13.)
- **G1 (hardness margin):** level-2 cumulative cost = 1,200 + 240·L₁ ≥ 4× budget; at L₁=840: 202,800 = 10.14× (canonicalized 6.78×);
  requires measured L₁ ≥ 329; else STOP/redesign.
- **G2 (oracle headroom):** generic-action oracle = 1,202/1,203 constructions = 28,848/28,872 ops = **6.0 %** ≤ 25 % of budget.
- **G3 (random floor):** derived pooled random floor ≈6×10⁻⁴ (conservative upper bound) < 1 %; probe-measured random-priority
  predicted β < 0.01.
- **G4 (learnability):** probe joint predicted β ≥ 0.25 pooled and ≥ 0.15 per dev seed (all pre-declared; §5.4).
- **G5 (coverage):** O < 0.90 and lookup predicted β ≤ 0.10 on the probe tasks; else STOP/uninterpretable.
- **G6 (governance):** the constructed-label regime is authorized [OI] (§4.1); if the owner/protocol withdraw it, STOP (no probe,
  no substitute label source).
### 9.2 Stage-4/5 rules (measured solve rates; each measured only after freeze/execution)
- **S1** plain hardness bound measured ≤ 0.05 (sanity only, not the primary result).
- **S2** random-priority shell ≤ 0.02 and shuffled-label V ≤ 0.02.
- **S3** oracle measured ≥ 0.95 (ceiling sanity; structurally 1.0).
- **S4 (primary)** learned pooled ≥ 0.20 with Wilson 95 % LB ≥ 0.17; learned − shuffled ≥ 0.10; learned − random ≥ 0.15; per-seed
  ≥ 0.10 in ≥ 2/3 seeds; FAIL if learned ≤ shuffled + 0.03; HOLD otherwise (no reclassification).
- **S5 (learned content)** learned − hand-coded heuristic ≥ 0.10; lookup control ≤ 0.10; O < 0.90; smaller-training-set curve must
  improve with N (no pure lookup signature).
- **S6 (invertibility/mixed family)** learned rate on non-invertible-root subset ≥ 0.15; branching B_inv ≤ 0.05 on the admitted
  family; per-op/per-shape reported; P1 measured ≤ 0.05. Replication only after PASS, under its own separately frozen registration.

## 10. Protocol completeness and changes from v0.1
### 10.1 Protocol §2 items 1–5 and amendment conditions
| Requirement | Where satisfied |
|---|---|
| §2.1 generic solver + formal op counting | §1.3, §1.5 |
| §2.2 plain/control separation; oracle ≥β; headroom not from family encoding template | §2.1–§2.3, §3, G1–G3 |
| §2.3 learnability obligation (own solved tasks, no target leakage, shared signal) | §4, §5, §7 |
| §2.4 forcedness accounting; template/setup probes specified | §3, §8, P1 and G/S rules |
| §2.5 quantitative failure conditions | §9 |
| Amendment: one bounded dev-only probe; dev seeds only; declared interpreter/cap/output/stop; isolated/network-free/capped; design diagnostic not evidence; outcome only gates proceed/stop | §5.1–§5.6 |
### 10.2 Changes from v0.1 (each A-finding → fix/accept)
| Finding | v0.2 status |
|---|---|
| A1 FATAL | Fixed structurally: generic action set every arm (§1.3); shell S2 policy (§1.4); mixed non-comb-closed family (§1.1); P1 quantified (§3); residual risk quantified (§11). **Still arguable, not certain** — see §11. |
| A2 plain strawman | Fixed: plain relabeled hardness bound; random-priority shell primary (§1.6). |
| A3 augmentation | Fixed: owner acceptance [OI] + exact scope; both orientations; training-seed only; O/lookup; STOP-8 disjunction (§4.1, §8 row 10). |
| A4 probe fit leakage | Fixed: fit shallow+augmentation only; dev depth-3/4 measurement-only (§5.2). |
| A5 canonical trajectory | Fixed: dynamic simulation of S2 pool growth; joint statistic (§5.3). |
| A6 marginal/depth-4 gate | Fixed: one joint predicted-β rule; no marginals; L=3 carried jointly (§2.4, §5.4). |
| A7 ST4 contradiction/redesign/leak | Fixed: one-shot, no HOLD/redesign/re-probe; decision frozen before probe; probe cannot move thresholds (§5.4). |
| A8 B_inv count/branching | Fixed: 213,120 ops ≈44.4 %; chain-like subset ≈18 %; branching variant specified with 1,024 cap as required arm; F4 uses it at 4× (§6.4). |
| A9 AC5 honor system | Fixed: hash-bound feature annex, surrogate audit, static check, freeze item (§6.5); audit-based limitation stated. |
| A10 hidden k | Fixed: ρ = outer-probe index; renamed level-conditioned; depth never passed (§4.2). |
| A11 family/filters under-specified | Fixed: full annex with op table, motifs, draw, F1–F5 algorithms/budgets, dedupe/collisions (§6). |
| A12 template probe missing | Fixed: P1 specified with derived costs and ≥0.95 STOP; oracle-supplying probe identified as ceiling (§3). |
| A13 stop rules | Fixed: G1–G5 (Stage 2) vs S1–S6 (Stage 4/5), each with measurement stage; lemma-refutation rule restricted (§9). |
| A14 power/statistics | Fixed: n, per-seed, CI, pooling, multiplicity, power frozen before probe (§5.6). |
| A15 probe cap | Fixed: 1.6B fit + 0.94G admission + 86M simulation ≈770 s < 900 s at 3.4M ops/s; throughput fallback and cap-hit STOP (§5.5). |
| A16 minor slips | Fixed: no integer boundary claim (§2.3); independence/association wording; H1/H2 tags unmeasured; seed wording; resampled floor dropped in favor of derived floor + measured floor (§5.4). |
| A17 Lemma 1/2 PASS | Accepted: arithmetic retained; no-collision assumption explicit; measured L₁ requirement added (§2.1, §6.6). |
| A18 no-run/evidence PASS | Accepted unchanged (this document is analysis only). |
| A19 learned-content PASS | Accepted with claim-boundary caveat: shell-dependent absolute rate; learned-vs-random is the attribution (§3, §11). |

## 11. Honest assessment `[J]`
- **Most likely fresh-Stage-3 attack (stated, quantified):** the shell's stage-1 atom-block probing concentrates the absolute rate on
  the 12/19 chain-like shapes, and the shell is incomplete on 6/19 mixed depth-4 shapes; a reviewer may call this "A1 by another
  name". The defense is real but arguable: the action set is generic, stage 2/3 pay composite+composite constructions with ≈20 % of
  the post-phase-A budget on every unsolved task, the family is non-comb-closed, the shell is incomplete by construction, P1 fails,
  and learned-vs-random isolates V; the claim boundary says the absolute rate is shell-dependent. I estimate **P(fresh Stage-3
  survival) ≈ 0.35–0.45**; it can fail, and that failure would be a legitimate negative design result.
- **Most likely probe outcome:** given the probe gate implies a chain-like joint rate P(Σr ≤ 62) ≈ 0.39 against random floors of
  2.6×10⁻³ (depth-3) and 5.9×10⁻⁵ (depth-4) — a ≈150×–6,600× lift — and given the C3 composite-label transfer is unproven, my
  estimate is **P(probe PROCEED) ≈ 0.10–0.25**. The design is built so that a probe STOP is clean, cheap, and informative.
- **Eventual non-forced positive:** **≈0.03–0.10** (probe proceed × confirmatory PASS × replication). These are judgments, not
  measurements, and must not be cited as probabilities of success.
- **What v0.2 cannot establish:** that the shell is the fair/only generic solver (it is a declared policy class); that the mixed
  family is representative of anything beyond this synthetic DSL; that constructed-label augmentation transfers; that 600 confirmatory
  tasks have adequate power for small effects (the design targets a large effect); anything about capability, novelty, or efficiency.
- **Failure conditions are pre-declared:** G1–G5/§5.4 (Stage 2), S1–S6 (Stage 4/5), P1 ≥ 0.95, cap hit, O ≥ 0.90, measured L₁ < 329,
  branch-cap invalidation, or any GT/S rule violated ⇒ STOP/negative design result; no threshold movement, no HOLD→PASS, no rescope
  as a template-conditioned demonstration.

## 12. Non-claims
This is a design analysis. It makes no claim about learning, guidance, capability, novelty, efficiency, robustness, language, or
frontier performance. No experiment for this line has been run; no probe, no task generation, no code, no result exists. Any future
run is gated by `PROGRAM-PROTOCOL.md`: fresh independent Stage-3 review of this artifact → Stage-4 frozen pre-registration (including
the materialized task set) → independent design review → one confirmatory execution exactly as frozen.
