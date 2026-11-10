# AXION prototype — implementation and reconciliation notes

**Status:** implementation draft, 2026-11-09. **One bounded three-seed screening run has been executed** (26 s wall inside a 600 s cap; Python 3.14.7 / numpy 2.5.3; payload, verdict, and metadata in `benchmark-output/`). The frozen-protocol verdict is **FAIL**, localized to the C5/H5 primitive-recovery gates: all capability, margin, oracle-gap, and oracle-DAG gates passed (BSRN query mean 0.9095 vs AMSR 0.3512; margin 0.5583; recovery 14/18 slots; exact oracle 1.0000). **The owner retired BSRN-Joint as lead candidate on 2026-11-09 (ADR-007); the package and executed artifacts are retained as exploratory evidence.** The run is `executed_by_invoker_not_independently_reviewed`; thresholds were frozen before the run and not changed afterwards; no compute-efficiency claim is made; runtime compliance remains `not_monitored_at_runtime`. A bounded preflight (finite-difference gradients, two-step updates, evaluator template/mismatch checks) passed earlier the same day. A second static review pass on 2026-11-09 found and fixed two blocking defects — a Phase-1 backward-callback arity mismatch in `prototype.py` and a missing held-out-index/pair binding in `evaluate_results.py` — and clarified the C5/H5 granularity in `benchmark-protocol.md`.

## Files in this package

- `prototype.py` — clean-room minimal BSRN-vs-AMSR screen with real parameter updates.
- `benchmark-protocol.md` — pre-run protocol, fixed thresholds, output schema, and governance.
- `evaluate_results.py` — strict schema/config validator and PASS/HOLD/FAIL evaluator.
- `run-results.json` — null `not_run` results template; `seeds` and `aggregate` are null.
- `preflight.py` — bounded preflight harness (7 checks); executed 2026-11-09, all checks passed, reports in `preflight-output/`.
- `benchmark-output/` — first executed screening run (payload, evaluator verdict JSON, provenance metadata, and `RESULTS-SUMMARY.md`); untracked local artifacts.
- `engine-design.md`, `decision.md`, `prior-art.md`, `limitations.md` — design, ADR, positioning, and limitations.
- `IMPLEMENTATION-NOTES.md` — this file.

No original Gemini package, protocol, evaluator, or results file was available in the workspace. This is therefore a **replacement implementation**, not a verified patch against the pasted source. The protocol, evaluator, template, and source were statically reconciled in earlier passes, but that reconciliation was incomplete: the second static pass found and fixed a Phase-1 callback arity defect and a missing evaluator binding between `heldout_index` and `pair`. A bounded preflight has since executed (see below); the full benchmark path has not, and no static review establishes that all implementation blockers are caught.

## What Phase 1 actually updates

- **BSRN:** shared bilinear skill bank `W[k, i, j, m]` with `K=6`, `V=8`; softmax over output `m`; pair-level routing logits `R[24 training pairs, 2 slots, 6 skills]`; softmax routing over skills; effective table per slot is the routing-weighted mixture of the six skill tables.
- **AMSR:** same routing initialization, same examples, same batch order, same family exposure, same optimizer, and same 400 updates; only the skill-table parameterization differs: `W_L[k, i, m] + W_R[k, j, m]`.
- Loss: mean cross-entropy on the final graph output. Intermediate states are unobserved and are marginalized through the soft distributions. The known family ID selects the graph template in Phase 1.
- 400 **actual** `Adam.step` calls per model per seed, batch size 64. There is no validation early stopping in this implementation.
- Initialization: BSRN skill logits `N(0, 0.1)`; AMSR factors `N(0, 0.1/sqrt(2))` each; shared routing logits `N(0, 0.01)` drawn identically for both models.
- Gradient clipping: global norm 10.0 for both models.
- `--holdout-f4` excludes F4 from Phase 1 only (24 pairs × 3 families × 96 = 6,912 examples). Phase 2 still evaluates all four families.

## What Phase 2 actually updates

