# AXION Engineering Decisions: Architecture, Benchmarks, and Controls

**Document Status:** Architectural decision record, 2026-11-09. Historical ADR-001/ADR-002 observations are not re-run or verified by this package. ADR-007 records the executed screening result and the retirement of BSRN-Joint as lead candidate; ADR-008 records the AXION-LGS E1 negative result and the closure of the lightweight LGS direction; ADR-009–ADR-015 record the structured-skill transfer screens, E2c/E2d, the AXION-deep G0c/L1/L2 line, and the 2026-11-10 independent-review correction (ADR-015 is authoritative on the corrected boundary). ADR-016 records the deep4 descriptive data-efficiency curve; ADR-017 closes the G0d non-forced design line for the tabular mechanism; ADR-018 records the AXION-search Stage-3 rejection of M1 v0.1 and the owner-authorized bounded v0.2 redesign. Repository handoff (2026-11-10): the full local snapshot is committed at `5b42abd` (branch `main`), with subsequent handoff commits; the owner publishes to `origin/main` as they choose (verify the current remote with `git ls-remote`; local commits may be unpushed); `uncommitted` wording inside an individual ADR records its decision-time state.  
**Decisions Covered:** ADR-001 through ADR-019.

---

## ADR-001: Retirement of KRΔ as Primary Lead
- **Context:** The initial prototype investigated KRΔ (Key-Routed Delta Memory), utilizing learned `ASSIGN` and `NO-OP` state updates.
- **Evaluation:** KRΔ achieved high accuracy, but empirical analysis revealed that `ASSIGN`/`NO-OP` memory updates admit a trivial exact deterministic dictionary solution requiring zero gradient updates. Furthermore, scalar operation counting showed substantial overlap with existing gated delta memory architectures.
- **Decision:** KRΔ is retired as the primary AXION engine lead. It is preserved strictly as a historical control.

---

## ADR-002: Rejection of VPR (Verified Patch Reuse) Scale-up
- **Context:** Gemini and Astra proposed VPR, a counterexample-guided program-repair controller operating over a small finite DSL.
- **Evaluation:** In local benchmark runs, VPR failed its pre-declared pass rule in one seed. More critically, an exact bounded enumerator achieved equal or superior test completion in roughly one-sixth the runtime (0.010 s vs. 0.059 s/seed).
- **Decision:** Do not scale VPR. Bounded program repair over synthetic DSLs does not represent the owner-valued from-scratch learning engine target.

---

## ADR-003: Adoption of BSRN-Joint Screening Benchmark
- **Context:** AXION requires a falsifiable prototype to test capability acquisition and compositional transfer across distinct task families without pretrained weights.
- **Decision:** Adopt the Bilinear Skill-Routing Network (BSRN-Joint) on a controlled modular arithmetic domain ($\mathbb{Z}_8$, 6 primitives, 4 graph templates). BSRN provides explicit representation capacity to isolate 2-argument discrete primitives and recombine them across 12 held-out operator pairs.
- **Scope Limit:** BSRN is adopted as a screening mechanism, not as the final AXION foundation.

---

## ADR-004: Purge of Unmatched "Scratch MT_MLP / MT_Transformer" Baselines
- **Context:** Early drafts included `MT_MLP` and `MT_Transformer` baselines.
- **Audit Finding:** Code inspection revealed that both keys executed the exact same untrained, task-specific linear readout with zero Phase 1 training. They were not genuine MLP or Transformer implementations, lacked structural information matching, and created a misleading impression of superiority.
- **Decision:** Completely remove `MT_MLP`, `MT_Transformer`, `Scratch_MT_MLP`, and `Scratch_MT_Transformer` from the primary model-key sets, results template model keys, protocol claims, and evaluator expectations. They appear only in the template/config `removed_models` provenance note, never as evaluated models. Baselines must be genuine, information-matched systems.

---

## ADR-005: Enforcement of Matched-Schedule Framing (Removal of `ops_ratio = 1.00`)
- **Context:** Earlier reports asserted `ops_ratio = 1.00 by construction` based on equal optimizer step counts between BSRN and AMSR, and used this to claim compute-to-capability efficiency.
- **Audit Finding:** Equal optimizer step counts do not imply equal compute. BSRN evaluates 3,360 parameters; AMSR evaluates 1,056 parameters. Their internal contraction dimensions and arithmetic graphs differ.
- **Decision:**
  1. Retract all claims of `ops_ratio = 1.00`.
  2. Reframe the benchmark strictly as a **matched-schedule** comparison (400 Phase 1 updates, 120 Phase 2 updates/task).
  3. Treat all step counters and wall-clock times as implementation-specific descriptive metrics.
  4. Remove compute-to-capability gates from the decision criteria.

---

## ADR-006: Inclusion of Exact Symbolic Oracle as an Anchor
- **Context:** Continuous neural relaxations of discrete tasks risk massive computational inefficiency compared to exact combinatorial search.
- **Decision:** Include `Exact_Symbolic_Oracle` as a mandatory non-learned control. The symbolic solver tests whether continuous modular learning is even competitive with bounded discrete search over the candidate hypothesis space. BSRN must finish within 0.15 accuracy of the symbolic oracle (Gate C6) to be considered viable.

---

## ADR-007: Retirement of BSRN-Joint as Lead Candidate

- **Context:** After a bounded preflight passed, the clean-room BSRN-Joint vs. AMSR-Joint screening package executed once inside its frozen protocol (`axion-bsrn-screen/0.2-learning`; seeds 101/102/103; 400 Phase-1 updates; 120 Phase-2 support-only updates per task). The evaluator verdict was **FAIL** under the frozen rules.
- **Executed result (verified local execution; invoker-run, not independently reviewed):** all capability, margin, oracle-gap, and oracle-DAG gates passed — BSRN query accuracy mean 0.9095 vs AMSR 0.3512 (mean margin 0.5583; per-seed margins 0.5137 / 0.4985 / 0.6626), symbolic-oracle gap 0.0905 (oracle mean 1.0000), oracle-DAG vs BSRN −0.00027. The FAIL is localized to primitive recovery: 14 of 18 seed×skill tables matched (4 / 4 / 6; fraction mean 0.7778, min seed 0.6667, entry accuracy mean 0.9175) versus the frozen C5 realizable mean cutoff 17/18 and H5 realizable mean cutoff 15/18. A same-machine deterministic rerun reproduced the numeric payload exactly, and a same-artifact audit reconfirmed the verdict with no material numerical or schema discrepancy.
- **Decision:** Retire BSRN-Joint as the lead candidate. Keep the implementation, protocol, executed payload, determinism rerun, audit, and external-review packet as exploratory/control evidence. Do not scale. Do not change the frozen C5/H5 thresholds after seeing the result. No further BSRN-Joint runs are authorized unless the owner approves a newly and explicitly pre-registered follow-up.
- **Interpretation (screening only):** the run suggests held-out capability transfer can occur without exact one-to-one table recovery in two of three seeds — a capability/recovery dissociation. That is a property of this bounded synthetic screen; it is not evidence of general capability, novelty, or compute efficiency, and it does not justify rescuing the pre-registered PASS claim.
- **Evidence paths:** `benchmark-output/screen-20261109T081359Z.json` (payload), `benchmark-output/screen-20261109T081359Z-evaluation.json` (verdict), `benchmark-output/run-metadata-20261109T081359Z.json`, `benchmark-output/repro-20261109T101508Z/` (determinism rerun), `benchmark-output/audit-20261109T102344Z.json` (same-artifact audit), `benchmark-output/review-packet/` (external-review packet). Recorded in the project context file §23–§24.

