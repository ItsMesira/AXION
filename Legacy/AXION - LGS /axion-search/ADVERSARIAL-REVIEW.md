# AXION-search — Stage-3 adversarial review of the M1 headroom proof

**Date:** 2026-11-11. **Reviewer:** independent-context adversarial reviewer — a different agent instance, no shared conversation with the designer, no access to the designer's reasoning. This is independent-context model review, **not** external/human review.
**Target:** `axion-search/HEADROOM-PROOF.md` v0.1 DRAFT (2026-11-10), M1 "distance-conditioned on-path value ranking".
**Evidence class:** read-only document review plus arithmetic. **No project code was executed, no probe, no task generation, no policy/randomness simulation, no training.** Numbers are analysis/derivation, not measurements. The proof's own `[J]` convention is respected.
**Scope:** `PROGRAM-PROTOCOL.md` §0–§7; `HEADROOM-PROOF.md`; `MECHANISM-CLASS-PROPOSAL.md` v0.2; context §14, §28, §29, §31, §32, §33, §34, §35, §36; `review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`; `axion-engine-next/decision.md` ADR-012…ADR-017; read-only prior art `axion-deep3/g0d_config.py`, `g0d_family.py`, `g0d_engine.py`; repo-wide grep for seeds 13001–13003. No external sources.

**Overall verdict in one line: `DOES-NOT-SURVIVE`.** The counting core is largely sound — I verified Lemma 1's and Lemma 2's arithmetic and the corrected random floor — but the design fails a binding Stage-2 condition before any run: the family is depth-homogeneous and the guided solver's only expansion is "chosen state + one atom", i.e. the family's own composition step. That is exactly the atom-extension-only policy the Stage-1 proposal ruled out (`MECHANISM-CLASS-PROPOSAL.md` §2: "not atom-extension-only — that would silently encode the chain template and repeat G0d v1"). The proof discloses the restriction (§1.1:28–29) but calls it "not solver knowledge"; it is solver knowledge. The required template probe is not specified, and the proof's own §9(iii):205 admits it cannot establish that the restriction is innocent. The C3 augmentation, probe design, and stop rules add material defects. A redesigned Stage-2 (mixed-shape family + genuinely generic any-two-state solver) may be viable; **this artifact cannot go to Stage 4**.

## 1. Stage-2 / amendment compliance checklist

| Required element / amendment condition | Status | Evidence and line references |
|---|---|---|
| Protocol §2 item 1: generic solver definition (no family template) + formal op-counting model | **PARTIAL** | §1.2:36–47 defines a generic action, but the guided macro (40–42) and the plain level counts (62–66) are atom-extension-only; the policy's action set *is* the family step. See A1. |
| Protocol §2 item 2: plain/control separation; plain ≤ α, oracle ≥ β, headroom not from family encoding template | **PARTIAL** | Lemma 1 (60–74) proves plain = 0 only for a strict size order conditional on F2; oracle (75–80) is full-information; the non-vacuous H(m) ladder (107–110) is analytic, not an evaluated arm. See A2, A6. |
| Protocol §2 item 3: learnability argument — labels from own solved easier tasks, no target leakage, train/eval share the signal | **PARTIAL** | §5.1–5.3 (133–152) give a plan; the k=2/3 labels exist only through construction-derived augmentation (148–152), not self-search traces; the probe's fit data is ambiguous (A4). See A3. |
| Protocol §2 item 4: forcedness accounting — every shortcut listed/excluded, template-probe/setup-gate probes specified and behaviourally constrained | **PARTIAL** | §7 has 13 rows (175–190), but no template-probe or setup-gate probe is specified; row 1 mentions a "template probe (eval-only) reported" that exists nowhere. See A12. |
| Protocol §2 item 5: quantitative failure conditions | **PARTIAL** | §8 ST1–ST9 (191–202) are numeric but internally inconsistent (ST4 vs §5.4:164) and ST1/2/3/6/7 require measurements Stage 2 does not produce. See A13. |
| Fully specified task family (protocol §2 preamble) | **PARTIAL** | §1.1:22–34 is a sketch: F1 "shallow" undefined, motifs not listed, F5 "cancelling" undefined, 24-example draw unspecified; "generator frozen in Stage 4". See A11. |
| Amendment: one bounded dev-only probe | **PARTIAL** | §5.4:153 says one probe, but §5.4:164 "REDESIGN (once)" and ST4:196 permit a second iteration. See A7. |
| Amendment: dev seeds only; no evaluation/confirmatory seeds | **PASS** | 13001–13003 (155–156); grep finds 13001/13002 only as `candidate_index` in `g0d-output/*.json`, never as seeds. Confirmatory range not yet named (Stage 4). |
| Amendment: declared interpreter, cap, output directory, stop conditions | **PARTIAL** | 157–158 declares `/opt/homebrew/bin/python3.14`, 900 s, `axion-search/dev-probe-output/`; the cap is arithmetically likely to be exceeded (A15) and "cap hit = incomplete diagnostic" is not a stop condition. |
| Amendment: isolated, network-free, time-capped | **PASS** (declared) | 157–158. No code exists to audit; the declaration is all Stage 2 can check. |
| Amendment: disclosed as design diagnostic, not evidence | **PASS** | 165–166 `dev_diagnostic_not_evidence`; §10:218–219. |
| Amendment: outcome only gates proceed/stop; may not move any threshold | **PARTIAL** | 166 says rank measurements "feed the Stage-4 threshold decision"; row 13:190 claims the opposite. See A7, A9. |
| Stage-3 artifact also needs the designer's point-by-point response (protocol §3:69) | **MISSING** | Not in this file; the designer/team lead must supply it before Stage 3 closes. |

