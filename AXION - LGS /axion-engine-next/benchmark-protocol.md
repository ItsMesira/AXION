# AXION Screening Benchmark Protocol: BSRN-Joint vs. AMSR-Joint

**Document Status:** Pre-run specification (2026-11-09).  
**Protocol Version:** `axion-bsrn-screen/0.2-learning`  
**Execution Status:** `not_run` (no empirical results exist; all claims remain hypotheses).  
**Static Revision:** Pre-run reconciliation adds strict config/threshold binding and the documented `--holdout-f4` condition. No threshold values were changed after any result, because no result exists.

---

## 1. Executive Summary & Core Hypothesis

This protocol specifies the screening benchmark for **BSRN-Joint** (Bilinear Skill-Routing Network) against **AMSR-Joint** (Additive Modular Skill Routing) on a synthetic composition task over modular arithmetic ($\mathbb{Z}_8$).

The research question under test is narrow:
> *Can a bank of bilinear skill tables ($W \in \mathbb{R}^{K \times V \times V \times V}$) acquire and compose primitive operations across held-out operator pairs under a matched optimization schedule more effectively than an information-matched additive-logit module bank ($W_L, W_R \in \mathbb{R}^{K \times V \times V}$)?*

### Critical Scope Boundaries
- **Matched Schedule, Not Matched Compute:** BSRN-Joint and AMSR-Joint receive identical data order, batch sequences, Adam hyperparameters, and optimizer update counts (400 Phase 1 steps, 120 Phase 2 steps/task). Optimizer step parity **does not imply FLOP or operation parity**. Previous claims of $\text{ops\_ratio} = 1.00$ are retracted. Step counts and wall-clock runtimes are recorded as implementation-specific descriptive metrics only.
- **Controlled Representation Difference:** Both models share the same data order, supervision, family-label exposure, pair grouping, routing initialization, graph-template menu, and optimizer schedule. The only intended architectural difference is the parameterization of the skill tables: bilinear full-rank lookup ($K \times V^3$) vs. additive rank-constrained logit factors ($2 \times K \times V^2$). Routing parameters are updated by each model's own gradients, so their values are not identical after initialization.
- **No Extrapolative Claims:** Success on this toy task ($V=8$, 6 primitives, 4 graph templates) does not establish general intelligence, natural language capability, compute efficiency over transformers, or superiority to frontier assistants.
- **Removed Fake Baselines:** The previously proposed `MT_MLP` and `MT_Transformer` keys were identical untrained linear readouts without Phase 1 training; they are excluded from this protocol's model-key set and the evaluator's expected model set. They remain only as provenance notes in `removed_models`.

---

## 2. Mathematical Definition of Tasks & Primitives

All operations are defined on the ring of integers modulo 8: $\mathbb{Z}_8 = \{0, 1, 2, 3, 4, 5, 6, 7\}$, with vocabulary size $V = 8$ and skill count $K = 6$.

### 2.1 Primitive Operations
For $x, y \in \mathbb{Z}_8$:
- **$P_0(x, y) = (x + y) \pmod 8$** (modular addition)
- **$P_1(x, y) = (x - y) \pmod 8$** (modular subtraction)
- **$P_2(x, y) = (x \cdot y) \pmod 8$** (modular multiplication)
- **$P_3(x, y) = x \oplus y$** (bitwise XOR)
- **$P_4(x, y) = (2x + y + 1) \pmod 8$** (affine linear)
- **$P_5(x, y) = \max(x, y)$** (non-linear selection)

### 2.2 Task-Family Graph Templates
Each task composes two primitive operator slots ($p_1, p_2 \in \{0, \dots, 5\}$) over three input variables $a, b, c \in \mathbb{Z}_8$ to produce a scalar output $y \in \mathbb{Z}_8$:

1. **F1 (Left Fold):**
   $$y = P_{p_2}(P_{p_1}(a, b), c)$$
2. **F2 (Right Branch):**
   $$y = P_{p_1}(a, P_{p_2}(b, c))$$
3. **F3 (Diamond):**
   $$y = P_{p_2}(P_{p_1}(a, b), P_{p_1}(b, c))$$
4. **F4 (Recurrent Feedback):**
   $$s_1 = P_{p_1}(a, b), \quad s_2 = P_{p_2}(s_1, c), \quad y = P_{p_1}(s_2, s_1)$$

Intermediate states ($s_1, s_2$) are unobserved in training and evaluation.

---

## 3. Data Split and Protocol Design

There are $K \times K = 6 \times 6 = 36$ ordered operator pairs $(p_1, p_2)$.

