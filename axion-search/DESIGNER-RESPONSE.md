# AXION-search — Designer's response to the Stage-3 adversarial review

**Status: DESIGNER RESPONSE v1.0, 2026-11-11. Analysis only — no code, no runs, no probe, no task generation, no git commands; this
is the only file written.** Target: `axion-search/ADVERSARIAL-REVIEW.md` (205 lines; verdict `DOES-NOT-SURVIVE`) and the v0.1
`axion-search/HEADROOM-PROOF.md` (219 lines). Evidence class **[J]** unless tagged. Line references: `P:nn` = HEADROOM-PROOF.md v0.1;
`R:nn` = ADVERSARIAL-REVIEW.md; `S:nn` = MECHANISM-CLASS-PROPOSAL.md v0.2; `PROTO:nn` = PROGRAM-PROTOCOL.md.
No capability, novelty, efficiency, or learning claim follows from this document.

## 0. Bottom line
- **A1 is accepted as FATAL.** The `DOES-NOT-SURVIVE` verdict is accepted; v0.1 cannot go to Stage 4 and no wording patch is offered.
  The guided arms' *realized* action set is atom extension only, the family is that policy's closure, and Stage-1 (`S:33–36`)
  explicitly forbade atom-extension-only; the "policy primitive, not solver knowledge" framing (`P:41–42`) is insufficient (§1).
- **One sub-claim is partially contested** without changing the verdict: A1/R:33's "a P1-like probe would supply the comb shape and
  the on-path ranking and return ≈1.0" conflates a *template probe* with the *oracle*. A correctly specified shape-aware,
  no-ranking template probe fails at budget (derived in §1.2); a shape+answer probe is the oracle ceiling (`P:75–80`), not a
  forcedness test. The missing template probe itself is a real defect (A12 accepted).
- **Recommendation: (b) one bounded Stage-2 v0.2 redesign scope** (§4): mixed-shape family, genuinely generic any-two-state action
  set (no atom-extension-only macro), one-shot probe, statistics frozen before the probe. Honest probabilities: fresh-Stage-3
  survival **≈0.35–0.45** conditional on the constructed-label governance decision; probe PROCEED **≈0.25–0.35**; eventual
  non-forced positive **≈0.10–0.15**. If the owner/protocol decline the constructed-label regime, v0.2 stops at its own STOP-8 and
  M1 is recorded as a negative design result. No thresholds softened; no template-conditioned reframing.
- Findings A2–A16 are accepted (A12 partially); A17–A19 are accepted with caveats. All MATERIAL findings get a concrete v0.2 fix;
  the v0.1 text defects are acknowledged, not re-argued.

## 1. A1 adjudication — FATAL, accepted
### 1.1 Why no defense is available
- The proof's *declared* solver allows "any two states + any op" (`P:36–38`), but the only search any guided arm actually performs is
  phase A plus repeated `E(s) = {op(s,a), op(a,s)}` (`P:40–42`). Declared capability is not realized capability: the guided policy
  never pays a composite+composite construction, so the guided arm's effective action set is atom extension.
- The family is depth-homogeneous by construction (`P:26–29`): every composition combines a composite with one atom. That is exactly
  the closure of the only realized guided action. The batch oracle is complete *because* the family lies in that closure (`P:76–78`);
  with any composite+composite shape the batch oracle cannot build the target at all.
- Stage-1 is explicit: the solver "may compose **any two pool states with any operator** (not atom-extension-only — that would
  silently encode the chain template and repeat G0d v1)" (`S:33–36`). The guided arms violate the parenthetical.
- No template/setup probe is specified anywhere: `P:178` mentions an "eval-only template probe" that exists nowhere, and `P:205`
  concedes the proof cannot establish the restriction is innocent.
- Therefore the absolute headroom, the oracle-completeness claim, and the feasibility of the learnability premise are
  **template-conditioned**; the clean learned-vs-random contrast (A19/R:152–155) does not rescue the absolute result. Accept FATAL.