## 2. Findings

### A1 — **FATAL** — the solver macro is the family grammar in policy clothing

**Attacked:** §1.1:26–29, §1.2:40–42, §7 row 1:178, §9(iii):205; `MECHANISM-CLASS-PROPOSAL.md` §2:33–36.
**Strongest counterargument:** The family is depth-homogeneous — every composition combines a composite with one atom. The guided batch `E(s) = {op(s,a), op(a,s)}` is exactly that composition step, and the batch oracle is complete only because of it. The proof calls this a "disclosed family-shape restriction, not solver knowledge". It is not innocent: the policy can never pay a composite+composite construction, so the claimed generic solver ("choose any two states in S and any op", §1.2:36–38) is not the solver any guided arm actually runs. Stage 1 explicitly required "any two pool states with any operator (not atom-extension-only)". The G0d-v1 pilot was killed for a fixed chain template with P1 = 0.983; a P1-like probe here that supplies the comb shape and the on-path ranking is the batch oracle of Lemma 2 — 1.0 at 8.4 % of budget, the same forcedness signal — but §7:178 mentions such a probe without specifying it (A12).
**Why it matters:** Audit condition (a) "evaluation template not given" is binding (protocol §0:14–16). A headroom that exists because the solver's action set is the family's closure is architecture-forced; the learned-vs-random contrast still isolates V, but the *absolute* headroom and the learnability feasibility are template-conditioned. The proof's own §9(iii) says it cannot establish the restriction is innocent; a Stage-2 artifact that cannot establish a binding condition has not discharged it. This is the G0d-v1 failure pattern in a milder form.
**Fix:** replace the batch macro with a genuinely generic any-two-state construction action for every arm and re-derive plain/oracle/random costs on a mixed-shape (or non-comb-closed) family; or, if the owner chooses, re-scope M1 as a *declared template-conditioned* mechanism and drop every non-forcedness claim. The latter is another L1/L2-style architecture-forced demonstration and does not meet the Stage-1/owner question.

### A2 — **MATERIAL** — "plain = strict size-ordered, solve 0" is a hardness bound, not a fair primary control

**Attacked:** §1.2:43, §2.1:66–72, §2.2:79–80, §3.1:96–102.
**Counterargument:** A strict level-ordered exhaustive searcher is a deliberately non-interleaved order; the fair "no ranking" control is the random-priority batch, which is already an arm. The prior G0c/deep plain arm (`axion-deep/deep_engine.py`:55–99) is the same style of all-pairs bottom-up enumeration and measured 0.0133 on the G0c-v2 family, not 0 — because a residual shallow-representation channel survived that filter. The proof's 0 is conditional on F2 completeness (§2.1:66–68) and on there being no size-3 representation channel; §2.1:73–74 itself discloses that risk. The "frozen convention" is therefore not a measured 0; it is a derived bound under a filter assumption. The dramatic "0 vs 1" headline is a provable hardness bound for one order, not a measured plain baseline; the informative gap is random-batch ≈ 1.1×10⁻³ vs learned 0.20.
**Why it matters:** Protocol §2 item 2 requires plain/control separation. The proof's own §9:209–210 concedes the point ("demand random-priority-batch, macro-only, and plain-batch variants"), but those variants are not in the arm list. A hostile reviewer sees the primary control chosen to fail.
**Fix:** label plain explicitly as a strict-order hardness bound, make random-priority the primary control, add the macro-only/plain-batch variants §9 asks for, and report plain/random on the same admitted family.