- The learned skill bank is frozen.
- Each held-out task (held-out operator pair × family) starts with routing logits `(2, 6)` and, for Joint models, topology logits `(4, )` at zero.
- 120 **actual** Adam updates per task on the support cross-entropy. Only support inputs and support labels are used.
- **BSRN_Joint / AMSR_Joint:** adapt both operator-slot routing and topology mixture weights over the four supplied graph templates.
- **BSRN_Oracle_DAG:** topology is fixed to the true family one-hot; only operator routing is adapted, with the same 120 updates.
- **Exact_Symbolic_Oracle:** no learning; enumerates 4 graph templates × 36 operator pairs (144 candidates) against support labels, then evaluates the selected candidate on query labels. It has zero optimizer steps.
- Query labels are used only after adaptation, for evaluation. They are never used for loss, selection, or early stopping.

## Schedule parity

| Item | BSRN_Joint | AMSR_Joint |
|---|---|---|
| Dataset and batch plan | identical per seed | identical per seed |
| Phase 1 families (default) | F1–F4 | F1–F4 |
| Phase 1 families (`--holdout-f4`) | F1–F3 | F1–F3 |
| Phase 1 steps | 400 | 400 |
| Phase 1 batch size | 64 | 64 |
| Phase 1 optimizer | Adam, lr 0.05, clip 10 | same |
| Initial routing logits | identical draw | identical draw |
| Phase 2 tasks | 48 per seed | 48 per seed |
| Phase 2 support / query | 48 / 128 | 48 / 128 |
| Phase 2 updates per task | 120 | 120 |
| Phase 2 optimizer | Adam, lr 0.05, clip 10 | same |
| Table parameterization | bilinear `W[k,i,j,m]` | additive `W_L[k,i,m]+W_R[k,j,m]` |

Phase 1 parameter counts differ by construction: BSRN has 3,360 parameters (3,072 skill logits + 288 routing logits); AMSR has 1,056 (768 additive logits + 288 routing logits). This is the controlled representation difference, not evidence of compute efficiency. Wall-clock fields are descriptive only. Equal update counts do not imply equal arithmetic, FLOPs, memory traffic, or wall-clock time.

## Reconciliation performed statically

1. **Model keys:** the source, protocol, template, and evaluator use exactly `BSRN_Joint`, `AMSR_Joint`, `BSRN_Oracle_DAG`, and `Exact_Symbolic_Oracle`. The old `MT_MLP` and `MT_Transformer` keys are not evaluated; they appear only as removed-model provenance (`removed_models` in the source config and template, the protocol's removal note, and the evaluator's expected-provenance check).
2. **Phase 1 step count:** 400 means 400 real optimizer updates, not loop passes.
3. **Phase 2 step count:** 120 real updates per task; 48 tasks per seed; 5,760 updates per trained model per seed. The exact reference has zero.
4. **Primitive-recovery schema:** one-to-one permutation plus `matched`, `fraction = matched / 6`, and `entry_accuracy`. The evaluator rejects duplicate assignments and inconsistent fractions.
5. **Compute claims:** no `ops_ratio = 1.00` or compute-to-capability gate. The framing is matched schedule only.
6. **F4 holdout language:** `--holdout-f4` is implemented in the CLI and config. F4 is excluded from Phase 1 but remains in the known Phase 2 template menu; this is not unknown-topology discovery.
7. **Thresholds:** the source emits the frozen block; the template carries the same block; the evaluator requires an exact key/value match. Thresholds are not changed after seeing results.
8. **Config binding:** the evaluator checks the protocol version, seeds, split, example counts, phase schedules, optimizer, initialization, parameter counts, model keys, and claim scope. It also recomputes the aggregate from seed records.
9. **Compliance status:** the output labels constraint flags as declared by the code and `runtime_monitoring: not_monitored_at_runtime`. These are not observed compliance claims.
10. **Overwrite protection:** `prototype.py` refuses to replace an existing output file unless `--overwrite` is passed.
11. **Phase-1 callback arity (fixed in the second static pass):** `_train_phase1` calls `table_backward_fn(m, g_t, routing, *params)`. `table_backward_bsrn` now accepts the skill-bank forward parameter, which its gradient does not use because the gradient follows from `m = softmax(w / TAU)`; this gives the BSRN and AMSR callbacks the same arity contract. Before this fix the BSRN Phase-1 path raised `TypeError` before the first `optimizer.step`, so its 400 reported updates were unreachable; the AMSR path was unaffected.
12. **Held-out index/pair binding (fixed in the second static pass):** `evaluate_results.py` now rejects any per-task record whose `pair` is not `EXPECTED_HELDOUT_PAIRS[heldout_index]` in the fixed held-out ordering, in addition to requiring that the pair be some held-out pair.
13. **C5/H5 granularity (protocol clarification):** `benchmark-protocol.md` now distinguishes the continuous recovery thresholds from the realizable three-seed outcomes: per-seed recovery fraction is `matched/6`, so the three-seed mean is always `k/18`; the C5 mean threshold effectively requires `>= 17/18`, the C5 minimum-seed threshold `>= 5/6`, and the H5 mean threshold `>= 15/18`. No numeric threshold value changed.

