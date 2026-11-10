# AXION-deep2 L2 — Domain-Transfer Test for Learned Decomposition: Pre-Registration (v1.0)

**Status:** PREPARED, FROZEN, NOT YET RUN under these hashes. Per owner instruction ("preregister L2, freeze everything, and run only after reviewing the registration"), the **confirmatory run awaits owner review of this document**; it will not be executed before that review. The pre-freeze dev smoke used **disjoint dev seeds 8801–8803 only**, never confirmatory seeds 9801–9803 (§10).
**Prepared:** 2026-11-10 (Asia/Bangkok) by the AXION primary engineering agent (DeepSeek Harness Lead).
**Scope:** one bounded domain-transfer experiment. No capability, novelty, efficiency, or frontier claim.

---

## 1. Why L2 exists

L1/L1b showed that per-operator inverse tables learned from self-solved depth-1 tasks reach 1.000 on depth-3 tasks where plain search (0.013) and brute-force composition (0.000) fail, replicated on fresh seeds. The open question is whether that reflects **reusable learning** or **particular structure of the L1 DSL**. L2 moves the mechanism to a genuinely different domain and asks:

> Does decomposition knowledge learned from self-solved shallow tasks survive a change of value domain, operator set, motif library, and composition orientation — or was L1 specific to its designed DSL?

## 2. Owner requirements, mapped to the design

| Requirement | How L2 implements it |
|---|---|
| Entirely different operator set | 12 new affine/multiplicative forms over Z₁₃ (no bitwise, and/or/max/min; none of L1's operators are reused) |
| Different DSL representation | value domain Z₁₃ (169 input pairs) instead of Z₁₆ (256); new human-authored motif library; flipped composition orientation |
| Not a rename of the same semantics | not merely renamed: different modulus/algebra; L1's operators are absent; motifs are new; the inner composition puts the motif on the LEFT so decomposition requires **second-argument** inversion (L1 required only first-argument inversion) |
| Self-generated shallow training | 3,000 depth-1 tasks per seed solved by the system's own bounded composition search; no teacher, labels, oracle answers, or hand-coded inverses in the learned arm |
| No hand-coded inverse information | learned arm uses only tables harvested from solved programs; hand-coded inverses exist only in the ceiling arm and are never used in training |
| Same 480k operation budget | every eval arm gets 480,000 elementary DSL ops/task; training also 480k ops/task |
| Randomized-table control | C4 randomizes the learned tables' predictions while keeping keys/usable ops/cost |
| Fresh evaluation seeds | 9801–9803 (never used in any prior run) |
| Frozen PASS threshold | copied UNCHANGED from L1: PASS iff gain ≥ +0.30 and learned ≥ 0.50; FAIL iff gain ≤ +0.10; else HOLD |
| Oracle planner as ceiling, out of training | C2 is the hand-coded planner, evaluation-only |

## 3. Domain and family (frozen)

- **Domain:** values mod 13 (prime), inputs x,y ∈ {0,…,12}, 169 input pairs; 24 visible examples per task.
- **Operators (12):** `sum` (a+b), `diff` (a−b), `shift3` (a+3b+5), `lin2a` (2a+b+7), `lin5a` (5a+2b+1), `lin7a` (7a+3b+9), `diff4b` (a−4b+6), `lin3a` (3a+5b+11), `prod` (a·b), `prod2` (a·b+2), `square` (a²+b), `prod3a` (a·b+3a+1). All coefficients are units mod 13, so ops 0–7 are invertible in both arguments; ops 8–11 are not invertible in general.
- **New motifs (8, human-authored size-2 programs over the new ops):** `shift3(lin5a(X,X),Y)`, `shift3(lin5a(X,Y),Y)`, `lin2a(lin7a(X,Y),X)`, `lin2a(lin7a(Y,Y),X)`, `lin5a(diff4b(X,X),Y)`, `lin5a(diff4b(Y,X),Y)`, `lin7a(lin3a(X,Y),Y)`, `lin3a(sum(X,Y),X)`. Sanity-verified distinct and not equivalent to any size-0/1 program.
- **Tasks:** depth-1 (training) = `op1(motif_i, motif_j)` (size 5, op1 over all 12). Depth-3 (evaluation) = `op3(op2(motif_k, op1(motif_i, motif_j)), motif_l)` (size 11, depth 5; op2/op3 from the eight invertible ops; inner composition has the motif on the LEFT). Evaluation tasks pass the same degeneracy filter as G0c-v2 (reject tasks solvable by brute composition at 2,000,000 ops = 4× eval budget), deterministic candidate draw `index*1000+j`.
- Confirmatory seeds 9801–9803; 100 admitted eval tasks/seed.

## 4. Arms (frozen; equal counted budget)

| Arm | Mechanism | Role |
|---|---|---|
| **C0_plain** | bounded bottom-up enumeration to size 11 | baseline |
| **C1_brute_lookup** | iterative exhaustive composition (3 rounds max) | non-forcedness control |
| **C2_handcoded** | decomposition with hand-coded first- and second-argument inverses (evaluation only) | headroom ceiling |
| **C3_learned** | same decomposition architecture; first- and second-argument inverse tables learned only from the system's own solved depth-1 tasks; only learned-usable directions used; predictions verified | **primary** |
| **C4_random_tables** | C3 with randomized table predictions (same keys/usable ops/cost) | learning control |

## 5. Frozen setup sanity (no attribution if violated)

- C0 ≤ 0.20, C1 ≤ 0.10, C2 ≥ 0.80 on the fresh seeds.
- For every one of the eight invertible operators, **both** learned tables (first-argument and second-argument) cover ≥ 0.98 of the 169 value pairs, and the operator is learned-usable in both directions.
- Otherwise → `setup_not_reproduced` (exit 3), no decision.

## 6. Frozen decision rule (unchanged from L1)

Let `gain = C3_learned − C0_plain` pooled over 300 eval tasks.
- **PASS:** `gain ≥ +0.30` **and** `C3_learned ≥ 0.50`.
- **FAIL:** `gain ≤ +0.10`.
- **HOLD/inconclusive:** otherwise, or incomplete/setup failure.
- No threshold movement after results; no reclassification. C4 isolates learned-content effect; C2 is the ceiling.

## 7. Pre-registered hypotheses and interpretation

- **H-transfer:** the same learning mechanism reaches PASS in the new domain. This would support the narrow statement that self-supervised acquisition of decomposition knowledge is **not specific to the L1 DSL** and is reusable across a genuinely different operator set/domain/representation/orientation. Still narrow: synthetic, human-designed architecture and budget; not general capability.
- **H-DSL-specific:** FAIL. Then L1's result is specific to its designed DSL, and the claim narrows accordingly.
- **HOLD:** no claim.
- The learned knowledge remains a per-operator table; the architecture, task grammar, DSL, motif library, and budget remain human-designed.

## 8. Run governance and freeze integrity

- Interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7; standard library only, no numpy). Hard cap 1800 s; output `l2-output/`; single confirmatory run; no retries, network, installs, commits, pushes, or data collection; no auto-scaling.
- `manifest-l2.json` records SHA-256 for the six L2 files and this document; the harness verifies them at runtime (mismatch → `harness_error`, exit 2).
- **Authorization:** owner instruction 2026-11-10 (domain-transfer requirements + "preregister L2, freeze everything, and run only after reviewing the registration"). **Confirmatory execution is gated on owner review of this frozen registration.**
- **Evidence status:** after execution it will be invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.
- **Hygiene:** dev smoke ran only on 8801–8803 (disjoint from every prior/confirmatory seed); confirmatory seeds 9801–9803 were never generated or scored before this freeze.

