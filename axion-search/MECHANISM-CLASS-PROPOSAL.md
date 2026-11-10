# AXION-search — Mechanism-class proposal (Stage 1, v0.2 — integrates independent scout input)

**Status: DRAFT Stage-1 deliverable, 2026-11-10. Design document only — no code, no experiments, no claim.**
Companion: `axion-search/PROGRAM-PROTOCOL.md`. v0.2 integrates the independent `mechanism-scout` input (which materially refined
candidate definitions, the shared frame, and Stage-2 obligations). It is not a pre-registration and authorizes no run.

## 1. What is being proposed

A **self-supervised learned search policy** for a *generic* program-construction searcher, trained only from the system's own solved
easier tasks. The mechanism class must be invertibility-free (no inverse tables, no operator inversion), must not be given the
evaluation template, and must not be guaranteed by any setup/coverage gate. The candidate classes were re-derived under the audit
conditions (context §32) and the project's negative lessons (E2d guidance +0.0000; G0d invertibility trap; L1/L2 architecture-forced;
deep4 realistic self-supervision budget N50≈1000/N90≈2000).

## 2. Shared experimental frame (frozen design intent for all candidates)

**Family.** Frozen human-authored Z₁₆ DSL (12 binary ops, including the 5 truly non-first-invertible ops `mul, and, or, max, min`)
plus the 8 human-authored size-2 motif atoms; depth-3 and depth-4 **mixed-shape** programs; 24 visible examples; a solve is a
24-example behavioral match. Admission filters are mechanism-agnostic (they never consult the learned arm): full-domain
non-degeneracy, brute-resistance at 4× budget, homogeneous target depth where applicable, and 24-example alternative-representation
diagnostics. **No filter-guaranteed headroom** (the G0c C2=1.0 anti-pattern).

**Budget and accounting.** 480,000 elementary ops/task = 20,000 paid constructions; 1 op = one DSL primitive applied to one visible
example (so one construction = 24 ops); identical accounting for every arm. Training compute is reported separately and matched
across the learned and label-shuffled controls. The **accounting contract** must be frozen in Stage 2 and must close the
*surrogate-evaluator loophole*: a learned model may not evaluate the DSL semantics of unpaid constructions. Permitted inference is
limited to declared scalar features of paid behaviors and search state; priority computation is **not** charged to the op budget but
CPU time is reported separately for every arm (no unauditable charging).

