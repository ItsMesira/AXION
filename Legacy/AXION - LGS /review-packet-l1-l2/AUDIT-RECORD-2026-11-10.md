# AXION L1/L1b + L2/L2b — Independent-Context Review Record (2026-11-10)

**What this is:** three fresh-context reviewer instances (same model family, no shared conversation context) audited the frozen L1/L1b and L2/L2b evidence in parallel on 2026-11-10: a read-only validity/leakage/claim-scope review, a read-only freeze/metrics/provenance audit, and an isolated re-execution of all four runs. This is **independent-context model review plus same-machine re-execution** — not external human review, not a third-party independent implementation. Everything remains invoker-run, single-machine, runtime-unmonitored, uncommitted.

Packet reviewed: `review-packet-l1-l2/` (45 files as supplied to the reviewers + bundle; packet v2 now carries 51 files + bundle — the five previously omitted files and this audit record — SHA-256 in `review-manifest.json`).

---

## 1. Verdicts

| Review | Verdict |
|---|---|
| Validity / leakage / claim-scope | **VALID-WITH-CONCERNS** — no fatal defect; measured numbers, no-leakage properties, controls, and hash chains hold; but the headline "two replicated non-forced positive mechanism results" is materially over-scoped |
| Freeze / metrics / provenance | **FREEZE-VALID** — no fatal or material integrity, budget, arithmetic, seed, or hash defects; minor/cosmetic findings recorded in §4 below |
| Isolated re-execution (all four runs) | **REPRODUCED** — L1, L1b, L2, L2b each replayed with **0 divergent fields**; deterministic on this machine |

No fatal finding. The results stand as measurements; their **interpretation must narrow** (below).

## 2. Material claim-scope corrections (accepted)

- **C1 — The 1.000 is architecture-forced, not non-forced.** The family generator restricts outer operators to the hand-coded invertible set; the eval-time planner enumerates exactly the family grammar; the setup gate requires near-complete tables on that same set before scoring. In L1, C2 (hand-coded) and C3 (learned) have **identical mean op counts on all six seeds**, and both are 1.000. "Non-forced" is true only against brute-force composition, which the generation filter makes 0 by construction. The experiment cannot fail once the setup sanity passes.
- **C2 — L2 is mechanism re-instantiation, not knowledge transfer.** L2 tables are re-learned from scratch on L2 tasks; no learned knowledge moves from L1. Both domains are instances of the same algebraic class (affine/translation systems with bijective slices); L2's `sum/diff/prod` are the same algebraic operations as L1's `add/sub/mul` over a different modulus. "Genuinely different domain / cross-domain transfer" overstates.
- **C3 — "Learned gain over plain" conflates architecture + library with learned content.** C0 is bare enumeration with no motif library; C1–C4 receive library atoms uncharged. The clean learned-content contrast is **C3 − C4 = +1.000** (correct tables vs randomized tables). The frozen headline comparison (C3 − C0) is a system-level contrast, not a learned-content contrast.
- **C4 — Fresh-seed reruns add determinism evidence, not discrimination.** Learned-table snapshots are identical across all six L1 seeds and all six L2 seeds; given the forced pipeline, L1b/L2b cannot fail. Wording: "same-code fresh-seed rerun of a deterministic pipeline", not "independent replication of a contingent effect".

## 3. Corrected claim boundary (authoritative)

**Can be supported:** In two hand-designed synthetic depth-3 composition families, with a human-designed decomposition template whose levels mirror the family grammar, per-operator inverse tables can be **recovered without hand-coded inverses** from ~3,000 self-solved depth-1 tasks per seed; with complete tables the template solves 300/300 admitted tasks at a 480,000-op cap, matching the hand-coded planner; randomized-table and brute-composition controls fail; fresh-seed reruns reproduce the payloads exactly. This is a **mechanism demonstration of tabular inverse-relation recovery plus a given architecture**; L2 adds that the same mechanism can be re-instantiated in a different synthetic domain of the same algebraic kind.

**Cannot be supported:** non-forcedness of the positive result; learned decomposition/search guidance; cross-domain transfer of learned knowledge; discrimination beyond these two families; general capability, novelty, efficiency, robustness, language, or frontier claims; "first reproduced" as independent evidence (deterministic pipeline); any "better than Claude/ChatGPT" claim.

