# AXION-LGS Phase-2: G0b + E2 Structured-Skill Screen — Pre-Registration (v1.0)

**Status:** PREPARED, NOT YET RUN under these frozen hashes. Multiple `--dev` (non-confirmatory) iterations were used to debug the harness; the final dev smoke passed and is recorded in §10. No confirmatory run exists yet.  
**Prepared:** 2026-11-09 (Asia/Bangkok) by the AXION primary engineering agent.  
**Scope:** one bounded mechanism screen on a redesigned synthetic family. It is **not** a capability benchmark, not a frontier comparison, and not evidence for “better than Claude/ChatGPT”.

---

## 1. Why this redesign exists (E1 negative result)

E1 (random depth-6 program induction, 20k-node budget) showed that a learned operator-order prior + macro library gave **no measurable gain** over plain bounded search (C3 0.2167 vs C0 0.2150; pre-registered FAIL). Diagnosis: that family was **hard but not learnable/reusable** — self-solved training tasks shared little transferable structure, and extracted macros did not recur in fresh random targets. G0 tested hardness only.

E2 tests a redesign where **reusable structure is real**: tasks are built from a small human-authored motif library, training exposes motifs through easy self-solved tasks, and evaluation requires **recombining** learned skills on held-out motif-pair tasks.

## 2. Domain (human-authored; no external data)

- Frozen 12-op binary DSL over Z₁₆, 24 visible labelled examples per task (same interpreter/verification semantics as before).
- **Motif library:** 8 human-authored size-2 programs (the reusable sub-skills). Each motif's full 256-input function was verified offline to be **distinct** and **not equivalent to any program of size 0 or 1**, so tasks cannot be solved by trivial/simpler programs when the motif is the target. Motif list (reprs): `add(add_plus_1(X,X),X)`, `add(add_plus_1(X,X),Y)`, `add(add_plus_1(X,Y),Y)`, `add(add_plus_1(Y,Y),Y)`, `add(and(X,Y),X)`, `add(and(X,Y),Y)`, `add(max(X,Y),X)`, `add(max(X,Y),Y)`.
- **Eval task:** `program = op_root(motif_i, motif_j)` (5 internal nodes, depth 3), where the motif pair is drawn from the **held-out** motif-pair split (modulo-3 rule on motif indices: 43 training pairs / 21 held-out pairs). The motif library is latent — solvers see only input/output examples.
- **Training curriculum (self-generated practice):** each training task's target is **one isolated motif** (24 examples). These are easy enough that the system can solve them itself; solving them exposes the reusable sub-skill. This is a curriculum choice, declared in advance; no teacher, no external labels, no motif definitions given to the solver.
- Seeds: 9001, 9002, 9003 (disjoint from all Phase-0/1 seeds). Per seed: 200 training tasks (indices 0–199) and 200 eval tasks (indices 1000–1199), disjoint.

## 3. Engine (self-solved learning only)

- Solve training tasks with bounded behavioral enumeration (20,000 created nodes/task, 2.0 s cap).
- **Expert iteration, 2 rounds:** collect self-solved programs; learn (a) operator-order prior from operator frequencies (Laplace smoothing 1.0) and (b) macro library = size-2 sub-skills ranked by frequency, **deduplicated by full 256-input function identity**, min count 3, max 8. Library grows only from verified solutions.
- Guided enumeration adds (i) a **reuse pass** that first tries compositions of already-known abstractions pairwise, and (ii) cheap-split-first ordering. These are part of the declared LGS mechanism; they affect all conditions identically through the shared engine.
- No neural networks, no pretrained weights, no teacher, no external API. Engine revision v0.2.2; E1's historical report retains its own (older) code hashes.

## 4. Stage A — G0b: hardness AND learnability gate

- Evaluate the 600 frozen eval tasks (3 seeds × 200) with the equal budget:
  - **hardness:** plain bounded search solve rate must be **≤ 0.50**;
  - **learnability ceiling:** with the **oracle** motif library (the 8 true motifs), solve rate must be **≥ 0.80** (proves the structure is real; this is a ceiling check, not a learned result).
- If either fails → **G0b inadmissible / not learnable**: no E2 decision, exit 3, stop the line.

## 5. Stage B — E2 conditions and decision (frozen)

Train separately per seed on the 200 isolated-motif tasks (self-solved, 2 expert rounds), then evaluate on the 200 fresh held-out-pair tasks per seed at the **same** 20,000-node and 2.0 s/task budget:

