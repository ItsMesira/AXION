# AXION-search — Stage-2 headroom proof (M1: distance-conditioned on-path ranking)

**Status: DRAFT Stage-2 deliverable (v0.1), 2026-11-10. Analysis only — no code, no runs, no experiments, no claim.** One bounded
dev-only signal-feasibility probe is *specified* in §5.4; it has **not** been executed and must not be run without the protocol/owner
authorization. Companion: `axion-search/MECHANISM-CLASS-PROPOSAL.md` v0.2 (M1 primary, M3-B1 component, M2/M4 controls),
`axion-search/PROGRAM-PROTOCOL.md` (Stage 2 + 2026-11-10 amendment). Not a pre-registration; authorizes nothing. Evidence class:
**[J] analysis/derivation** unless tagged; there is no **[VLE]** here. Numbers marked *(derived)* follow from the definitions.

**Corrections to the v0.2 headroom sketch found while writing this proof (kept as the honest record):**
- **C1 (random floor):** v0.2's "random expansion ~6%" is **withdrawn as an overestimate** — it counts only the first of the *two*
  required on-path expansions and ignores pool growth. Corrected floors: ≈1.1×10^-3 (fixed random priority), ≈1.5×10^-4 (resampled).
  Consequence: non-vacuity must come from the graded ladder (§3.2) and an **absolute** learned-rate floor, not a margin over random.
- **C2 (cost lemma):** "expected paid ≤ path_len/p" is **not a valid bound** for a rank-order policy (`p` there is a rank-cutoff
  probability, not a per-draw hit rate). Replaced by the cutoff Lemma 3 (§4.1).
- **C3 (label class):** the depth-1/2 curriculum contains **no k=2 composite-state labels** — exactly the class eval ranking needs. A
  declared self-composition augmentation is proposed (§5.3); without it M1 is expected to stop.
- **C4 (generic-shortcut baseline):** a hand-coded generic *value-domain inversion* baseline (forward enumeration over Z16; no inverse
  tables) plausibly solves ≈25–30% of unfiltered depth-3 tasks in ≈25% of budget (§2.4) → admission filter F4 is required.
- The plain-unattainability lemma (§2) **survives** scrutiny and is robust to dedupe/canonicalization variants (worst case 6.7× the
  budget); no correction.