### 3.1 Partition Rule
The pair split is partitioned deterministically using the modulo-3 sum rule:
- **Training Pairs (24 pairs):** $(p_1 + p_2) \pmod 3 \neq 0$
  $$\begin{aligned}
  &(0,1), (0,2), (0,4), (0,5), (1,0), (1,1), (1,3), (1,4), (2,0), (2,2), (2,3), (2,5), \\
  &(3,1), (3,2), (3,4), (3,5), (4,0), (4,1), (4,3), (4,4), (5,0), (5,2), (5,3), (5,5)
  \end{aligned}$$
- **Held-Out Test Pairs (12 pairs):** $(p_1 + p_2) \pmod 3 = 0$
  $$\begin{aligned}
  &(0,0), (0,3), (1,2), (1,5), (2,1), (2,4), (3,0), (3,3), (4,2), (4,5), (5,1), (5,4)
  \end{aligned}$$

Every primitive $P_0 \dots P_5$ appears in both operator slots across both training and held-out sets.

### 3.2 Phase 1: Shared Representation Pretraining
- **Default examples:** 96 unique input triples $(a, b, c)$ per training pair and per active family:
  $$24 \text{ pairs} \times 4 \text{ families} \times 96 \text{ examples} = 9,216 \text{ total examples per seed}.$$
- **Optional `--holdout-f4` condition:** Excludes F4 from Phase 1 only. Phase 1 then uses F1–F3 and $24 \times 3 \times 96 = 6,912$ examples per seed. F4 is still present in the four-template Phase 2 menu, so this condition tests adaptation to a known but untrained composition template; it is not unknown-topology discovery.
- **Batch Size:** 64.
- **Optimization:** Exactly 400 Adam steps ($\text{lr} = 0.05, \beta_1 = 0.9, \beta_2 = 0.999, \epsilon = 10^{-8}$, global norm clip 10.0).
- **Objective:** Cross-entropy on the predicted distribution of the final scalar output $y$. Intermediate latent states are integrated out via soft distributions.

### 3.3 Phase 2: Few-Shot Held-Out Task Adaptation
- **Tasks:** $12 \text{ held-out pairs} \times 4 \text{ families} = 48 \text{ tasks per seed}$.
- **Dataset per task:** Sampled without replacement from $V^3 = 512$ possible input triples:
  - **Support Set:** 48 triples $(a, b, c, y)$.
  - **Query Set:** 128 triples $(a, b, c, y)$, strictly disjoint from the support set.
- **Adaptation Protocol:**
  - The learned skill bank is **completely frozen**.
  - Joint models train task-specific operator-routing logits and topology logits; `BSRN_Oracle_DAG` fixes the topology one-hot and trains operator routing only. The exact symbolic reference trains nothing.
  - Adaptation uses the **support set only**.
  - Query labels are strictly held out and evaluated only once adaptation is complete.
  - Exactly 120 Adam steps per task for each learned model ($\text{lr} = 0.05$, clip 10.0). Total Phase 2 steps per seed: $48 \times 120 = 5,760$ learner updates per trained model; the exact reference has zero optimizer steps.

### 3.4 Protocol Seeds
Fixed seeds: **101, 102, 103**. `prototype.py --allow-partial-seeds` is a development escape hatch only; its output has `protocol_seeds_complete: false` and is rejected by the evaluator.

---

## 4. Models in the Benchmark

The package defines exactly four model keys:

| Model Key | Type | Description | Trainable Phase 1 Params | Trainable Phase 2 Params/Task |
|---|---|---|---|---|
| `BSRN_Joint` | Primary Candidate | Shared bilinear tables + soft skill routing + soft topology mixture | $6 \times 8^3 + 24 \times 2 \times 6 = 3,360$ | $2 \times 6 + 4 = 16$ |
| `AMSR_Joint` | Primary Baseline | Shared additive tables + soft skill routing + soft topology mixture | $2 \times 6 \times 8^2 + 24 \times 2 \times 6 = 1,056$ | $2 \times 6 + 4 = 16$ |
| `BSRN_Oracle_DAG` | Control Ablation | BSRN skill bank + true topology one-hot fixed (adapts routing only) | Same as BSRN_Joint | $2 \times 6 = 12$ |
| `Exact_Symbolic_Oracle` | Non-Learned Reference | Enumerates all $4 \times 6 \times 6 = 144$ candidate compositions on support set | 0 | 0 |

---

## 5. Primitive Recovery Metric

To evaluate whether the learned skill bank disentangles the ground-truth primitives, we compute the optimal one-to-one assignment between learned skill tables $\hat{M}_k = \arg\max_m M_k[i, j, m]$ and ground-truth tables $P_p$. The implementation maximises the lexicographic score `(matched_tables, matching_entries)`, so exact-table count is primary and entry accuracy breaks ties:

$$\pi^* = \arg\max_{\pi \in S_6} \left( \sum_{k=0}^5 \mathbf{1}\left[\hat{M}_k == P_{\pi(k)}\right], \sum_{k=0}^5 \sum_{i,j} \mathbf{1}\left[\hat{M}_k[i,j] == P_{\pi(k)}[i,j]\right] \right)$$

