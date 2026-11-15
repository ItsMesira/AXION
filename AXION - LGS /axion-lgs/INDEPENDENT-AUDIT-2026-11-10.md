# AXION-LGS E2/E2b — Independent-Context Audit Record (2026-11-10)

**What this is:** three fresh-context reviewer instances (same model family, `deepseek-flash`, no shared conversation context) audited the frozen E2/E2b artifacts in parallel on 2026-11-10. This is **independent-context model review plus same-machine re-execution** — it is **not** the project's designated external/human independent review, not a third-party replication, and not an independent reimplementation. Evidence classes below are kept separate.

Reviewers: `validity-auditor` (task-4, read-only adversarial validity audit), `metrics-auditor` (task-5, read-only freeze/metrics audit), `replication-runner` (task-6, isolated re-execution in `review-output/independent-rerun/`). The Lead did not edit their findings.

---

## 1. Verdicts

| Audit | Verdict |
|---|---|
| Validity/leakage (task-4) | **VALID-WITH-CONCERNS** — PASS valid under frozen rule and attributable to learned macros; no leakage/oracle/eval-on-train/metric artifact; but outcome essentially forced by construction |
| Freeze/metrics/hash (task-5) | **FREEZE-VALID** — hash chain, thresholds, decision arithmetic, budgets, report integrity all reproduce; only minor reporting defects |
| Re-execution (task-6) | **REPRODUCED-WITH-DIVERGENCE** — E2b exact (158/158 payload fields); E2 157/158 (one load-sensitive `mean_nodes` field, no rate/count/decision divergence) |

No fatal finding. The pre-registered conditional execution for E2c (context §26.2) was therefore satisfied.

## 2. What the audits verified (positive)

- **Hash chain:** all 8 frozen code files, `PHASE2-PRE-REGISTRATION.md`, `manifest-phase2.json`, `manifest-phase2b.json`, `phase2_replication.py`, and `PHASE2B-REPLICATION-PRE-REGISTRATION.md` recompute to the recorded SHA-256s; both reports' `artifacts.code_sha256` match current bytes; mtime chronology orders pre-registration → manifest → run for both runs.
- **Thresholds:** `phase2_config.py` 0.50 / 0.80 / 0.15 / 0.15 / 0.05 equal the pre-registrations, both manifests, and both report config blocks — no post-hoc movement.
- **Decision arithmetic:** E2 pooled 165/600 = 0.275, C2/C3 600/600 = 1.000, gain +0.725 ≥ 0.15 and C3 ≥ pooled-oracle−0.15 → PASS; E2b 180/600 = 0.300, C2/C3 1.000, gain +0.700 → PASS. Code rule matches pre-registration verbatim. All per-seed rates recompute exactly.
- **No leakage:** the learning path never touches `structured.MOTIFS` or target programs; the solver reads only visible examples/target behavior; conditions differ only by learned op-order/macros; learned macro reprs are 0/24 syntactically identical to the motif definitions (genuinely search-derived, though function-identical).
- **Budgets/report integrity:** all four conditions share the 20,000-node and 2.0 s/task caps; identical reuse-pass and node-counting path; `dev_mode: false`; sanity passed; timestamps/elapsed/filename consistent; E2b differs from E2 only by seeds (verified in `phase2_replication.py`).
- **Re-execution:** the frozen code, re-run by a reviewer with the frozen interpreter, reproduced E2b exactly and E2 except one descriptive node-count statistic (see §4-D).

## 3. Material concerns found (claim-scope, not integrity)

- **M1 (forcing).** Once the library recovers all 8 motif functions (which the isolated-motif curriculum makes near-deterministic), the engine's reuse pass exhaustively composes atom pairs — exactly the eval grammar `op(motif_i, motif_j)` — so C2 = C3 = oracle = 1.000 is structurally near-guaranteed for any seed. E2 is therefore a **mechanism demonstration**, not a discriminating transfer test; **E2b cannot fail and adds ~no statistical information** beyond robustness of the deterministic pipeline.
- **M2 (vacuous oracle gap).** The G0b oracle ceiling is forced to 1.000, so the "C3 ≥ oracle−0.15" clause is always satisfied; the gate is a mechanism sanity check, not an informative ceiling comparison.
- **M3 (freeze timing).** The E2 pre-registration was frozen **after** a dev PASS smoke (`phase2-output/phase2-g0b-e2-20261109T141650Z.json`) on the same confirmatory seeds 9001–9003 (first 20 eval tasks/seed), with identical frozen code, ~35 s before the confirmatory run. Dev iterations and the pre-freeze smoke are disclosed in PHASE2 §10, but the confirmatory seeds were partially observed before freeze; E2b mitigates seeds, not design selection.
- **M4 (E2b provenance).** The E2b report records the **E2** pre-registration and manifest hashes and omits `phase2_replication.py`, because the frozen harness hardcodes the E2 paths (`phase2_experiment.py:41-52`). `manifest-phase2b.json` (written ~0.1 s pre-run) does record the replication runner and E2b pre-registration, and the reviewer verified those hashes externally; the report itself cannot bind the run to its own governance docs. **E2c fixes this class of defect** (its harness self-attests its own pre-registration/manifest and enforces a runtime freeze check).

