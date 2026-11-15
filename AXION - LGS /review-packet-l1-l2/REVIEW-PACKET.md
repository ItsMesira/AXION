# AXION L1/L1b + L2/L2b — Independent Review Packet (2026-11-10)

**Purpose:** independent inspection of two replicated self-supervised positive mechanism results before any further claim or run. The original `non-forced` framing was the pre-review claim; this v2 packet records the review that narrowed it (see `AUDIT-RECORD-2026-11-10.md` and the v2 note at the end). **This packet is not itself evidence**; the reports inside it are claims to be verified.

**Reviewer contract:** read-only outside a designated `review-output/…` directory; no new experiments (re-execution replays of the frozen runners excepted); verify from code and raw JSON, not from prose; classify findings fatal/material/minor/cosmetic; independent-context model review (fresh context, same model family) — **not** external human review.

---

## 1. What is being claimed (and what is not)

**Maximum supportable claim (as corrected by the 2026-11-10 review):** in two hand-designed synthetic depth-3 composition families, with a human-designed decomposition template whose levels mirror the family grammar, per-operator inverse tables can be recovered without hand-coded inverses from ~3,000 self-solved depth-1 tasks per seed, and that template then solves 300/300 admitted tasks at a 480,000-elementary-op cap (matching the hand-coded planner; randomized-table and brute-composition controls fail; fresh-seed reruns reproduce payloads exactly). This is an **architecture-forced tabular-mechanism demonstration**; non-forcedness holds only against brute composition, and L2 is **mechanism re-instantiation**, not knowledge transfer. The clean learned-content contrast is C3−C4 = +1.000.

**Supported runs (measurements; interpretation narrowed by the correction above):**
- **L1** (seeds 9601–9603) and **L1b** replication (fresh 9701–9703): depth-1 self-solved training → depth-3 evaluation; learned 1.000 vs plain 0.0133/0.0100, brute composition 0.0000, hand-coded ceiling 1.0000, randomized tables 0.0000.
- **L2** (seeds 9801–9803) and **L2b** replication (fresh 9901–9903): same mechanism in a new Z₁₃ domain with 12 new affine/multiplicative operators, new motif library, and flipped composition requiring second-argument inversion; learned 1.000 vs plain 0.0000, brute 0.0000, ceiling 1.0000, randomized tables 0.0000.
- Supporting admissibility gates: **G0c-v1 FAIL** (non-forcedness arm: brute 0.1233 > 0.10 due to true functional degeneracies) and **G0c-v2 PASS** after one pre-registered generation-time degeneracy filter (brute at 2M ops = 4× eval budget), thresholds unchanged.

**Explicitly NOT claimed:** general capability, generalisation beyond these families, novelty, efficiency, robustness, language ability, assistant superiority, frontier comparison, "better than Claude/ChatGPT". No scaling. External/human independent review absent. Single machine, invoker-run, runtime unmonitored, uncommitted.

## 2. Known limitations the reviewer must weigh (pre-disclosed, not excuses)

1. **Decomposition architecture is human-designed and mirrors the eval grammar.** Once the learned tables are exact and coverage is full, the hand-coded-style planner solves the depth-3 grammar by construction. The learned component is the per-operator inverse table; the eval-time planning template is not learned. A central question: does PASS establish learnability of the required knowledge, or is it structurally forced given the architecture?
2. **L2 may be less different than advertised.** Both domains' invertible operators are affine systems (Z₁₆ mixed ops vs Z₁₃ affine forms); L2 changes modulus, coefficients, motifs, and inverse direction, but a reviewer may judge the algebra similar/isomorphic enough that cross-domain transfer is easier than the claim implies.
3. **Tabular, not representational, learning.** The learned knowledge is a per-operator 16×16 (L1) or 13×13 (L2) input-value → output-value lookup of a simple algebraic relation; the randomized-table control addresses content-vs-architecture, not whether this scales or generalises.
4. **Self-solving uses the same search family** as evaluation (bounded composition search), and the training tasks are the same grammar at depth 1. Training is self-supervised with no labels/teacher/hand-coded inverses, but it is not unsupervised.
5. **Dev smokes preceded each freeze** on disjoint dev seeds (disclosed in each pre-registration); confirmatory seeds were never generated or scored pre-freeze.
6. **Provenance gaps:** L1b/L2b reports record the L1/L2 pre-registration and manifest hashes (the harness hardcodes those paths) and do not self-attest the replication runner; `manifest-l1b.json` / `manifest-l2b.json` were written pre-run and externally attest the runners. E2b had the same gap (documented earlier).
7. **No runtime monitoring, single machine, wall-clock not treated as a comparable metric; elementary-op counting is implementation-specific.**

## 3. Artifact map