## 1. Formal setting
### 1.1 Family sketch (design intent; generator frozen in Stage 4)
Domain Z16; 12 human-authored binary ops (`add, sub, mul, xor, and, or, max, min, add_plus_1, sub_plus_3, two_a_plus_b, xor_shift_y`;
5 truly non-first-invertible); atom library A, |A| = 10 (8 size-2 motifs + X + Y; atom behaviors from the human-authored definitions
are background knowledge, identical for every arm). Task: target behavior t = (t_1..t_24) on 24 visible input pairs. Depth-3 = 4 atom
leaves, 3 uniform-random ops; depth-4 = 5 leaves, 4 ops; **depth-homogeneous shapes only** (every composition combines a composite
with one atom; 4 shapes at depth 3, 8 at depth 4; no composite+composite/balanced shape). Solve = exact match on the 24 examples.
This restriction makes an extend-by-atom policy and a forward-only oracle complete **without inversion**; it is a **disclosed
family-shape restriction** (§7 row 1), not solver knowledge.
Admission filters (mechanism-agnostic; never consult a learned arm): **F1** full-domain non-degeneracy (target's full 256-input
function not representable by a shallow program; G0c-v2 lesson); **F2** no size-≤2 atom-level program matches t on the 24 examples
(exact; 202,800 generation-time constructions, uncharged to eval arms); **F3** brute-composition resistance at 4× gate budget; **F4**
generic-inversion-baseline resistance at 4× budget (§2.4); **F5** grammar hygiene (no repeated/cancelling adjacent atoms; G0c-v1
lesson). Yield and post-filter op/shape mix are reported; no filter uses the learned arm.
### 1.2 The one frozen generic solver
Pool S of paid states; a state is a behavior vector b ∈ Z16^24 (on the 24 examples); initial S = A. **Phase A** (declared policy
primitive, every arm): pay all 10×10 ordered atom-pair constructions × 12 ops = **1,200 constructions = 28,800 ops**; add novel
behaviors (dedupe by 24-example behavior). **The solver's only action:** choose any two states in S and any op, pay **1 construction =
24 ops**, add the novel behavior; success when the paid behavior equals t. **Budget: N = 20,000 constructions = 480,000 elementary ops
per task, every arm.** **Guided-arm batch macro** (hand-coded, identical in *every* guided arm): after phase A, repeat: rank the states
in S, choose a state s, pay E(s) = {op(s,a), op(a,s) : a ∈ A, op ∈ 12} = **240 constructions = 5,760 ops**; stop on match. The batch is
240 ordinary solver actions composed by the policy, not a different solver. After phase A the budget permits
floor((480,000−28,800)/5,760) = **78 batches**. Arms: **plain** = strict size-ordered single constructions (frozen G0c/deep convention;
it also executes phase A as its size-1 level); **random-priority, hand-coded-heuristic, shuffled-label, learned, oracle** = phase A +
batch macro, differing **only** in the state ranking. Control decomposition: plain→random-batch measures the macro;
random/heuristic→learned isolates learned content. The learned artifact is `V(b(s), t, k)` only — no learned library/macros at eval;
M3-B1 (V as a pre-construction filter) is a Stage-5 ablation, not part of this proof.
### 1.3 Accounting contract (freeze in Stage 4)
**AC1:** 1 op = one DSL primitive applied to one visible example; 1 construction = 24 ops, paid **before** any of its behavior is
observed; per-example lazy screening is a different accounting model, excluded identically for all arms. **AC2:** atom behaviors are
background knowledge (240 ops/task), waived identically; the C0-bare/library asymmetry is removed. **AC3:** equal action set, budget,
and phase A for all arms; CPU time reported separately per arm; no time cap used as a search shortcut. **AC4:** training compute
outside the 480k eval budget, reported, matched across learned / label-shuffled / augmentation controls. **AC5 (surrogate-evaluator
rule):** no eval-time interpreter/verifier calls outside counted constructions; a policy feature may compute arbitrary scalar functions
of *paid* behavior vectors and t, **but applying the DSL operator table to construct or estimate an unpaid construction's behavior
counts as a construction and must be paid** (the batch macro does exactly this, visibly); feature list frozen. **AC6:** equal
information: same atoms, same 24 examples; no hidden program/shape/index/seed reaches any arm. **AC7:** per-task wall caps are harness
safety only; time-capped tasks reported and handled identically.
## 2. Counting headroom lemma
### 2.1 Lemma 1 (plain unattainability) — verified, robust *(derived)*
Levels are atom-level construction sizes; phase A creates size 1.
- Level 1: paid 10×10×12 = **1,200 constructions (28,800 ops)**; distinct behaviors **L_1 = 840** (8 commutative ops × 55 unordered
  pairs + 4 non-commutative × 100 = 440 + 400; assuming no accidental collisions).
- Level 2: paid (10×840 + 840×10)×12 = **201,600 constructions = 4,838,400 ops**; cumulative to complete level 2 = **202,800
  constructions = 4,867,200 ops = 10.1× the budget**.
- A strict size-ordered searcher must complete level 2 before paying any size-3 construction; therefore it can never construct a
  depth-3/4 target within N = 20,000 unless the target already matches a size-≤2 program on the 24 examples, which F2 excludes.
  **Plain solve rate = 0 (conditional on F2 completeness).**