## 4. Minor / reporting findings (none decision-affecting)

- **A.** `config.family.example_count = 10` in both reports, while the structured family uses 24 (`phase2_experiment.py:97` snapshots `BASE_CONFIG.EXAMPLE_COUNT`; tasks use `structured.EXAMPLE_COUNT_STRUCTURED`; sanity asserts 24; pre-registration/manifest say 24). Reporting-only.
- **B.** `OP_PRIOR_PSEUDOCOUNT` omitted from the report config snapshot (code/manifest/pre-registration all 1.0).
- **C.** Stale design text: `phase2_experiment.py:12` / `structured.py:11-12` describe training on "motif-pair combinations"; actual training used isolated motifs, and `TRAIN_MOTIF_PAIRS` is unused by training. `phase2_config.py:17` comment says 100 training tasks vs `TRAIN_TASK_COUNT = 200`. `engine.py:1` says "v0.2" vs pre-registration "v0.2.2"; `engine.py:4` says macro size 2-4 vs frozen size 2.
- **D. Load-sensitive node accounting (from re-execution).** `guided_enumeration_solve` has a 2.0 s/task wall-clock cap overlapping the 20,000-node budget, and `mean_nodes = created/tasks`, so `mean_nodes` is load-sensitive by construction. The reviewer's E2 rerun ran under heavy exogenous load and diverged only in `e2.per_seed.9002.conditions.C1_prior_only.mean_nodes` (15,148.975 → 14,963.665, −1.22 %); all solve rates/counts/gains/decisions matched. Which run was time-truncated cannot be decided without a third E2 execution, which was not authorized. Treat `mean_nodes` as descriptive, not a comparable budget statistic.
- **E.** Eval tasks are drawn with replacement from 252 possible tasks; only ~126–144 distinct per 200/seed, so effective precision is lower than nominal (rate unbiased). Relevance is low for a forced 1.000 but matters for future designs.
- **F.** E2 sanity never validates `make_easy_structured_task`; the report keeps no per-task `node_cap`/`time_cap` reasons.
- **G.** The context file still says LGS is "planning only / no code or runs" (§25 preamble and §14 snapshot) — corrected in context §26 (this pass).
- **H.** Authorization ("do it then") was recorded in reports/manifests but has no separate written owner record in the workspace; it remains an owner-instruction claim, not workspace-verifiable evidence.

## 5. Claim boundary after audit

E2/E2b may be cited only as: *within a human-curated synthetic family with a human-designed isolating curriculum, the bounded self-supervised pipeline recovered the 8 latent size-2 motif functions from its own solved easy tasks and solved held-out pair compositions at an equal search budget; the operator-order prior contributed nothing; the reuse pass then makes the held-out pair compositions structurally solvable.* They may **not** be cited as evidence of uncertainty-bearing transfer, an informative oracle-gap result, discovery of reusable structure from uncurated data, robustness across designs, general capability, efficiency, novelty, or any frontier comparison. The next discriminating pre-registration (if any) should evaluate **outside the reuse pass's exact hypothesis class** — e.g. deeper/other compositions, held-out motif sets, or a reuse-pass ablation — and should freeze the pre-registration **before** any dev smoke on the confirmatory seeds.

**Evidence paths:** `phase2-output/phase2-g0b-e2-20261109T141741Z.json`, `phase2-output/phase2-g0b-e2-20261109T141903Z.json`, `manifest-phase2*.json`, `PHASE2*-PRE-REGISTRATION.md`, `review-output/independent-rerun/RERUN-EVIDENCE.md`, `review-output/independent-rerun/comparison.log`, `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json` (E2c; see context §26.2), `axion-engine-next/decision.md` ADR-010.