---

## ADR-008: Lightweight LGS Direction Closed After E1 FAIL

- **Context:** The AXION-LGS plan proposed a library-growing search engine. Before any engine work, the G0 admissibility gate passed on the frozen task family (bounded enumeration 0.227, random 0.113, trivial 0.080; sanity passed). Phase-1 screen E1 then tested the lightweight version of the LGS hypothesis: a learned operator-order prior plus a macro library extracted from the system's own self-solved tasks, guiding bounded enumeration at an equal counted budget (20,000 created nodes/task; 3 seeds × 200 fresh eval tasks × 4 conditions).
- **Executed result (verified local execution; invoker-run):** E1 **FAIL**. Pooled solve rates: C0 plain 0.2150, C1 prior-only 0.2150, C2 macros-only 0.2167, C3 prior+macros 0.2167; C3−C0 = +0.0017, below the pre-registered +0.03 FAIL cutoff. Harness sanity passed (10/10); all frozen code hashes matched; 47.1 s. Report: `phase1-output/phase1-e1-20261109T134506Z.json`.
- **Diagnosis:** the random depth-6 program family is hard for bounded search but provides little **learnable, reusable structure**: same-difficulty training tasks are only ~24% solvable, the self-solved programs share few transferable patterns, and the extracted macros rarely recur in fresh random targets; operator ordering cannot overcome the behavior-space explosion within the fixed budget. G0 tested hardness only, not learnability.
- **Decision:** close the lightweight LGS direction **as specified**; do not build a heavier neural-policy version on this evidence; do not move thresholds after the result. Any continuation requires a redesigned task family with structured, reusable sub-skills, a new hardness gate **including a learnability check** (G0b), and a new pre-registration before any run.
- **Interpretation (screening only):** a legitimate negative result for one lightweight self-learning mechanism on one synthetic family. It is not evidence that learned guidance can never help, not evidence about AXION's broader ambition, and not a capability or frontier comparison. No threshold was changed and no scale-up follows.
- **Evidence paths:** `axion-lgs/PHASE1-SCREEN-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase1.json`, `phase1-output/phase1-e1-20261109T134506Z.json`, `phase1-output/phase1-e1-20261109T134414Z.json` (non-confirmatory dev smoke), `phase0-output/phase0-gate-20261109T134129Z.json` (G0 pass). Recorded in the project context file §25.

---

## ADR-009: Structured-Skill Transfer Screen (E2) Passed and Replicated — Narrow Evidence Only

- **Context:** E1 (ADR-008) failed on a random-program family that was hard but not learnable/reusable. The family was redesigned around an explicit reusable-skill hypothesis: 8 human-authored, non-degenerate size-2 motifs; training on self-solved *isolated* motif tasks; evaluation on held-out motif-**pair** compositions at an equal 20,000-created-node budget. A new gate G0b required both hardness (plain search ≤ 0.50) and a learnability ceiling (oracle motif library ≥ 0.80) before E2.
- **Executed result (verified local execution; invoker-run, single machine):** G0b passed (plain 0.275, oracle ceiling 1.000; 600 eval tasks). E2 PASS: pooled rates C0 plain **0.275**, C1 prior-only **0.275**, C2 macros-only **1.000**, C3 prior+macros **1.000** — gain **+0.725**; every seed recovered all 8 motif functions from its own solved training tasks. **E2b replication PASS on fresh seeds 9101–9103:** C0 0.300, C1 0.300, C2 1.000, C3 1.000 — gain **+0.700**. Frozen code hashes matched in both runs; no thresholds were moved. Reports: `phase2-output/phase2-g0b-e2-20261109T141741Z.json`, `phase2-output/phase2-g0b-e2-20261109T141903Z.json`; pre-registrations: `axion-lgs/PHASE2-PRE-REGISTRATION.md`, `axion-lgs/PHASE2B-REPLICATION-PRE-REGISTRATION.md`.
- **Decision:** retain E2/E2b as **narrow positive mechanism evidence** (self-solved easy tasks → function-keyed macro library → transfer to held-out compositions at equal search budget; the learned macro/reuse library drives the gain — the operator-order prior alone does nothing). Do **not** claim general capability, novelty, efficiency, or any frontier comparison, and make no “better than Claude/ChatGPT” claim. The result is conditioned on a curated motif library and an isolating curriculum (the human design supplies the reusable structure; the system does not discover motifs from uncurated data). No scaling; no threshold movement.
- **Next:** designated independent review/replication of the E2+E2b artifacts; only then, if desired, pre-register a harder transfer hypothesis (learn motifs from composed tasks, or held-out motif sets) before any further run. No further BSRN or LGS run is authorized by this ADR.
- **Evidence paths:** both phase-2 reports, both pre-registrations/manifests, the frozen `axion-lgs/` code (engine v0.2.2), and the project context §25.

---

## ADR-010: E2 Claim Narrowed by Independent-Context Audit; E2c Composition-Only Transfer = HOLD

### Context

ADR-009 retained E2/E2b as narrow positive mechanism evidence and deferred any broad statement until designated independent review. On 2026-11-10, three fresh-context reviewers (same model family, no shared conversation context; read-only audits + isolated same-machine re-execution) audited the frozen E2/E2b artifacts in parallel. No fatal validity defect was found, but the audit materially narrows what E2/E2b may support. E2c was then written, frozen, and executed as the pre-registered harder transfer test that removes E2's human-designed isolating curriculum.

### Audit outcome (verified reviewer execution; independent-context model review, not external/human review)