### 1.2 What a real template/setup probe would measure, and why it fails to solve
A forcedness probe must supply *family/grammar knowledge* but **not** the solution path or its ranking; otherwise it is the oracle.
Define **P1 (shape-aware, no ranking)**: the solver is told the target's shape (a chain-like orientation for chain shapes; the
balanced/root-split form for mixed shapes), may compose the same atoms and generic actions, and uses a deterministic no-ranking order
(lexicographic over candidate constructions).
- Chain-like depth-3 shapes: shape-aware level-2 enumeration = 840 level-1 behaviors × 10 atoms × 12 ops = **100,800 constructions
  = 5.04× the 20,000-construction budget**; level-3 needs more. Expected P1 rate at budget ≈ 0.
- Balanced depth-3: root = op(L1a, L1b); shape-aware enumeration of level-1 pairs = 840×839 ordered pairs ×12 ops ≈ **8.47M
  constructions = 423× budget** (≈4.23M = 211× if one orientation is pre-canonicalized). Expected P1 rate ≈ 0.
- An "oracle-supplying" probe (shape **plus** on-path ranking) returns 1.0 in 1,680 constructions (`P:76–77`) — this is Lemma 2's
  full-information ceiling, not a forcedness probe.
So the reviewer's specific P1≈1.0 sentence is off: shape knowledge alone does not force the solve. **The FATAL stands on the action-set
closure and its alignment with the family**, which is independent of what P1 would measure. The defect that no P1 was specified is
accepted (A12); in v0.2 a real P1 is specified and expected ≈0.

### 1.3 Consequence
v0.1 is dead as a Stage-2 artifact. The counting/accounting core is retained (§4.3); the fix path is a new Stage-2 artifact under
§3/§4, not an edit of v0.1.

## 2. Point-by-point response, A1–A19
Each entry: disposition → argument (with line references) → concrete v0.2 fix or explicitly accepted v0.1 limitation.

### A1 — FATAL — **ACCEPT (full).**
Argument §1.1; partial contest of the P1 characterization §1.2 (no verdict change). **Fix:** §3/§4 new artifact; v0.1 cannot be
patched.

### A2 — MATERIAL — **ACCEPT.**
`P:43` defines plain as strict size order and `P:66–74` derives rate 0 conditional on F2 and on that order; the reviewer is right
that this is a *provable hardness bound*, not a fair primary control, and that "0 vs 1" overstates discrimination (the real floor is
the random-priority arm ≈1.1×10⁻³; `P:96–102`). **Fix (v0.2):** label plain "hardness bound"; make random-priority shell the
primary no-ranking control; add macro-only (stage-1-only) and plain-batch variants as `P:209–212` itself asks; report measured
plain/random rates on the same admitted family; the claim boundary uses the measured floor, never 0.

### A3 — MATERIAL — **ACCEPT.**
Criticisms are correct: the augmentation labels are construction-derived, not self-search-traced (`P:148–152`); `T = op(P2, m)` and
`T = op(op(P2,m),m′)` only attach the new atom on the right, so only the root-right half of the 4/8 chain-like shapes is generated;
ST8 (`P:201`) is a conjunction that can fail to fire; the provenance question is deferred to Stage 3. **Fix (v0.2):** (i) treat a
declared "constructed-label self-supervision" regime as an explicit owner/protocol decision *before* any probe; (ii) generate both
orientations at every level (left/right attachment) so all chain-like shapes appear, and both sides for mixed shapes; (iii) derive
augmentation only from training-seed solves, never from eval tasks; (iv) probe reports O and the lookup control; (v) STOP-8 becomes a
disjunction: no explicit acceptance ⇒ STOP. Without acceptance, M1 is recorded as a negative design result.

### A4 — MATERIAL — **ACCEPT.**
`P:159–160` puts "dev depth-3 instances" in the fit list, contradicting `P:138–143` (shallower-only) and creating a leakage path: V
would interpolate on the eval-depth class. **Fix (v0.2):** fit only depth-1/2 self-solves + augmentation; dev depth-3/4 instances are
measurement-only, never in training, features, or hyperparameter selection; the data list and hyperparameters are frozen before the
probe.

### A5 — MATERIAL — **ACCEPT.**
The probe's "canonically expand L1* then rank L2*" (`P:161`) gives an optimistic rank: in the real shell, L1* surfaces after r1−1
off-path probes that grow the pool, so L2*'s dynamic rank is stochastically worse. **Fix (v0.2):** the probe simulates the shell's
pool growth (dev-only, diagnostic, declared) and measures the conditional rank distribution of L2* (and depth-4 on-path states) given
the realized r_l; the gate uses the dynamic statistic. If that simulation is judged beyond the amendment, gate on a conservative
worst-case bound (rank after r1 worst-case off-path probes) instead.

