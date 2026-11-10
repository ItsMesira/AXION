# AXION-search — Mechanism-class proposal (Stage 1, v0.1 draft)

**Status: DRAFT Stage-1 deliverable, 2026-11-10. Design document only — no code, no experiments, no claim.**
Companion: `axion-search/PROGRAM-PROTOCOL.md` (five gated stages). This proposal will be revised after an independent mechanism-scout
input and before Stage 2; it is not a pre-registration and authorizes nothing.

## 1. The hypothesis space we are allowed to test

The 2026-11-10 audit conditions are binding: (a) the evaluation template must not be given, (b) the operator set must not be the
hand-coded invertible set, (c) no setup gate may guarantee the solve, (d) fresh seeds. The mechanism must therefore be a **learned
search policy** whose benefit comes from *ordering/pruning/proposing* inside a **generic** solver, trained only from the system's own
solved easier tasks, on a family whose success is not guaranteed by the evaluation architecture.

The target mechanism class is: **self-supervised learned search guidance** — the system solves easier tasks with a generic bounded
searcher, learns from its own successful search traces how to prioritize work, and uses that learned policy to solve harder tasks
where the unguided solver exhausts the same budget. Operator invertibility is irrelevant in this class: nothing needs to be inverted.

## 2. Candidate mechanism classes

### M1 (recommended) — Self-imitation **expansion ordering**

- **What is learned:** a scoring/ranking function `f(state, examples) → priority` over search states (candidate programs/partial
  behaviors), used by a generic best-first/bottom-up searcher. Parameters: small linear/logistic model over interpretable features
  (example-match count, novel-behavior flag, depth/size, operator statistics, partial-consistency, and a behavior-frequency/novelty
  term). No family template, no operator-inversion tables.
- **Training signal (self-supervised):** on a distribution of *easier* tasks solved by the plain bounded searcher, record the search
  trace and label expansions that lie on the found solution path as positives and explored-but-off-path expansions as negatives;
  fit the ranker to reproduce the successful ordering. No teacher, no oracle labels, no target program at eval time.
- **Generic solver:** best-first over the same grammar with the same counted budget; the policy only reorders the open list. It knows
  nothing about the family's composition shape.
- **Why not architecture-forced:** the solver is a generic searcher (no family planner); no template is supplied; no setup/coverage gate
  exists; all 12 operators are legal at every position; success depends on whether the learned ordering transfers to unseen harder
  tasks. A perfect test can fail: if the ordering signal does not transfer, the learned policy ≈ randomized policy at equal budget.
- **Headroom sketch:** construct (in Stage 2) a family of larger programs where the plain size/lexicographic order must enumerate a
  combinatorial prefix before reaching a solution (plain solve rate ≤ α at budget), while an oracle ordering that knows which
  expansions are on a solution path reaches it early (oracle rate ≥ β). The headroom gap is **ordering information**, not extra
  compute or template knowledge. The learning bet is that path-membership is predictable from the cheap features learned from easier
  tasks (shared subgoal statistics across depths).
- **Controls:** plain solver; randomized-priority policy with the same score distribution; shuffled-label policy (same features,
  permuted training labels); feature-ablation policy (remove each feature group); oracle-path policy (headroom ceiling); fixed
  hand-designed heuristic (to show learned content adds beyond a hand-coded rule); equal-feature-access control (random policy gets
  the same features but random weights); equal-budget and equal-training-data controls.
- **Failure modes/leaks:** target leakage through features (features may only use the current candidate, visible examples, and static
  DSL properties); training/eval overlap (fresh seeds and disjoint task indices); family construction accidentally encoding the
  ordering rule (forcedness probe); oracle gap real but unlearnable (learned ≈ random/shuffled); policy overfitting to training depth
  (test at two depths); compute accounting must charge feature/priority computation to the guided arm.
- **CPU cost:** small: tabular/linear ranker over features, online search traces, toy grammar — feasible on one CPU in minutes.
- **Negative result:** learned policy's solve rate is not distinguishable from randomized/shuffled policy at equal budget on fresh
  confirmatory seeds, or the gain disappears when any single feature group is ablated/charged, or a template/setup probe explains the
  gain. Then the class fails and is recorded; no claim.

### M2 — Learned **subgoal proposal**

