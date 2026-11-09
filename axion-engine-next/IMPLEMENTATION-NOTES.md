# AXION prototype — implementation and reconciliation notes

**Status:** implementation draft, 2026-11-09. **Not executed and not behavior-tested.** The Python files have passed a static `ast.parse` syntax check only. A second static review pass on 2026-11-09 found and fixed two blocking defects — a Phase-1 backward-callback arity mismatch in `prototype.py` and a missing held-out-index/pair binding in `evaluate_results.py` — and clarified the C5/H5 granularity in `benchmark-protocol.md`. The earlier "statically reconciled" status was therefore incomplete. No empirical result exists. All empirical claims remain `not_run`, and runtime policy compliance remains `not_monitored_at_runtime`.

## Files in this package

- `prototype.py` — clean-room minimal BSRN-vs-AMSR screen with real parameter updates.
- `benchmark-protocol.md` — pre-run protocol, fixed thresholds, output schema, and governance.
- `evaluate_results.py` — strict schema/config validator and PASS/HOLD/FAIL evaluator.
- `run-results.json` — null `not_run` results template; `seeds` and `aggregate` are null.
- `engine-design.md`, `decision.md`, `prior-art.md`, `limitations.md` — design, ADR, positioning, and limitations.
- `IMPLEMENTATION-NOTES.md` — this file.

No original Gemini package, protocol, evaluator, or results file was available in the workspace. This is therefore a **replacement implementation**, not a verified patch against the pasted source. The protocol, evaluator, template, and source were statically reconciled in earlier passes, but that reconciliation was incomplete: the second static pass found and fixed a Phase-1 callback arity defect and a missing evaluator binding between `heldout_index` and `pair`. No execution or behavior test has occurred, and no static review establishes that all implementation blockers are caught.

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

## Assumptions and blockers

- **The prototype uses numpy analytic gradients, not an autograd framework.** No autograd framework was confirmed available in the authoring environment. The manual derivatives and indexing have only been statically reviewed; this is not evidence of numerical correctness.
- **The prototype and evaluator have not been executed.** Syntax was checked with `ast.parse`; analytic gradients, indexing, evaluator branches, and output compatibility have only been statically reviewed.
- **numpy is required.** In this workspace, default `python3` (3.15) has no numpy; `/opt/homebrew/bin/python3.14` does. Do not install packages. Confirm the intended runner before execution.
- **No finite-difference gradient check, smoke test, convergence test, or evaluator test has run.** These require separate explicit owner authorization.
- **Convergence is unknown.** A successful optimization is not guaranteed; a failure would be a legitimate screening result, not a reason to scale up.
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
- [x] All results remain `not_run`; runtime compliance is `not_monitored_at_runtime`.
- [x] BSRN Phase-1 backward callback arity matches `_train_phase1`'s `(m, g_t, routing, *params)` call; AMSR callback unchanged (static inspection, second pass).
- [x] Evaluator rejects a held-out `pair` that does not match its `heldout_index` in the fixed ordering (static inspection, second pass).
- [x] Protocol C5/H5 wording distinguishes continuous thresholds from realizable three-seed outcomes, with numeric thresholds unchanged (static inspection, second pass).
- [ ] Runtime gradient check, smoke run, convergence check, and evaluator test remain blocked pending explicit authorization.
