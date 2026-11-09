# AXION Screening Prototype: Technical Limitations and Scaling Boundaries

**Document Status:** Critical limitations disclosure, 2026-11-09.  
**Scope:** `axion-engine-next/prototype.py` and BSRN-Joint architecture.

---

## 1. Scale and Representational Bottlenecks

### 1.1 The $O(K V^3)$ Parameter Explosion
In BSRN, each 2-argument discrete operator over vocabulary $V$ is represented as a dense 3-tensor $W \in \mathbb{R}^{V \times V \times V}$.
- At the toy scale $V = 8$, a table has $8^3 = 512$ logits. For $K=6$, the bank has 3,072 parameters, which easily fits in memory.
- If vocabulary is scaled to natural language or byte-level tokens ($V = 256$):
  $$V^3 = 256^3 = 16,777,216 \text{ logits per table}.$$
  A bank of $K=32$ tables would require over 536 million parameters for single 2-argument scalar tables.
- For standard LLM vocabularies ($V = 32,000$ or $100,000$), unconstrained dense tabulation is completely intractable ($10^{14}$ to $10^{15}$ parameters per table).
- **Implication:** The dense tabular parameterization used in this prototype cannot scale directly to continuous domains, large vocabularies, or multi-argument functions without low-rank tensor factorization, continuous embedding projections, or neural function approximation.

### 1.2 Fixed Finite Vocabulary ($\mathbb{Z}_8$)
The benchmark evaluates modular arithmetic over integers modulo 8. It does not evaluate open-ended reasoning, variable-length sequential processing, memory management, or generalization to unseen numbers outside $\{0, \dots, 7\}$.

---

## 2. Structural Priors and Supervision

### 2.1 Hand-Specified Graph Topologies
During both Phase 1 and Phase 2, models are provided with the exact mathematical graph equations for the four task families ($F_1, F_2, F_3, F_4$).
- The model adapts a 4-dimensional mixture vector $\beta \in \mathbb{R}^4$ over these four candidate graph templates (three acyclic, one recurrent).
- It does **not** discover novel graph topologies, induce program trees from unbounded DSLs, or learn variable binding from scratch.

### 2.2 F4 Holdout Framing
The `--holdout-f4` experimental condition withholds Family 4 from Phase 1 training, but provides Family 4's exact forward equation in the candidate mixture menu during Phase 2 adaptation. This tests adaptation to an unseen composition template chosen from a known menu of four templates; it does not constitute unconstrained structural synthesis.

---

## 3. Compute and Optimization Disclaimers

### 3.1 Step Parity vs. Compute Equivalence
BSRN-Joint and AMSR-Joint are matched in optimizer steps (400 steps in Phase 1, 120 steps per task in Phase 2). However:
- BSRN materializes a full $(6, 8, 8, 8)$ tensor and performs multi-dimensional einsum contractions.
- AMSR stores $(6, 8, 8)$ matrices and computes additive logit broadcasts.
- Their arithmetic operation counts, cache line behaviors, and memory bandwidth demands differ.
- Step parity serves only as a schedule normalization control; it must never be cited as proof of equal compute or FLOP efficiency.

### 3.2 Unmonitored Runtime
All runtime declarations (`synthetic_data_only`, `network_calls_made: False`, `pretrained_weights_loaded: False`) are declared structural properties of the code as statically inspected. They are labeled `runtime_monitoring: not_monitored_at_runtime`; no sandboxed runtime supervisor verified them.

---

## 4. Practicality vs. Exact Combinatorial Solvers

The inclusion of `Exact_Symbolic_Oracle` highlights an inherent tension in continuous relaxation methods:
- On this bounded task, the exact reference enumerates all $4 \text{ templates} \times 6 \text{ slots} \times 6 \text{ slots} = 144$ candidate programs. Its runtime and accuracy have not been measured here; no performance claim is made.
- If future measurements show symbolic search is cheaper and more accurate than training continuous relaxation parameters, using gradient descent for discrete program discovery on this scale would be an experimental study of neural dynamics, not an optimal engineering solution.
- BSRN must only be judged as a vehicle to understand whether continuous gradient optimization can reliably isolate latent discrete primitives under exact, multi-task supervision on this finite domain.