### A3 — **MATERIAL** — C3 augmentation is not admissible as specified, and it is shape-biased

**Attacked:** §5.3:144–152, §8 ST8:201; `MECHANISM-CLASS-PROPOSAL.md` §6.3:109–110.
**Counterargument:** (a) The protocol's learnability obligation says labels come from successful self-search traces (or equivalent); the augmented k=2/3 labels are construction-derived, not traced. (b) The augmented tasks are system-generated from solved P2s and atoms — a step beyond the self-solved shallow tasks, and a governance question the project's human-authored-data principle and owner should decide, not Stage 3 silently. (c) `T = op(P2, m)` always adds the new atom on the right; only the root-right half of the 4 depth-3 / 8 depth-4 shapes is generated, while the eval measures all shapes. (d) ST8 is a conjunction: if Stage 3 accepts the provenance, or if the no-augmentation probe is never run, the stop never fires. The proof says without augmentation M1 "is expected to stop" (C3, 15–16) but does not make that a hard gate.
**Why it matters:** The class's viability depends on an unadjudicated label-source exception; the augmentation also biases the training shape distribution, which is exactly the train/eval mismatch the probe is supposed to detect.
**Fix:** obtain explicit owner/protocol acceptance of a declared "constructed-label self-supervision" regime (or reject it); generate both orientations at every step so all 4/8 shapes appear; derive augmentation only from training seeds (never eval tasks); report O and the lookup control in the probe; make ST8 a disjunction: no explicit acceptance ⇒ stop.

### A4 — **MATERIAL** — the probe's "data / fit" list puts dev depth-3 instances with generator labels into fitting

**Attacked:** §5.4:159–161; contradicted by §5.2:138–143.
**Counterargument:** "**Data / fit:** dev shallow self-solves, dev augmentation, and dev depth-3 instances (F1–F5 admitted). Fit V with a task-index split..." If V is fit on depth-3 dev instances, the probe tests interpolation on held-out tasks, not depth transfer; a random task-index split does not prevent training on the eval-depth class. §5.2 says training tasks are at shallower depth. The "generator labels measurement-only" sentence (161) applies to measurement (ii), not to the fit list. This is a potential target-leakage path exactly where the proof claims none.
**Why it matters:** The probe is the only Stage-2 evidence for the learnability premise; contamination would make a PROCEED uninterpretable and would violate the no-target-leakage condition.
**Fix:** fit V only on depth-1/2 self-solves plus augmentation; depth-3 dev instances are measurement-only, never in the training set, features, or hyperparameter selection; state this as an explicit freeze condition.

### A5 — **MATERIAL** — the probe's canonical trajectory overstates the dynamic L2* rank

**Attacked:** §5.4:161; §4.1:116–121; §9:204(ii).
**Counterargument:** The probe ranks L1* in the phase-A pool, then "canonically expand L1*" and ranks L2*. In the actual policy, L1* may surface at rank r1 > 1, after r1−1 off-path batches have grown the pool; L2*'s rank in that larger pool is stochastically worse than in the canonical pool. Lemma 3's r_l are on the actual dynamic trajectory; the probe's are on a canonical one. The proof admits "canonical trajectory" in §9 but not that it is optimistic, so the probe's p̂ is an upper bound on the policy's p.
**Why it matters:** The PROCEED gate can pass while the actual solve rate is below β; the Stage-2 → Stage-4 threshold link is broken.
**Fix:** measure L2* rank after simulated off-path batches at r1 (or report the conditional rank distribution and a conservative bound), and use the dynamic measurement for the gate.

### A6 — **MATERIAL** — the probe gate does not imply the stated β (joint rate and depth-4)

**Attacked:** §4.2:127–131; §5.4:162–164.
**Counterargument:** (a) For depth-4, β = 0.20 requires p ≥ 0.585, but the probe's proceed threshold is 0.50 at m = 26; 0.50³ = 0.125 < 0.20. (b) The probe requires ≥0.50 of tasks have L1* rank ≤ 39 and ≥0.50 have L2* rank ≤ 39 — possibly on different task subsets. The joint rate can be as low as 0 (disjoint sets) while both marginals are 0.50. Lemma 3 needs the joint; "independently" (§4.1:120) is an assumption the probe does not test. A learned arm could pass the probe and solve far below β.
**Why it matters:** The §4.2 numbers are advertised as "forced by the arithmetic"; they are not, because the gate's statistics are marginal and the depth-4 threshold is below its own implication.
**Fix:** require the joint top-m rate on the same tasks, separately for depth-3 and depth-4; set the depth-4 threshold at 0.585 (or increase m and re-derive); report conditional rank distributions.