## 9. Frozen hashes

`manifest-l2.json` records SHA-256 for `l2_config.py`, `l2_dsl.py`, `l2_family.py`, `l2_engine.py`, `l2_filter.py`, `l2_experiment.py`, and this document. The run report records the same values. No L1/LGS file is imported or used by the L2 learned arm.

## 10. Development-run record (non-confirmatory)

Final `--dev` smoke before freeze: `l2-output/l2-dev-20261110T021854Z.json`, `dev_mode: true`, dev seeds 8801–8803, 20 eval tasks/seed, full 3,000-task training per seed, 28.0 s. Harness health confirmed: 3,000/3,000 depth-1 tasks self-solved per seed (~2.6 s); **first-argument usable operators were exactly the eight invertible ops; second-argument usable operators were the same eight plus `square` (a²+b), which the learner correctly identified as second-argument-invertible though first-argument-non-invertible**; coverage 1.000 for both tables on all eight outer ops; arms: C0 0.0000, C1 0.0000, C2 1.0000, C3 1.0000, C4 0.0000; setup passed. **Dev results are not the confirmatory result and may not be cited as such.** Code and this document were frozen after this smoke; confirmatory seeds were never used in dev.

## 11. Non-claims

No general capability, novelty, efficiency, robustness, language, assistant-superiority, or frontier claim; no "better than Claude/ChatGPT" claim. Single-machine, invoker-run, runtime unmonitored, not independently reviewed, uncommitted. No scaling.