| Condition | Guidance |
|---|---|
| **C0_plain** | default operator order, no macros |
| **C1_prior_only** | learned operator order, no macros |
| **C2_macros_only** | default order, learned macro library |
| **C3_prior_macros** | learned operator order + learned macro library (hypothesis) |

Let `C0, C1, C2, C3` be pooled solve rates over 600 eval tasks.
- **PASS:** `C3 - C0 >= +0.15` **and** `C3 >= oracle_rate - 0.15`.
- **FAIL:** `C3 - C0 <= +0.05`.
- **HOLD/inconclusive:** anything else, incomplete run, or sanity failure.
- No threshold movement after results; all seeds and macros reported.

## 6. Interpretation (pre-registered)

- **PASS** means only: “in this synthetic family, sub-skills learned from self-solved easy tasks transfer to held-out compositions at this budget.” It would justify a **separate pre-registered replication** (new seeds) before any broader claim; it is not capability, novelty, or frontier evidence.
- **FAIL** means this curriculum/transfer design is unsupported; stop or redesign; no scaling.
- **HOLD** means no claim; any redesign requires a new pre-registration.
- No frontier-model comparison exists in this experiment; the frontier arm remains `not_run` under the no-spend/no-API rule.

## 7. Run governance

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only).
- Hard wall-clock cap **1800 s** (internal; external watchdog 1860 s); output `phase2-output/` (one JSON report; no other writes).
- Single confirmatory run; no retries, network, installs, commits, pushes, or data collection.
- **Authorization:** owner instruction of 2026-11-09 (“do it then”) covering the pre-registered Phase-0/1/2 chain. Execution status is invoker-run; not independent; runtime unmonitored.

## 8. Frozen code hashes (must match the run report)

| File | SHA-256 |
|---|---|
| `config.py` | `f08fe71c8f93162d7e1bcf71e1e8fcc273ae86b6afaf8f93577fa30c80c02fa9` |
| `dsl.py` | `9b258e85dba0f961d5f47ce06b20d252466594730548d6d1571ef92357865549` |
| `generator.py` | `51a21aa6ff1f3c03ed31a621256529ff2f4bcfee3238d49eadabc9b774b2667c` |
| `baselines.py` | `847a0f5de3317c838163e323a06fe8713700af8437e55684b09dd67be12123e6` |
| `engine.py` | `8f879b915def24ff7e5243ccf0953777a1763127b1ac3a5e20e27a50a42f0785` |
| `structured.py` | `2c79dd4c0517ba24b491e8ccab658463e44a64be597fb9aa205103af20d4b01c` |
| `phase2_config.py` | `34868399e3c2f34ae85f0a1770cc3129165a06ea5360dd87d45808995423ebf9` |
| `phase2_experiment.py` | `28f94d8622e4f8603607fd7ebb84ce5c1c2b1774fe23e260e95515588a45ecb7` |

`manifest-phase2.json` records these plus this document's SHA-256. The run report records the same hashes; a mismatch invalidates the run.

## 9. Frozen configuration summary

Seeds 9001/9002/9003; 200 train tasks/seed (isolated motifs); 200 eval tasks/seed (held-out motif pairs); 24 examples; 20,000-node and 2.0 s/task budgets; 2 expert rounds; macro size 2, min count 3, max 8, function-keyed; operator prior pseudocount 1.0; G0b thresholds 0.50 (hardness) and 0.80 (ceiling); E2 margins +0.15 / oraclegate −0.15 / fail +0.05.

## 10. Development-run record (non-confirmatory)

Several `--dev` iterations were used to debug and redesign the family before this freeze (reports under `phase2-output/`, all `dev_mode: true`, not evidence). The final dev smoke before freeze: `phase2-output/phase2-g0b-e2-20261109T141650Z.json` — G0b passed (plain 0.233, oracle 1.0), E2 pass in dev (C3 1.0 vs C0 0.233; 8/8 motif macros recovered). **Dev results are not the confirmatory E2 result and may not be cited as such.** Code was frozen after that smoke.

## 11. Non-claims

No general capability, novelty, efficiency, language, assistant-superiority, or “better than Claude/ChatGPT” claim. The curated motif curriculum makes a positive result narrow: it would show only that self-solved *easy* tasks can yield reusable macros that transfer to held-out *compositions* in this synthetic family. Any such result needs independent replication before even a narrow claim is drafted.