### A7 — **MATERIAL** — ST4 contradicts §5.4; "one redesign" violates the one-probe amendment; the probe feeds the thresholds it may not move

**Attacked:** §5.4:164,166; §8 ST4:196; §7 row 13:190.
**Counterargument:** §5.4 says "REDESIGN (once) otherwise" for (0.20, 0.50); ST4 says "<0.50 → stop" and "between → one redesign maximum" — if <0.50 stops, the redesign branch is unreachable, and the two rules contradict. "One redesign" after seeing the probe is a second design iteration, while the amendment permits exactly one probe and says a failed premise ends Stage 2 (protocol §2:56–62). §5.4:166 says the rank measurements "feed the Stage-4 threshold decision", and row 13:190 says the probe cannot move thresholds; Stage 4 freezes after the probe, so row 13 is circular. The margin gate depends on an undefined "hand-coded heuristic", which makes it easier to pass.
**Why it matters:** The probe is the only Stage-2 decision; an ambiguous, after-the-fact gate is exactly what the amendment was written to prevent.
**Fix:** one-shot probe; pre-declare PROCEED/STOP ranges with no overlap and no redesign; freeze the Stage-4 β/m/decision rule *before* the probe; define the heuristic exactly; make the margin numeric and auditable.

### A8 — **MATERIAL** — the C4 / B_inv derivation is off by 2×, and the branching B_inv is not an evaluated arm

**Attacked:** §2.4:85–94; §7 row 8:185; ST7:199–200.
**Counterargument:** The text says "12 ops × 10 atoms × 2 orientations" = 240 combos, each 384 ops = 92,160 per level; two levels = 184,320; plus phase A 28,800 = 213,120 ≈ 44 % of budget. The proof uses 120 combos (46,080/level) and concludes ≈121k ≈ 25 %. The literal derivation is off by 2×. The "≈25–30 % solve rate" is a 0.29 injectivity estimate under uniform-orientation assumptions, plausible but not derived for the 4/8 shapes. F4 removes tasks the simple B_inv solves at 4× budget, but the "branching/ambiguous-preimage B_inv variant is not bounded" (93–94) and is not specified as an evaluated arm; ST7 says "if it solves >5 %" but nothing implements it. The F4 admission-yield < 20 % threshold is arbitrary (no derivation).
**Why it matters:** F4 is the main defense against a generic inversion shortcut; if the baseline/cost and the branching variant are not pinned down, the filter's effect on the admitted family — and therefore on learnability — is not auditable.
**Fix:** correct the op count (240 combos, ≈213k ops); specify the exact B_inv algorithm(s) and which one F4 uses; add the branching variant as a required evaluated arm; derive or justify 5 %/20 %; report per-op/shape yields.

### A9 — **MATERIAL** — AC5 is an honor system, not an enforceable surrogate rule

**Attacked:** §1.3 AC5:53–56; §5.1:133–137; §7 row 7:184.
**Counterargument:** AC5 permits "arbitrary scalar functions of paid behavior vectors and t" and forbids "applying the DSL operator table to construct or estimate an unpaid construction's behavior." Any hand-coded value-domain inversion, or a precomputed algebraic table, is a scalar function of paid data that estimates unpaid behavior; a learned network can approximate the operator. The only enforcement is "audit-based; a reviewer should grep the feature code path" (row 7). The ≈30–40 features are not frozen in the proof; "root op" and "atom indicator" are not obviously paid-behavior-only.
**Why it matters:** The surrogate-evaluator loophole is the exact route by which the learned arm could smuggle invertibility back in — the G0d/L1/L2 failure mode. An honor-system rule does not discharge protocol §2 item 1's "formal op-counting model" or the Stage-3 compute/information attack.
**Fix:** freeze the exact feature list (names, formulas, inputs) in a hash-bound annex; restrict features to declared primitives that do not range over the value domain with operator semantics; add a surrogate probe (can the feature set alone reconstruct the operator table?); make the code audit a Stage-4 freeze item.

### A10 — **MATERIAL** — the `k` conditioning variable is target-depth information that AC6 says is hidden