- Robustness: (a) commutativity pre-canonicalization before paying → level-2 paid 8×8,400 + 4×16,800 = **134,400 (3,225,600 ops)**,
  still **6.7×** the budget; (b) syntactic (no behavior dedupe) pool → 288,000 paid, worse; (c) full-domain dedupe costs 256
  ops/construction and only increases cost; (d) an interleaved size-3 schedule is a *different* heuristic arm (bounded by §3.1), not
  the plain control. No accounting variant tested here lets plain reach level 3 within budget.
- Residual risk: F2 is exact only for size ≤2; an **undetected size-3-representation channel** remains possible (G0d-v2 lesson).
  Measured plain/random rates on dev/fresh admitted tasks are the check; >0.05 triggers redesign (ST1).
### 2.2 Lemma 2 (path-oracle cost) — derived
Full-information **batch** order (expand L1*, then L2*, …): depth-3 = 1,200 + 2×240 = **1,680 constructions = 40,320 ops (8.4% of
budget)**; depth-4 = 1,200 + 3×240 = 1,920 constructions = 46,080 ops (9.6%). The target is built only by the final on-path expansion,
so success is guaranteed under full information. Full-information **single-construction** order: 3 constructions = 72 ops (depth-3),
4 = 96 (depth-4) — a non-learnable ceiling that bounds the gap, not evidence. Headroom gap (derived): plain 0 vs batch-oracle 1.0 at
≤10% of budget; the gap is **ordering information**, not extra compute.
### 2.3 Non-forcedness of the headroom
No admission filter consults the learned arm; the oracle is not used in admission (F1–F5 use only fixed declared baselines); the
family is drawn by a human-authored generator and no arm gets shape/depth/orientation. The headroom is "room for ranking to help", not
a solve guarantee; it is **vacuous as discrimination** unless a learned ranker captures it (§4, §5) — what Stage 2/3 must test.
### 2.4 CORRECTION C4 — generic inversion shortcut (design consequence: F4)
A hand-coded baseline **B_inv** (no inverse tables, no operator algebra) derives required child behavior by forward enumeration over the
value domain: per 12 ops × 10 atoms × 2 orientations, try all 16 values per example (16 ops/example = 384 ops/combo). Where the
corresponding argument slice is injective on the observed values, the required child behavior is unique; recurse one level, then look
the required level-1 behavior up in the paid level-1 pool. Cost ≈ 1,200 (phase A, 28.8k) + 120×384 (46.08k) + 120×384 (46.08k) +
verification ≈ **121k ops ≈ 25% of budget** *(derived)*. Injectivity holds always for the 6 first-invertible ops and the 7
second-invertible ops; with uniform orientation, P(both outer levels invertible) ≈ 0.29 → **B_inv plausibly solves ≈25–30% of
unfiltered depth-3 tasks at ≈25% of budget**. Design consequence: F4 removes tasks B_inv solves at 4× budget; B_inv is also an
evaluated baseline arm (expected 0 on the admitted family). Residual risk: a branching/ambiguous-preimage B_inv variant is not bounded
by this derivation — Stage-3 attack item; if it solves >5% of admitted tasks, redesign (ST7).
## 3. Random and graded-hint ladder
### 3.1 Random floors (derived; CORRECTION C1)
Necessary condition: a batch policy must expand the true L1*; for a fixed target-independent order P(rank ≤ 78) ≤ 78/840 = **9.3%**
(coarse bound only). Refined two-hit estimate (random fixed priority): ranks r1 ~ U(1,840), then r2 uniform in the growing pool (≈850
+ 160 per expansion; ≤160 novel behaviors/batch); success iff r1 + r2 ≤ 78 → integral estimate ≈ **1.1×10^-3**; resampled random
expansion ≈ **1.5×10^-4**. v0.2's "≈6%" counts only 78/1,200 (first hit) and omits the second required expansion and pool growth:
**withdrawn**. Consequence: random/shuffled arms expected ≈0; a confirmatory PASS needs an **absolute** learned-rate floor (e.g. ≥0.20
pooled) plus oracle-gap capture; the m-ladder supplies non-vacuity.
### 3.2 Graded-hint ladder (definitions; derived boundaries)
- **Information-axis hints (from v0.2): H1** = root operator revealed; **H2** = root operator + outer atom revealed; **H3** = full
  solution revealed. *Derived consequence:* under the batch macro, H1/H2 do not reduce the choice of expansions (the macro pays all ops
  and atoms regardless), so their measured rates are expected ≈ plain/random; H1/H2 are diagnostics, not a non-vacuity gradient.
