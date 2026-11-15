# AXION-LGS Phase-1 Screen E1 — Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under frozen hashes. One tiny `--dev` smoke run (non-confirmatory) validated the harness; it is recorded in §9 and not cited.  
**Prepared:** 2026-11-09 (Asia/Bangkok) by the AXION primary engineering agent.  
**Scope:** one bounded mechanism screen. It is **not** a capability benchmark, not a frontier-model comparison, and not evidence for any “better than Claude/ChatGPT” claim.

---

## 1. Question

After the G0 admissibility gate passed (domain hard for bounded search: pooled enumeration 0.227, random 0.113, trivial 0.080), does a *lightweight learned guidance + reusable macro library*, trained only on the system's own self-solved tasks, improve bounded-search solve rate on fresh tasks at an equal counted budget?

**Hypothesis (E1):** on fresh depth-target tasks at a fixed 20,000-created-node budget, guided enumeration using (a) a learned operator-order prior and (b) a macro library extracted from self-solved programs (condition **C3**) solves more tasks than plain bounded enumeration (**C0**) and more than either ablation alone (**C1** prior-only, **C2** macros-only).

## 2. Domain (unchanged from the frozen G0 artifacts)

- Human-authored 12-op binary DSL over Z₁₆; 6 internal nodes; minimum composition depth 5; 10 visible labelled examples per task (6 core + 4 verification probes); success = exact behavioral consistency with all 10 examples under the DSL interpreter.
- Task generator, DSL, and behavior-equivalence semantics are byte-identical to the G0 v1.1 package (hashes in §8). No new data, no external data, no learned components imported.
- **Seeds:** 8001, 8002, 8003. Per seed: **training tasks = indices 0…99** (100 tasks); **eval tasks = indices 1000…1199** (200 tasks). The two index ranges are disjoint by construction, so no eval task is ever used for training.
- Training tasks are self-solved; there are no external labels or teachers. The verifier is the interpreter on the 10 visible examples.

## 3. Learned components (no neural networks, no pretrained weights)

1. **Operator-order prior:** after each expert-iteration round, count operator occurrences over all self-solved programs (across sizes); order the 12 operators by descending Laplace-smoothed frequency (pseudocount 1.0; ties keep DSL order). Guided enumeration iterates operators in that order.
2. **Macro library:** canonical subtrees of size 2–4 appearing ≥3 times across self-solved programs; keep at most 12, ranked by frequency then lexicographically. Macros are prior knowledge available as atoms in guided enumeration (they do not consume the created-node budget).

**Expert iteration:** 3 rounds. Round 0 uses the plain order and no macros; each round solves the 100 training tasks with the current guidance, appends newly solved programs, then recomputes prior and library from all self-solved programs so far. The final state (prior + library) is applied to the eval set.

## 4. Conditions (all evaluated on the same 200 eval tasks per seed)

| Condition | Guidance |
|---|---|
| **C0_plain** | default DSL operator order, no macros (bounded-search baseline) |
| **C1_prior_only** | learned operator order, no macros (prior ablation) |
| **C2_macros_only** | default order, macro library (library ablation) |
| **C3_prior_macros** | learned operator order + macro library (the hypothesis) |

**Equal counted budget:** 20,000 created candidate nodes per task and a 2.0 s/task wall cap, identical for every condition. Macro atoms are prior knowledge; only created combinations count against the node budget (same accounting for C2 and C3).

## 5. Metrics and frozen decision rule

- Primary: pooled solve rate over 600 eval tasks per condition; per-seed rates and mean created nodes also reported.
- Harness check: 10 depth-0/1 tasks must be solved 10/10 by guided plain search; otherwise the run is **inconclusive** (no decision).
- Run must be complete (3 seeds × 200 eval tasks × 4 conditions).
- Let `C0, C1, C2, C3` be pooled solve rates.
  - **PASS (E1):** `C3 - C0 >= +0.10` **and** `C3 - max(C1, C2) >= +0.05`.
  - **FAIL:** `C3 - C0 <= +0.03`.
  - **HOLD/inconclusive:** anything else, or incomplete run, or harness failure.
- No threshold movement after results. No seed selection; all seeds reported.

## 6. Interpretation (pre-registered)

- **PASS** means only: “this lightweight learned-guidance + macro mechanism helps on this synthetic suite at this budget”. It does not establish capability, novelty, or superiority; it would justify a *separate, pre-registered* heavier Phase-2 design.
- **FAIL** means the lightweight LGS mechanism is unsupported at this scale; heavier neural-policy versions are not justified by this evidence (reconsider the mechanism rather than scaling it).
- **HOLD** means marginal/no claim; any redesign must be newly pre-registered before another run.
- No frontier-model comparison exists in this experiment. The planned frontier arm remains `not_run` under the no-spend/no-API rule; no frontal claim may be made.

## 7. Run governance

- Interpreter: `/opt/homebrew/bin/python3.14` (Python 3.14.7; **standard library only**).
- Hard wall-clock cap: **1800 s**, enforced inside the harness; external watchdog 1860 s.
- Output: `phase1-output/` (one JSON report; no other writes).
- Single confirmatory run; no retries; no network; no installs; no commits/pushes; no data collection.
- **Authorization:** owner instruction of 2026-11-09 (“go with it, it's fine”) covering the pre-registered Phase-0/Phase-1 chain after the G0 pass. Execution status is invoker-run; it is not independent evidence and runtime is not monitored.

## 8. Frozen code hashes (must match the run report)

| File | SHA-256 |
|---|---|
| `config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `generator.py` | `51a21aa6ff1f3c03ed31a621256529ff2f4bcfee3238d49eadabc9b774b2667c` |
| `baselines.py` | `847a0f5de3317c838163e323a06fe8713700af8437e55684b09dd67be12123e6` |
| `phase0_gate.py` | `0a3d100fba16d2dfaae1e71e15b990dedb57b70857a0d3fead70b21b4d3441f2` |
| `engine.py` | `39ca209eb23b93bd7ad98c19928fa48171ef10ccdc940d12348e96d374660907` |
| `phase1_config.py` | `42511b37c5d7f1e8f99d76908190d53ca30ee3958d80606d3dd4d2d42bb265e1` |
| `phase1_experiment.py` | `3c268e5b5caf49e7fb1782082d44f51ef01cfff6e5f991a2b22bc7e10f7bb312` |

`manifest-phase1.json` records these plus this document's SHA-256. The run report records the same hashes; a mismatch invalidates the run.

## 9. Dev-run record (non-confirmatory)

`phase1-output/phase1-e1-20261109T134414Z.json` — `--dev` smoke run (10 training tasks, 10 eval tasks, 2,000-node budget, 1 round) to validate plumbing. It is labelled `dev_mode: true`, is not evidence, produced no claim, and is **not** the confirmatory run. No code changes were made after it except none; the frozen hashes above are the confirmatory code.

## 10. Non-claims

No claim of general capability, novelty, efficiency, language ability, assistant superiority, or “better than Claude/ChatGPT”. The mechanism is deliberately lightweight (no neural policy); a PASS here is a promising-but-narrow synthetic signal requiring replication, and a FAIL is a legitimate negative result that does not invalidate AXION’s broader ambition.