- **Freeze/metrics audit: FREEZE-VALID.** Hash chain, thresholds, decision arithmetic (E2 gain +0.725; E2b +0.700), equal budgets, and report integrity all reproduced. Minor reporting defects only: `family.example_count` recorded 10 while tasks used 24 (metadata-only); pseudocount omitted from snapshot; stale comments; E2b report does not self-attest its replication runner/pre-registration/manifest.
- **Validity audit: VALID-WITH-CONCERNS.** No leakage, oracle path, eval-on-train, or metric artifact; the learned library is genuinely search-derived. But the 1.000 outcome is **structurally forced** once the 8 motif functions are recovered (the reuse pass exhaustively composes atom pairs, which is the eval grammar), so E2 is a **mechanism demonstration, not a discriminating transfer test**, and E2b cannot fail and adds little statistical information. The oracle-gap clause is vacuous (oracle ceiling forced to 1.000). The E2 pre-registration was frozen after a dev PASS smoke on the same confirmatory seeds (partially observed pre-freeze; disclosed in PHASE2 §10).
- **Re-execution: REPRODUCED-WITH-DIVERGENCE.** E2b reproduced exactly (158/158 payload fields). E2 reproduced 157/158: one `mean_nodes` cell differed by −1.22 % under heavy exogenous machine load, because the engine's 2.0 s/task wall-clock cap overlaps the 20,000-node budget; no solve rate, count, gain, or decision diverged. `mean_nodes` is descriptive and load-sensitive; not a comparable budget statistic.

Full record: `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`.

### Executed E2c result (verified local execution; invoker-run, single machine)

- New files only: `axion-lgs/PHASE2C-PRE-REGISTRATION.md`, `phase2c_config.py`, `phase2c_experiment.py`, `manifest-phase2c.json`; frozen E2/E2b files untouched (hashes rechecked). Fresh seeds 9201–9203; **composition-only curriculum** (200 train tasks/seed of `op_root(motif_i, motif_j)` over the 43 TRAIN motif pairs; no isolated-motif task anywhere); same family, engine v0.2.2, budgets, 2 expert rounds, four conditions, and decision thresholds as E2; 200 held-out-pair eval tasks/seed; runtime freeze check passed (8/8 files + pre-registration hash match); 358.6 s; `dev_mode: false`.
- **G0b passed:** plain 0.290 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80.
- **E2c: HOLD/inconclusive** (no claim per the frozen rule): C0 plain **0.290**, C1 prior-only **0.290**, C2 macros-only **0.3767**, C3 prior+macros **0.3767** → gain **+0.0867** (PASS needs ≥ +0.15; FAIL if ≤ +0.05 → HOLD). Per-seed C3: 0.345 / 0.345 / 0.440 (C0: 0.245 / 0.335 / 0.290). Operator-order prior again added nothing.
- **Pre-registered diagnostic (explanatory only):** the learned library recovered only **4 of the 8** latent motif functions pooled ({1,4,5,7}; per seed {5,7}, {1}, {1,4,5}); all learned macros were true motif functions (no spurious macros). Composition-only self-training solved 84 / 93 / 111 of 200 train tasks over 2 rounds but exposed only a subset of the reusable sub-skills. The bottleneck is **acquisition from composed tasks**, not the reuse step; the partial library still transferred measurably (+0.0867), consistent with reuse working for the sub-skills actually recovered.
- Report: `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`.

### Decision

1. **Narrow the E2/E2b claim** to the audited boundary: a mechanism demonstration under a human-designed isolating curriculum, not evidence of uncertainty-bearing transfer. E2b is a determinism/robustness replication of a forced pipeline, not additional evidence of transfer.
2. Record **E2c = HOLD** as the pre-registered answer to "can the isolating curriculum be removed?": composition-only self-training was **insufficient** to bootstrap the full reusable library in this family, though it produced a partial, above-FAIL-floor transfer signal. The isolating curriculum is therefore **load-bearing (partially)** for E2's 8/8 recovery. No claim beyond that.
3. **No threshold movement, no scaling, no reclassification of HOLD as PASS**, and no further LGS run without a new pre-registration that is frozen **before** any dev smoke on its confirmatory seeds and designs evaluation **outside the reuse pass's exact hypothesis class** (e.g. deeper/other compositions, held-out motif sets, or a reuse-pass ablation).
4. The designated external/human independent review remains **absent**; the 2026-11-10 audits are independent-context model review plus same-machine re-execution only.

### Evidence paths

`phase2-output/phase2-g0b-e2-20261109T141741Z.json`, `phase2-output/phase2-g0b-e2-20261109T141903Z.json`, `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`, `axion-lgs/PHASE2C-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase2c.json`, `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`, `review-output/independent-rerun/RERUN-EVIDENCE.md`, project context §26.

---

## ADR-011: Learned Abstractions Do Not Guide Search (E2d Ablation); LGS Line Hits K10 Stop Condition

### Context

ADR-010 narrowed E2/E2b to a mechanism demonstration: the audit showed the C2/C3 = 1.000 is structurally forced once the eight motif functions are recovered, because the engine's reuse pass exhaustively composes atom pairs — exactly the eval grammar. The audit prescribed three discriminating follow-ups (deeper/other compositions, held-out motif sets, or a reuse-pass ablation). E2c (composition-only curriculum) was executed first and returned HOLD. E2d executed the third, cleanest attribution test: keep the frozen E2 training (isolated-motif curriculum, frozen engine v0.2.2) so the library is recovered 8/8, then evaluate with the **reuse pass disabled** for the test conditions.

### Executed E2d result (verified local execution; invoker-run, single machine)

- New frozen files only (`PHASE2D-PRE-REGISTRATION.md`, `phase2d_config.py`, `phase2d_engine.py`, `phase2d_experiment.py`, `manifest-phase2d.json`); frozen E2 files untouched; runtime freeze check passed 9/9 files + pre-registration hash; fresh seeds 9301–9303; dev smoke used disjoint seeds 8301–8303 **before** the freeze; confirmatory seeds never touched pre-freeze; 314.4 s.
- **G0b passed:** plain 0.3233 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80.
- **Setup sanity passed:** every seed recovered 8/8 motif functions (400 solved training programs each); reference C4 (learned macros, reuse ON) solved **1.000**; the ablation engine with reuse ON was **outcome-identical** to the frozen engine on the 20-task probe per seed.
- **Attribution result: `reuse_composition_only`** (frozen rule; exit 1). Pooled rates with the reuse pass **disabled**: C0 plain **0.3233**, C1 prior-only **0.3233**, C2 learned macros **0.3233**, C3 prior+macros **0.3233** — **guidance gain C2−C0 = +0.0000**. The E2-style reference with reuse ON: **1.000** (reuse-pass contribution **+0.6767**). Per-seed no-reuse rates are identically flat (0.325 / 0.355 / 0.290 across all four conditions). Outcome attribution shows macro atoms merely reclassified 30 tasks from enum-solved to atom-solved; they added **zero** net solves.
- Report: `phase2d-output/phase2d-g0b-e2d-20261110T003543Z.json`; pre-registration `axion-lgs/PHASE2D-PRE-REGISTRATION.md` (`6879b823…`); manifest `axion-lgs/manifest-phase2d.json` (`88781652…`).