### A6 — MATERIAL — **ACCEPT.**
Both parts are right: depth-4 needs p ≥ 0.585 but `P:129` gates at 0.50 (0.50³ = 0.125 < 0.20), and the two ≥0.50 marginals in
`P:162–164` can hold on disjoint task subsets while the joint rate is 0. **Fix (v0.2):** replace marginal gates with one joint
statistic computed per dev task from measured ranks: predicted β = fraction of dev tasks on which the frozen shell's cost model
succeeds (chain-like iff Σ r_l ≤ 78; balanced/mixed iff top-1 child + affordable partner sweep). Report per depth and pooled; no
marginal-only gate; the depth-4 requirement is carried by the same joint statistic (L = 3), not a separate 0.50.

### A7 — MATERIAL — **ACCEPT.**
`P:164` ("REDESIGN (once)") contradicts `P:196` (ST4 "<0.50 → stop"), introduces a second design iteration the amendment does not
allow, and `P:166` lets the probe "feed the Stage-4 threshold decision" while `P:190` forbids it. **Fix (v0.2):** one-shot probe, no
redesign; a single pre-declared boundary (PROCEED iff predicted β ≥ 0.25; STOP otherwise, no HOLD, no re-probe); freeze
β/n/shell/decision rule in the v0.2 artifact *before* the probe and have Stage 4 freeze it verbatim; define the hand-coded heuristic
exactly (e.g. rank pool states by per-example equality count with a novelty tie-break, formula frozen); the learned-content margin is
numeric on the same dev tasks (predicted β_learned − β_heuristic ≥ 0.10).

### A8 — MATERIAL — **ACCEPT on arithmetic.**
The count is wrong: 12 ops × 10 atoms × 2 orientations = 240 combos × 384 ops = 92,160 ops per level; two levels = 184,320, plus
phase A 28,800 and verification ≈ **213,120 ops ≈ 44.4 % of the 480,000 budget**, not ≈121k/25 % (`P:89–91`). The 0.29 estimate is
restated: per orientation-uniform level P(invertible slice) = ((6/12) + (7/12))/2 ≈ 0.542; two levels ⇒ 0.293. Applicability is
narrower in a mixed family: B_inv derives a child only when the composition has a known atom partner, so it applies to the chain-like
subset (12/19 shapes) ⇒ expected shortcut rate ≈ 0.29 × 0.63 ≈ **18 %** of the mixed family. **Fix (v0.2):** correct the count;
specify B_inv exactly (unique-preimage, two-level, both orientations) and add the branching/ambiguous-preimage variant as a required
evaluated arm with a pre-declared branching cap; F4 uses the branching variant at 4× budget; replace the arbitrary 5 %/20 % with
derived conditions (require admitted family ≥ 40 % non-invertible-root tasks and report F4 yield; if F4 leaves too few tasks for the
pre-declared power requirement, stop).

### A9 — MATERIAL — **ACCEPT (v0.1 limitation).**
AC5 (`P:53–56`) is an honor system: "arbitrary scalar functions" admits a value-domain inversion or a learned surrogate; the ≈30–40
features are not frozen (`P:134–137`); "root op"/"atom indicator" are not obviously paid-behavior-only. **Fix (v0.2):** hash-bound
feature annex with exact names/formulas/inputs; restrict features to comparisons/statistics of paid behavior vectors and t (no
op-table application, no value-domain enumeration); add a feature-surrogate audit (can the frozen feature map alone predict unpaid
construction behavior above a pre-declared threshold? if so, reject the feature set); static code check plus Stage-4 freeze item.

### A10 — MATERIAL — **ACCEPT.**
`k = distance to the root` (`P:46`, `P:142`) requires knowing the target depth; AC6 (`P:56–57`) forbids hidden shape/depth. **Fix
(v0.2):** define the conditioning variable operationally as ρ = outer-probe index (known to the policy: phase-A is 0, each stage-1
probe increments by one); train V with ρ from own traces/augmented known constructions; at eval ρ is known; rename the mechanism
"level-conditioned on-path ranking"; alternatively (explicit owner decision) declare task depth an allowed task input and add it to
AC6. This must be frozen before the probe. v0.1's "distance-conditioned" name is withdrawn.