## Bounded preflight executed (2026-11-09)

Authorized run: interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), hard wall-clock cap 120 s, output directory `preflight-output/`. Command: `python3 axion-engine-next/preflight.py --output-dir preflight-output --cap-seconds 120`. Elapsed ≈ 1.85 s; exit code 0. Passing report: `preflight-output/preflight-20261109T080851Z.json`. Nothing was committed or pushed.

All seven preflight checks passed:

1. **Environment:** Python 3.14.7 / numpy 2.5.3, macOS arm64.
2. **Constants/template:** 24 training / 12 held-out pairs with identical source-evaluator ordering, 17 identical threshold keys/values, four model keys, `not_run` template, and callback arities 4 (BSRN) / 5 (AMSR).
3. **Phase-1 gradients:** central finite differences matched the analytic gradients for BSRN and AMSR on a mixed-family batch and an F4-only batch; max |analytic − numeric| was 2.1e-10 to 4.4e-10 (numeric gradient scales 8.7e-4 to 2.2e-2).
4. **Phase-2 gradients:** central finite differences matched the analytic operator-routing, topology-β, and fixed-topology oracle-DAG gradients on F1–F4; max |analytic − numeric| was 1.2e-10 to 4.5e-10.
5. **Phase-1 real updates:** two actual Adam steps through `train_bsrn_phase1` and `train_amsr_phase1` each — `optimizer_steps == 2`, parameters moved by ≈0.1001, routing logits by ≈0.1001, effective tables changed, and losses were finite.
6. **Evaluator template:** accepted the checked-in `run-results.json` and returned `NOT_RUN` with schema and threshold binding valid.
7. **Evaluator mismatch:** rejected held-out index 0 paired with `(0, 3)` (itself a valid held-out pair) via the index/pair binding, while a correct summary was accepted.

The first harness run failed only its Phase-2 loss-consistency assertion because the harness compared the evaluator's **summed** support loss with its own **mean** loss (ratio exactly 48 = support size). That was a preflight-harness defect, not a package defect; the comparison was corrected in `preflight.py` and the run repeated. The first report is preserved at `preflight-output/preflight-20261109T080825Z.json`.

**Evidence boundary:** these are verified local preflight results on small batches and two optimizer steps only. They do not demonstrate convergence, full 400/120-step behavior, full executed-payload evaluator behavior, or any benchmark outcome. No benchmark run had occurred at the time of that preflight; a later bounded run is recorded below.

## First bounded screening run executed (2026-11-09)

