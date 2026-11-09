# AXION Engine Design: BSRN-Joint Architecture and Formulation

**Document Status:** Technical specification, 2026-11-09.  
**Implementation Target:** `axion-engine-next/prototype.py`  
**Execution Status:** `not_run`.

---

## 1. Motivation and Architectural Objective

The goal of the Bilinear Skill-Routing Network (BSRN) screening prototype is to test whether continuous routing over a shared bank of multi-argument discrete operator tables can discover and isolate reusable functional primitives from compositional task supervision, and recombine them to solve held-out tasks.

In this synthetic modular domain over $\mathbb{Z}_8$ ($V=8$), tasks are defined as compositions of two primitive operators selected from $K=6$ primitives ($P_0 \dots P_5$) organized according to four fixed graph templates ($F_1 \dots F_4$): three acyclic templates and one recurrent-feedback template. This document occasionally uses “template” rather than “DAG” because F4 is not acyclic.

Intermediate states are latent and unobserved. The model must learn primitives solely from input-output observations of compositions.

---

## 2. Core Mathematical Formulations

### 2.1 Bilinear Skill Bank (BSRN)
The BSRN bank consists of $K=6$ unconstrained 3-tensor logit tables:
$$W \in \mathbb{R}^{K \times V \times V \times V}$$

Each skill table $M_k \in \Delta^{V}$ is obtained by applying a temperature-scaled softmax over the output vocabulary dimension $m$:
$$M_k[i, j, m] = \frac{\exp\left(W[k, i, j, m] / \tau\right)}{\sum_{m'=0}^{V-1} \exp\left(W[k, i, j, m'] / \tau\right)}$$
where $\tau = 1.0$ is the fixed inverse-temperature scale used by the implementation. $M_k[i, j, m]$ represents the conditional probability $P(m \mid i, j; \text{skill } k)$.

### 2.2 Additive Modular Skill Bank (AMSR Baseline)
To isolate the expressivity of full bilinear interaction from modular routing, AMSR decomposes the logits additively:
$$W_L, W_R \in \mathbb{R}^{K \times V \times V}$$
$$\text{Logits}_{\text{AMSR}}[k, i, j, m] = W_L[k, i, m] + W_R[k, j, m]$$
$$M_k^{\text{AMSR}}[i, j, m] = \frac{\exp\left(\text{Logits}_{\text{AMSR}}[k, i, j, m] / \tau\right)}{\sum_{m'=0}^{V-1} \exp\left(\text{Logits}_{\text{AMSR}}[k, i, j, m'] / \tau\right)}$$

AMSR has $2 \times K \times V^2 = 768$ skill parameters compared to BSRN's $K \times V^3 = 3,072$ parameters. AMSR enforces rank-1 additive factorizability across the two input slots for each output class.

### 2.3 Modular Skill Routing
For each task or pair, the model learns routing logits $R \in \mathbb{R}^{2 \times K}$ over the two operator slots $s \in \{0, 1\}$. Softmax routing yields:
$$r_s = \text{softmax}(R[s, :]) \in \Delta^K$$

The effective operator table for slot $s$ is the mixture of skill tables:
$$T_s[i, j, m] = \sum_{k=0}^{K-1} r_s[k] M_k[i, j, m]$$

### 2.4 Topology Routing (Joint Mixture)
In Phase 2, the Joint model is not given the generating family label. It parameterizes template selection via topology logits $\beta \in \mathbb{R}^4$ over the four known graph templates:
$$w = \text{softmax}(\beta) \in \Delta^4$$

The composite predictive distribution over output $y$ is:
$$p_{\text{mix}}(m \mid a, b, c) = \sum_{f=0}^3 w_f \cdot p_f(m \mid a, b, c; T_1, T_2)$$
where $p_f$ is the predictive distribution under graph template $f$.

---

## 3. Graph Template Marginalization & Forward Passes

For inputs $a, b, c \in \mathbb{Z}_8$, let $t_1 = T_0$ and $t_2 = T_1$:

1. **Family F1 (Left Fold):** $y = P_{p_2}(P_{p_1}(a, b), c)$
   $$p_1(i) = t_1[a, b, i] = P(s_1 = i)$$
   $$p_{\text{F1}}(m) = \sum_{i=0}^{V-1} p_1(i) \cdot t_2[i, c, m]$$

2. **Family F2 (Right Branch):** $y = P_{p_1}(a, P_{p_2}(b, c))$
   $$p_2(j) = t_2[b, c, j] = P(s_2 = j)$$
   $$p_{\text{F2}}(m) = \sum_{j=0}^{V-1} p_2(j) \cdot t_1[a, j, m]$$

3. **Family F3 (Diamond):** $y = P_{p_2}(P_{p_1}(a, b), P_{p_1}(b, c))$
   $$p(i) = t_1[a, b, i], \quad q(j) = t_1[b, c, j]$$
   $$p_{\text{F3}}(m) = \sum_{i=0}^{V-1} \sum_{j=0}^{V-1} p(i) \cdot q(j) \cdot t_2[i, j, m]$$