## 4. Minor/cosmetic findings (recorded; frozen artifacts not edited)

- **L2 pre-registration erratum:** motif #8 text says `lin3a(sum(X,Y),X)`; frozen code/report execute `lin3a(shift3(X,Y),X)`. Registration text does not exactly describe the executed family (mechanism-neutral; code hash governed the run). Recorded as erratum; frozen pre-registration not edited.
- L1/L2 reports omit degeneracy-filter diagnostics (attempts/rejections), so per-task admissibility is not auditable from the confirmation reports alone (the G0c-v2 gate report does record them).
- "100/100 distinct task hashes" claims are vacuous: `task_sha256` includes the unique logical index and only one seed was probed. Claims removed from records.
- `--cap-seconds` is recorded but the internal deadline uses `C.DEFAULT_CAP_SECONDS` (1800) in both harnesses; no effect on these runs (cap = default), but a smaller CLI cap would not bind.
- Op-cap arms report 480,024 ops (+24) because the cap is checked after increment; reporting-only, cannot change a decision.
- Training compute (~3,000 tasks/seed) is outside the 480k eval budget; keep "matched schedule, not matched compute" explicit.
- Plain arm is macro-free by design while C1–C4 receive library atoms uncharged (disclosed); headline "plain fails" partly reflects library access.
- Owner-review gate for L2 is an owner-instruction claim, not workspace-attestable; session record: the owner replied "do it" after the frozen registration was presented. Recorded as such.
- L1b/L2b reports do not self-attest their runners/pre-registrations (harness hardcodes L1/L2 paths); `manifest-l1b.json`/`manifest-l2b.json` were written pre-run and match current runners (metrics auditor confirmed). Residual provenance gap; disclosed.
- Packet v1 omitted five manifest-referenced files (`axion-lgs/{config,dsl,structured}.py`, `axion-deep/{g0c_config,g0c2_config}.py`) — fixed in packet v2.
- G0c-v1 diagnosis numbers (75.7% / 32.3%, "all 37 brute solves degeneracies") have no archived script/output; not recomputable. Thresholds were not moved and G0c-v2's filter was independently pre-registered.
- Dev-report `eval_task_count` metadata shows 100 while dev scored 20/seed (dev-only reporting).

## 5. Re-execution evidence

Isolated replays under `review-output/l1l2-rerun/` (only writes): report elapsed L1 155.9 s, L1b 78.7 s, L2 109.4 s, L2b 109.7 s — see `REPLAY-REPORT.md` for exact commands; L1 exit 0, L1b exit 0, L2 exit 0, L2b exit 0; **0 divergent decision-relevant fields each**; all artifact hashes matched current files; no time-cap terminations. Wall-clock differences only (host load; wall-clock is not a comparable metric).

## 6. Actions taken

1. Corrected the claim wording in `axion-deep/L1-RESULTS-2026-11-10.md` and `axion-deep2/L2-RESULTS-2026-11-10.md` (architecture-forced; mechanism re-instantiation; C3−C4 as learned-content contrast; deterministic rerun).
2. Appended ADR-015 (authoritative corrected boundary) and added correction pointers to ADR-013/ADR-014.
3. Updated the project context (§14 snapshot, §29, §31, new §32) and `AGENTS.md`/`README.md`/plan to the corrected boundary.
4. Fixed the packet omissions and re-issued packet v2 with this record.
5. No frozen artifact (code, pre-registration, manifest, report) was edited; no thresholds moved; no new experiments run.

**Bottom line:** the L1/L2 evidence is internally valid, hash-bound, deterministic, and free of leakage — but it is a **design-forced tabular-mechanism demonstration**, not a non-forced or transfer result. Any stronger claim would require a new pre-registration whose evaluation template is not given, whose outer-operator set is not the hand-coded invertible set, and whose solve path is not guaranteed by the setup gate.

**Post-issue reconciliation (2026-11-10):** a documentation-consistency pass updated the project §14 snapshot and stale headline wording in `README.md`/`AGENTS.md`/`AXION-NEXT-GENERATION-PLAN.md`/`decision.md`, normalized the packet manifest's audit-record path, corrected the artifact map and review-time file count, and fixed the replay-timing typo above. No frozen artifact, threshold, or run report was edited; no new experiment was run.