**Equal information.** Every arm receives the same 10 precomputed atoms (8 motifs + X, Y); the classic "C0 gets no library" asymmetry
is removed (the audit's C3 finding). An optional withheld-motif ablation can test library generalization as a secondary diagnostic.

**One generic solver.** One frozen budget-counted construction search used by every arm: a paid action builds one candidate
`(state_left, state_right, op)` at 24 ops; the solver may compose **any two pool states with any operator** (not atom-extension-only
— that would silently encode the chain template and repeat G0d v1). No evaluation-time template, no grammar-enumerating planner, no
inverse tables.

**Control ladder (graded, not one binary oracle).** plain size-ordered | random-action | shuffled-label learned | feature-ablated
learned | hand-coded heuristic (no learning) | graded hints H1 = root operator, H2 = root operator + outer atom, H3 = full solution
(eval-only ceiling) | oracle-gap capture. A binary oracle gap is vacuous (E2 lesson); graded hints quantify how much guidance is
enough.

**Audit conditions.** (a) template not given; (b) full 12-op draws with a target of ≥ 40% non-invertible root operators and per-op
reporting; (c) no setup gate on the learned state (scored as-is; shuffled/random arms may fail); (d) fresh dev/confirmatory seeds,
freeze before any confirmatory smoke. **Correction:** fresh seeds and disjoint task indices do **not** prevent behavioral overlap —
depth-1/2 training tasks can be behaviorally identical to eval-target subtrees. A declared behavioral-overlap diagnostic plus a
coverage-matched control are required (see §6).

## 3. M1 (primary) — distance-conditioned on-path value ranking ("self-imitation construction ordering")

- **What is learned:** `V(b(s), b(t), k) → P(state s is on a solution path with k compositions left)`, a small std-lib
  logistic/linear ranker over ~30–40 quantized features of the paid behaviors (target/state match statistics, histograms, novelty,
  size, operators/atoms used, remaining capacity `k`). No pretrained weights, no DSL-surrogate computation.
- **Solver integration:** rank pool states and candidate constructions by `V`; only the top-k candidates are paid. Everything else is
  the frozen generic solver.
- **Training signal (self-supervised):** per seed, self-solve depth-1 and depth-2 tasks with the frozen plain solver at a declared
  training budget; label traced constructions as on-path iff their behavior equals a subtree behavior of the system's *own* found
  solution; `k` = remaining compositions to the root. **Depth-ladder curriculum:** depth-2 traces supply k = 0,1,2 and both atom and
  depth-1 composite states; evaluation at depth 3/4 requires k up to 3–4, i.e. one-to-two composition levels of extrapolation that
  must be *tested*, not assumed.
- **Why it is not architecture-forced:** same generic solver for every arm; the template/mixed-shape grammar is never given; no setup
  or coverage gate; forward-only construction actions; full 12-op family; no inverse tables. A perfect-looking result can fail: if the
  ranking does not transfer, the learned arm must land at the shuffled-label/random level at equal budget.
- **Headroom sketch (Stage 2 must make this rigorous):**
  - *Counting lemma:* plain size order must complete the depth-2 level (≈288,000 constructions = ≈6.9M ops) before reaching depth 3,
    far above the 20,000-construction budget; the depth-1 level alone is ≈1,200 constructions (28,800 ops). A hidden-solution
    construction order builds a depth-3/4 target in 3–4 paid constructions (≈72–96 ops), giving headroom.
  - *Non-vacuity:* random expansion is not 0 — expanding one random depth-1 state with all atoms costs ~240 constructions, and the
    budget permits ~78 such expansions after level 1, so the random baseline is ~6% (needs a pre-declared margin).
  - *Conditional cost lemma:* with on-path ranking precision `p` at a declared cutoff, expected paid constructions ≤ path_len / p; a
    dev-measured precision threshold therefore implies budget sufficiency.
  - *Learnability premise:* the depth-transfer of the ranking is an empirical premise; Stage 2 must exhibit a dev-only
    separation/top-k-precision measurement (§7) or stop.
- **Controls:** full ladder plus `V`-without-`k` ablation (tests the distance-ladder claim), per-op/shape/depth/k reporting, and a
  coverage-matched/held-out-composition control to separate learning from literal subtree coverage.
- **Failure modes / leaks:** labels may be trivial ("bigger/newer is useful" mimics size order → E2d-like null); k=2 composite-state
  transfer is the crux; behavior-hash memorization (feature blacklist); 24-example degeneracy; the surrogate-evaluator loophole;
  invertibility-confounded gains (gain only on first-invertible-root tasks ⇒ negative, not a learning result); behavioral train/eval
  overlap.
- **Negative result (pre-declared in Stage 4):** `V_learned − V_shuffled ≤ +0.03` pooled is FAIL (HOLD in (0.03, 0.10]); a FAIL with
  plain/random ≈ 0 and the graded oracle ≈ 1.0 is an interpretable "depth transfer failed" negative. The design is cheap enough
  (minutes on one CPU) that a clean negative is acceptable and useful.

## 4. Component candidates, controls, and dark horses

- **M3 (learned pruning):** only variant **B1**, the same on-path scorer used as a *pre-construction filter* (a component/ablation of
  M1, not an independent mechanism). Optional **B2** — a bounded Stage-2 feasibility probe of a learned coarse
  equivalence/symmetry reduction — is allowed only if it can exhibit a non-trivial sound learned group; otherwise it is dropped. A
  matched-rate random-prune control is mandatory.
- **M2 (learned subgoal/syntax proposal):** retained **as a control/ablation for M1 only**. Target-independent proposals are learned
  op/macro priors (E2d measured +0.0000 guidance for that), and target-conditioned proposals drift toward inverse-like decomposition
  (the G0d trap) and are confounded with library acquisition (audit C3).
- **M4 (portfolio/restart scheduling):** control/baseline only. Portfolio complementarity cannot create headroom that no generic
  config has; it is diagnostic, not the mechanism.
- **Rejected dark horse:** learned example-order/lazy-verification policy — it optimizes paid-op accounting, not capability.

## 5. Ranking

**Primary: M1 (distance-conditioned on-path ranking).** Only candidate whose headroom proof is constructible and whose
non-forcedness is clean. **M3-B1** as a component/ablation; **M2** and **M4** as controls. Stage 2 is to be written **for M1 only**;
a Stage-2 failure stops the class.

## 6. Stage-2 obligations (what the headroom proof must contain)

1. **Formal solver, family, and accounting contract** — including the surrogate-evaluator rule and the equal-information/equal-capacity
   controls.
2. **Constructive, non-vacuous headroom** — plain/random baselines measured/derived (not asserted), graded oracle hints, and the
   counting/cost lemmas above; no headroom by filter construction.
3. **Learnability/depth-transfer premise** — a pre-declared measurement (AUC/top-k precision ranking shallow states) and the cost-lemma
   threshold it must meet; if it cannot be exhibited, M1 stops at Stage 2 with a negative design result.
4. **Attribution vs coverage** — behavioral-overlap diagnostic and coverage-matched/held-out-composition/smaller-training-set controls
   such that any gain cannot be explained by literal train/eval subtree overlap or by the shared atom library.
5. **Forcedness/leakage ledger** — every shortcut listed and excluded or bounded (template probe, setup gate, example-level shallow
   representations, seed reuse, target leakage, surrogate evaluation, invertibility-confounded gains).
6. **Pre-declared failure thresholds** — minimum oracle gap, maximum shuffled/random rates relative to learned, per-op/shape stability,
   and the exact conditions that would make the Stage-2 result a stop.

## 7. Governance amendment for the learnability premise

PROGRAM-PROTOCOL Stage 2 says "no runs". The learnability/depth-transfer premise cannot be honestly asserted analytically without
smuggling in family construction. **Amendment (2026-11-10, recorded in the protocol and context):** Stage 2 may run **one bounded,
dev-only signal-feasibility probe** — self-solve dev-seed shallow tasks, fit `V`, and measure dev-only AUC/top-k precision — under
these conditions: dev seeds only; no eval/confirmatory seeds touched; declared interpreter/cap/output/stop conditions; disclosed as a
design diagnostic, **not evidence**; its outcome only gates proceed/stop (it cannot be cited as a learning result, cannot move any
threshold, and cannot become a prereg outcome). This is the minimum honest way to test the premise the whole design rests on.

## 8. Hardest open questions for Stage 2 (from the independent scout)

1. **Depth transfer:** can a ranker trained on k = 0,1,2 labels from depth-1/2 traces rank k = 2 composite states and k = 3 states
   above chance without inversion in disguise? If not, M1 stops cleanly.
2. **Non-vacuous and non-forced simultaneously:** plain/random near 0 (with the random-expansion ~6% floor accounted), graded headroom
   not filter-guaranteed, ≥ 40% non-invertible roots, no template/setup gate, and a genuinely generic solver (any two states + any
   op) — possibly forcing mixed-shape tasks and a recount of the 20,000-construction budget.
3. **Attribution:** training on depth-1/2 tasks literally trains on eval-target subtrees; can a gain be distinguished from coverage and
   lookup via the pre-declared coverage-matched/smaller-training-set controls? If not, no positive result can be attributed to a
   learning mechanism.
4. **Accounting:** freeze the surrogate-evaluator contract so the learned arm cannot compute unpaid DSL semantics; report CPU separately
   for all arms.

## 9. Non-claims

This is a design proposal. It makes no claim about learning, guidance, capability, novelty, efficiency, robustness, language, or
frontier performance. No experiment has been run for this line; no result exists. Any future run is gated by the program protocol.