The metric schema is:
- `assignment`: List of length 6 naming the assigned primitive for each skill (e.g. `["P0", "P1", "P2", "P3", "P4", "P5"]`).
- `matched`: Integer count of fully recovered tables ($64/64$ exact match).
- `fraction`: Ratio $\text{matched} / 6.0$. Because `matched` is an integer in $[0, 6]$, each seed's fraction is a multiple of $1/6$, and with exactly three seeds the across-seed mean can only be $k/18$ for integer $k \in [0, 18]$, never an arbitrary value.
- `entry_accuracy`: Elementwise cell accuracy across all $6 \times 8 \times 8 = 384$ entries under $\pi^*$. Its per-seed granularity is $1/384$ (and $1/1152$ for its three-seed mean), so it is not a source of coarse-cutoff ambiguity.

---

## 6. Decision Rules & Pass/Hold/Fail Gates

All thresholds are pre-declared and frozen prior to running code.

### 6.1 PASS Criteria (All Must Hold)
1. **C1 (Mean Query Accuracy):** BSRN_Joint across-seed mean query accuracy $\ge 0.85$, and minimum seed $\ge 0.85$.
2. **C2 (Per-Family Robustness):** BSRN_Joint across-seed mean query accuracy $\ge 0.78$ and minimum seed $\ge 0.78$ on every individual family (F1, F2, F3, F4).
3. **C3 (Margin over AMSR):** Across-seed mean margin $(\text{BSRN} - \text{AMSR}) \ge 0.10$, and $(\text{BSRN} - \text{AMSR}) > 0.0$ on every individual seed.
4. **C4 (Family Margin):** Across-seed mean margin $(\text{BSRN} - \text{AMSR}) \ge 0.05$ on every individual family.
5. **C5 (Primitive Recovery):** BSRN_Joint primitive recovery fraction mean across seeds $\ge 0.90$, minimum seed fraction $\ge 0.833$, and entry accuracy mean $\ge 0.95$. The two fraction thresholds are continuous bounds on a discrete quantity: per-seed fraction is $\text{matched}/6$ with integer $\text{matched} \in [0, 6]$, so the three-seed mean is always $k/18$ for integer $k \in [0, 18]$. The mean floor is therefore realizable only as $\ge 17/18$ ($16/18 = 0.888\ldots < 0.90 \le 17/18 = 0.944\ldots$), i.e. at least 17 of the 18 seed$\times$skill slots recovered, and the minimum-seed floor only as $\ge 5/6$ ($4/6 = 0.666\ldots < 0.833 < 5/6 = 0.833\ldots$). The only recovery patterns meeting both fraction conditions are $(6,6,5)$ in any seed order and $(6,6,6)$; the entry accuracy condition is separate and far finer-grained.
6. **C6 (Symbolic Reference):** BSRN_Joint query accuracy mean is within 0.15 of the Exact_Symbolic_Oracle query accuracy mean:
   $$\text{Mean}(\text{BSRN}) \ge \text{Mean}(\text{Oracle}) - 0.15$$
7. **C7 (Oracle DAG Consistency):** BSRN_Oracle_DAG query accuracy mean $\ge \text{BSRN\_Joint query accuracy mean} - 0.02$.

### 6.2 HOLD Criteria (Screening Inconclusive, Further Investigation Warranted)
If PASS is not achieved, HOLD requires:
- **H1:** BSRN_Joint query accuracy mean $\ge 0.75$.
- **H2:** BSRN_Joint per-family query accuracy mean $\ge 0.70$ for all families.
- **H3:** BSRN minus AMSR across-seed margin $\ge 0.05$.
- **H4:** BSRN outperforms AMSR on at least 2 out of 3 seeds.
- **H5:** BSRN_Joint primitive recovery fraction mean $\ge 0.78$. Because the three-seed mean is always $k/18$, the realizable requirement is $\ge 15/18 = 5/6 = 0.833\ldots$ ($14/18 = 0.777\ldots < 0.78$), i.e. at least 15 of the 18 seed$\times$skill slots recovered. H5 has no per-seed floor, so e.g. $(6,6,3)$ meets it with one seed at $1/2$.

### 6.3 FAIL Criteria
Any outcome that satisfies neither PASS nor HOLD is declared **FAIL**.

---

## 7. Execution and Verification Governance