4. **Family F4 (Recurrent Feedback):** $s_1 = P_{p_1}(a, b), s_2 = P_{p_2}(s_1, c), y = P_{p_1}(s_2, s_1)$
   $$p(i) = t_1[a, b, i] = P(s_1 = i)$$
   $$P(s_2 = j \mid s_1 = i) = t_2[i, c, j]$$
   $$P(y = m \mid s_2 = j, s_1 = i) = t_1[j, i, m]$$
   $$p_{\text{F4}}(m) = \sum_{i=0}^{V-1} \sum_{j=0}^{V-1} p(i) \cdot t_2[i, c, j] \cdot t_1[j, i, m]$$

All intermediate states are integrated out analytically; no Monte Carlo sampling is required.

---

## 4. Analytic Gradient Derivations & Updates

Loss function is mean cross-entropy over a batch of size $B$:
$$L = \frac{1}{B} \sum_{b=1}^B \ell_b = \frac{1}{B} \sum_{b=1}^B -\log p_{\text{mix}, b}(y_b)$$

The output gradient for example $b$ is:
$$\frac{\partial L}{\partial p_{\text{mix}, b}(m)} = -\frac{1}{B \cdot p_{\text{mix}, b}(y_b)} \mathbf{1}[m = y_b]$$

### 4.1 Topology Mixture Gradient ($\beta$)
$$w_f = \text{softmax}(\beta)_f$$
$$\frac{\partial L}{\partial \beta_f} = \sum_{b=1}^B w_f \left( \sum_{m} \frac{\partial L}{\partial p_{\text{mix}, b}(m)} p_{b, f}(m) - \sum_m \frac{\partial L}{\partial p_{\text{mix}, b}(m)} p_{\text{mix}, b}(m) \right)$$
Because $\frac{\partial L}{\partial p_{\text{mix}, b}}$ already contains the $\frac{1}{B}$ normalizer, summing over the batch $b=1 \dots B$ yields the correctly normalized mean gradient over the support set.

### 4.2 Operator Routing Gradient ($R$)
Gradients backpropagate through each graph template into effective tables $t_1, t_2$:
$$g_{t_s} = \sum_{f=0}^3 w_f \cdot \frac{\partial L}{\partial t_{s, f}}$$
$$\frac{\partial L}{\partial M_k} = \sum_{s=0}^1 r_s[k] \cdot g_{t_s}, \quad \frac{\partial L}{\partial r_s[k]} = \sum_{i, j, m} g_{t_s}[i, j, m] M_k[i, j, m]$$
$$\frac{\partial L}{\partial R[s, k]} = r_s[k] \left( \frac{\partial L}{\partial r_s[k]} - \sum_{k'=0}^{K-1} r_s[k'] \frac{\partial L}{\partial r_s[k']} \right)$$

### 4.3 Skill Table Gradient ($W$)
For BSRN:
$$\frac{\partial L}{\partial W[k, i, j, m]} = \frac{1}{\tau} M_k[i, j, m] \left( \frac{\partial L}{\partial M_k[i, j, m]} - \sum_{m'=0}^{V-1} M_k[i, j, m'] \frac{\partial L}{\partial M_k[i, j, m']} \right)$$

For AMSR, gradients wrt logits decompose into marginal sums:
$$\frac{\partial L}{\partial W_L[k, i, m]} = \sum_{j=0}^{V-1} \frac{\partial L}{\partial \text{Logits}[k, i, j, m]}, \quad \frac{\partial L}{\partial W_R[k, j, m]} = \sum_{i=0}^{V-1} \frac{\partial L}{\partial \text{Logits}[k, i, j, m]}$$

---

## 5. Learning Schedule and Execution Workflow

1. **Phase 1 (Pretraining):**
   - Default: 24 training pairs $\times$ 4 families $\times$ 96 examples = 9,216 examples per seed. With `--holdout-f4`, F4 is excluded and the total is 6,912 examples per seed.
   - 400 Adam steps with batch size 64.
   - Skill bank $W$ (or $W_L, W_R$) and pair routing logits $R$ are jointly updated.

2. **Phase 2 (Held-out Task Adaptation):**
   - 12 held-out pairs $\times$ 4 families = 48 tasks per seed. F4 remains in this menu even under `--holdout-f4`.
   - For each task: skill bank is frozen; Joint-model routing logits $R \in \mathbb{R}^{2 \times 6}$ and topology logits $\beta \in \mathbb{R}^4$ are initialized to zero. `BSRN_Oracle_DAG` fixes the topology one-hot and trains $R$ only.
   - 120 Adam steps on the 48 support examples for each learned model; the exact symbolic reference has zero optimizer steps.
   - Disjoint query set (128 examples) is evaluated post-adaptation.