Authorized single run: `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), 600 s hard wall cap (not hit; actual 26 s), output `benchmark-output/`. Commands: `prototype.py --output benchmark-output/screen-20261109T081359Z.json`, then `evaluate_results.py --input … --format json`. Exit codes 0/0. Payload `benchmark-output/screen-20261109T081359Z.json` (≈276 KB); verdict `benchmark-output/screen-20261109T081359Z-evaluation.json`; provenance `benchmark-output/run-metadata-20261109T081359Z.json`; summary `benchmark-output/RESULTS-SUMMARY.md`. Nothing was committed or pushed; the null template `run-results.json` is unchanged.

**Protocol verdict: FAIL.** Frozen rules require all C1–C7 for PASS and all H1–H5 for HOLD. C1–C4, C6, C7 and H1–H4 passed; **C5 and H5 (primitive recovery) failed**, so the protocol declares FAIL.

| Metric | Executed result |
|---|---|
| BSRN_Joint query mean / min seed | 0.9095 / 0.8621 |
| AMSR_Joint query mean | 0.3512 |
| BSRN − AMSR mean margin (per-seed) | 0.5583 (0.5137 / 0.4985 / 0.6626) |
| Per-family margin (F1–F4) | 0.5946 / 0.5794 / 0.6339 / 0.4251 |
| BSRN_Oracle_DAG query mean | 0.9092 |
| Exact_Symbolic_Oracle query mean | 1.0000 (all seeds/families) |
| Symbolic-oracle gap | 0.0905 (C6 limit 0.15) |
| BSRN primitive recovery matched / seed | 4 / 4 / 6 → 14 of 18 slots; mean 0.7778 |
| BSRN entry accuracy mean | 0.9175 |
| AMSR primitive recovery matched / seed | 1 / 1 / 1 |

**Interpretation (screening only):** capability transfer and oracle proximity passed every capability gate, but exact one-to-one tables were recovered only in 14/18 seed×skill slots. That is below the frozen C5 requirement (realizable mean cutoff 17/18) and below the frozen H5 requirement (realizable mean cutoff 15/18 = 0.8333), so neither PASS nor HOLD applies. This is a capability/recovery dissociation, not evidence that the metric is wrong; thresholds must not be changed after seeing the result. The run used three fixed seeds and a single invocation, so no significance, stability, compute-efficiency, or general-capability claim is supported. The exact symbolic oracle's 1.0000 accuracy is a measured reference in this run (it was previously unmeasured) but remains a non-learned control.

**Determinism rerun (2026-11-09):** a second invocation with the identical protocol (`benchmark-output/repro-20261109T101508Z/`, 28 s, exit 0; same interpreter, 300 s cap versus the canonical run's 600 s cap, neither hit) reproduced the numeric payload exactly after removing only `generated_at_utc` and `wall_clock_seconds_descriptive_only`: 0 differing fields across the whole payload, identical evaluator JSON (verdict FAIL). This is a same-machine pipeline determinism check, not new scientific evidence.

**Independent-context audit (2026-11-09):** a fresh-context auditor ran a read-only, same-artifact cross-check (`benchmark-output/audit-20261109T102344Z.json`). It independently recomputed all 17 frozen thresholds from protocol §6 and the evaluator source, reconfirmed the gate booleans and the FAIL verdict, and found no material numerical or schema discrepancy: seed/model/task counts, held-out index→pair binding, 48/128 support/query granularity, 400/9,216 Phase-1 and 120/0 Phase-2 step counts, `holdout_f4: false`, aggregate statistics, and `matched/6` permutations all recomputed cleanly. Static checks confirmed Phase 1 uses `TRAIN_PAIRS` only, Phase 2 adapts on `support_y` only, query labels are used only after the 120-step loop, `optimizer.step` operates on computed gradients, the exact oracle scores candidates on support labels only, and the executed source hashes match HEAD. It also corroborated the determinism comparison. Findings: (i) the rerun cap wording is corrected above; (ii) the executed `prototype.py` docstring and the protocol header retain pre-run status text — both are intentionally preserved, because editing the executed source would break its recorded SHA-256 provenance (`ce6fb27c…`) and the protocol is a frozen pre-run specification, so current status lives here and in the context file; (iii) on 3 of 48 tasks per seed (positions 1, 29, 31) the exact oracle's `selected_graph`/`selected_p1`/`selected_p2` differ from the generating composition, but an exhaustive check over all 512 input triples found all 9 cases function-equivalent (e.g. F1/F2 with (P0,P0) both compute a+b+c), so this is a benchmark identifiability property — `selected_*` must not be read as a unique ground-truth identification — and accuracy is 1.0 on those tasks. Audit limitations: same-artifact cross-check by another agent instance, not the project's designated external independent review and not an independent reimplementation; provenance metadata is self-attested; runtime remains `not_monitored_at_runtime`; the payload contains no raw triples; determinism is same-machine only.

**Next decision is owner-level:** accept the FAIL and retire/revise the screening candidate, commission independent review/reproduction, or pre-register a new follow-up (without retroactively changing C5/H5). No automatic scale-up.

**Disposition and external review:** the owner retired BSRN-Joint as lead candidate on 2026-11-09 (ADR-007; context §24) and selected the pause-compute path. All further compute on it is paused, and the implementation, frozen protocol, payload, verdict, determinism rerun, audit, and review packet are retained as exploratory evidence. A read-only external independent-review packet is prepared at `benchmark-output/review-packet/` (`REVIEW-PACKET.md` plus `review-manifest.json` with SHA-256 hashes of every artifact). The run remains `not_independently_reviewed` until that review returns; the packet authorizes no runs, code changes, threshold changes, commits, or publication.

## Assumptions and blockers

- **The prototype uses numpy analytic gradients, not an autograd framework.** No autograd framework was confirmed available in the authoring environment. The manual derivatives and indexing were statically reviewed and then passed a small-batch central finite-difference check in the bounded preflight; that is evidence for the checked configurations only, not for full-training numerical behavior.
- **The prototype and evaluator have now been executed end-to-end once.** A bounded preflight (small-batch finite-difference gradients, two Phase-1 Adam steps per model, evaluator template/mismatch checks) ran first, followed by one bounded three-seed screening run with evaluator validation (2026-11-09). The run is invoker-executed, not independently reviewed; independent reproduction has not occurred.
- **numpy is required.** In this workspace, default `python3` (3.15) has no numpy; `/opt/homebrew/bin/python3.14` does. Do not install packages. Confirm the intended runner before execution.
- **A finite-difference gradient check, two-step update checks, and one full three-seed run have now executed.** The single run cleared the capability, margin, and oracle-related gates but failed the C5/H5 primitive-recovery gates; convergence robustness across runs or independent implementations is unknown.
- **Convergence robustness is unknown.** In the one executed run, BSRN Phase-1 loss fell to 0.34 / 0.30 / 0.03 across seeds while AMSR stayed near 1.4–1.7; one run is not a stability or generalization result, and a failure would be a legitimate screening outcome rather than a reason to scale up.
- **Static review is not run-readiness.** An independent static review was recorded in the context file (§20), but a later second static pass (§21) found two blocking defects that review missed, including the Phase-1 callback arity mismatch. However careful, static review does not establish behavioral correctness or that all blockers are caught; the two fixes in this pass are also static corrections only.
- **No network, pretrained weights, external model calls, data upload, paid compute, commit, or push were used.**

## Static-review checklist

- [x] Model keys and primitive-recovery schema match across source, protocol, template, and evaluator (static inspection).
- [x] All four Phase 2 families are always evaluated, including under `--holdout-f4`.
- [x] Support/query construction is disjoint by index; `task_backward` receives support labels only.
- [x] F4 backward path reviewed statically, including the shared `T1` for `s1` and the final operator.
- [x] `g_beta` uses an unnormalized sum after the loss gradient has already been normalized by the support size.
- [x] `optimizer_steps` is tied to actual `Adam.step` calls in both phases.
- [x] Fake `MT_MLP`/`MT_Transformer` model keys are absent from the evaluated set.
- [x] Compute-to-capability language is replaced by matched-schedule language and descriptive runtime.
- [x] Before this run, all results were `not_run`; the executed payload is labeled `executed_by_invoker_not_independently_reviewed` and runtime compliance remains `not_monitored_at_runtime`.
- [x] BSRN Phase-1 backward callback arity matches `_train_phase1`'s `(m, g_t, routing, *params)` call; AMSR callback unchanged (static inspection, second pass).
- [x] Evaluator rejects a held-out `pair` that does not match its `heldout_index` in the fixed ordering (static inspection, second pass).
- [x] Protocol C5/H5 wording distinguishes continuous thresholds from realizable three-seed outcomes, with numeric thresholds unchanged (static inspection, second pass).
- [x] Finite-difference gradient checks passed in the bounded preflight: Phase 1 for BSRN/AMSR including F4, and Phase 2 routing + topology-β for F1–F4 plus the oracle-DAG path (small batches only).
- [x] Two-step Phase-1 real-update checks passed for BSRN and AMSR in the bounded preflight (exact step counts; params, routing, and tables changed).
- [x] Evaluator accepted the `not_run` template and rejected a mismatched held-out index/pair in the bounded preflight.
- [x] One bounded three-seed screening run executed end-to-end and was validated by the evaluator (2026-11-09; invoker-run, not independently reviewed); verdict FAIL localized to C5/H5 primitive recovery.
- [x] Determinism rerun reproduced the numeric payload exactly (0 differing fields after stripping timestamps/wall-clock; identical evaluator JSON), and a fresh-context same-artifact audit reconfirmed every gate, the thresholds, schema/data integrity, and the FAIL verdict.
- [ ] The project's designated external independent review/reproduction, the `--holdout-f4` condition, and the owner's keep/revise/retire decision remain open; no automatic scale-up.