### A11 — MATERIAL — **ACCEPT.**
`P:22–34` is a sketch: "shallow" undefined, motifs unlisted, 24-example draw unspecified, "cancelling" undefined, F3/F4 prose only,
and the 840/201,600 counts assume no collisions. **Fix (v0.2):** hash-bound generator annex: exact motif list (the frozen
human-authored LGS library, provenance recorded), 12-op table, deterministic 24-example draw, F1–F5 algorithms and budgets (F1
full-domain non-degeneracy at DSL depth ≤ 2; F2 exact size-≤2 enumeration; F3 defined brute arm at 4× budget; F4 the specified B_inv
at 4× budget; F5 degeneracy conditions), dedupe/collision handling and measured collision count, admission-yield reporting. The
mixed-shape family set is frozen in the same annex (5 depth-3 + 14 depth-4 Catalan shapes).

### A12 — MATERIAL — **PARTIAL: probe missing accepted; P1 characterization contested (see §1.2).**
**Fix (v0.2):** specify P1 (shape-aware, no-ranking) with derived expected outcomes — chain-like 100,800 constructions = 5.04× budget
→ ≈0; balanced ≈4.23–8.47M = 211–423× → ≈0 — plus a pre-declared threshold (≥ 0.95 ⇒ stop/rescope) and a measured report; a probe
that supplies the on-path ranking is the oracle, not a template probe. v0.1 limitation: no probe specified.

### A13 — MATERIAL — **ACCEPT.**
ST1/2/3/6/7 (`P:192–200`) require solve-rate/coverage measurements that Stage 2 does not produce (`P:166`), ST4/ST5 overlap (A7),
ST9 is overbroad. **Fix (v0.2):** split the rules. Stage-2 gate rules G1–G5 (fire from arithmetic/ranking): G1 level-2 cost ≥ 4×
budget margin; G2 oracle cost ≤ 25 % of budget (derived ≈6.0 %); G3 random floor < 1 % (derived 10⁻⁴–10⁻³); G4 probe predicted
β ≥ 0.25 (joint statistic); G5 coverage O < 0.90 from the same dev tasks. Stage-4/5 rules S1–S6 (measured solve rates, per-op
subsets, B_inv/filter yield, learned-vs-shuffled, replication). Each rule carries its measurement stage explicitly; ST9 restricted
to refutation of frozen definitions.

### A14 — MATERIAL — **ACCEPT.**
No pre-declared n, per-seed rule, CI, pooling, multiplicity, or power (`P:162–164`, `P:206(v)`); a 0.50 threshold at n ≈ 300 has
low power at the β-implied 0.45. **Fix (v0.2):** pre-declare n (e.g. dev 3 seeds × 150 depth-3 + 150 depth-4 tasks; confirmatory
same or larger), per-seed minimum (≥ 2/3 seeds in the predicted direction), pooled CI lower bound, single primary test (no
multiplicity), and a power calculation at the β-implied p; freeze the decision rule in the v0.2 artifact before the probe; report all
seeds. v0.1 limitation accepted.

### A15 — MATERIAL — **ACCEPT.**
The cap arithmetic is right: 3×(3,000×28,800 + 500×2.4M + augmentation) ≈ 4.2B counted ops; at the prior L1 throughput
(≈3.4M ops/s) that is ≈1,240 s > 900 s. **Fix (v0.2):** reduce depth-2 self-solves to 100–150/seed (total ≈1.2–1.6B ≈ 350–470 s
at prior throughput) or pre-declare a 1,800 s cap (bounded local, no run in Stage 2); cap-hit = STOP (not "incomplete diagnostic");
a two-stage probe only if pre-declared; re-estimate from measured throughput at Stage 4.

### A16 — MINOR — **ACCEPT.**
Corrections: (i) no integer boundary equality: Σm = 78 gives 1,200 + 18,720 = 19,920 constructions = 478,080 ops (the bound is
78.33); (ii) P(solve) ≥ Πp holds under independence/positive association, not in general — state the assumption or use the joint
statistic; (iii) H1/H2 tagged "measured" (`P:111–113`) with no Stage-2 arm: label unmeasured/Stage-4; (iv) the resampled 1.5×10⁻⁴
needs a stated model and derivation — provide it or drop the number (v0.2 uses the derived fixed-order floor plus a measured
resampled floor); (v) seed wording: "not used as seeds" (13001/13002 appear only as `candidate_index` in `g0d-output`). All accepted.