- **L1:** `axion-deep/l1_config.py`, `learned_decomp.py`, `l1_experiment.py`, `l1b_replication.py`, `L1-PRE-REGISTRATION.md`, `L1B-REPLICATION-PRE-REGISTRATION.md`, `L1-RESULTS-2026-11-10.md`, `manifest-l1.json`, `manifest-l1b.json`
- **G0c basis:** `axion-deep/G0C*-PRE-REGISTRATION.md`, `G0C-RESULTS-2026-11-10.md`, `manifest-g0c*.json`, `deep_family.py`, `deep_engine.py`, `g0c_filter.py`, `g0c*_gate.py`
- **L2:** `axion-deep2/l2_config.py`, `l2_dsl.py`, `l2_family.py`, `l2_engine.py`, `l2_filter.py`, `l2_experiment.py`, `l2b_replication.py`, `L2-PRE-REGISTRATION.md`, `L2B-REPLICATION-PRE-REGISTRATION.md`, `L2-RESULTS-2026-11-10.md`, `manifest-l2.json`, `manifest-l2b.json`
- **Reports:** `g0c-output/`, `g0c2-output/`, `l1-output/`, `l2-output/` JSON (confirmatory and dev-smoke reports)
- **Decision/boundary docs:** `axion-engine-next/decision.md` (ADR-012–ADR-015), `AXION-CURRENT-PLAN-AND-CONTEXT.md` (§28–§32), earlier E2 audit `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`
- `review-manifest.json` lists every included file with SHA-256; `axion-l1-l2-review-bundle-20261110.zip` bundles them.

## 4. Verification instructions

- Hashes: `review-manifest.json` records SHA-256 for every file; the working tree originals must match. Each run report also records code/prereg/manifest hashes; the harnesses verify them at runtime (`freeze_integrity`).
- Re-execution commands (replays only; write to an isolated directory):
  - `python3.14 axion-deep/l1b_replication.py --output-dir review-output/l1l2-rerun/l1b`
  - `python3.14 axion-deep2/l2b_replication.py --output-dir review-output/l1l2-rerun/l2b`
  - L1/L2 confirmatory seeds can be replayed by a small runner that sets `l1_config.EVAL_SEEDS=(9601,9602,9603)` / `l2_config.EVAL_SEEDS=(9801,9802,9803)` and calls the frozen `main` (same pattern as the replication runners). Expected wall time ~80 s (L1) / ~100 s (L2) each on this machine.
- Compare payloads excluding timestamps/elapsed/paths/interpreter fields; compare all rates/counts/gains/decisions, learned-table usable sets, coverage, and artifact hashes.

## 5. Questions for the reviewer (answer explicitly)

1. **Validity/leakage:** is the learned arm genuinely free of teacher knowledge, hand-coded inverses, target leakage, or training/eval task overlap? Does the degeneracy filter bias or trivialize evaluation?
2. **Forcedness:** given the human-designed eval-time decomposition template matches the family grammar, what exactly does PASS establish? Is the claim boundary in §1 correctly scoped, too strong, or too weak?
3. **Domain difference:** is L2 a genuinely different domain, or effectively an isomorphic affine system with different constants/moduli? Does that materially weaken "cross-domain transfer"?
4. **Freeze/metrics:** do all hashes, thresholds, budgets, decision arithmetic, seed hygiene (dev/confirmatory disjoint; no reused seeds), and report/manifest integrity hold? Any provenance gaps beyond the disclosed L1b/L2b runner attestation?
5. **Re-execution:** do the frozen runners reproduce the archived payloads on the same seeds in an isolated directory (or does any decision-relevant field diverge)?
6. **Claim wording:** which exact sentences in the results records and decision ADRs overreach, and what should they say instead?

## 6. Reviewer outputs

- Return a concise message to the Lead with verdict(s), findings by severity with file/line or JSON-path evidence, and any claim-wording corrections.
- For the re-execution reviewer: exact commands + exit codes + match/divergence table.

---

**Packet v2 note (2026-11-10, post-review):** re-issued after the independent review to add `AUDIT-RECORD-2026-11-10.md`, the corrected L1/L2 results records, the corrected decision/context documents, and five previously omitted frozen files. Frozen code, pre-registrations, manifests, and run reports are unchanged. Review verdicts: validity VALID-WITH-CONCERNS; freeze FREEZE-VALID; replay REPRODUCED (0 divergent fields per run). The claim boundary in §1 is narrowed by the corrections: the 1.000 is architecture-forced; non-forcedness holds only against brute composition; L2 is mechanism re-instantiation, not knowledge transfer.

**Post-issue consistency pass (2026-11-10):** §1 claim wording, §3 artifact map, and the review-time file counts were reconciled to the ADR-015/§32 boundary; the manifest's audit-record path was normalized and the bundle re-issued. No frozen artifact, pre-registration, manifest, or run report was edited; no new experiment was run.