- **Authorization Requirement:** Execution requires explicit written owner instruction naming the Python interpreter, runtime cap, and output destination.
- **Runtime Integrity:** The checked-in `run-results.json` is a null template with `execution_status: not_run`. A real execution writes `execution_status: executed_by_invoker_not_independently_reviewed`; that status means the invoker ran the source, not that an independent supervisor verified the run.
- **Runtime Monitoring:** Runtime constraint verification is reported as `runtime_monitoring: not_monitored_at_runtime`. A configured policy flag is not evidence that the policy was monitored.
- **Reproducibility:** Code must execute network-free, dependency-free (standard library + numpy only), and write to a non-destructive destination file. `prototype.py` refuses to replace an existing output unless `--overwrite` is supplied.

---

## 8. Output Schema and Evaluator Binding

The source, protocol, results template, and evaluator use the same schema version and exact model keys:

`schema_version = "axion-bsrn-screen/0.2-learning"`

Model keys, in order: `BSRN_Joint`, `AMSR_Joint`, `BSRN_Oracle_DAG`, `Exact_Symbolic_Oracle`.

### 8.1 Top-level fields

An output payload contains:

- `schema_version`, `generated_at_utc`, `execution_status`, `runtime_monitoring`, `verdict`, `declared_constraints`, `thresholds`, `config`, `seeds`, `aggregate`.
- The null template uses `verdict: NOT_RUN`; a real run writes `verdict: PENDING_EVALUATION`. The evaluator computes PASS/HOLD/FAIL and does not trust a pre-declared verdict.
- The `thresholds` block must exactly match the frozen values in Section 6 and in `evaluate_results.py`.
- The `config` block must exactly match the fixed counts, seeds, split, optimizer settings, model keys, parameter counts, and phase settings declared in Sections 3–4.
- For `execution_status: not_run`, `seeds` and `aggregate` must be `null`.
- The declared constraint flags are declarations only; they remain `not_monitored_at_runtime`.

### 8.2 Primitive recovery

For `BSRN_Joint` and `AMSR_Joint`, each seed contains:

- `assignment`: a permutation of all six primitive names, with no duplicates.
- `matched`: integer in `[0, 6]`.
- `fraction`: exactly `matched / 6.0`.
- `entry_accuracy`: in `[0, 1]`.

The aggregate block stores the across-seed mean and minimum fraction, mean entry accuracy, and mean matched count. The evaluator recomputes these from the seed records and rejects inconsistencies.

### 8.3 Evaluator rejection rules

`evaluate_results.py` rejects, among other malformed inputs:

- Missing, extra, or drifted threshold keys/values.
- Unknown execution statuses or a `runtime_monitoring` value other than `not_monitored_at_runtime`.
- Missing/extra model keys, wrong seed IDs or seed counts, and config drift from the fixed split, counts, phases, optimizer, initialization, or parameter counts.
- Booleans used as numbers, non-finite values, out-of-range accuracies, missing families, duplicate primitive assignments, and inconsistent aggregate statistics.
- Executed payloads whose per-task coverage is incomplete or whose Phase 1/Phase 2 optimizer-step counts do not match the declared schedule.

### 8.4 Per-seed and aggregate fields

Each seed record contains `seed`, `phase1`, `models`, and `data`.

- `data`: `phase1_examples`, `phase2_tasks`, `support_size_per_task`, `query_size_per_task`, `holdout_f4`, `phase1_active_families`.
- `phase1`: exactly `BSRN_Joint` and `AMSR_Joint`; each has `optimizer_steps`, `batch_size`, `examples`, `final_train_loss`, `loss_trace`, and `wall_clock_seconds_descriptive_only`.
- `models`: exactly the four model keys. Joint models carry `primitive_recovery`; `BSRN_Oracle_DAG` carries `primitive_recovery: null` and `skill_bank: "BSRN_Joint"`; the exact reference carries `primitive_recovery: null`.
- `phase2`: `model`, `tasks`, `optimizer_steps_per_task`, `total_optimizer_steps`, `support_accuracy_mean`, `query_accuracy_mean`, `query_accuracy_per_family`, and `per_task`. Learned models also carry `wall_clock_seconds_descriptive_only`.
- Learned `per_task`: `heldout_index`, `pair`, `family`, `support_accuracy`, `query_accuracy`, `support_loss_final`, `query_loss_final`, `optimizer_steps`.
- Exact `per_task`: `heldout_index`, `pair`, `family`, `selected_graph`, `selected_p1`, `selected_p2`, `support_accuracy`, `query_accuracy`, `optimizer_steps`.

The `aggregate` object has exactly the four model keys. Each model record has `query_accuracy_mean_across_seeds`, `query_accuracy_min_seed`, `query_accuracy_max_seed`, `support_accuracy_mean_across_seeds`, `query_accuracy_per_family_mean`, and `query_accuracy_per_family_min_seed`. Joint models additionally have the primitive-recovery aggregate described in Section 8.2. The evaluator recomputes these values from the seed records.

No empirical result exists. The checked-in template remains `not_run`; the evaluator and prototype have been statically inspected only.