### A17 — PASS — **ACCEPT with caveat.**
Arithmetic verified. Add explicitly: L₁ = 840 assumes no accidental behavior collisions; the conclusion is robust while
L₁ > (20,000−1,200)/240 = 78.3 (i.e. L₁ ≥ 79; 840 is 10.7× that margin). Report measured L₁ on dev as a sanity number.

### A18 — PASS — **ACCEPT.**
Evidence-class discipline and no-run status confirmed; only the seed wording correction (A16-v) applies.

### A19 — PASS — **ACCEPT with caveat.**
The batch is paid; the learned-vs-random contrast isolates V. The absolute rate is macro/prior-dependent, and v0.1's ledger row 1
(`P:178`) understated that. In v0.2 the claim boundary must state that the attributed result is learned-vs-random at equal shell and
budget, and the absolute rate is shell-dependent.

## 3. The reviewer's key question, answered with arithmetic
Question (R:157–169): if the atom-extension macro is replaced by a genuinely generic any-two-state action per arm on a mixed-shape
family, does (i) plain↔oracle headroom survive, (ii) what is the oracle/batch cost under 20,000 constructions, (iii) is there a
learnable ranking target reachable within a declared probe/cap?
### 3.1 Definitions used for the arithmetic
**Family v0.2 (mixed):** all 5 depth-3 Catalan shapes over 4 atoms (4 chain-like: root split (3,1) or (1,3); 1 balanced: root
(2,2)); all 14 depth-4 Catalan shapes over 5 atoms (8 chain-like: one atom attached per level; 6 with a composite+composite
composition somewhere). Uniform shape draw ⇒ 12/19 chain-like, 7/19 mixed.
**Action set (every arm):** pay one construction (any two paid states, any op) = 24 ops; budget 20,000 constructions = 480,000 ops;
phase A = all atom pairs = 1,200 constructions = 28,800 ops (paid, shared).
**Shell (policy, every guided arm; V is the only difference):** after phase A: (1) stage-1 atom-block probes: for outer states in the
arm's ranking order, pay `E(s)` = 240 constructions (10 atoms × 2 orientations × 12 ops), up to K = 10 probes (2,400 constructions);
(2) stage-2 composite-partner sweep: for the top-1 outer state, pay constructions `(s,p)`,`(p,s)` for p in the 840 non-atom core
states (24 constructions/partner) up to remaining budget; (3) stage 3, if budget remains, stage-2 on the next ranked outer state.
Every construction is a generic action; the shell never restricts the action set, and it does pay composite+composite constructions
in stage 2. Oracle (evaluation-only ceiling) pays the hidden path constructions directly.
### 3.2 (i) Plain↔oracle headroom survives
- Lemma 1 is **family-shape independent**: every depth-3/4 target has construction size 3/4, so any strict size-ordered searcher
  must complete level 2 (201,600 constructions; 10.14× budget; 134,400 = 6.72× with commutativity canonicalization) before paying any
  size-3 construction; F2 removes size-≤2 representations. Plain stays a hardness bound ≈0 (A2 language fix).
- Oracle under the generic action: phase A + (L−1) path constructions, L = target depth: depth-3 = 1,200 + 2 = **1,202 constructions
  = 28,848 ops = 6.01 %**; depth-4 = 1,200 + 3 = **1,203 constructions = 28,872 ops = 6.02 %**. Balanced depth-3 = 1,200 + 1 = 1,201
  (6.0 %). The old batch oracle was 8.4 %/9.6 %; the generic action makes the ceiling *cheaper*, not infeasible. Headroom survives.
### 3.3 (ii) Costs under the 20,000-construction budget
- Chain-like shapes (12/19): the shell's on-path construction is an atom extension, found by the atom block of the ranked outer
  state: cost = 240·Σ r_l; remaining after phase A = 18,800 constructions ⇒ **Σ r_l ≤ 78** (same bound as v0.1). Oracle ranking
  Σ r_l = 2 (depth-3) or 3 (depth-4) ⇒ 480/720 constructions. Random-priority floor: depth-3 ≈1.1×10⁻³ (fixed order)/≈1.5×10⁻⁴
  (resampled); depth-4 ≈1.3×10⁻⁴ (volume of {Σr ≤ 78} for 3 ranks over 840³). Floor is ≈0.
