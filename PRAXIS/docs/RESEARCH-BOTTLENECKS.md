# Transformer Bottlenecks and Architectural Alternatives — Evidence Review for PRAXIS

**MEASURED** = reported in the cited source; **CLAIM** = author assertion or this document's analysis; **UNVERIFIED** = not checked here. Linked statements are backed by linked abstracts; nothing was reproduced locally.

## 1. What is actually measured about transformer bottlenecks

### 1.1 In-context vs in-weights learning

ICL is not a free consequence of scale. Chan et al. found it emerges when training data has burstiness, many rare classes, and dynamic meanings; uniform i.i.d. data does not produce it. Initially ICL traded off against weight-based learning (IWL); later work found co-existence under a skewed Zipfian distribution. The same naturalistic distributions elicited ICL in transformers but not recurrent models ([Chan et al. 2022, arXiv:2205.05055](https://arxiv.org/abs/2205.05055), MEASURED).

ICL is also often transient. On synthetic data where both strategies solve the task, ICL first emerges then disappears in favor of IWL while loss keeps falling; asymptotic preference is IWL, and L2 regularization may help ([Singh et al. 2023, arXiv:2311.08360](https://arxiv.org/abs/2311.08360), MEASURED). In linear settings, trained transformers implement gradient descent or ridge regression in the forward pass ([von Oswald et al. 2022, arXiv:2212.07677](https://arxiv.org/abs/2212.07677); [Akyürek et al. 2022, arXiv:2211.15661](https://arxiv.org/abs/2211.15661), MEASURED). Consequence: in-context knowledge lives only in one pass's activations, is never written to weights, and can vanish with more training — ICL is not memory (**CLAIM**).

### 1.2 Catastrophic forgetting

Catastrophic interference was measured in 1989: learning a second task rapidly destroyed performance on the first ([McCloskey & Cohen 1989, doi:10.1016/S0079-7421(08)60536-8](https://doi.org/10.1016/S0079-7421(08)60536-8)). Elastic weight consolidation mitigates it by slowing learning on important weights, demonstrated on MNIST classification tasks and sequential Atari ([Kirkpatrick et al. 2017, arXiv:1612.00796](https://arxiv.org/abs/1612.00796), MEASURED). That is mitigation, not a solution: one shared parameter set remains.

The problem persists at LLM scale. Continual instruction tuning of 1B–7B models showed forgetting in domain knowledge, reasoning, and reading comprehension, with severity increasing over that scale range ([Luo et al. 2023, arXiv:2308.08747](https://arxiv.org/abs/2308.08747), MEASURED); a later GLUE-based study reached the same qualitative conclusion under 10B ([arXiv:2504.01241](https://arxiv.org/abs/2504.01241), MEASURED). Any design that keeps taking gradient steps in the same weights inherits this.

### 1.3 Test-time adaptation / test-time training

Dynamic evaluation adapts to recent history with gradient steps, improving word-level perplexity to 51.1 (PTB) and 44.3 (WikiText-2), and character-level bits/char to 1.19 (text8) and 1.08 (Hutter) ([Krause et al. 2017, arXiv:1709.07432](https://arxiv.org/abs/1709.07432), MEASURED). Test-time training turns one unlabeled test sample into a self-supervised problem and updates parameters before predicting, improving classification under shift ([Sun et al. 2020, arXiv:1909.13231](https://arxiv.org/abs/1909.13231), MEASURED).

TTT layers make the hidden state itself a model updated by self-supervision at test time. At 125M–1.3B parameters, TTT-Linear/TTT-MLP keep reducing perplexity with more context, while Mamba cannot after 16k tokens; TTT-MLP still has memory-I/O problems ([Sun et al. 2024, arXiv:2407.04620](https://arxiv.org/abs/2407.04620), MEASURED). Test-time learning is real but is gradient descent at inference: per-input cost plus the same forgetting risk (**CLAIM**).

### 1.4 Systematic and compositional generalization

SCAN: seq2seq RNNs generalize under small train/test differences but fail spectacularly when systematic composition is required ([Lake & Baroni 2018, arXiv:1711.00350](https://arxiv.org/abs/1711.00350), MEASURED). CFQ maximizes compound divergence while keeping atom divergence small; three standard architectures fail, with a strong negative correlation between compound divergence and accuracy ([Keysers et al. 2020, arXiv:1912.09713](https://arxiv.org/abs/1912.09713), MEASURED). COGS found 96–99% in-distribution accuracy but only 16–35% on systematic splits, with seed sensitivity ±6–8% ([Kim & Linzen 2020, arXiv:2010.05465](https://arxiv.org/abs/2010.05465), MEASURED).

This is not only data scarcity. Across 20,910 models and 15 tasks, RNNs and transformers failed to generalize on non-regular tasks despite capacity to fit the training set; only structured memory (stack/tape) generalized on context-free and context-sensitive tasks ([Delétang et al. 2022, arXiv:2207.02098](https://arxiv.org/abs/2207.02098), MEASURED). Shallow transformers can simulate finite-state automata with O(log T)-depth "shortcut" solutions, but these are brittle ([Liu et al. 2022, arXiv:2210.10749](https://arxiv.org/abs/2210.10749), MEASURED). Caveat: later pretrained/chain-of-thought work raised some scores; whether the limitation is gone is **UNVERIFIED**.

### 1.5 Sample and compute scaling

Kaplan et al. measured cross-entropy loss as a power law in model size, data size, and compute across more than seven orders of magnitude; width and depth mattered little ([Kaplan et al. 2020, arXiv:2001.08361](https://arxiv.org/abs/2001.08361), MEASURED). Chinchilla trained 400+ models (70M–16B parameters, 5–500B tokens) and concluded parameters and tokens should scale equally; its 70B model with 4× more data than Gopher beat 280B Gopher, 175B GPT-3, 178B Jurassic-1, and 530B Megatron-Turing NLG, reaching 67.5% MMLU ([Hoffmann et al. 2022, arXiv:2203.15556](https://arxiv.org/abs/2203.15556), MEASURED). With up to 900B tokens and 9B-parameter models, up to 4 epochs of repeated data was roughly equivalent to unique data, after which additional compute value decays to zero ([Muennighoff et al. 2023, arXiv:2305.16264](https://arxiv.org/abs/2305.16264), MEASURED). "Emergence" is partly a metric artifact: discontinuous metrics manufacture jumps that continuous ones smooth out ([Wei et al. 2022, arXiv:2206.07682](https://arxiv.org/abs/2206.07682) vs [Schaeffer et al. 2023, arXiv:2304.15004](https://arxiv.org/abs/2304.15004), MEASURED in the latter). No scaling law for program search was found — **UNVERIFIED**.

## 2. The alternative families

### 2.1 Predictive coding and local learning

Predictive coding passes errors up and predictions down; under conditions analysed in the paper, local Hebbian plasticity approximates backprop ([Whittington & Bogacz 2017, doi:10.1162/NECO_a_00949](https://doi.org/10.1162/NECO_a_00949); review: [Millidge et al. 2022, arXiv:2107.12979](https://arxiv.org/abs/2107.12979), MEASURED theoretically). PCX benchmarked PCNs at larger scale than usual, reported SOTA among PC methods, and named scalability as the field's main open problem ([Pinchetti et al. 2024, arXiv:2407.01163](https://arxiv.org/abs/2407.01163), MEASURED). Cost: iterative relaxation per update; no demonstrated large-scale parity with backprop.

### 2.2 Forward-forward

Forward-forward replaces backprop with two forward passes (positive/negative data) and a layer-local goodness objective ([Hinton 2022, arXiv:2212.13345](https://arxiv.org/abs/2212.13345)). Hinton's own framing: "works well enough on a few small problems to be worth further investigation" (CLAIM by author, quoted from abstract). No large-scale win is reported there or found here; parity is **UNVERIFIED**.

### 2.3 State-space models (S4, Mamba, Mamba-2)

S4 reported 91% on sequential CIFAR-10 without augmentation and strong long-range results ([Gu et al. 2021, arXiv:2111.00396](https://arxiv.org/abs/2111.00396), MEASURED). Mamba adds input-dependent selectivity, claims 5× higher inference throughput than transformers with linear scaling, and reports state of the art across language, audio, and genomics ([Gu & Dao 2023, arXiv:2312.00752](https://arxiv.org/abs/2312.00752); throughput MEASURED, language superiority is the paper's CLAIM). Mamba-2's core layer is 2–8× faster, "competitive with Transformers on language modeling", and SSMs are reported to "match or outperform Transformers at small to medium scale" ([Dao & Gu 2024, arXiv:2405.21060](https://arxiv.org/abs/2405.21060)).

The failures matter as much. Across 17 attention and attention-free gated-convolution LMs, attention-free models underperformed by up to 2.1 PPL on the Pile; 82% of the gap was explained by associative recall, and a 70M attention model beat a 1.4B gated-convolution model on that task ([Arora et al. 2023, arXiv:2312.04927](https://arxiv.org/abs/2312.04927), MEASURED). Fixed-size-state models are provably limited at copying ([Jelassi et al. 2024, arXiv:2402.01032](https://arxiv.org/abs/2402.01032), MEASURED). SSMs cannot express computation outside TC0 and fail state tracking such as permutation composition ([Merrill et al. 2024, arXiv:2404.08819](https://arxiv.org/abs/2404.08819), MEASURED/formal).

### 2.4 Fast weights

Fast weights store temporary memories and avoid copying activity patterns ([Ba et al. 2016, arXiv:1610.06258](https://arxiv.org/abs/1610.06258); [Schmidhuber 1992, doi:10.1162/neco.1992.4.1.131](https://doi.org/10.1162/neco.1992.4.1.131)). Linearized self-attention is formally equivalent to fast-weight programming, and delta-rule programming improved synthetic retrieval, MT, and LM over additive updates ([Schlag et al. 2021, arXiv:2102.11174](https://arxiv.org/abs/2102.11174), MEASURED). Capacity and interference remain limits; no evidence that fast weights beat softmax attention at scale — **UNVERIFIED**.

### 2.5 Hyperdimensional computing / vector-symbolic architectures

HDC/VSA represents symbols as high-dimensional random vectors composed by binding, bundling, and permutation ([Kanerva 2009, doi:10.1007/s12559-009-9009-8](https://doi.org/10.1007/s12559-009-9009-8); [Plate 1995, doi:10.1109/72.377968](https://doi.org/10.1109/72.377968); survey: [Kleyko et al. 2023, arXiv:2111.06077](https://arxiv.org/abs/2111.06077)). Evidence is concentrated in tiny-data, low-power classification: an EMG gesture system with on-chip training reported 85% average accuracy over 11 gestures on an ultra-low-power platform ([IEEE TBioCAS 2019, doi:10.1109/TBCAS.2019.2914476](https://doi.org/10.1109/TBCAS.2019.2914476), MEASURED). No measured evidence was found that HDC learns compositional program semantics or competes with transformers — **UNVERIFIED**.

### 2.6 Modern Hopfield networks

The modern continuous Hopfield network stores exponentially many patterns in the associative dimension, retrieves with one update, has exponentially small retrieval errors, and its update rule is equivalent to attention ([Ramsauer et al. 2020, arXiv:2008.02217](https://arxiv.org/abs/2008.02217), MEASURED). This is a memory/retrieval substrate and a lens on attention, not a replacement architecture.

### 2.7 Program synthesis and library learning

DreamCoder alternates search and sleep: solve tasks, abstract repeated fragments into a growing library, train a neural recognition model on replayed problems. It rediscovers map/fold, vector algebra, and classical physics including Newton's and Coulomb's laws ([Ellis et al. 2021, arXiv:2006.08381](https://arxiv.org/abs/2006.08381)). Stitch replaces its deductive abstraction search with corpus-guided top-down synthesis: 3–4 orders of magnitude faster, 2 orders of magnitude less memory, comparable or better compressivity, scaling to corpora that are intractable for deductive approaches ([Barke et al. 2023, arXiv:2211.16605](https://arxiv.org/abs/2211.16605), MEASURED). LAPS uses natural-language annotations to improve library quality, search efficiency, and generalization on three domains, even without hints at test time ([Wong et al. 2021, arXiv:2106.11053](https://arxiv.org/abs/2106.11053), MEASURED). Costs: DSL design, search budget, and a neural recognition model in DreamCoder's original form.

### 2.8 Bayesian program learning

BPL represents concepts as probabilistic programs. On one-shot character classification it achieved human-level performance while outperforming the deep learning approaches of 2015 ([Lake et al. 2015, doi:10.1126/science.aab3050](https://doi.org/10.1126/science.aab3050), MEASURED). It relies on a hand-built DSL and costly inference, and was demonstrated on simple visual concepts.

## 3. Evidence scorecard

| Family | Measured evidence | Scale | Verdict |
|---|---|---|---|
| SSM (S4/Mamba/Mamba-2) | Competitive PPL, 5× inference throughput, 2–8× faster core ([2312.00752](https://arxiv.org/abs/2312.00752), [2405.21060](https://arxiv.org/abs/2405.21060)) | 125M–3B | Real, but loses associative recall, copying, state tracking ([2312.04927](https://arxiv.org/abs/2312.04927), [2402.01032](https://arxiv.org/abs/2402.01032), [2404.08819](https://arxiv.org/abs/2404.08819)) |
| TTT layers | Better long-context PPL than Mamba ([2407.04620](https://arxiv.org/abs/2407.04620)) | 125M–1.3B | Real, but inference-time gradient cost; no forgetting fix |
| Dynamic evaluation | PTB 51.1, WikiText-2 44.3 PPL ([1709.07432](https://arxiv.org/abs/1709.07432)) | Word-level LM | Real gain, pre-transformer era |
| Program synthesis / library learning | Human-level one-shot (BPL, [aab3050](https://doi.org/10.1126/science.aab3050)); 3–4 orders faster library learning (Stitch, [2211.16605](https://arxiv.org/abs/2211.16605)) | Narrow domains | Strongest evidence on the axes PRAXIS needs |
| Predictive coding | SOTA among PC methods; scalability open ([2407.01163](https://arxiv.org/abs/2407.01163)) | Small–medium | No evidence vs backprop transformers |
| Forward-forward | Few small problems ([2212.13345](https://arxiv.org/abs/2212.13345)) | MNIST-class | Speculative |
| Fast weights | Equivalence to linear attention; delta-rule gains ([2102.11174](https://arxiv.org/abs/2102.11174)) | Small | Mechanism, not an architecture win |
| HDC/VSA | 85% on 11-gesture EMG, ultra-low power ([TBCAS 2019](https://doi.org/10.1109/TBCAS.2019.2914476)) | Tiny | Real only in tiny-data/low-power niche |
| Modern Hopfield | Exponential capacity; attention equivalence; 3/4 MIL SOTA ([2008.02217](https://arxiv.org/abs/2008.02217)) | n/a | Lens/substrate, not alternative |

Mostly speculative as general replacements: PC/FF as scale training substrates, fast weights as superior memory, HDC as structured representation, SSMs as a better backbone. **CLAIM**: the outperform claims found here are the architecture papers' own, at small-to-medium scale; no independent matched-compute comparison was found, and none compares an alternative to a symbolic synthesizer on program-synthesis tasks. That comparison is **UNVERIFIED** and is PRAXIS's operating point. Only SSMs (speed, long context) and TTT layers (long context against Mamba) show measured wins at small scale, and neither is a general accuracy win.

## 4. Concrete design implications for PRAXIS

PRAXIS targets short programs with exact semantics, not language modeling. Most transformer bottlenecks are avoidable by construction; the alternatives are mostly unproven, so every choice needs a falsifier.

**4.1 No transformer, no LLM yardstick.** Pretrained models are banned; a from-scratch transformer is indefensible at 16 GB given measured scaling laws ([2001.08361](https://arxiv.org/abs/2001.08361)). Success is measured on PRAXIS tasks, not LM benchmarks (**CLAIM**).

**4.2 Explicit, append-only memory.** ICL is transient and unstored ([2311.08360](https://arxiv.org/abs/2311.08360)); gradient continual learning forgets ([2308.08747](https://arxiv.org/abs/2308.08747)). A versioned program library is inspectable, reversible, and structurally immune to interference. Falsifier: run a task sequence and re-test old families; if old-family solve rate degrades materially, the design is wrong.

**4.3 Library learning is the highest-value mechanism, Stitch-style.** DreamCoder's quality is real, and Stitch's 3–4 orders-of-magnitude speedup makes corpus-guided top-down abstraction the variant that fits a laptop ([2211.16605](https://arxiv.org/abs/2211.16605)). Objective: MDL compression, not reuse count. Falsifier: flat enumeration vs library-augmented search at equal node budget; if the library does not cut nodes-to-solution by a set margin (e.g., 2×) or improve compression, drop it.

**4.4 Search is the compute bottleneck.** The synthesis evidence ([aab3050](https://doi.org/10.1126/science.aab3050), [2006.08381](https://arxiv.org/abs/2006.08381), [2211.16605](https://arxiv.org/abs/2211.16605)) is about making search tractable. Budget node expansions per second under a hard cap and measure the nodes-vs-solve-rate curve. Falsifier: solve rate flat over a wide budget range means the representation/search is wrong, not underpowered.

**4.5 Compositional OOD splits plus continuous metrics are the evaluation.** COGS: 96–99% IID vs 16–35% OOD ([2010.05465](https://arxiv.org/abs/2010.05465)); CFQ shows the same pattern ([1912.09713](https://arxiv.org/abs/1912.09713)); "emergence" is often a threshold artifact ([2304.15004](https://arxiv.org/abs/2304.15004)). Report solve rate, nodes, wall-clock, peak RSS, library size, and compression, with IID and OOD separately. Falsifiers: a neural-scale OOD gap means the symbolic representation is not delivering systematicity; a conclusion that flips under a continuous metric was about the metric.

**4.6 Any neural component is a frozen, offline-trained heuristic.** Train a small recognition model on PRAXIS's solved programs, and ablate it. Falsifier: disable guidance at equal solve rate; if node expansions do not drop by a set margin (e.g., 2×), remove it.

**4.7 Keep Bayesian scoring, approximate it.** BPL's human-level one-shot result is the strongest sample-efficiency evidence here ([aab3050](https://doi.org/10.1126/science.aab3050)), but MCMC is too expensive; use an MDL/size prior plus beam search. Falsifier: beam-MDL vs uniform-cost enumeration; if the prior does not improve sample efficiency, drop it.

**4.8 "Test-time adaptation" means re-search and memoization, not weight updates.** Dynamic evaluation and TTT gain measurably ([1709.07432](https://arxiv.org/abs/1709.07432), [2407.04620](https://arxiv.org/abs/2407.04620)) but pay per-input optimization and inherit forgetting. The PRAXIS analogue is adding solved programs/abstractions to the library and warm-starting search. Falsifier: on a related-task stream, whether warm starts reduce total nodes; if not, skip adaptation.

**4.9 HDC/Hopfield only as a tested retrieval index.** HDC evidence is narrow ([TBCAS 2019](https://doi.org/10.1109/TBCAS.2019.2914476)); modern Hopfield is mathematically attention ([2008.02217](https://arxiv.org/abs/2008.02217)). For a laptop-scale library, an exact hash index will likely dominate. Falsifier: retrieval accuracy/latency vs an exact index at equal memory; the alternative must win on a measured axis.

## PRAXIS DESIGN DECISIONS

- **ADOPT** a symbolic core: typed DSL plus exact interpreter. Only family here with a measured one-shot win and compositional semantics by construction ([aab3050](https://doi.org/10.1126/science.aab3050), [2010.05465](https://arxiv.org/abs/2010.05465)).
- **ADOPT** MDL/compression-driven library learning, Stitch-style. 3–4 orders of magnitude faster than DreamCoder at comparable compressivity ([2211.16605](https://arxiv.org/abs/2211.16605)).
- **ADOPT** append-only, versioned program memory. ICL is transient ([2311.08360](https://arxiv.org/abs/2311.08360)) and gradient CL forgets ([2308.08747](https://arxiv.org/abs/2308.08747)).
- **ADOPT** compositional OOD splits as the primary benchmark. COGS: 96–99% IID vs 16–35% OOD ([2010.05465](https://arxiv.org/abs/2010.05465)).
- **ADOPT** continuous metrics with hard node/time/memory budgets. Apparent emergence is often a metric artifact ([2304.15004](https://arxiv.org/abs/2304.15004)).
- **AVOID** online gradient updates to shared weights. Catastrophic forgetting is measured from 1989 through 1B–7B LLMs ([1612.00796](https://arxiv.org/abs/1612.00796), [2308.08747](https://arxiv.org/abs/2308.08747)).
- **AVOID** a from-scratch transformer or any LLM-scale neural runtime. Scaling laws need compute/data incompatible with 16 GB; pretrained models are banned ([2001.08361](https://arxiv.org/abs/2001.08361), [2203.15556](https://arxiv.org/abs/2203.15556)).
- **AVOID** SSMs as backbone. Match at small/medium scale but lose recall, copying, state tracking ([2312.04927](https://arxiv.org/abs/2312.04927), [2402.01032](https://arxiv.org/abs/2402.01032), [2404.08819](https://arxiv.org/abs/2404.08819)).
- **AVOID** predictive coding and forward-forward as training substrates. No measured parity at scale; PCN scalability open, FF preliminary ([2407.01163](https://arxiv.org/abs/2407.01163), [2212.13345](https://arxiv.org/abs/2212.13345)).
- **AVOID** fast weights as core memory. Linear attention plus delta rule; no measured scale win ([2102.11174](https://arxiv.org/abs/2102.11174)).
- **TEST-LATER** HDC/Hopfield as a library retrieval index. Narrow evidence; must beat an exact index on a measured axis ([TBCAS 2019](https://doi.org/10.1109/TBCAS.2019.2914476), [2008.02217](https://arxiv.org/abs/2008.02217)).
- **TEST-LATER** test-time adaptation as warm-started re-search. Gradient TTA gains come with cost and forgetting; only the non-gradient analogue is defensible ([1709.07432](https://arxiv.org/abs/1709.07432), [2407.04620](https://arxiv.org/abs/2407.04620)).
