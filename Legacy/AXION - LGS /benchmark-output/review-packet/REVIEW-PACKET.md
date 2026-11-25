# AXION — External Independent Review Packet

**Prepared:** 2026-11-09 (Asia/Bangkok).  
**Prepared by:** AXION primary engineering agent, on owner instruction.  
**Owner decision:** path A — pause all further compute and commission an external independent review of the first executed screening run. **The candidate BSRN-Joint was subsequently retired as lead on 2026-11-09 (ADR-007) and is retained as exploratory evidence; this review is archival due diligence on the executed result, not a gate for scaling or a decision to revive the candidate.**  
**Review mode:** READ-ONLY. Nothing in this packet authorizes a new training/benchmark run, a code change, a threshold change, a commit, a push, or a public release.

---

## 1. What you are reviewing

One archived execution of the pre-registered synthetic screen **BSRN-Joint vs AMSR-Joint** (protocol `axion-bsrn-screen/0.2-learning`), plus:

- the source that produced it (exact SHA-256 recorded below),
- the evaluator verdict on the payload,
- the run/provenance metadata,
- a same-machine determinism rerun,
- a same-artifact audit performed by another agent instance (not the designated external review — you are that review).

The run was executed locally on CPU with synthetic data only. It is labeled `execution_status: executed_by_invoker_not_independently_reviewed`. **The frozen protocol's verdict is FAIL**, localized to the C5/H5 primitive-recovery gates; all capability, margin, oracle-gap, and oracle-DAG gates passed.

## 2. Headline result (to be verified, not trusted)

| Item | Value |
|---|---|
| Protocol version | `axion-bsrn-screen/0.2-learning` |
| Seeds | 101, 102, 103 (all present) |
| `BSRN_Joint` query accuracy mean / min seed | 0.9094509548611112 / 0.8621419270833334 |
| `AMSR_Joint` query accuracy mean | 0.3511827256944444 |
| BSRN − AMSR mean margin | 0.5582682291666667 |
| `BSRN_Oracle_DAG` query mean | 0.9091796875 |
| `Exact_Symbolic_Oracle` query mean | 1.0000 (all seeds/families) |
| Symbolic-oracle gap | 0.09054904513888884 (C6 limit 0.15) |
| BSRN primitive recovery matched / seed | 4 / 4 / 6 → 14 of 18 slots; fraction mean 0.7777777777777777 |
| C5 fraction min seed / entry accuracy mean | 0.6666666666666666 / 0.9175347222222222 |
| **Verdict** | **FAIL** — C1–C4, C6, C7 pass; C5 fails; H1–H4 pass; H5 fails |

Gate rule: PASS iff all C1–C7; otherwise HOLD iff all H1–H5; otherwise FAIL.

## 3. Review scope — required checks

Please independently assess, with evidence paths and your own recomputation where possible:

1. **Artifact integrity.** Verify the SHA-256 hashes in `review-manifest.json`; check payload, evaluator verdict, and metadata are internally consistent and mutually consistent. Check the executed source hashes against the current/committed files and that the commit timestamp precedes the run.
2. **Protocol conformance.** Verify the payload's schema, config, model keys, threshold block, seed set, pair split, example counts (9,216 Phase-1 examples), Phase-2 task coverage (12 held-out pairs × 4 families = 48 per model per seed), support/query sizes (48/128), optimizer step counts (Phase 1 400; Phase 2 120/task for learned models, 0 for the exact oracle), `holdout_f4: false`, per-task `heldout_index` ↔ `pair` binding, and all aggregate statistics (means/min/max, per-family, primitive recovery).
3. **Verdict correctness.** Extract the frozen thresholds independently from `benchmark-protocol.md` §6 **and** the `CANONICAL_THRESHOLDS` block in `evaluate_results.py`; recompute C1–C7 and H1–H5 from the payload; derive PASS/HOLD/FAIL; compare with the archived evaluator verdict. Check there is no post-hoc threshold movement (and no way the payload could have been evaluated against different values).
4. **Data-path claims.** By static reading of `prototype.py`, verify: Phase 1 iterates `TRAIN_PAIRS` only (held-out pairs excluded); Phase 2 adaptation loss uses support labels only; query labels are used only after adaptation for evaluation; `optimizer.step` is called on computed gradients in both phases; `Exact_Symbolic_Oracle` selects candidates on support labels only and never uses query labels for selection.
5. **Result assessment.** Is the FAIL correctly localized to primitive recovery? Is the capability/recovery dissociation real and material (high held-out accuracy with only 14/18 exact primitive tables recovered)? What does it imply for the pre-registered screening hypothesis?
6. **Recommendation.** Keep, revise, or retire BSRN-Joint as the lead candidate under the project's rules — without moving C5/H5 after seeing the result. Note any analyses that could be pre-registered as a *new* follow-up, and any blockers that must be fixed before any further run.

## 4. Rules for the reviewer

- Read-only: do not execute `prototype.py`, `run_seed`, `run_experiment`, the prototype CLI, or any training/benchmark; do not run the evaluator CLI as if producing new results.
- You may run independent read-only analysis scripts on the existing artifacts (stdlib/numpy) and read source text.
- No network access, no package installs, no git add/commit/push, no modification of project source/protocol/template.
- You may write one review report, e.g. `benchmark-output/review-packet/REVIEW-RESULT-<name>.md` (or outside the project), and nothing else.
- Distinguish evidence classes: verified local execution vs. your own recomputation vs. inference. Do not promote one to another.