- Balanced depth-3 (1/19): stage 1 cannot solve (root needs two composites). After phase A + 2,400 stage-1: remaining 16,400
  constructions ⇒ affordable partner positions ≤ 683 of 840 (81.3 %); expected partner position 420 ⇒ expected total
  1,200 + 2,400 + 10,080 = **13,680 constructions = 328,320 ops ≈ 68 % of budget**; worst case 23,760 > 20,000, so some fail.
  Success ≈ P(top-1 outer state is a root child) × 0.813.
- Depth-4 mixed shapes with a composite+composite level (6/14): one sweep is affordable only if the top-1 outer state is right and
  the partner is early; two such constructions generally exceed budget ⇒ learned arm expected to fail them; oracle solves them
  (1,203 constructions).
- Pooled arithmetic (uniform 19-shape mix): predicted β = (12/19)·p_chain + (1/19)·p_bal3 + (6/19)·p_mixed4. With
  p_bal3 ≈ 0.813·p₁ and p_mixed4 ≈ q small, β = 0.20 requires p_chain ≈ (0.20 − 0.0426 p₁ − 0.316 q)/0.632. At p₁ = 0.10,
  q = 0.02: **p_chain ≈ 0.30**. So a chain-like joint rate ≈0.30 carries β = 0.20 under this mix; that is the honest requirement.
### 3.4 (iii) Learnable ranking target and the declared probe/cap
- Target: state-level on-path **ranking** (not construction ranking): chain-like requires the joint statistic P(Σ r_l ≤ 78) with
  L = 2/3 on the same dev tasks; balanced/mixed require top-1 outer-state precision p₁ and sweep affordability. Both are computable
  from V's ranks measured on dev tasks, per shape and pooled, under a declared simulation of the shell's pool growth (dynamic ranks,
  A5) — no dev solve rate is measured.
- Probe (one-shot, dev seeds): fit V on depth-1/2 self-solves + augmentation (governance precondition, A3); measure on dev mixed
  depth-3/4 tasks: joint predicted β as above, the dynamic rank distributions, p₁, the hand-coded heuristic's joint β on the same
  tasks, and coverage O. **PROCEED iff predicted β ≥ 0.25; STOP otherwise** (no HOLD, no redesign). Decision rule, β, n, and the
  frozen data list are fixed in the v0.2 artifact *before* the probe; Stage 4 freezes them verbatim.
- Cap: with depth-2 self-solves reduced to 150/seed, the fit cost is 3 × (3,000×28,800 + 150×2.4M + 3,000×29k) ≈ 1.6B counted ops
  ≈ **470 s at the prior L1 throughput (3.4M ops/s) < 900 s**; mixed-task rank measurement adds ≈17M ops (negligible). Reachable.
- Honest answer: the generic action space **does not make the target unlearnable by construction**, and the oracle is *cheaper*
  (6.0 %), not infeasible. But learnability is untested: the k = 2 composite label gap (C3) remains, the chain-like joint requirement
  (predicted β ≥ 0.25 under the frozen mix) is demanding, and my judgment is P(proceed) ≈ 0.25–0.35. If the protocol instead demands
  the *policy itself* rank arbitrary construction triples with no shell, the target becomes top-18,800-of-≈8.7M at level 2 (≈0.22
  percentile; random 0.22 %) and the probe's ranking measurement would evaluate ≈2.6B candidate scores on dev — likely unlearnable
  and beyond the cap. That variant would kill v0.2, and I would then recommend STOP.
### 3.5 What the v0.2 arithmetic does not fix
- The C3 crux is unchanged: without the constructed-label regime there are no k = 2 composite labels, and even with it the transfer
  is unproven; the probe is the cheap gate.
- The shell's stage-1 atom-block probe concentrates the *absolute* rate on the chain-like majority (12/19). A fresh Stage-3 can
  legitimately call this "A1 by another name"; the defense is that the action set is generic, the family is non-comb-closed, stage 2
  pays composite+composite constructions, and the template probe fails. That defense is arguable, not certain (see §4 probability).