- **What is learned:** a proposal model that, from visible examples, emits candidate intermediate behaviors/subprograms for a generic
  top-down search to verify; search is generic, proposals are learned from subprograms observed on solution paths of easier self-solved
  tasks.
- **Why different:** no inversion, no template; the learned component narrows the search space by proposing plausible subgoals.
- **Headroom sketch:** oracle proposals reduce branching drastically; plain search must enumerate the same subgoals. Headroom is
  proposal quality.
- **Risks:** proposal space is large and toy training data are small; validating a proposal costs ops; a proposal model over behaviors
  can become a lookup table of the training distribution. Good candidate but harder to make headroom-provable at this scale.

### M3 — Learned **behavior-novelty/utility pruning**

- **What is learned:** a utility/novelty classifier decides which candidate behaviors to keep in a bounded bottom-up frontier (reducing
  waste from low-value expansions); trained from self-search traces (which kept behaviors later appear on solution paths).
- **Why different:** the generic solver is unchanged except for a learned retention policy; no invertibility.
- **Headroom sketch:** on families where most expansions are behaviorally redundant, oracle pruning reaches the solution within budget
  while plain enumeration wastes it.
- **Risks:** dedupe-by-behavior is already a hand-coded baseline; the learned component must beat exact-behavior memoization plus
  simple novelty rules; signal may be too weak to matter at toy scale.

### M4 — Learned **restart/portfolio scheduling**

- **What is learned:** a scheduler chooses search orders/restarts budgets based on task features; trained from self-run outcomes.
- **Why different:** meta-level control, no invertibility.
- **Risks:** likely weak at this scale; learning signal is coarse and noisy; kept only as a control/portfolio baseline, not primary.

## 3. Ranking (pre-scout, to be revised)

1. **M1 self-imitation expansion ordering** — cleanest non-forcedness story (generic solver, ordering-only), cheapest CPU, headroom
   gap is provable as an ordering gap, and its failure is informative (guidance does not transfer). Recommended primary.
2. **M3 learned pruning** — cheap fallback; must beat hand-coded dedupe/novelty baselines.
3. **M2 learned subgoal proposal** — most ambitious; headroom proof harder at toy scale.
4. **M4 portfolio scheduling** — control, not primary.

## 4. Proposed Stage-2 obligations for M1 (what the headroom proof must establish)

1. **Formal generic solver and budget:** define the best-first searcher, the op-counting model (including feature/priority computation),
   and the plain ordering. No family planner, no template.
2. **Constructive headroom family:** a family ℱ (deterministic generator, no template mirroring) and budget B such that
   plain solve rate ≤ α and oracle-path ordering ≥ β, with the gap arising only from ordering.
3. **Learnability argument:** show why path-membership is predictable from the declared features on ℱ, from self-solved easier
   tasks, without target leakage — ideally a constructive sketch: a subgoal-statistics model shared between easy and hard distributions,
   and a demonstration that the ranking is not a target lookup.
4. **Forcedness accounting:** every potential shortcut (template probes, setup gates, example-level shallow representations, seed
   reuse, oracle information in the learned arm) is listed and excluded or bounded; the family/task admission must not guarantee
   success.
5. **Failure thresholds (pre-declared, before any run):** minimum oracle gap, maximum randomized/shuffled-policy rate relative to
   learned, minimum fresh-seed stability, and rejection criteria if the ablated/charged learned arm loses its gain.

## 5. Open questions for the scout / adversarial review

- Is there a family where the success of a *learned* ordering (not just an oracle ordering) is plausible at this scale, without
  smuggling in a hand-designed feature that encodes the solution?
- Can the fixed hand-designed heuristic control be made genuinely equal-information, so that "learned beats random" cannot be
  explained by feature access alone?
- How should feature/priority computation be charged so the guided arm is not silently given more compute?
- Does the M1 design repeat the E2d failure (learned abstractions not guiding search), and what exactly differs? The difference claimed
  here is direct online ordering of expansions trained on successful traces, not a static macro library/prior; this must be shown, not
  assumed.
- What is the smallest non-trivially-forced family where plain search provably fails and a *learned* ordering has a fair chance?

## 6. Non-claims

This is a design proposal. It makes no claim about learning, guidance, capability, novelty, efficiency, robustness, language, or
frontier performance. No experiment has been run for this line; no result exists. Any future run is gated by the program protocol
(headroom proof → adversarial review → frozen preregistration → independent design review → execution).