## 5. Questions to answer in the review report

1. Does the payload exactly conform to the frozen protocol schema/config/thresholds? (yes/no + evidence)
2. Is the FAIL verdict correct under the frozen rules? (yes/no + your recomputation)
3. Is there any evidence of post-hoc threshold movement, payload/evaluator inconsistency, or mismatch between the recorded source hashes and the actual executed code? (yes/no + evidence)
4. Do the data-path claims in §3.4 hold statically? (yes/no + line references)
5. Is the C5/H5 failure correctly localized, and is the capability/recovery dissociation genuine? What does it mean for the hypothesis?
6. Keep / revise / retire recommendation with reasoning; any pre-registerable follow-up question; any blocker before a future run.
7. Any additional finding — including documentation inconsistencies, unverifiable provenance, or evaluator limitations — with severity.

## 6. Known findings already documented (please adjudicate, do not silently accept)

1. **Rerun cap wording.** The determinism rerun used a 300 s cap; the canonical run used 600 s. Both finished far under cap (26 s / 28 s). The implementation notes initially said "same cap"; this has been corrected.
2. **Preserved pre-run status text.** `prototype.py`'s module docstring and the protocol header still contain pre-run status text ("not executed", `not_run`). This is intentional: editing the executed source would break its recorded SHA-256 provenance, and the protocol is a frozen pre-run specification. Current status lives in `IMPLEMENTATION-NOTES.md` and the context file §23.
3. **Exact-oracle `selected_*` non-uniqueness.** On 3 of 48 tasks per seed (payload positions 1, 29, 31) the oracle's `selected_graph`/`selected_p1`/`selected_p2` differ from the task's generating composition. Exhaustive checking over all 512 input triples found all 9 cases function-equivalent (e.g. F1/F2 with (P0,P0) both compute `a+b+c`); support/query accuracy is 1.0. Treat `selected_*` as "a candidate that fits", not a unique ground-truth identifier.
4. **Self-attested provenance.** Metadata hashes/interpreter/exit codes are recorded by the invoker; there is no cryptographic signature of the payload. Runtime compliance is explicitly `not_monitored_at_runtime`.
5. **No raw data in payload.** The payload contains no `(a,b,c,y)` triples or checkpoints; support/query disjointness and label semantics are verifiable only statically from source construction and accuracy denominators.
6. **Same-machine determinism only.** The rerun was the same interpreter, numpy version, machine, and source hash; it is not cross-machine or independent reproduction.

## 7. Artifact inventory

Paths are relative to the project root. The authoritative hash list is `review-manifest.json` (same directory as this packet).

| Role | Path |
|---|---|
| Canonical payload (executed, 3 seeds) | `benchmark-output/screen-20261109T081359Z.json` |
| Archived evaluator verdict | `benchmark-output/screen-20261109T081359Z-evaluation.json` |
| Canonical run metadata | `benchmark-output/run-metadata-20261109T081359Z.json` |
| Determinism rerun dir | `benchmark-output/repro-20261109T101508Z/` (payload, verdict, metadata, comparison) |
| Same-artifact audit (context only) | `benchmark-output/audit-20261109T102344Z.json` |
| Human-readable result summary | `benchmark-output/RESULTS-SUMMARY.md` |
| Preflight reports | `preflight-output/preflight-20261109T080825Z.json`, `preflight-output/preflight-20261109T080851Z.json` |
| Executed source | `axion-engine-next/prototype.py` |
| Evaluator | `axion-engine-next/evaluate_results.py` |
| Frozen protocol | `axion-engine-next/benchmark-protocol.md` |
| Null results template | `axion-engine-next/run-results.json` |
| Preflight harness | `axion-engine-next/preflight.py` |
| Implementation notes | `axion-engine-next/IMPLEMENTATION-NOTES.md` |
| Project context/handoff | `AXION-CURRENT-PLAN-AND-CONTEXT.md` (esp. §14, §22, §23) |

## 8. Provenance of the canonical run

- Git HEAD: `6c782e9460f7cd0b38b7e3088c8b918dd5b0842e` (`6c782e9`, commit time 2026-11-09T07:43:18Z, before the run).
- Interpreter: `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), macOS arm64.
- Command: `python3 axion-engine-next/prototype.py --output benchmark-output/screen-20261109T081359Z.json`, then `python3 axion-engine-next/evaluate_results.py --input <payload> --format json`.
- Cap: 600 s wall (not hit); actual wall duration 26 s; benchmark exit code 0; evaluator exit code 0.
- Execution status recorded by the code: `executed_by_invoker_not_independently_reviewed`; `runtime_monitoring: not_monitored_at_runtime`.
- Thresholds were frozen before the run and were not changed afterwards. The null template `run-results.json` was not overwritten.

## 9. What this packet does not contain and does not authorize

- No new runs, no code changes, no threshold changes, no follow-up experiment, no commit, no push, no public release.
- No raw synthetic tuples, no model checkpoints, no independent reimplementation.
- Owner/agent roles and the project's designated-review convention are described in `AGENTS.md`; proposals from any model are not approvals.

---

*End of packet. Please return your review as described in §5, including your name/date/model and explicit evidence references.*