- **H(m) = the informative ladder:** "the next on-path state is guaranteed within top-m at each level". By Lemma 3, solve iff
  L·m ≤ 78; depth-3 requires **m ≤ 39**, depth-4 **m ≤ 26**. Ladder H(1) > H(5) > H(26/39) > H(78) > random; H(39) is the exact
  sufficiency boundary. A random ranker's top-39 rate among 840 states is 4.6%, so H(39) needs a **≈10× lift** — a concrete,
  non-vacuous target (a binary oracle 0→1 gap was vacuous in E2; the ladder quantifies how much ranking information suffices).
- **Derived vs measured:** plain rate (0 derived; measured as sanity), random floors (derived; measured as control), H3 cost
  (derived), H(m) boundaries (derived), H1/H2 and hand-coded-heuristic rates (measured; no derivation), learned rate (measured; Stage 5
  only — Stage 2 contains only the §5.4 ranking diagnostic, not a solve rate).
## 4. Conditional cost lemma
### 4.1 Lemma 3 (cutoff form; CORRECTION C2)
After phase A let R = 78 batches; let L = 2 (depth-3) or 3 (depth-4) be the number of on-path expansions needed; let r_l be the rank
of the l-th on-path state in the pool when its level is reached under the learned ranking (dynamic re-ranking).
- **If r_l ≤ m_l for all l and Σ_l m_l ≤ 78, the batch policy solves within N** at cost 1,200 + 240·Σm_l constructions ≤ 20,000
  (= 480,000 ops; equality at the boundary). *(derived, immediate)*
- **If P(r_l ≤ m_l) = p_l independently, then P(solve) ≥ Π_l p_l**; with symmetric allocation m = 78/L, ≈ p^L. *(derived under
  independence; the probe reports joint/rank distributions so Stage 4 can check the assumption.)*
- **Worst case / missed on-path state:** if some r_l > m_l the policy keeps paying off-path batches; success is possible only if
  budget remains when the state surfaces, otherwise the task fails at full cost N. Mean op count of guided arms is therefore near
  budget and is not a discriminator (consistent with the E2d `mean_nodes` caveat).
- **Correction:** the v0.2 formula "expected ≤ path_len/p" is invalid here; `p` is a rank-cutoff probability, not a per-draw hit
  rate. The cutoff lemma is the correct obligation.