**Attacked:** §1.2:43–47 (`V(b(s), t, k)`), §5.1:137, §5.2:142 ("k = distance to the root"), AC6:56–57, §1.1:28.
**Counterargument:** k = distance to the root requires knowing whether the target is depth-3 or depth-4. The eval family contains both; AC6 says "no hidden program/shape/index/seed reaches any arm". If the task states its depth, AC6 is violated; if not, k cannot be computed as specified. The probe can use generator labels for k (measurement-only), but the deployed policy cannot. Either k is redefined as the search level (known) — then the mechanism is not distance-conditioned as claimed — or the design leaks depth.
**Why it matters:** "Distance-conditioned" is the mechanism's name and its key feature; an undefined k at eval makes the mechanism under-specified and makes the probe/eval comparison invalid.
**Fix:** define k operationally (e.g., expansions paid since phase A), state it in AC6, and either drop the "distance to root" claim or give the arm the depth and declare it as an allowed task input (owner decision).

### A11 — **MATERIAL** — the family and filters are not fully specified

**Attacked:** §1.1:22–34.
**Counterargument:** F1 "not representable by a shallow program" — "shallow" undefined; the 8 motif atoms are not listed; the 24-example draw procedure is not specified; F5 "no repeated/cancelling adjacent atoms" — "cancelling" undefined; F3 "brute-composition resistance" — the brute arm is not defined; F4 is prose only. The proof says "generator frozen in Stage 4" (22), but protocol §2 requires a fully specified family in Stage 2. The 840/201,600 counts assume no accidental collisions and exact enumeration; they are arithmetic, not a generator guarantee.
**Why it matters:** Without a full family specification, the derived numbers cannot be checked and Stage 4 is free to choose a different family.
**Fix:** specify the generator, filters, motif list, example draw, dedupe/collision handling, and freeze them in the Stage-2 artifact or a hash-bound annex.

### A12 — **MATERIAL** — the required template probe is missing

**Attacked:** §7 row 1:178; protocol §2 item 4:48–49.
**Counterargument:** No template probe is defined: what is supplied (comb shape? op positions? motif roles?), what is measured, what threshold, what happens if it is high. The G0d precedent P1 supplied the chain template and failed at 0.983; a P1-like probe here would supply the comb template + oracle ranking and likely solve ~1.0 at ~8.4 % of budget — the forcedness signal the protocol asks for. The proof mentions a probe only in the ledger; it is not a specification or an analysis.
**Why it matters:** The missing probe is the one that would test A1; protocol §2 item 4 explicitly requires it.
**Fix:** specify a P1-like probe with a pre-declared threshold (e.g., ≥0.95 = stop) and report it; if high, A1 is confirmed and the class stops.

### A13 — **MATERIAL** — most "Stage-2 stop rules" cannot fire in Stage 2

**Attacked:** §8:191–202; §3.2:111–113; §5.4:166.
**Counterargument:** ST1 (measured plain/random dev rate), ST2 (dev oracle rate), ST3 (measured random-priority dev rate), ST6 (dev O/lookup), ST7 (B_inv dev rate, F4 yield) all require solve-rate/coverage measurements the Stage-2 probe does not produce ("No dev *solve rate* is measured", 166). They are Stage-4/5 rules mislabeled Stage-2. ST9 ("any lemma refuted") is too broad — A16's boundary error would trigger it. ST4/ST5 overlap/contradict (A7).
**Why it matters:** A stop-rule set that mostly cannot fire at Stage 2 does not gate Stage 2; the artifact can "pass" while the real gates are deferred.
**Fix:** split Stage-2 gate rules (probe ranking, arithmetic) from Stage-4/5 rules (solve rates, O, B_inv); make each rule's measurement and timing explicit.

### A14 — **MATERIAL** — statistical power and the decision rule are not adequate or pre-declared

**Attacked:** §5.4:162–164; §9:206(v).
**Counterargument:** 3 dev seeds × ~100 depth-3 tasks; a 0.50 threshold at n ≈ 300 has ~50 % power at a true p = 0.47 (the β-implied 0.45 is below the threshold). The confirmatory 3 × 100 = 300 at β = 0.20 vs controls ≈ 0 is a large effect, but there is no per-seed consistency rule, no CI, no multiplicity/pooling declaration, no power analysis. A pooled 60/300 can hide one seed at 0.05. The proof admits "statistical sufficiency" is not established (206(v)) yet still uses the numbers as gates.
**Why it matters:** Protocol §3's attack surface includes statistical validity; a PASS/FAIL rule without power/per-seed rules is not honest.
**Fix:** pre-declare n, per-seed minimum, CI/lower bound, pooling, multiplicity, and power at the β-implied p; increase n or accept a wider HOLD band; report all seeds.

