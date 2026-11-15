# Note — Acquisition accounting for L1/L2 (arithmetic over existing frozen payloads)

**Date:** 2026-11-13
**Evidence class:** `[J]` derived arithmetic over `executed` payloads already in the repo. **No new run.** No frozen artifact edited, no threshold moved, no claim about capability or novelty.
**Inputs:** `axion-deep/l1_config.py`, `axion-deep/deep_family.py`, `axion-lgs/structured.py` (motif library), `l1-output/l1-20261110T015813Z.json`, `l1-output/l1-20261110T020002Z.json`, `l2-output/l2-20261110T022209Z.json`, `l2-output/l2-20261110T022410Z.json`.

## 1. Why this note exists

The L1/L2 reports state an "equal 480,000-elementary-op budget per task". Every arm pays that per *evaluation* task. But the learned arm also pays an **acquisition** cost — 3,000 self-solved shallow training tasks per seed — which is not charged against anything in the reported comparison. The review of the 60 proposals (2026-11-13, §9.4) and GPT's Engine 3 both require net-benefit accounting: `future savings − acquisition cost`. The numbers were never computed. They are computable from the frozen payloads in about five lines.

## 2. Family geometry (from the frozen sources)

| Quantity | Value | Source |
|---|---:|---|
| Motif library | 8 motifs | `axion-lgs/structured.py` (`N_MOTIFS`) |
| Outer ops (op1) | 12 | `deep_family.ALL_OPS` |
| Mid/outer ops (op2, op3) | 6 each (first-arg-invertible) | `INVERTIBLE_FIRST_ARG_OPS` |
| Task program space | 8⁴ × 12 × 6 × 6 = **1,769,472** | arithmetic |
| Cost per full program evaluation | 24 examples × 11 nodes = **264** ops | `EXAMPLE_COUNT`, program size 11 |
| Cost to enumerate the space | **4.67 × 10⁸** ops | arithmetic |
| Frozen per-task budget | **480,000** ops | `l1_config.EVAL_OP_BUDGET` |
| Enumeration / budget | **973×** | arithmetic |

So the family is *not* exhaustible by plain search — good design, and it explains C0's 0–2%. This note does not dispute that.

## 3. What each arm actually spent (mean ops per task, from the payloads)

| Arm | L1 seed 9601 | L1 seed 9701 | L2 seed 9801 | L2 seed 9901 | Solve rate |
|---|---:|---:|---:|---:|---:|
| C0 plain | 472,570 | 480,024 | 480,024 | 480,024 | 0.013 / 0.010 |
| C1 brute lookup | 480,024 | 480,024 | 480,024 | 480,024 | 0.000 |
| C2 hand-coded ceiling | 41,352 | 43,354.80 | 52,102.32 | 49,286.64 | 1.000 |
| C3 learned | 41,352 | 43,354.80 | 55,770.24 | 52,708.08 | 1.000 |
| C4 randomized tables | 74,880 | 74,880 | 130,560 | 130,560 | 0.000 |

Two facts fall out immediately:

1. **L1's C3 and C2 are identical to the op** (41,352 / 40,282.56 / 41,784.96 across the three seeds; and 43,354.80 / 42,074.40 / 41,891.28 in the replication). The learned table and the hand-coded formula are interchangeable in cost as well as in result — the cleanest possible statement of the ADR-015 "architecture-forced" reading.
2. **In L2 the learned arm is slightly *more* expensive than the hand-coded ceiling** (+3,668 / +2,508 / +2,202 ops, ~+5%). Recovering the relation from data instead of from a formula costs a little. Reasonable, but it means learning bought no operational advantage over the hand-coded planner it replaces.

## 4. The acquisition account

Per seed, the learned arm's training is capped at `TRAIN_TASK_COUNT × TRAIN_OP_BUDGET` = 3,000 × 480,000 = **1.44 × 10⁹ ops**.

| Quantity | Value |
|---|---:|
| Acquisition (cap) per seed | 1.44 × 10⁹ ops |
| As a multiple of one evaluation-task budget | **3,000×** |
| Saving per evaluation task (480,000 − 41,352) | 438,648 ops |
| **Break-even task count** | **3,283** |
| Evaluation tasks actually run per seed | **100** |
| Net position at 100 tasks | **≈ −1.40 × 10⁹ ops** (≈ 33× the total evaluation spend) |

**Reading.** The L1/L2 mechanism is a valid demonstration that a per-operator inverse table can be *acquired from self-solved tasks and used by the decomposition template*. It is **not** a demonstration of net benefit at the protocol's task count: it would need ~3,300 held-out tasks to repay its acquisition, and the frozen protocol evaluates 100 per seed. At 100 tasks the learned arm is roughly 33× net-negative in counted ops.

## 5. Caveats (stated, not buried)

1. **1.44 × 10⁹ is an upper bound.** `TRAIN_OP_BUDGET` is a cap; the *actual* training ops are **not recorded in the L1/L2 result payloads**. That absence is itself a reporting gap: the net-benefit question cannot be answered from the frozen record, only bounded. This is consistent with the 2026-11-10 audit's "filter diagnostics absent from L1/L2 reports" finding.
2. **The saving is understated, not overstated.** C0 hits its cap in most seeds, so 480,000 is a lower bound on plain search's true cost; using it *shrinks* the measured saving and *inflates* the break-even. The direction of the error is against my conclusion, which makes the conclusion conservative.
3. Training is per seed, but the *table* is small (12 ops × 256 pairs = 3,072 entries for L1; 8 × 169 × 2 for L2), so a cheaper acquisition route is clearly available — this is a statement about the specific protocol, not about the mechanism class.
4. This note says nothing about forcedness, capability, novelty, or the correctness of the L1/L2 results. Those stand as recorded in ADR-013/014/015.

## 6. What follows

- **The break-even number is the interesting quantity, not the solve rate.** Any future run of this mechanism class should report `acquisition ops ÷ per-task saving` alongside the solve rate, and should either (a) run ≥3,300 evaluation tasks, or (b) reduce acquisition cost and report the curve.
- **The cheapest research question in the whole AXION record is now explicit:** can the table be acquired for less than 3,000 × 480,000 ops? That is exactly what a *learned abstraction-pricing* mechanism (Gemini's EB-MDL eviction, review rank 1) would have to demonstrate — a smaller, cheaper library that keeps the solve rate. It is measurable with the existing harness, on the existing family, with no new family design.
- **Reporting fix, no threshold movement:** record `train_ops_actual` per seed in the result payload. This is a schema addition, not a change to any frozen number or decision rule.

## 7. Limits

Arithmetic over four existing payloads plus the frozen configs; no execution; no re-analysis of the underlying runs; single mechanism class; the acquisition cap is an upper bound and the actual figure is unrecorded. Not evidence for or against any proposed engine, and not a retraction of L1/L2.