### 4.2 Implied dev-measured precision target
For a pre-declared confirmatory target β = 0.20 pooled: depth-3 needs p ≥ √0.20 ≈ **0.45**; depth-4 p ≥ 0.20^(1/3) ≈ **0.585** (under
independence). Stage-2 probe rules (§5.4): **proceed iff p̂ ≥ 0.50** at m = 39 (depth-3) and m = 26 (depth-4) on the composite label
classes, plus a learned-vs-hand-coded margin ≥0.10; **stop iff p̂ ≤ 0.20** or the margin fails. These are Stage-2 design gates, not
experiment thresholds; Stage 4 freezes the confirmatory decision rule independently.
## 5. Learnability / depth-transfer premise and the bounded dev-only probe
### 5.1 What is learned
`V(b(s), t, k) → [0,1]`: a declared small model (linear/logistic ranker; optional 2-layer MLP of bounded width — both std-lib SGD, no
pretrained weights) over ≈30–40 declared scalar features: comparisons of b(s) with t (per-example equality count, Hamming match,
histogram-bin agreement), behavior summaries (entropy, distinct values, constant/injective flags), novelty (min Hamming distance to
other paid behaviors), size, root op, atom indicator, and k. No feature applies a DSL operator to unpaid data (AC5).
### 5.2 Trace labels (self-supervised)
Training tasks from the frozen family generator at shallower depth, self-solved by the frozen plain solver at a declared training
budget (outside the eval budget): ≈3,000 depth-1 tasks (≤28,800 ops each) and ≈500 depth-2 tasks (cap 4.8M ops = 10× eval; expected
≈2.4M ops, ≈97–99% solved). For each solved program, traced paid states whose behavior equals a subtree behavior of the system's
**own** found solution are labelled on-path with k = distance to the root; others are off-path. No teacher, oracle answers, or
hand-coded inverses.
### 5.3 Depth-ladder curriculum and the label-class gap (C3)
- Depth-1 traces: k=0 (root), k=1 (atoms). Depth-2 traces: k=0,1,2 for atoms and depth-1 composites, but composites appear **only at
  k=1**; **no composite is ever labelled k=2**. Eval needs composite k=2 (L1*) and composite k=1 (L2*). The state-type transfer at
  k=2 is therefore not guaranteed by the curriculum — it is the crux.
- **Declared self-composition augmentation:** from the self-solved depth-2 programs P2 (known construction) and atoms, form depth-3
  tasks T = op(P2, m) and depth-4 tasks T = op(op(P2, m), m′). Solution path and all k labels are known **by construction** (no
  search), supplying composite k=2/3 labels cheaply (≈3,000–5,000 tasks/seed; label cost dominated by the level-1 pool, ≈29k ops/task).
  Governance: self-generated tasks derived from own solved human-authored-DSL programs; Stage 3 must accept provenance, else the
  no-augmentation variant is used and M1 is expected to stop (ST8).
### 5.4 Bounded dev-only signal-feasibility probe (SPECIFIED — NOT RUN; design diagnostic, NOT evidence)
- **Purpose:** test whether V ranks on-path states well enough for §4.2; an analytic assertion would beg the family-design question.
- **Scope:** one probe. Dev seeds **13001–13003** (proposed fresh range; unused by any prior line; confirmatory range reserved in
  Stage 4 and untouched). No confirmatory/eval seeds generated or scored. Output `axion-search/dev-probe-output/` (new dir; one JSON
  + one short markdown). Interpreter `/opt/homebrew/bin/python3.14` (3.14.7, stdlib only). Wall cap **900 s**; network-free; no
  retries; cap hit = incomplete diagnostic (not a pass). Estimated cost ≈5–8 CPU-minutes.
- **Data / fit:** dev shallow self-solves, dev augmentation, and dev depth-3 instances (F1–F5 admitted). Fit V with a task-index
  split; report the no-augmentation variant.
- **Measurements (per dev seed, pooled):** (i) held-out dev shallow AUC/top-m precision at k=1,2; (ii) **composite-state ranking** — for ≥100 dev depth-3 tasks rank the true L1* (k=2) in the phase-A pool, then canonically expand L1* and rank L2* (k=1); generator labels are **measurement-only**, never passed to V; (iii) hand-coded-heuristic ranks; (iv) no-augmentation V ranks.
- **Pre-declared probe decision (design gate):** PROCEED iff augmented-V ≥0.50 of dev depth-3 tasks have L1* rank ≤39 **and** ≥0.50
  have L2* rank ≤39 **and** V's top-39 rate exceeds the hand-coded heuristic's by ≥0.10. STOP iff either composite rate ≤0.20 or
  V ≤ heuristic. REDESIGN (once) otherwise; record the negative diagnostic if stopped.
- **Status:** `dev_diagnostic_not_evidence`; not citable as a result, cannot move any threshold, cannot become a prereg outcome; it
  gates proceed/stop only. No dev *solve rate* is measured; rank measurements feed the Stage-4 threshold decision via Lemma 3.