### Decision

1. **The LGS guidance hypothesis fails on the structured family.** Learned macros and the learned operator prior measurably do **not** improve generic bounded search at equal budget when the exhaustive reuse shortcut is removed. E2's entire reported gain is attributable to the reuse pass's composition table, not to learned search guidance. The learning contribution in this design is limited to **library acquisition** (recovering reusable motifs from self-solved tasks under an isolating curriculum).
2. **The plan's K10 stop/pivot condition is met in substance.** Across the pre-registered screens there is no independently replicated *discriminating* pass: E1 FAIL; E2 PASS but structurally forced and narrowed by audit (ADR-010); E2b is a same-machine deterministic replication that cannot fail and adds little; E2c HOLD; E2d FAIL. K10 (`AXION-NEXT-GENERATION-PLAN.md` Part 7: after three pre-registered screens with no independently replicated pass, stop the engine search or narrow to a tool niche) therefore applies. **Recommend stopping the LGS engine-search line or narrowing it to a documented mechanism niche**, pending an explicit owner decision. No new LGS run is authorized by this ADR.
3. **No threshold movement, no scaling, no reclassification** of E2/E2b/E2c/E2d. The narrow positive facts that survive are: a bounded verifier-grounded loop can recover the human-authored motifs it trains on; recovered motifs enable an exhaustive composition lookup that solves exactly that composition class; composition-only training recovers only a subset (E2c); and without the reuse pass, learned abstractions add nothing (E2d).
4. The external/human independent review remains absent; all results are single-machine, invoker-run, runtime-unmonitored, uncommitted.

### Evidence paths

`phase2d-output/phase2d-g0b-e2d-20261110T003543Z.json`, `phase2d-output/phase2d-dev-20261110T003447Z.json` (non-confirmatory dev), `axion-lgs/PHASE2D-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase2d.json`, `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`, `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`, project context §26–§27.


---

## ADR-012: Depth-3 Composition Family Admitted (G0c-v1 Fail → G0c-v2 Pass); No Learning Claim

### Context

ADR-011 closed the old LGS line: with the exhaustive reuse pass disabled, learned abstractions contributed +0.0000, so any future guidance test needs a task regime where plain search is hard, brute-force composition is insufficient, and structured decomposition is possible. G0c designed and measured exactly those three arms on a new human-authored depth-3 motif-composition family (11 internal nodes; `T = op3(op2(op1(motif_i, motif_j), motif_k), motif_l)`; ops 2/3 restricted to the six first-argument-invertible DSL ops; 24 examples; equal budget 480,000 elementary ops/task; frozen thresholds).

### Executed results (verified local execution; invoker-run, single machine)

