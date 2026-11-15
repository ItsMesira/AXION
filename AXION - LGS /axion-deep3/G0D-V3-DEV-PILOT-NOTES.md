# AXION-deep3 — G0d v3 dev pilot and closure of the non-forced design line (dev-scope only)

**Status: DEV PILOT NOTES + DESIGN-LINE CLOSURE — 2026-11-10. No confirmatory seeds run. No pre-registration frozen. No result claim.**
Owner standing approval (context §4) covers these bounded local synthetic dev pilots. This note records a dev-scope negative design
finding; it is not evidence about learning, guidance, capability, or the L1/L2 mechanism.

## What v3 changed (vs the rejected v1/v2 designs)

- **Equal-depth shapes only:** the 4 composition-depth-3 shapes (left_comb, mixed_left, mixed_right, right_comb); the depth-4
  balanced shape was dropped, so admitted DSL program depth is homogeneous 5 (60/60).
- **Cheaper admission tier:** C2-solvability checked at 2× gate budget (960,000 ops) instead of 4×.
- **C2 scheduling fix:** for invertible roots try the M1/M2 inverse path first; for non-first-invertible roots try bounded M3
  guess-and-check **first**; phase order M1 interleaved → M3 extension → M2.
- **Shallow-representation filter:** bounded plain enumeration up to program size 7 over the atom library, sub-budget 240,000 ops
  (declared cheaper proxy; see limitation below).

## Dev pilot (seeds 11101–11103; 60 admitted from 201 draws = 29.9%; 20 tasks/seed; 80.2 s < 300 s cap; 11/11 sanity; deterministic)

| Arm | Dev rate | Requirement | Status |
|---|---:|---:|---|
| C0 plain | 0.0000 | ≤ 0.20 | pass |
| C1 brute | 0.0000 | ≤ 0.10 | pass |
| C2 generic structured @ gate budget | **0.8000** (per-seed 0.60 / 0.90 / 0.90) | ≥ 0.80 | **pass, exactly at threshold (marginal)** |
| P1 fixed-chain template + complete tables | **0.4667** | < 0.95 | pass (template dominance broken) |

Structural checks: (ii) all 12 ops at composition positions ✅; (iii) all 4 shapes present ✅ (14/17/14/15); (iv) P1 < 0.95 ✅;
(v) C2 ≥ 0.80 ✅ marginal; (vi)/(vii) C0/C1 ✅; **(i) non-first-invertible root fraction 11/60 = 0.1833 < 0.25 ❌**.

Root-op distribution: first-invertible ops 49/60 (op0 5, op1 11, op3 3, op8 9, op9 6, op11 15); op10 (second-argument-invertible
only) 3/60; truly non-invertible ops 8/60 (op2 3, op4 1, op5 1, op6 3). C2 solve paths: M1 47, M3 1, unsolved 12 (no M2 at gate).
C2 by root invertibility: first-invertible roots 0.878 vs non-first 0.455. Filter rejections: degenerate 19, shallow_representable
**0**, structured-unsolvable@2× 122, brute-solvable 0. The shallow probe exhausted its declared sub-budget on every admitted task but
covered only ≈3.1% of the size-2 compound search space — recorded as too weak to be the leak remedy, and it caught nothing on this
sample.

## Why (i) fails — mechanistic, not a tuning problem

All four equal-depth shapes force a root+middle decomposition: left_comb/mixed_left need a first-argument-invertible root, while
mixed_right/right_comb need a second-argument-invertible root. The truly non-invertible operators {mul, and, or, max, min} therefore
have **no structural generic route** and are rejected by the admission filter; they enter the admitted set only through accidental
alternative 24-example representations (8 tasks) — the same residual shallow/visible-function channel seen in v2. Op10
(two_a_plus_b, second-invertible only) enters only via mixed_right/right_comb roots. The result is an effective root-op bias of
≈86.7% invertible-capable roots vs 50% under uniform draws, even though draws are uniform over all 12 ops, all 12 ops appear at
composition positions, and the fixed-chain template advantage is gone (P1 = 0.4667).

Raising the C2 budget/headroom would not fix this; it would only admit more accidental alternative representations, strengthening the
shallow channel. There is no honest way to hit a 25% truly-non-invertible-root fraction with an inverse-table mechanism at this
budget and domain: invertibility is exactly what makes the structured solver viable, so selecting tasks it can solve selects
invertible-root structure.

## Closure decision (2026-11-10, under owner standing approval)

**Close the G0d non-forced design line for the current tabular inverse-table mechanism after three rejected dev-only admissibility
designs** (v1 template-forced; v2 headroom/structural; v3 structural root-operator bias with marginal headroom). No confirmatory
G0d run was ever performed; no G0d pre-registration was frozen; no threshold was moved; no NF1 learning arm exists. The negative
design result is retained as the finding that a genuinely non-forced test (audit conditions a–d) is **not constructible with this
tabular mechanism and solver family** at this scale: condition (b) (no hand-coded invertible outer set) and generic structured
headroom are in direct tension for inverse-table knowledge.

**What would reopen it:** a new mechanism proposal whose headroom does not depend on operator invertibility (e.g. learned search
guidance/ordering over a general solver — note E2d found no guidance signal in the LGS line, so this needs its own design), or an
explicit owner decision to change the family spec/thresholds *before* any confirmatory freeze, with the bias disclosed. Further
design iterations without such a proposal are not planned.

## Protocol status

Dev-scope only: no confirmatory seeds (11201–11203) run; no freeze/manifest; no NF1 arms; no frozen file, doc, preregistration,
manifest, or report edited; no threshold moved after seeing results; v1/v2 paths remain runnable (v1 task hashes reproduce the
committed v1 report 60/60). Records: this note, `G0D-V1-DEV-PILOT-NOTES.md`, `G0D-V2-DEV-PILOT-NOTES.md`, and the dev reports under
`g0d-output/`.