## 6. Attribution vs coverage
**Behavioral-overlap metric O:** for each task, evaluate every training program (shallow + augmented) on that task's 24 examples
(training-side CPU, uncharged, declared) and compute the fraction of tasks whose on-path L1*/L2* behaviors both appear among
training-program behaviors. O≈1 → a lookup table could solve; O≈0 → no literal subtree coverage. **Controls:** (i) **table-lookup
policy** — rank states by "behavior appeared in training", no V; learned ≈ lookup ⇒ gain is coverage; (ii) **smaller-training-set
curve** N_train ∈ {100, 500, 1,500, 3,000+} — learning should improve with N; (iii) **held-out-composition curriculum** — train on a
declared op-pair/atom subset disjoint from a pre-declared eval subset (Stage 4 freezes it); (iv) learned rate stratified by O.
**Uninterpretable (pre-declared):** O ≥ 0.90; learned ≈ lookup; gain only in O=1 tasks; gain vanishes under held-out composition.
## 7. Forcedness / leakage ledger
| # | Shortcut | Excluded or bounded | Residual risk |
|---|---|---|---|
| 1 | Template-given / shape-aware solver | Solver action is a generic single construction over any two paid states; batch macro is a declared policy primitive shared by all guided arms; no shape/depth/orientation passed. Template probe (eval-only) reported, not used in admission. | Family is depth-homogeneous (one atom per composition) and the batch policy extends by atoms: a policy prior aligned with family shape. Disclosed; all guided arms share it; learned contrast is V only. Stage-3 attack item. |
| 2 | Setup/coverage gate guarantees solve | None. Learned state scored as-is; no coverage/consistency precondition; shuffled/random arms can fail. | Keep threshold-free in Stage 4; rely on measured controls and the probe gate. |
| 3 | Filter-guaranteed headroom | F1–F5 use only fixed declared baselines (incl. B_inv), never the learned arm; plain/random/oracle rates measured on fresh admitted tasks; oracle not in admission. | Filter design could bias the family; report per-op/shape composition of admitted tasks. |
| 4 | Example-level shallow representations | F2 exact for size ≤2 (complete enumeration); the size-3 channel is incomplete and disclosed. | Undetected size-3 reps (G0d-v2). ST1 uses measured plain/random rates as the check. |
| 5 | Seed reuse | Fresh ranges; dev/confirmatory disjoint; no G0/L1/L2/deep3/deep4 seeds. | Proposed ranges must be recorded before any run (Stage 4). |
| 6 | Target leakage | AC6; hidden program/shape/index/seed not passed to any arm; probe generator labels measurement-only. | Code-path audit needed in Stage 3/4 (feature code could read task-dict fields). |
| 7 | Surrogate evaluation (free DSL semantics) | AC5; V scores only paid states + t; no op application in features; frozen feature list. | Enforceability is audit-based; a reviewer should grep the feature code path. |
| 8 | Invertibility-confounded gain | Per-op subset reporting; require learned−shuffled gain on the non-invertible-root subset; B_inv baseline + F4 filter. | Branching B_inv variant not bounded (§2.4). |
| 9 | Mixed-shape generator bias | Depth-homogeneous shapes only; per-shape balance and reporting; homogeneous DSL depth (G0d-v2 lesson). | Exclusion of balanced/composite+composite shapes is itself a design choice (row 1). |
| 10 | Compute/information mismatch | AC3/AC4; equal budget/atoms/training data; training compute matched across learned/shuffled/augmentation controls; CPU reported. | Training self-solve budget (10× eval) must be justified as training, not eval. |
| 11 | Training/eval behavioral overlap | §6 metric O + lookup/coverage/size-curve controls. | Fresh seeds and disjoint indices alone are insufficient (audit correction); O must be reported. |
| 12 | Multiple comparisons / harking | One confirmatory run; frozen thresholds; all arms reported; probe thresholds pre-declared; no HOLD→PASS. | Probe result must not tune confirmatory thresholds beyond the pre-declared gate. |
| 13 | Probe-to-threshold leakage | Probe is dev-only, non-evidence, gates proceed/stop only; Stage 4 independently freezes the decision rule. | Reviewer must confirm the probe outcome cannot move frozen numbers. |
## 8. Pre-declared Stage-2 stop rules (numeric; design gates, not experiment outcomes)
- **ST1 (hardness):** measured plain or random-priority dev rate > 0.05, or any accepted accounting variant making level-2 cost < 4×
  budget → stop/redesign the family.