### A15 — **MATERIAL** — the probe's 900 s cap is arithmetically likely to be exceeded

**Attacked:** §5.2:138–143; §5.4:157–158.
**Counterargument:** 3,000 depth-1 tasks × 28,800 ops = 86.4M/seed; 500 depth-2 tasks × expected 2.4M ops = 1.2B/seed; 3 seeds ≈ 3.9B ops, plus augmentation ≈ 0.3–0.4B, ≈ 4.2B. The prior L1 run did 3 seeds × 3,000 depth-1 self-solves in 76.6 s (≈ 3.4M counted ops/s), implying ≈ 1,240 s — above the 900 s cap. A cap hit is declared "incomplete diagnostic (not a pass)" (158), so the probe would likely produce no signal and Stage 2 would end without a diagnostic. The "≈5–8 CPU-minutes" estimate is unsupported by the declared data sizes.
**Why it matters:** The one permitted probe must be executable within its declared cap; otherwise the learnability premise cannot be exhibited and the class stops by default.
**Fix:** reduce depth-2 self-solves (e.g., 100/seed), raise the cap, or pre-declare a two-stage probe; re-estimate from actual solver throughput; make the cap-hit rule a STOP, not an "incomplete" pass.

### A16 — **MINOR** — small arithmetic/labeling/evidence-class slips

**Attacked:** §4.1:118–121; §3.2:112; §3.1:99–100; §5.4:155.
**Counterargument:** "cost 1,200 + 240·Σm ≤ 20,000 (equality at the boundary)" — at Σm = 78 the cost is 19,920 constructions = 478,080 ops, not 480,000; the exact boundary is 78.33, so no integer equality. "P(solve) ≥ Π p_l" is not a lower bound without independence; under independence it is equality. H1/H2 are tagged "measured" (112) but no Stage-2 arm/run measures their solve rates; the probe measures ranking. The resampled random 1.5×10⁻⁴ is not reproducible from the stated model (the fixed-priority 1.07×10⁻³ is). Seeds 13001/13002 appear as `candidate_index` in `g0d-output`; not seed reuse, but "unused by any prior line" should say "not used as seeds".
**Why it matters:** In a document whose authority rests on arithmetic and evidence tags, these are real slips.
**Fix:** correct the wording/tags; label H1/H2 unmeasured/derived; show the resampled derivation or drop it; clarify the seed wording.

### A17 — **PASS** — Lemma 1 and Lemma 2 arithmetic verified

I independently recomputed: 1,200 constructions = 28,800 ops; L₁ = 8×55 + 4×100 = 840 (the DSL has exactly 8 commutative ops — `add, mul, xor, and, or, max, min, add_plus_1` — and 4 non-commutative — `sub, sub_plus_3, two_a_plus_b, xor_shift_y`; verified read-only in `axion-lgs/dsl.py`); level-2 = (10×840 + 840×10)×12 = 201,600 = 4,838,400 ops; cumulative 202,800 = 4,867,200 ops = 10.14× the 480k budget; canonicalized level-2 = 8×8,400 + 4×16,800 = 134,400 = 3,225,600 ops = 6.72×. The level-2 count is complete for a generic size-ordered solver: at level 2 the only new combinations are atom + level-1 (two level-1 states compose to a 3-op program, i.e. level 3). Lemma 2: 1,200 + 2×240 = 1,680 = 40,320 ops = 8.4 %; 1,200 + 3×240 = 1,920 = 46,080 ops = 9.6 %; floor(451,200/5,760) = 78. These are correct **under the proof's stated assumptions** (no accidental behavior collisions; exact enumeration). A truly massive collision rate (level-1 pool < 83) would be needed to change the conclusion; the proof should state that assumption rather than leave it implicit.
**Caveat:** Lemma 1's plain = 0 is conditional on F2 and strict size order (A2); the arithmetic is sound, the interpretation is the issue. **Fix:** none for the arithmetic; state the no-collision assumption explicitly.

### A18 — **PASS** — no-run evidence and evidence-class discipline

`axion-search/` contains only the protocol, proposal, and proof; there is no `dev-probe-output/`, no probe JSON/markdown, and no new files. `git status --porcelain` was empty before this review. The proof's "no code/no runs" claim is consistent with the workspace. The proof's `[J]` tags, "derived" labels, and §10 non-claims are honest; no measured claim is made. I cannot prove no process ran outside the workspace, but no artifact exists.
**Caveat:** The g0d outputs do contain 13001/13002 as `candidate_index`; that is not seed reuse, but it weakens the literal "unused by any prior line" wording (A16). **Fix:** none for the evidence class; correct the seed wording (A16).

