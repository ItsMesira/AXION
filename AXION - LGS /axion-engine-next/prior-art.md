# AXION Prior Art & Scholarly Positioning

**Document Status:** Conceptual review, 2026-11-09.  
**Scope:** Bilinear Skill Routing Networks (BSRN), Additive Baselines (AMSR), and related architectures.

---

## 1. Grounding and Scholarly Context

AXION's BSRN prototype is a concrete modular learning mechanism designed to test compositional skill reuse from scratch. It is essential to delineate where this design builds upon existing scholarly literature and where it does not constitute a de novo foundational invention.

### 1.1 Neural Tensor Networks (NTN)
- **Reference:** Socher et al. (2013), *Reasoning With Neural Tensor Networks for Knowledge Base Completion*, NeurIPS.
- **Connection:** NTNs introduced bilinear tensor products $x^T W^{[1:k]} y$ to capture relational interactions between discrete entity embeddings.
- **Distinction in BSRN:** BSRN does not use continuous embedding vectors with bilinear layer contractions. Instead, BSRN parameterizes discrete categorical lookup tables directly over a finite vocabulary ($V=8$), normalized via softmax along the output class axis. It represents a fully tabulated discrete relation tensor rather than a bilinear low-rank latent projection.

### 1.2 Dynamic Routing and Modular Networks
- **Reference:** Rosenbaum et al. (2018), *Routing Networks: Fast and Flexible Non-Local Task Routing*, ICLR; Andreas et al. (2016), *Neural Module Networks*, CVPR; Kirsch et al. (2018), *Modular Networks: Learning to Decompose Neural Computation*.
- **Connection:** Routing networks learn to route inputs dynamically through a library of reusable modules arranged in task-specific graphs.
- **Distinction in BSRN:** Standard modular networks compose deep neural modules (MLP, ConvNet) using discrete reinforcement learning or soft attention over module outputs. BSRN composes discrete scalar transition probability tensors via soft convex combinations over tables and graph templates, marginalizing unobserved states over finite alphabets.

### 1.3 Soft Modularization
- **Reference:** Yang et al. (2020), *Multi-Task Learning with Soft Modularization*, NeurIPS.
- **Connection:** Yang et al. route features through a 3D grid of shared modules with routing weights learned across tasks.
- **Distinction in BSRN:** BSRN routes over tabular primitive operations in fixed symbolic graph topologies (left fold, right branch, diamond, recurrent feedback) rather than layer-to-layer feature transformations.

### 1.4 Sparsely-Gated Mixture-of-Experts (MoE)
- **Reference:** Shazeer et al. (2017), *Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer*, ICLR.
- **Connection:** MoE routes token representations to $k$ selected feed-forward experts.
- **Distinction in BSRN:** BSRN uses dense soft routing over all $K=6$ skill tables during training and adaptation, not top-$k$ sparse dispatch. It is designed for small-scale exact marginalization rather than large-scale parallel throughput.

### 1.5 Program Synthesis and Execution-Guided Search
- **Reference:** Ellis et al. (2021), *DreamCoder: Growing Generalizable Knowledge with Wake-Sleep Program Learning*; Odena et al. (2020), *BUSTLE*; Chen et al. (2021), *Execution-Guided Neural Program Synthesis*.
- **Connection:** Program synthesis searches for symbolic ASTs over DSL primitives that satisfy input-output examples.
- **Distinction in BSRN:** BSRN avoids combinatorial search over ASTs by casting primitive discovery and graph routing as continuous gradient descent over relaxation weights. The discrete DSL is embedded into continuous tensors $M \in \Delta^V$. However, the `Exact_Symbolic_Oracle` control is a bounded symbolic reference; its measured accuracy and cost have not been established here, so it is not evidence that symbolic search is superior.

---

## 2. Expressivity Comparison: Bilinear vs. Additive

The comparison between BSRN-Joint and AMSR-Joint specifically tests the necessity of full bilinear interaction ($O(V^3)$ parameters per module) against additive logit decomposition ($O(V^2)$ parameters per module).

### Analytical Representability (unverified sketch)
The following is a model-generated analytical sketch, not a theorem verified in this workspace. It is included to frame the baseline, not to pre-judge the empirical result.
1. **$P_5 = \max(x, y)$:** At the $\arg\max$ level, an additive module may be able to allocate structured potentials:
   $$\text{Logits}(i, j, m) = W_L(i, m) + W_R(j, m)$$
   The condition for a maximum, $\max(x, y) = m$, can be expressed as $(x \le m \land y = m) \lor (x = m \land y \le m)$. Whether a strict unique argmax is achievable under this factorisation has not been proved here.
2. **$P_0 \dots P_4$ (Modular addition, subtraction, multiplication, XOR, affine):**
   These primitives contain embedded Latin-square and checkerboard substructures. A short cycle/counting argument suggests a single additive factorisation cannot give XOR a strict unique $\arg\max$ on the four binary inputs, but this is an unverified analytical claim, not a measured result.
3. **Mixture Expressivity:**
   A convex mixture of six additive modules can represent more patterns than a single factor, but whether AMSR-Joint recovers the primitives under this optimizer and schedule is an empirical question. This benchmark is designed to screen that question; it has not been run.

---

## 3. Honest Positioning

BSRN is **not** presented as a revolutionary breakthrough or a finished general-purpose architecture. It is a controlled experimental vehicle for testing continuous modularization and primitive recovery on finite synthetic domains.