- **ST2 (oracle):** batch-oracle cost > 25% of budget or dev oracle rate < 0.95 → stop.
- **ST3 (random floor):** measured random-priority dev rate > 0.10 or random-sampling > 0.02 → stop (no discrimination possible).
- **ST4 (learnability):** probe composite top-39 rate < 0.50 (augmented V) → stop; ≤0.20 → stop; between → one redesign maximum.
- **ST5 (learned content):** V's probe top-39 rate ≤ hand-coded heuristic + 0.10 → stop (macro/heuristic explains the gain).
- **ST6 (coverage):** dev O ≥ 0.90 or the lookup policy matches V → stop/uninterpretable.
- **ST7 (inversion shortcut):** B_inv dev rate on the F4-admitted family > 0.05 → strengthen filter or stop; F4 admission yield < 20%
  → stop.
- **ST8 (label class):** Stage 3 rejects the augmentation provenance and the no-augmentation probe composite rate < 0.20 → stop.
- **ST9 (external):** any lemma refuted in Stage 3 (or a numerical pilot contradicting it) ⇒ stop/redesign; no Stage-4 freeze.
## 9. Open problems and honest assessment [J]
- **What this proof cannot establish:** (i) rank transfer to the confirmatory family (dev-only, canonical trajectory, one machine);
  (ii) that V beats a hand-coded heuristic; (iii) that the depth-homogeneous family restriction is innocent; (iv) filter completeness
  (shallow representations, branching B_inv); (v) statistical sufficiency (3 seeds × 100; ≈60/300 expected); (vi) anything beyond this family.
- **Likeliest failure mode:** no learnable composite-k=2 signal → learned ≈ random-priority ≈ 0.1–0.5% → clean FAIL. Second
  likeliest: learned beats random but is matched by the hand-coded heuristic or the lookup control (mechanism not identified).
- **What an adversarial reviewer should attack first:** (1) the plain baseline and the batch macro are hand-coded choices that could
  flatter the comparison — demand random-priority-batch, macro-only, and plain-batch variants; (2) the C3 label gap and augmentation
  provenance/admissibility; (3) the depth-homogeneous family restriction as covert template; (4) the branching B_inv variant and F4
  completeness; (5) AC5 enforceability; (6) probe→threshold leakage; (7) power/seed count.
- **Probability estimate (judgment, not measurement, not citable):** ≈0.30–0.40 that Stage 2 survives including the probe **if** the
  augmentation is admissible; ≈0.35–0.50 that a confirmatory run PASSes if reached; overall ≈0.10–0.20. With augmentation rejected,
  overall ≈0.02–0.05. A clean probe STOP is itself a valuable, cheap negative design result.
- **What is gained either way:** a formal solver/accounting contract, a robust plain-unattainability lemma, corrected random/cost
  analyses, a concrete precision target (top-39/26 with p ≥ 0.45–0.59), and a decisive, bounded signal-feasibility test.
## 10. Non-claims
This is a design analysis; it makes no claim about learning, guidance, capability, novelty, efficiency, robustness, language, or frontier performance. No experiment for this line has been run; no result exists. Any future run is gated by `PROGRAM-PROTOCOL.md`: Stage 3 adversarial review → Stage 4 frozen pre-registration → Stage 5 independent design review and single confirmatory execution.