### A19 — **PASS** — the macro is paid and the learned-content contrast isolates V

The batch's 240 constructions are paid (5,760 ops), not uncharged; phase A is paid and shared; atom behaviors are waived identically (AC2); the learned-vs-random-priority contrast isolates V; the proof discloses that the macro is hand-coded and asks for macro-only/plain-batch variants (§9:209–210). "Does the macro do the real work?" — the macro does the structural expansion; V does the ordering; the learned-content contrast is clean, but the absolute rate is macro-dependent and the claim boundary should say so.
**Caveat:** the macro is also the template-alignment problem (A1); paid does not mean innocent. **Fix:** state the macro dependence of the absolute rate in the claim boundary and keep the learned-vs-random contrast as the attributed result.

## 3. The sharp questions, answered

- **Plain = strawman?** Partly. It is a legitimate *provable hardness bound* for a strict size order, but not a fair primary plain baseline; the fair control is random-priority batch. The "0 vs 1" headline overstates the discrimination; the real gap is ≈1.1×10⁻³ vs 0.20. **MATERIAL (A2).**
- **Family-shape covert template?** Yes, on the current specification. The family is the batch macro's closure; the guided policy is atom-extension-only, which Stage 1 explicitly ruled out. The disclosure does not cure the violation of audit condition (a). **FATAL (A1).**
- **Does the macro do the real work?** The macro does the structural expansion; V does the ordering. The learned-vs-random contrast is clean (PASS, A19), but the absolute headroom is macro-dependent and template-conditioned (A1). The proof should not let "V only" imply "no hand-coded solver in the absolute result".
- **Augmentation admissible?** Not as specified. It is a construction-derived label regime, not self-search traces; it is shape-biased; and ST8 defers the governance to Stage 3 with a conjunction that can fail to fire. Conditionally admissible only with explicit owner/protocol acceptance, all-shape generation, no eval-task-derived augmentation, and probe O/lookup. **MATERIAL (A3).**
- **B_inv / F4 sound?** The direction is right (F4 is a legitimate mechanism-agnostic filter), but the arithmetic is off 2× (≈213k, not ≈121k), the 0.29 solve-rate estimate is coarse, the branching variant is unbounded and not an evaluated arm, and the 5 %/20 % thresholds are unjustified. **MATERIAL (A8).**
- **Probe non-gameable?** No: dev depth-3 in the fit list (A4), canonical trajectory (A5), marginal-only/depth-4 gate (A6), ST4 contradiction and "one redesign" (A7), probe→threshold (A7/A9), undefined heuristic, and a likely cap hit (A15). **MATERIAL (A4–A7, A14, A15).**
- **Power adequate?** No. 3×100 at β = 0.20 is a large-effect design, but the probe's 0.50 threshold has ~50 % power at the β-implied 0.45; no per-seed/CI/multiplicity/pooling rules. The proof admits it; Stage 4 must fix it. **MATERIAL (A14).**
- **AC5 enforceable?** No. It is audit-based and permits "arbitrary scalar functions"; the feature list is not frozen; a value-domain inversion or a learned surrogate fits the letter of the rule. **MATERIAL (A9).**
- **Non-vacuity real?** Partially. The m-ladder plus absolute floor plus ≈10× lift is a genuine improvement over the binary E2 oracle, but the ladder is analytic, not an arm; the probe gate's joint/depth-4 issues mean the stated β is not implied; the "one redesign" reintroduces researcher freedom. **MATERIAL (A6, A7, A13).**
- **Ledger completeness?** Row 1 is the weakest (it admits the shape prior but calls it non-fatal); row 3 is misleading (F3/F4 guarantee C1/B_inv ≈ 0 by construction — the same "filter-guaranteed" pattern the audit record flagged for G0c-v2); row 13 is circular; the ledger lacks rows for the `k`/depth leak (A10), the augmentation shape bias (A3), and the probe fit leakage (A4). **MATERIAL (A1, A3, A8, A10).**
- **§9 honest assessment?** The list of what it cannot establish is honest and useful; the probability estimate is a judgment, not a derivation, and does not condition on A1; it should not be used as a gate. **MINOR.**

## 4. Overall verdict, required fixes, limitations, stop

