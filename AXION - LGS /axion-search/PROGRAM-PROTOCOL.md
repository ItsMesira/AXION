# AXION-search — Program protocol: five gated stages for a new mechanism class

**Status: ACTIVE (2026-11-10). Owner decision recorded in project context §36.**
The project question is now: *can we discover a genuinely new learning mechanism that demonstrates non-forced capability under
controlled conditions?* — not frontier superiority. This protocol defines how a candidate mechanism moves from idea to execution.
**No experiment may run before Stage 4 is frozen and Stage 5's independent design review has passed.**

## 0. Non-negotiables inherited from the project record

- The next experiment must **earn its positive result**. No impressive-numbers-but-unestablished-mechanism runs (the BSRN, LGS and
  L1/L2 lesson).
- A positive result is only meaningful if the intended mechanism is **identified**, not just a metric that moved. Architecture-forced
  or setup-guaranteed wins count as failures of the experiment, even when the numbers are perfect.
- The audit conditions for a genuinely non-forced test are binding: (a) evaluation template not given; (b) operator set not the
  hand-coded invertible set; (c) no setup gate that guarantees the solve; (d) fresh seeds. Plus: equal counted budgets, randomized/
  shuffled controls, oracle-gap accounting, no target leakage, dev/confirmatory seed separation.
- Evidence classes stay separate: owner instruction, verified local execution, model-generated proposal, unverified claim. A proposal
  is not approval; a gate pass is not authorization for the next stage's run.

## 1. Stage 1 — Mechanism-class proposal

**Question:** what class of learned mechanism could plausibly solve a search problem *without relying on operator invertibility*, and
why is it not forced by the evaluation architecture?

**Artifact:** `axion-search/MECHANISM-CLASS-PROPOSAL.md` — at least 3 candidate classes, each with: what is learned and how it is
trained self-supervised from the system's own solved easier tasks; the generic solver it guides; why no template/setup gate
guarantees success; a headroom argument sketch; required controls; leakage/failure modes; CPU cost; and what a negative result would
look like. Ends with a ranked recommendation and the open questions Stage 2 must answer.

**Exit criteria:** the proposal names one chosen mechanism class, states the exact hypothesis, and lists the Stage-2 proof
obligations. If no candidate survives a first-principles critique, the line stops here (a negative design result).

**No runs in Stage 1.** Reading prior artifacts and reasoning only.

## 2. Stage 2 — Headroom proof

**Question:** does the chosen mechanism have *mathematical room* to succeed on a family that satisfies the audit constraints?

**Artifact:** `axion-search/HEADROOM-PROOF.md`. Must contain, for a fully specified task family and counted-op budget:

1. **A generic solver definition** (no family template, no grammar-enumerating planner) and a formal op-counting model.
2. **Plain/control separation:** a constructive family where the plain solver's solve rate is provably ≤ α at the budget, and an
   **oracle-guided** version of the solver (using only information the learned policy could in principle possess) achieves ≥ β.
   This is the headroom gap; it must not arise from the family encoding the evaluation template.
3. **Learnability obligation:** an argument (not a promise) for why the ordering signal is learnable from the system's *own* solved
   easier tasks without target leakage — e.g. the features are functions of the current search state and the visible examples, the
   training labels come from successful self-search traces, and the training/evaluation distributions share the signal.
4. **Forcedness accounting:** explicit list of every way the family, solver, or scoring could make success inevitable; why each is
   absent; what the template-probe / setup-gate probes are and how they must behave.
5. **Failure conditions:** quantitative conditions under which the design is abandoned (e.g. oracle gap below a pre-declared floor;
   learnable-signal argument refuted; forcedness probe triggered).

**Exit criteria:** the proof is reviewed by an independent-context critic (Stage 3 can double as this), and either survives or the
design class is revised/stops.

**Amendment (2026-11-10, owner standing approval): bounded dev-only signal-feasibility probe.** The learnability/depth-transfer
premise cannot be honestly asserted analytically without smuggling in family construction. Stage 2 therefore permits **one** bounded,
dev-only probe: self-solve dev-seed shallow tasks, fit the candidate policy, and measure dev-only AUC/top-k precision. Conditions: dev
seeds only (no evaluation/confirmatory seeds generated or scored); declared interpreter, cap, output directory, and stop conditions;
isolated, network-free, time-capped; disclosed as a **design diagnostic, not evidence**; its outcome only gates proceed/stop and may
not be cited as a learning result or used to move any threshold. If the premise cannot be exhibited, Stage 2 ends as a negative design
result. No other runs are permitted in Stage 2.