- **G0c-v1 FAILED** (`g0c-output/g0c-gate-20261110T014520Z.json`, seeds 9401–9403): plain 0.0467 ✅, planner 1.0000 ✅, brute lookup **0.1233 ❌** (limit 0.10). Declared post-failure diagnosis: all 37 brute solves were **true functional degeneracies** (target's full 256-input function equalled a size-5/8 program) from repeated/cancelling adjacent motifs; the brute arm never reached genuine depth-3 targets, so E2d-style forcedness did not occur — the generator admitted degenerate tasks.
- **G0c-v2 PASSED** (`g0c2-output/g0c2-gate-20261110T014829Z.json`, fresh seeds 9501–9503, 82.5 s): single pre-registered correction = generation-time degeneracy filter (a candidate task is admitted only if the brute arm at 2,000,000 ops = 4× gate budget cannot solve it); family/arms/budget/**thresholds unchanged**; deterministic candidate draw `index*1000+j`; 342 draws → 300 admitted, 42 rejected degenerate (12.3 %, matching the v1 diagnosis). Result: plain **0.0133** ✅, brute **0.0000** ✅, planner **1.0000** ✅; 100/100 distinct tasks per seed; runtime freeze check 9/9 files + pre-registration hash matched; report/manifest/file hashes verified.

### Decision

1. The depth-3 composition family is **admissible** for a future, separately pre-registered **guidance-learning test**. This is a precondition result only: no learning, guidance, capability, novelty, efficiency, robustness, generalisation, or frontier claim. The inversion planner is hand-coded domain knowledge and is a headroom ceiling, not a learned result.
2. The v1 failure, diagnosis, and the v2 correction are recorded as-is; no threshold was moved and no prior result was reclassified. G0c-v2 is a family-design correction, not threshold shopping: the filter removes tasks that a small program can represent, which cannot fairly distinguish guidance mechanisms.
3. **No learning run is authorized by this ADR.** The next step is a new pre-registration for the guidance-learning test (learned arm trained only on self-solved shallower tasks, no teacher/oracle answers/hand-coded inverses; controls plain/random/heuristic/oracle-planner; equal 480k-op budget; frozen PASS margin and oracle gap; fresh seeds; dev seeds disjoint). That run needs explicit owner authorization.
4. No external/human independent review; all evidence is single-machine, invoker-run, runtime-unmonitored, uncommitted. The project-level "better than Claude/ChatGPT" objective remains `not_run`.

### Evidence paths

`axion-deep/G0C-RESULTS-2026-11-10.md`, `axion-deep/G0C-PRE-REGISTRATION.md`, `g0c-output/g0c-gate-20261110T014520Z.json`, `axion-deep/G0C2-PRE-REGISTRATION.md`, `axion-deep/manifest-g0c2.json`, `g0c2-output/g0c2-gate-20261110T014829Z.json`, `axion-deep/g0c_filter.py`, project context §28.

---

## ADR-013: Learned Decomposition from Self-Solved Shallow Tasks — First Reproduced Non-Forced Positive Signal (Narrow)

### Context

ADR-011 closed the old LGS line (learned guidance contributed +0.0000 without the exhaustive reuse pass). ADR-012 admitted the G0c-v2 depth-3 family: plain search 0.0133, brute-force composition 0.0000, hand-coded inversion planner 1.0000 at an equal 480,000-elementary-op budget. L1 then tested whether the planner's knowledge can be **learned by the system itself** from its own solved shallow tasks.

### Executed result (verified local execution; invoker-run, single machine)

- **L1 PASS** (`l1-output/l1-20261110T015813Z.json`, seeds 9601–9603, 76.6 s) and **L1b replication PASS** (`l1-output/l1-20261110T020002Z.json`, fresh seeds 9701–9703, 78.2 s). Frozen code/config/thresholds; runtime freeze checks 10/10 + pre-registration hash matched; hashes verified.
- Design: 3,000 self-solved depth-1 tasks per seed (no teacher, labels, oracle answers, or hand-coded inverses in the learned arm) → per-operator `(target, right) -> left` majority tables; operator usable iff all observed pairs consistent. Evaluation: 100 G0c-v2 filtered depth-3 tasks per seed; equal 480k-op budget for all arms.
- **Results (both runs):** C0 plain **0.0133 / 0.0100**; C1 brute composition **0.0000**; C2 hand-coded planner **1.0000**; **C3 learned 1.0000**; C4 randomized tables **0.0000**; gain C3−C0 **+0.9867 / +0.9900**; setup sanity passed (coverage 1.000 on all outer ops).
- The learner **discovered invertibility from data**: usable ops were exactly the six first-argument-invertible ops; the six non-invertible ops were flagged contradictory. The learned arm matched the hand-coded ceiling; the randomized-table control was 0, so the effect is carried by learned table content.

### Decision

1. Record L1/L1b as the project's **first reproduced, non-forced, self-supervised positive mechanism signal** — narrow and synthetic: self-solved shallow experience supplies decomposition knowledge that transfers to deeper tasks where plain search and brute-force composition fail at the same budget. It is depth extrapolation with a randomized-table control, replicated on fresh seeds.
2. **The claim ceiling is explicitly narrow.** The architecture, level-1 enumeration table, DSL, motif library, task grammar, and budget are human-designed; the learned knowledge is a per-operator 16×16 lookup of a simple algebraic relation. No general capability, novelty, efficiency, robustness, language, or frontier claim, and no "better than Claude/ChatGPT" claim. External/human independent review remains absent; runtime unmonitored; uncommitted.
3. No scaling; no threshold movement; no reclassification. Next options (each requires a new pre-registration and explicit owner authorization): data-efficiency learning curve; transfer to a different operator set/DSL; depth-4 extrapolation; fewer visible examples; designated independent review/replication of the L1/L1b artifacts.

### Evidence paths

`axion-deep/L1-RESULTS-2026-11-10.md`, `axion-deep/L1-PRE-REGISTRATION.md`, `axion-deep/manifest-l1.json`, `l1-output/l1-20261110T015813Z.json`, `axion-deep/L1B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep/manifest-l1b.json`, `l1-output/l1-20261110T020002Z.json`, project context §28–§29.

**Correction (2026-11-10, independent review):** the claim in this ADR is narrowed by ADR-015. The family is non-forced only against brute composition (filter-guaranteed) and the 1.000 is architecture-forced; the clean learned-content contrast is C3−C4; fresh-seed reruns are deterministic-pipeline reruns.

---

## ADR-014: L2 Domain Transfer — Learned Decomposition Survives a Genuinely Different Domain (PASS + Replicated, Narrow)

### Context

ADR-013 recorded L1/L1b: per-operator inverse tables learned from self-solved depth-1 tasks reached 1.000 on depth-3 tasks where plain search (0.013) and brute-force composition (0.000) fail. The open question was whether that was a property of the learning mechanism or of the L1 DSL. L2 moved the mechanism to a genuinely different domain: Z₁₃ arithmetic (169 pairs), 12 new affine/multiplicative operators with unit coefficients (no bitwise/selection ops), a new 8-motif human-authored library, and a flipped composition orientation requiring **second-argument** inversion. Architecture, budget (480,000 elementary ops/task), randomized-table control, hand-coded ceiling (evaluation-only), and decision thresholds were kept identical; the registration was frozen and executed only after owner review.

### Executed result (verified local execution; invoker-run, single machine)

- **L2 PASS** (`l2-output/l2-20261110T022209Z.json`, seeds 9801–9803, 99.7 s) and **L2b replication PASS** (`l2-output/l2-20261110T022410Z.json`, fresh seeds 9901–9903, 102.6 s). Registration frozen before the runs; runtime freeze checks 7/7 files + pre-registration hash matched; report↔manifest↔file hashes verified.
- **Results (both runs):** C0 plain **0.0000**; C1 brute composition **0.0000**; C2 hand-coded ceiling **1.0000**; **C3 learned 1.0000**; C4 randomized tables **0.0000**; gain **+1.0000**; setup sanity passed (both learned tables cover 1.000 of the 169 value pairs for all eight outer operators and are usable in both directions).
- **The learner discovered per-argument invertibility from data:** first-argument usable = exactly the eight invertible operators; second-argument usable = the eight plus `square` (correctly identified as second-argument-invertible only); remaining non-invertible operators flagged contradictory.

### Decision

1. Record L2/L2b as **narrow cross-domain mechanism evidence**: the learned-decomposition effect is not specific to the L1 DSL, and it replicated on fresh seeds with a randomized-table control. This strengthens L1 but does not change its claim ceiling.
2. **Claim ceiling unchanged:** architecture, both domains, DSLs, motif libraries, task grammars, and budgets are human-designed; learned knowledge is a per-operator table of a simple algebraic relation. No general capability, novelty, efficiency, robustness, language, or frontier claim; no "better than Claude/ChatGPT" claim. External/human independent review remains absent; runtime unmonitored; uncommitted.
3. No scaling; no threshold movement; no reclassification. Next options (each needs a new pre-registration + explicit owner authorization): designated independent review/replication of L1/L1b/L2/L2b; data-efficiency learning curve; depth-4 extrapolation; fewer visible examples; a third, less-structured domain.

### Evidence paths

`axion-deep2/L2-RESULTS-2026-11-10.md`, `axion-deep2/L2-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2.json`, `l2-output/l2-20261110T022209Z.json`, `axion-deep2/L2B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2b.json`, `l2-output/l2-20261110T022410Z.json`, project context §30–§31.

**Correction (2026-11-10, independent review):** the claim in this ADR is narrowed by ADR-015. L2 is a mechanism re-instantiation in a different synthetic domain of the same algebraic class (tables re-learned; no learned knowledge transfers); the 1.000 is architecture-forced; the frozen L2 pre-registration has a motif-text erratum (motif #8 written `sum`, executed `shift3`).


---

## ADR-015: Independent Review Narrows L1/L1b and L2/L2b to an Architecture-Forced Tabular-Mechanism Demonstration

### Context

L1/L1b (ADR-013) and L2/L2b (ADR-014) were presented as replicated, non-forced, self-supervised positive mechanism results, and L2 as cross-domain transfer. A review packet (`review-packet-l1-l2/`) was issued and inspected by three fresh-context reviewers on 2026-11-10: a validity/leakage/claim-scope review, a freeze/metrics/provenance audit, and an isolated re-execution of all four runs. This review is independent-context model review plus same-machine re-execution — **not** external human review.

### Review outcome

- Validity: **VALID-WITH-CONCERNS** (no fatal defect). Freeze/metrics: **FREEZE-VALID** (no fatal or material defect). Re-execution: **REPRODUCED** for all four runs (0 divergent decision-relevant fields each; hashes matched; no time caps).
- Material corrections (accepted): (1) the learned 1.000 is **architecture-forced** — the family restricts outer ops to the hand-coded invertible set, the eval-time planner enumerates the family grammar, and the setup gate requires near-complete tables on that set; L1's hand-coded C2 and learned C3 have identical mean op counts, so PASS cannot fail given the setup checks. "Non-forced" holds only against brute composition, which the generation filter guarantees to 0. (2) **L2 is mechanism re-instantiation, not transfer** — tables are re-learned from scratch, no learned knowledge moves, and both domains are instances of the same algebraic class. (3) The clean learned-content contrast is **C3 − C4 = +1.000**, not C3 − C0 (C0 has no motif library). (4) Fresh-seed reruns are **deterministic-pipeline reruns** (learned snapshots identical across seeds), adding determinism evidence, not discrimination.
- Minor findings recorded: L2 pre-registration motif #8 text erratum (`sum` vs executed `shift3`); L1/L2 reports omit filter diagnostics; vacuous "distinct task hash" claims removed; `--cap-seconds` is recorded but the internal deadline uses the 1800 s default; op-cap reporting overshoot +24; training compute outside the 480k eval budget; owner-review gate is an owner-instruction claim (session: owner replied "do it" after the frozen registration was presented); L1b/L2b runner-attestation gap (pre-disclosed, mitigated by pre-run manifests); packet v1 omitted five manifest-referenced files (fixed in packet v2).

### Corrected claim boundary (authoritative)

**Supported:** In two hand-designed synthetic depth-3 composition families, with a human-designed decomposition template whose levels mirror the family grammar, per-operator inverse tables can be **recovered without hand-coded inverses** from ~3,000 self-solved depth-1 tasks per seed; with complete tables the template solves 300/300 admitted tasks at a 480,000-elementary-op cap, matching the hand-coded planner; randomized-table and brute-composition controls fail; fresh-seed reruns reproduce payloads exactly. L2 adds that the mechanism can be re-instantiated in a different synthetic domain of the same algebraic kind.

**Not supported:** non-forcedness of the positive result; learned decomposition/search guidance; cross-domain transfer of learned knowledge; discrimination beyond the two families; any general capability, novelty, efficiency, robustness, language, or frontier claim; "first reproduced" as independent evidence; any "better than Claude/ChatGPT" claim.

### Decision

1. Adopt the corrected boundary above; treat ADR-013/ADR-014 headline wording as superseded where it conflicts.
2. Correct the results records and project documentation (done in the same pass); record the minor findings without editing frozen code/pre-registrations/manifests/reports.
3. **No further run is authorized by this ADR.** A genuinely non-forced test would need a new pre-registration with (a) an evaluation template that is not given, (b) an outer-operator set that is not the hand-coded invertible set, (c) no setup gate that guarantees the solve, and (d) fresh seeds — and explicit owner authorization.
4. The external/human independent review remains absent; all evidence remains single-machine, invoker-run, runtime-unmonitored, uncommitted.

### Evidence paths

`review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`, `review-packet-l1-l2/review-manifest.json`, `review-packet-l1-l2/axion-l1-l2-review-bundle-20261110.zip`, `axion-deep/L1-RESULTS-2026-11-10.md` §7, `axion-deep2/L2-RESULTS-2026-11-10.md` §6, `review-output/l1l2-rerun/REPLAY-REPORT.md`, project context §32.

---

## ADR-016: Descriptive Data-Efficiency Curve of the Learned Inverse-Table Mechanism

### Context

After the L1/L2 independent-review correction (ADR-015) narrowed the claims to an architecture-forced tabular-mechanism demonstration, and after the G0d genuinely-non-forced design line was paused following two rejected dev-only admissibility designs, the project moved to an audit-listed cheaper option: a **descriptive** data-efficiency curve for the same frozen mechanism (project context §33–§34).

### Executed result (verified local execution; invoker-run, single machine, not independently reviewed)

Frozen registration `axion-deep4/DATAEFF-PRE-REGISTRATION.md` (SHA-256 `5fc44319…`) and freeze manifest `axion-deep4/manifest-dataeff.json` (status `frozen`; 12/12 file hashes matched; pre-registration hash bound) were frozen before the single confirmatory run on fresh seeds 12001–12003 (`dataeff-output/dataeff-20261110T131541Z.json`; 263.6 s; 3/3 seeds; freeze verified; 6/6 sanity checks). Design: frozen G0c-v2 family reused read-only, 100 eval tasks/seed at 480,000 elementary ops; training = N self-solved depth-1 tasks/seed (nested prefix); arms C0 plain, C2 hand-coded headroom, C3 learned inverse tables, C4 randomized tables.

Pooled C3: 0.000 at N ≤ 100, 0.017 at N = 250, 0.343 at N = 500, **0.887 at N = 1000**, **1.000 at N = 2000 and 3000**; per-seed C3 at N = 1000 = 0.93 / 0.89 / 0.84; C4 = 0.000 at every N; C0 = 0.010; C2 = 1.000; mean outer-op coverage 0.2407 → 1.000. Descriptive endpoints: **N50 = 1000**, **N90 = 2000**; mean cumulative training ops ≈ 7.93 M at N = 1000 and ≈ 16.17 M at N = 2000 (outside the eval budget).

### Decision

Record the curve as a **narrow descriptive result**: within this frozen synthetic family and mechanism, near-complete learned tables become sufficient for the frozen decomposition template at roughly 1,000–2,000 self-solved shallow tasks per seed, with the randomized-table control at 0 and plain search ≈ 0.01. **No non-forcedness, capability, learned-guidance, transfer, novelty, or compute-efficiency claim follows**; the L1/L2 audit correction remains authoritative (architecture-forced; non-forced only against brute composition; training compute is outside the eval budget). No threshold exists or was moved; no scaling; no follow-up run is authorized without a new pre-registration and owner authorization.

### Evidence paths

`axion-deep4/DATAEFF-PRE-REGISTRATION.md`, `axion-deep4/manifest-dataeff.json`, `axion-deep4/DATAEFF-RESULTS-2026-11-10.md`, `dataeff-output/dataeff-20261110T131541Z.json`, project context §34.

---

## ADR-017: G0d Non-Forced Design Line Closed for the Tabular Mechanism After Three Rejected Dev Designs

### Context

Following ADR-015, the audit-prescribed genuinely non-forced test was pursued in AXION-deep3 (G0d family-admissibility gate covering audit conditions (a)–(d)). Three designs were built and **dev-piloted only** (no confirmatory seeds, no frozen preregistration): v1 fixed chain (template-forced, P1 = 0.983; admission filter restored the invertible-outer-operator bias); v2 variable shapes at 4×-budget admission (P1 = 0.467 but C2@gate = 0.633 < 0.80 and non-first-invertible root 0.233 < 0.25); v3 equal-depth shapes, 2× admission tier, invertibility-aware solver scheduling and a shallow-representation probe (6 of 7 checks; C2@gate = 0.8000 marginal, P1 = 0.4667, all 12 ops and all 4 shapes present with homogeneous depth; structural (i) non-first-invertible root = 0.1833 < 0.25 failed).

### Decision

**Close the G0d non-forced design line for the current tabular inverse-table mechanism.** The blocker is mechanistic, not a threshold-tuning issue: every equal-depth shape forces a root+middle decomposition, so the truly non-invertible operators {mul, and, or, max, min} have no generic structured route and enter the admitted set only through accidental alternative 24-example representations; invertibility-based headroom and audit condition (b) are in direct tension for this mechanism. No G0d pre-registration was ever frozen, no G0d confirmatory seeds were run, no threshold was moved, and no NF1 learning arm exists. Retain the negative design result. **Reopening requires a new mechanism proposal whose headroom does not depend on operator invertibility** (e.g. learned search guidance over a general solver, with its own design — E2d found no guidance signal in the LGS line), or an explicit owner decision to change the family spec/thresholds before any freeze with the bias disclosed. No further G0d redesign is planned without such a decision.

### Evidence paths

`axion-deep3/G0D-V1-DEV-PILOT-NOTES.md`, `axion-deep3/G0D-V2-DEV-PILOT-NOTES.md`, `axion-deep3/G0D-V3-DEV-PILOT-NOTES.md`, the `g0d-output/` dev reports (v1/v2/v3, all `dev_mode: true`), project context §33.

---

## ADR-018: AXION-search M1 v0.1 Rejected at Stage 3 (Template-Conditioned Solver); Owner Authorizes One Bounded v0.2 Redesign

### Context

Following the owner's Option-1 decision (context §36), mechanism class M1 ("distance-conditioned on-path value ranking" over a budget-counted construction search) was specified in the Stage-2 headroom proof (`axion-search/HEADROOM-PROOF.md` v0.1, committed `9ce5bac`, 2026-11-10; analysis only, no runs). Its counting core was well-formed: Lemma 1 plain strict-order unattainability (202,800 constructions = 10.14× the 20,000-construction budget; 134,400 = 6.72× canonicalized), Lemma 2 batch-oracle cost (8.4%/9.6%), corrected random floors (≈1.1×10⁻³ / 1.5×10⁻⁴), cutoff Lemma 3 (Σm ≤ 78 ⇒ m ≤ 39/26), and a declared accounting contract were independently re-verified by the reviewer.

A fresh **independent-context adversarial review** (`axion-search/ADVERSARIAL-REVIEW.md`, committed `f1c0078`, read-only, no runs) returned **`DOES-NOT-SURVIVE`**. **FATAL A1:** every guided arm's realized action set was atom-extension-only (`E(s) = {op(s,a), op(a,s)}`), and the depth-homogeneous family is exactly that action's closure — so the batch oracle's completeness, the absolute headroom, and the learnability premise were template-conditioned. That contradicts the Stage-1 requirement that the solver "may compose any two pool states with any operator (not atom-extension-only — that would silently encode the chain template and repeat G0d v1)" and protocol audit condition (a) "template not given". The required template probe was missing. **15 MATERIAL findings** were also recorded (plain=0 is a hardness bound not a fair primary control; C3 augmentation construction-derived/shape-biased; probe fit-list leakage, canonical-trajectory optimism, marginal-only gate, depth-4 threshold below the β-implied 0.585; ST4/§5.4 contradiction and probe→threshold circularity; C4/B_inv count off 2× ⇒ ≈213,120 ops ≈44.4%; AC5 honor-system feature route; hidden k = target depth; family/filters underspecified; probe cap likely ≈1,240 s > 900 s; stop rules mostly not Stage-2-firable; no pre-declared power/per-seed/CI), plus 1 MINOR and 3 PASS (Lemma 1/2 arithmetic verified; no-run evidence consistent; batch is paid and learned-vs-random isolates V).

The designer's point-by-point response (`axion-search/DESIGNER-RESPONSE.md`, committed `921297f`, 2026-11-11; analysis only) accepted A1 and every material finding, supplied fixes, and quantified the generic-action alternative: generic any-two-state oracle = 1,202/1,203 constructions = 28,848/28,872 ops = 6.0% of budget; chain-like shell Σr ≤ 78; balanced depth-3 expected ≈13,680 constructions ≈68%; depth-4 mixed likely infeasible for the learned arm; P1 template probe (shape-aware, no ranking) expected ≈0 at budget, while a probe supplying the on-path ranking is the oracle ceiling; probe ≈1.6B ops ≈470 s < 900 s. The owner then decided (2026-11-11, recorded from the owner's answer): accept the **constructed-label self-supervision regime** and authorize **exactly one bounded Stage-2 v0.2 redesign**.

### Decision

1. **Close M1 v0.1 as a Stage-3 negative design result.** It cannot go to Stage 4. No threshold is softened; no template-conditioned reframing is accepted. The counting/accounting core, the C1/C2 corrections, the corrected C4 arithmetic, and the design lessons are retained.
2. **Accept the constructed-label self-supervision regime** for this line, as a methodology decision: synthetic depth-3/4 training tasks are built by composing the system's own solved depth-2 programs with atoms on the human-authored DSL/8-motif library; labels are known by construction; no teacher, oracle answers, or external data; derived from training seeds only, never from eval tasks. This decision is about the synthetic curriculum for this line and does not relax any other hard constraint.
3. **Authorize one bounded Stage-2 v0.2 redesign** with: mixed-shape non-comb-closed Catalan family (5 depth-3 + 14 depth-4 shapes); a genuinely generic any-two-state construction action for every arm; a declared shell policy heuristic over that action set (not a restricted action set); a specified P1 template probe expected ≈0; corrected B_inv and branching-variant arm; hash-bound feature annex and surrogate audit; operational ρ replacing hidden k; corrected stop-rule split; pre-declared statistics; and a frozen one-shot dev-only probe with cap-hit = STOP.
4. **The gate order is binding:** fresh independent-context Stage-3 review of v0.2 → one-shot dev-only diagnostic probe (dev seeds 13001–13003; ≈470 s; `dev_diagnostic_not_evidence`; cannot move thresholds) → Stage 4 frozen pre-registration → Stage 5 independent design review → at most one confirmatory run. A fresh-review FATAL or probe STOP ends M1 with a documented negative design result; no further redesign is authorized.
5. **Honest odds recorded** (designer judgment, not evidence): fresh-Stage-3 survival ≈0.35–0.45; probe PROCEED ≈0.25–0.35; eventual non-forced positive ≈0.10–0.15.

### Consequences

- No run of any kind has occurred for this line. The next possible run remains the bounded dev-only probe, only after the fresh v0.2 review; the probe is not evidence and cannot move any frozen number.
- If v0.2 is killed at review or the probe stops, the recorded result is: "M1's absolute headroom was template-conditioned; the generic-action v0.2 redesign was defined but its central composite k=2 ranking premise did not survive the gates." No capability, novelty, efficiency, robustness, language, or frontier claim follows.
- Prior lines' frozen artifacts are untouched; the L1/L2 review packet is resynced only for the context/decision copies (no frozen code, pre-registration, manifest, or run report changes).

### Evidence paths

`axion-search/HEADROOM-PROOF.md` (v0.1, `9ce5bac`), `axion-search/ADVERSARIAL-REVIEW.md` (`f1c0078`), `axion-search/DESIGNER-RESPONSE.md` (`921297f`), `axion-search/HEADROOM-PROOF-V0.2.md` (pending), `axion-search/PROGRAM-PROTOCOL.md`, project context §36–§37.

---

## ADR-019: NewIdea Review Recorded; No Engine Adopted; Equal-Information Probe Attempted and Stopped at Its Own Gates

**Date:** 2026-11-13
**Status:** Accepted as a *record of a review and a failed instrument*, not as an approval of any proposal.
**Evidence classes:** review, ranking and diagnosis are model-generated analysis (`[J]`), not independent human review; the three dev passes are `executed_locally_by_reviewer`; the probe outcome is `instrument_design_failure`. No capability, novelty, efficiency, robustness or frontier claim is made.

### Context

The owner supplied three AI-generated research documents (carbon, gpt6.1sol, Geminisomething), each proposing 20 non-neural engines for self-learning coding intelligence from zero, and asked for an independent scientific review that verifies claims, challenges proofs, detects duplication and ranks the proposals. The owner then instructed that the review's recommended measurement be attempted.

### Decision

1. **Adopt no engine.** All 60 are recorded as unadopted. Nothing in the three documents authorizes work, spending, or a scale-up, and their $10–$1,000 tiers assume paid cloud spot instances, which remain outside standing authorization.
2. **Record the review** at `AXION-INDEPENDENT-REVIEW-2026-11-13.md` with the findings of context §38, including: the 60→six-families collapse; the zero-verified-engine finding; the 11-result proof audit of which none concerns an engine; the shared `H(x)⊕H(y)` "operator isolation" error in two of the three documents; the uncited prior art (QuickSpec, Ruler, POWERPLAY, Manna–Waldinger); and the three candidate contributions worth retaining (EB-MDL eviction; learned intermediate-state ranking; proof-indexed repair algebra).
3. **Record the failed instrument attempt** without softening it. Three pre-registered versions of the equal-information 2×2 probe stopped at their own dev gates (union solve rate 1.0 / 1.0 / 0.9 against a frozen `[0.15, 0.85]` band). No evaluation run occurred; no evaluation seed was generated; no threshold was moved; the third pre-registration's "no fourth family" commitment was honoured.
4. **Correct the review's own claim** that this measurement is cheap. The recommendation stands; the cost estimate was wrong. A v4 specification is recorded at `review-probe/RESULTS-2X2-PROBE-2026-11-13.md` §3 and requires its own freeze before any run.

### Consequences

- The binding constraint on this project is unchanged and is now better evidenced: it is the absence of a control that separates learned guidance from supplied guidance at equal information and equal compute — not the absence of candidate mechanisms.
- No frozen artifact was edited; no prior line was reopened; the AXION-search gate order (fresh Stage-3 review of v0.2 → one-shot dev-only probe → Stage 4 → Stage 5 → at most one confirmatory run) is untouched by this ADR.
- If the owner wants either retained contribution tested, it must enter the existing `axion-search` v0.2 harness as a candidate bias source after that harness passes its own fresh Stage-3 review, or arrive as a new pre-registration. This ADR authorizes neither.
- A negative instrument result is recorded as a result. It is not permission to widen a band, add a fourth family, or re-run on the same seeds.

### Evidence paths

`AXION-INDEPENDENT-REVIEW-2026-11-13.md`; `review-probe/PREREG-2X2-PROBE.md` (v1), `-V2.md`, `-V3.md`; `review-probe/probe_2x2.py`, `probe_2x2_v2.py`, `probe_2x2_v3.py`; `review-probe/output/probe-stopped.json`, `probe-v2-stopped.json`, `probe-v3-stopped.json`; `review-probe/RESULTS-2X2-PROBE-2026-11-13.md`; project context §38.

---

### Addendum to ADR-019 (2026-11-13, same day): v4 built, parked at its own gate

v4 was implemented to the specification recorded in `RESULTS-2X2-PROBE-2026-11-13.md` §3 (random-order unguided arm, size-order reference, oracle ceiling, larger behaviour space, censored-cost reporting) and pre-registered as `review-probe/PREREG-2X2-PROBE-V4.md`.

- **One implementation defect was found and fixed before any evaluation seed was generated**: priorities were pushed un-negated into a min-heap, inverting every guided arm. The oracle ceiling arm exposed it (an arm that knows the target returned `s_O = 0.0`). The fix is an implementation correction; the frozen protocol is unchanged; both gate records are retained.
- **Corrected gate: invalid.** Size-order solve rate was 0.833 / 0.833 / 1.000 at budgets 1,500 / 3,000 / 6,000, against a frozen requirement of ≤ 0.45. Oracle 1.000 throughout. **No evaluation run was performed and no evaluation seed was consumed.** The pre-registration's "no fifth family" commitment was honoured.
- **Instrument characterisation (`diagnose_space.py`, dev seeds only):** on 12 dev tasks of target size 4–8, all three orderings solve 12/12 within the budget; median evaluations to solve are **7 (oracle), 157 (size-order), 1,237 (random)**, max 3,264. The entire headroom between no guidance and an oracle is a factor of ~177 in evaluations over an already-exhaustive space, so no budget exists at which a solve-rate comparison can discriminate.
- **Consequence recorded:** at DSL scales of 10–25 primitives with 3–10-node targets — the regime the library-learning literature occupies — size-ordered enumeration with observational dedup is near-exhaustive at ~10³ evaluations. Guidance effects there are search-order constants, which is consistent with E2d and is a caution for any "beats enumeration at depth 8" claim. A discriminating equal-information test needs minimal target size ≥12–14 and ~5×10⁸ evaluations (~1.5–5 h optimised), i.e. the review's "cheap" was wrong by 2–3 orders in evaluations.
- **No claim** is made for or against learned guidance by any of this. The probe line is closed for this session; v5 requires its own pre-registration.