**Verdict: `DOES-NOT-SURVIVE`.** The proof's counting core is a real contribution: Lemma 1's plain-unattainability, Lemma 2's batch-oracle cost, the corrected random floor, and the accounting contract are sound and reusable. But a Stage-2 proof must show headroom on a family that satisfies the audit conditions, and this one does not: the depth-homogeneous family and the atom-extension batch macro are the same composition step, so the guided solver is a shape-aware policy, not the generic solver Stage 1 required. The proof's own §9(iii) concedes it cannot establish innocence, and the required template probe (which would test it) is not specified. The C3 augmentation, the probe's fit list/canonical trajectory/marginal gate, ST4's contradiction, the C4 arithmetic, and AC5's unenforceability are material and would each need fixing; together they are not a wording patch but a redesign. A redesigned Stage-2 — mixed-shape family, genuinely generic any-two-state solver, no atom-extension macro, one-shot probe, frozen family/features/statistics — may be viable and would inherit the sound lemmas. This artifact cannot go to Stage 4.

**(a) Minimal required fixes (for a new Stage-2 attempt; not a Stage-4 freeze of this design):**
1. Replace the atom-extension macro with a generic any-two-state construction action for every arm; use a mixed-shape or non-comb-closed family; re-derive plain/oracle/random costs and the headroom.
2. Resolve C3: explicit owner/protocol acceptance of a declared constructed-label regime, or reject it and stop; generate all shapes/orientations; no eval-task-derived augmentation; probe O/lookup.
3. Fix the probe: depth-3 dev instances measurement-only; dynamic L2* ranking; joint top-m rate; depth-4 at 0.585; one-shot no-redesign; freeze β/m/decision before the probe.
4. Freeze the family/filters/feature list/heuristic and the `k` definition; add the template probe and the branching B_inv arm; correct the C4 count.
5. Fix the stop-rule split (Stage-2 vs Stage-4/5), the ST4/§5.4 overlap, and the statistical power/per-seed rule.
6. Re-check the probe cap/data sizes against the solver's measured throughput; make cap-hit a STOP.

**(b) Findings that could be accepted as limitations (with the claim narrowed):**
- The depth-homogeneous restriction *if* the owner re-scopes M1 to a declared template-conditioned mechanism and drops the non-forced claim. That is not the project's Stage-2 question, so I do not recommend it.
- 3 seeds × 100 tasks if the confirmatory claim is explicitly a bounded diagnostic and Stage 4 pre-declares a wide HOLD band.
- Plain = 0 as a hardness bound (not as the primary plain result).
- Training compute outside the eval budget (disclosed; matched across learned controls), the no-collision assumption in L₁ = 840, and single-machine/synthetic scope.

**(c) What should stop now:** M1 as specified. The template-conditioned macro (A1) is a Stage-2 failure under the protocol's stop rule ("architecture-bound … stop rather than soften the test", protocol §7:130). If the owner rejects the C3 augmentation, M1 also stops by the proof's own ST8 expectation. The class can be re-proposed; the counting/accounting core should be kept.

## 5. What I could NOT verify

- No probe, ranking, AUC, top-k, or solve rate exists; the learnability/depth-transfer premise is **untested** (by design). I did not run anything.
- The family generator and filters F1–F5 are not implemented in this line; I verified the arithmetic under the stated assumptions, not the generator's behavior, collision rate, or admission yield.
- The "hand-coded heuristic", the shuffled-label procedure, the exact 30–40 features, and the `k` definition are not specified, so their fairness/enforceability cannot be checked.
- The B_inv 0.29 solve-rate estimate depends on uniform orientation/injectivity assumptions I could not derive from the family shapes; the resampled 1.5×10⁻⁴ random floor has no visible derivation (the fixed-priority 1.07×10⁻³ does).
- The probe cap estimate uses the prior L1 run's 76.6 s / 3-seed timing as a rough throughput benchmark, not a measurement of this probe; the actual interpreter/CPU could differ.
- Confirmatory power cannot be assessed without the Stage-4 decision rule (which does not exist yet).
- Seed reuse: I found 13001/13002 only as `candidate_index` in `g0d-output` JSONs, not as seeds; I cannot prove no unlogged prior use of the seed range.
- I cannot prove no code/process ran outside the workspace; the absence of artifacts is consistent with the proof's claim but is not a negative proof.
- The designer's point-by-point response (protocol §3) is not part of this file and remains outstanding.

## 6. Non-claims

This is a design review, not a result. No capability, novelty, efficiency, robustness, language, or frontier claim follows from it; no positive or negative learning claim is established. This review authorizes no run, no probe, no code, and no threshold movement. The proof's derived numbers remain analysis; nothing here converts them into measurements. The only file written is this one.