## 3. Stage 3 — Adversarial review

**Question:** can we break the design before reality does?

**Artifact:** `axion-search/ADVERSARIAL-REVIEW.md`, produced by at least one **independent-context reviewer** (different agent
instance, no shared conversation with the designer) plus the designer's point-by-point response. Attack surface must include:

- architecture-forcedness (does the eval solver/planner mirror the family grammar? does a setup/coverage gate imply success?);
- memorization / target leakage (train-eval overlap, feature side-channels, target-index leakage, seed reuse);
- benchmark exploitation (family sampling artifacts, degeneracies, example-level shallow representations, cherry-picked tasks);
- compute/information mismatch (equal budgets, uncharged work, training compute hidden, oracle knowledge in the learned arm);
- killed alternatives (does the design rely on a hidden hand-coded solver?);
- statistical validity (seed count, decision rule, dev/confirmatory separation, replay determinism).

**Exit criteria:** no unresolved fatal attack. Every material finding is either fixed in the design or explicitly accepted as a
limitation that the claim will not outrun. If a fatal attack survives, the class stops or is redesigned; no Stage 4.

## 4. Stage 4 — Pre-registration (freeze)

**Question:** is the test guaranteed to be honest before we see data?

**Artifact:** `axion-search/<MECH>-PRE-REGISTRATION.md` + freeze manifest with SHA-256 of the prereg, the full harness code, and all
read-only dependencies. It must freeze:

- hypothesis and what would count as the mechanism being demonstrated;
- task family construction (deterministic draw, filters, no template given), arms (plain, randomized/shuffled policy, learned,
  oracle headroom, plus leak controls), equal budget accounting;
- seeds (dev/confirmatory/replication, disjoint from every prior line), metrics, controls, and **explicit PASS/FAIL/HOLD or
  "no-decision" rules with numbers**;
- analysis plan, multiplicity handling, what will be reported regardless of outcome;
- kill criteria; the claim boundary; the non-claims;
- exactly one confirmatory execution (plus a separately frozen replication only if PASS and only if pre-declared).

**Exit criteria:** manifest frozen and verified; prereg hash bound; no code, threshold, family, seed, or metric change afterwards.
Dev smoke (dev seeds only) must happen after the freeze and be disclosed; it cannot move anything frozen.

## 5. Stage 5 — Execution + independent design review gate

**Question:** does the mechanism actually survive contact with data, and does an independent reviewer agree the design earns it?

**Requirements before any run:**
1. Stages 1–4 artifacts exist and are committed.
2. An **independent design review** — an independent-context reviewer who did not write the design — has read the prereg, the
   headroom proof, and the adversarial review, and signed off that the test would discriminate: a positive result would establish the
   intended mechanism and a negative result would count. This review is **not** external/human review; external/human review remains
   a separate, still-absent step if the result is ever promoted.
3. The owner's standing approval covers only bounded local, network-free, time-capped synthetic execution (context §4/§14).

**Execution:** single confirmatory run exactly as frozen, freeze check must pass, then decision per the frozen rule. Negative and
HOLD outcomes are reported and retained; no threshold movement, no HOLD-to-PASS, no rescaling. A replication requires its own frozen
registration and PASS. Any result is `executed_by_invoker_not_independently_reviewed`, single-machine, runtime-unmonitored, until
external review exists.

## 6. Roles and independence

- **Designer** writes Stage-1 proposal, headroom proof, prereg. The designer must not be the only reviewer of their own design.
- **Adversarial reviewer** (Stage 3) and **design reviewer** (Stage 5 gate) are independent-context agents, ideally different
  instances, with no shared conversation with the designer.
- **Owner** decides whether to proceed after Stage 4 and authorizes the execution window (interpreter, cap, output dir, stop
  conditions). The owner's standing approval covers the run envelope, not the scientific claim.
- **Team Lead** records every stage transition in project context; nothing is silently promoted.

## 7. Stop rules

- Any stage can end in a documented negative design result; that is a valid outcome and does not invalidate the project.
- No stage may be skipped; no run may be authorized ahead of Stage 4 freeze + Stage 5 design review.
- If the chosen class proves to be architecture-bound, target-leaking, or headroom-free in Stage 2/3, stop rather than soften the
  test. The failure mode we are explicitly avoiding is another polished number that does not identify a mechanism.
