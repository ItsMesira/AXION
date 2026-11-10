# AXION-deep3 — G0d v1 dev pilot: the draft family is still template-forced (dev-scope only)

**Status: DEV PILOT NOTES — 2026-11-10. No confirmatory seeds were run. No pre-registration was frozen. No result claim is made.**
This note records a development-pilot finding for the draft G0d family (`axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md`), under
the owner's standing approval for bounded local synthetic research. Dev seeds only (11101–11103); all reports are `dev_mode: true`
and are **not** gate evidence.

## What was built (untracked; frozen dependencies untouched)

- `axion-deep3/g0d_config.py` — draft config: full 12-op depth-3 chain family, 11 program nodes / depth 5 / 24 examples, equal
  480,000 elementary ops/task, 2.0 s/task, 20 tasks/seed in dev, 100 confirmatory, dev seeds 11101–11103 / confirmatory 11201–11203,
  manifest/frozen-prereg paths, op-accounting declaration.
- `axion-deep3/g0d_family.py` — deterministic generator over the full 12 ops × 8 motifs (no invertibility restriction in draws);
  generation-time filters: full-domain degeneracy (two readings of depth ≤ 2), C2-solvable at 480k, brute-resistant at 2,000,000.
- `axion-deep3/g0d_engine.py` — op-counted arms: C0 plain generic enumeration; C1 brute composition; **C2 generic structured search**
  (code-generated exact inverse tables + generic bounded recursive search, no chain template); **P1 template-given + complete-table
  probe** (report-only forcedness diagnostic). Budget checked before spend, so no arm exceeds 480,000 ops.
- `axion-deep3/g0d_gate.py` — runner/report/manifest helper; confirmatory path refuses without frozen preregistration + manifest;
  `--dev-mode` ceiling 300 s; cap tested (cap 4 s ⇒ incomplete at 4.6 s).
- Canonical dev report: `g0d-output/g0d-gate-dev-20261110T121904Z.json`. Sanity: 9/9 checks passed; identical 60-record payload on
  repeat.

## Dev pilot result (3 dev seeds × 20 tasks = 60 admitted from 267 draws; 63.6 s wall)

| Arm | Dev solve rate | Note |
|---|---:|---|
| C0 plain | 0.0000 | hardness arm |
| C1 brute | 0.0000 | non-forcedness arm |
| C2 generic structured | 1.0000 | **filter-guaranteed** — not independent evidence |
| P1 template-given + complete tables | 0.9833 (59/60) | forcedness probe |

Gate decision (dev-scope): `gate_failed_forcedness` — P1 ≥ 0.95 ⇒ family rejected upstream, per the draft's own rule.
Filter rejections: degenerate 40 (DSL 4, compound 36), structured-unsolvable 165, brute-solvable 2; admitted/draw 22.5%.

## Why this matters (the design is self-defeating as written)

- **Admission bias:** admitted tasks had op3 first-invertible fraction **1.000**, op2 **0.950**, op1 **0.533** — even though raw
  generation draws uniformly from all 12 ops. The "C2-solvable" admission filter effectively re-imposes the invertible-outer-operator
  restriction, so audit condition (b) fails *in effect*.
- **Template still fits:** the family is still the fixed left-deep chain shape, so the template-given + complete-table probe solves
  59/60. Audit condition (a) is not satisfied in the family design.
- C2's 1.000 is circular (filter-guaranteed); the load-bearing pilot numbers are C0, P1, and the admitted-op distribution.

**Pilot conclusion:** G0d v1 is not a genuinely non-forced family and must not be pre-registered or run on confirmatory seeds. This
is a dev-scope negative design finding, not evidence about learning, guidance, capability, or the L1/L2 mechanism.

## v2 design direction (to be piloted, then registered if admissible)

1. **Variable-shape family:** depth-3 tasks as any full binary tree over 4 motif leaves and 3 composition ops (5 comb shapes), all
   ops drawn uniformly from the full 12-op set; program size 11; 24 examples; same 480k-op budget. This breaks the fixed chain
   template that P1 exploits.
2. **Independent admission filter:** admit on existence at a *budget tier*, not C2 at the gate budget; include explicit
   **structural non-forcedness checks** on the admitted set (e.g., ≥ 30% of admitted tasks with a non-first-invertible root op and
   all 12 ops represented at composition positions). The headroom (C2 ≥ 0.80) is then measured, not guaranteed.
3. **Strengthened C2:** add guess-and-check for non-invertible root/argument positions so C2 can solve mixed-operator tasks without
   relying on invertibility; keep P1 as the chain-template forcedness probe and require P1 < 0.95 on admitted tasks.
4. Re-run dev pilot on 11101–11103; if the structural and P1 checks pass and C2 ≥ 0.80 at the gate budget, freeze a final G0d-v2
   pre-registration + manifest, then (with standing approval recorded) run the single confirmatory gate on 11201–11203.

**Protocol status:** no confirmatory seeds run, no preregistration frozen, no frozen artifact edited, no NF1 learning arms run, no
threshold moved. Packets and prior lines untouched. Owner standing approval (2026-11-10) covers these bounded dev pilots; spending,
cloud, data upload, and public release remain outside it.