## 4. Recommendation: (b) one bounded v0.2 redesign scope
**Recommendation: (b).** The FATAL is structural but the fix is structural too (generic action set + non-comb-closed family), and
PROTO:53–54 explicitly allows "revised/stops"; the one-shot probe is the cheap, protocol-compliant test of the one premise that has
never been tested (C3). This is not a reframing of v0.1 and does not soften any threshold; v0.1 itself stops as `DOES-NOT-SURVIVE`.
### 4.1 Bounded scope (what a v0.2 artifact must contain)
1. Frozen generic solver: action = any two paid states + any op, 24 ops; shell as §3.1 with the atom-block *probe* and composite
   partner sweep, declared for every arm; plain = explicit hardness bound; primary control = random-priority shell; oracle = path
   order; add macro-only (stage-1-only), shuffled-label V, feature-ablated V, and the exact hand-coded heuristic.
2. Mixed-shape family (5 depth-3 + 14 depth-4 Catalan shapes, uniform draw) + hash-bound generator/filters annex (A11) + corrected
   B_inv (A8) and the specified P1 template probe (A12, expected ≈0).
3. Probe rebuilt to A4/A5/A6/A7/A14/A15: fit shallower-only; dynamic joint statistic; one-shot; decision frozen before probe; cap
   and data sizes re-derived; cap-hit = STOP.
4. C3 governance as a precondition: explicit owner/protocol decision on constructed-label self-supervision; both-orientation
   augmentation; training-seed-only derivation; STOP-8 disjunction.
5. Fixed AC5 feature annex and surrogate audit (A9); operational ρ definition replacing hidden k (A10); corrected boundary and
   evidence tags (A16); stop-rule split (A13); pre-declared power/per-seed/CI rules (A14).
6. A fresh Stage-3 review of v0.2 (independent instance) **before** the probe is authorized; the probe cannot move thresholds; a
   probe STOP or a fresh-Stage-3 FATAL ends M1 with a documented negative design result and no redesign.
### 4.2 Honest probability [J]
- Fresh-Stage-3 survival of v0.2: **≈0.35–0.45**, conditional on the constructed-label regime being accepted (a fresh reviewer may
  rate the shell's chain-like concentration MATERIAL or FATAL; the arithmetic in §3 is my defense, not a guarantee).
- Probe PROCEED: **≈0.25–0.35** (C3 label gap and the demanding chain-like joint statistic).
- Eventual non-forced positive: **≈0.10–0.15** (probe→confirmatory transfer, plus independent replication); **≈0** if the
  constructed-label regime is refused (v0.2 stops at STOP-8 without a probe).
### 4.3 What is retained either way
- Counting/accounting core: Lemma 1 (1,200/28,800; 840; 201,600/4,838,400; 202,800 = 10.14×; 134,400 = 6.72×) and its robustness;
  Lemma 2's path-oracle cost arithmetic (and the generic-action update 1,202–1,203 constructions = 6.0 %); phase-A/construction
  accounting; the 78-probe/240-construction budgets.
- C1 correction: two-hit random floor ≈1.1×10⁻³/1.5×10⁻⁴; "oracle gap" must be graded.
- C2 correction: rank-cutoff Lemma 3 (Σm ≤ 78; m = 39/26; ≈10× lift) replacing "path_len/p".
- C4/B_inv corrected: ≈213k ops ≈44.4 % of budget; applies ≈18 % of a mixed family; F4 required and specified.
- Design lessons: headroom must not live in the solver's action-set closure; a template/setup probe must be specified and derived in
  Stage 2, not mentioned in a ledger; constructed-label self-supervision is a governance decision; a probe must use joint dynamic
  statistics and a frozen one-shot rule; hidden conditioning variables (k/depth) are leaks.
- Negative design result (if M1 stops): "M1's headroom was macro/template-conditioned; its central k = 2 composite ranking premise
  was never tested in an admissible design; the generic-action v0.2 scope is technically definable (oracle 6.0 %, chain-like
  Σr ≤ 78, probe ≈470 s) but the probability of an eventual non-forced positive was estimated ≈0.10–0.15, and the constructed-label
  regime was not authorized." No capability/learning claim.
## 5. Non-claims
This is a design-response analysis. It makes no claim about learning, guidance, capability, novelty, efficiency, robustness,
language, or frontier performance. No experiment for this line has been run; no result exists; no probe has been executed. Any future
run remains gated by `PROGRAM-PROTOCOL.md` (fresh Stage 3 → Stage 4 frozen pre-registration → Stage 5 independent design review).
