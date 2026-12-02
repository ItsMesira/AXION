# PRAXIS: Prior Art and Algorithms for Program-Synthesis Self-Learning

*Research note, 2026-12-02. Citations are primary sources (DOI/arXiv). `[CLAIM]` = design judgment or derived estimate; `[UNVERIFIED]` = not sourced. Dates verified: Escher is CAV 2013, LAPS is ICML 2021.*

## 1. Program synthesis

### 1.1 Bottom-up enumeration + observational equivalence (Escher)

Escher enumerates typed terms bottom-up from input variables by applying components (Forward rule) ([Albarghouthi, Gulwani & Kincaid, CAV 2013](https://doi.org/10.1007/978-3-642-39799-8_67); [PDF](https://awsb.me/papers/cav13a.pdf)). **Observational equivalence**: programs yielding the same output vector on the examples are interchangeable (substitutable in any context); keep one representative per class. **Goal graph**: conditionals become an AND-OR graph over value vectors with don't-cares; SplitGoal creates condition/then/else subgoals and Resolve builds an if, avoiding an if-then-else cross-product. **Termination**: recursive self returns err unless arguments decrease under a well-founded order; a Saturate rule adds recursively dependent examples so recursive calls are verified.

On 22 typed components with a 60 s timeout and size heuristic (which beat depth), most tasks solve in under a second: reverse 0.064 s vs 5.864 s without equivalence checks, stutter 0.160 s vs 43.515 s, take 0.084 s vs 9.233 s; without the goal graph several tasks time out ([Fig. 6](https://awsb.me/papers/cav13a.pdf)).

### 1.2 Type-directed search

Escher, DreamCoder and Stitch search typed lambda calculi; DreamCoder's type-directed enumeration baseline needed 24 h/task and generated up to 400 million programs ([DreamCoder §5](https://arxiv.org/abs/2006.08381)). Index subterms and productions by type and form only well-typed applications: typing cuts the naive L^a branching factor multiplicatively, the difference between minutes and hours.

### 1.3 Execution-guided synthesis

Chen, Liu & Song execute partial programs to prune a neural decoder, raising Karel accuracy from ~77% to >90% ([ICLR 2019](https://www.iclr.cc/virtual/2019/poster/760)). Ellis et al. execute partial programs in a REPL and combine a policy with a value function under sequential Monte Carlo ([NeurIPS 2019](https://arxiv.org/abs/1906.04604)). Every subterm of a typed DSL is cheap to execute, so its output vector is the semantic feature: use it for dedupe, subgoal matching, and rejecting candidates that cannot match any open goal.

### 1.4 Version-space algebra

A version space is the set of hypotheses consistent with the examples; boundary-set representation keeps general/specific boundaries when the space is convex and definite ([Mitchell 1982](https://doi.org/10.1016/0004-3702(82)90040-6); [Lau et al., Machine Learning 2003](https://doi.org/10.1023/A:1025671410623)). Lau et al. generalize to arbitrary functions with union/join operators; SMARTedit generalized correctly from one or two demonstrations. `[CLAIM] For a tiny typed DSL, skip full VSA initially: observational equivalence is already a version-space quotient; revisit for domains with known action grammars.`

### 1.5 Cost models, pruning, termination

Escher uses program size (better than depth); DreamCoder uses a PCFG prior P[ρ|L,θ]=Π P(l|L,θ), a description length equivalent to MDL when production weights are <1 ([LAPS §S4.1](https://arxiv.org/abs/2106.11053)); Stitch uses explicit constants cost_t, cost_app, cost_$i, cost_α ([Stitch §4](https://doi.org/10.1145/3571234)). Pruning: equivalence dedupe, typing, cost-bound/iterative deepening, beam (DreamCoder keeps k=5/task), branch-and-bound (Stitch). Iterative deepening on cost is the only safe general bound; recursion needs a well-founded guard or depth cap.

## 2. Library learning

### 2.1 DreamCoder: wake–sleep over a probabilistic library

DreamCoder alternates wake search with two sleep phases ([Ellis et al., PLDI 2021](https://doi.org/10.1145/3453483.3454080); [arXiv](https://arxiv.org/abs/2006.08381)). Wake enumerates candidates in decreasing order of a recognition model Q(ρ|x), keeping a beam of k=5. Abstraction sleep refactors waking programs and adds library functions, minimizing description length of library plus refactored programs; refactorings are bounded by λ-calculus evaluation steps (they used 3), and version spaces plus equivalence graphs encode ~10^14 refactorings in ~10^6 nodes ([§3](https://arxiv.org/abs/2006.08381)). Dreaming sleep trains Q on replay (real tasks) and fantasies (programs sampled from the library)—an endless self-generated curriculum.

Evidence/cost: 20 iterations; roughly a day on 20–100 CPUs per domain; ablations show both abstraction and dreaming contribute substantially; deeper libraries correlate with more held-out tasks solved (r=0.79) ([§5](https://arxiv.org/abs/2006.08381)).

### 2.2 Stitch: corpus compression by top-down synthesis

Stitch learns abstractions by corpus-guided top-down synthesis ([Bowers et al., POPL 2023](https://doi.org/10.1145/3571234); [arXiv](https://arxiv.org/abs/2211.16605)). It refines an abstraction body with holes, computes matched corpus subtrees, and scores compression: high-level utility is abstraction size × number of applicable locations; exact local utility = size − application cost (cost_t + cost_app·arity) + multi-use savings from shared arguments ([§4](https://doi.org/10.1145/3571234)). Its admissible bound: refining a partial abstraction shrinks its match set, so the sum of matched subtree costs upper-bounds branch utility; branch-and-bound and a linear-time DP rewrite make it optimal modulo the argument-capture caveat. It is 3–4 orders of magnitude faster and uses 2 orders less memory than DreamCoder's learner; libraries learn in seconds to minutes on a few hundred programs (mean length 76–189 symbols), and degrade gracefully under early stopping ([Stitch](https://arxiv.org/abs/2211.16605)).

### 2.3 LAPS: language-conditioned joint learning

LAPS adds a joint prior over (program, natural-language description), improving library quality, search efficiency, and generalization on three domains even without language at test time ([Wong et al., ICML 2021](https://arxiv.org/abs/2106.11053)). Its recognition model transfers: 64-d task encoder, 2-layer 64-unit MLP, output tensor (|L|+1)×(|L|+2)×A giving production bigrams ([§S4.2](https://arxiv.org/abs/2106.11053)).

### 2.4 Compression objectives

MDL supplies the objective: minimize DL(library) + DL(corpus | library) ([Rissanen 1978](https://doi.org/10.1016/0005-1098(78)90005-5)); DreamCoder's PCFG prior is the Bayesian form. `[CLAIM] The trap is corpus-relativity: an abstraction that pays on the wake corpus may be useless later. Score by ΔDL and measured search-node reduction separately.`

### 2.5 Failure modes

- **Computational cost / stopping**: DreamCoder is CPU-days per domain ([§5](https://arxiv.org/abs/2006.08381)); Stitch's speedup is the response. `[CLAIM] Stopping is unprincipled; cap iterations and require minimum ΔDL per round.`
- **Single-use abstractions / overfitting**: in two LLM math library-learning systems reuse was rare; LEGO-Prover logs show no lemma reused verbatim more than once and at most one reused exactly once, with gains attributed mainly to self-correction/consistency rather than reuse ([Berlot-Attwell et al. 2024](https://arxiv.org/abs/2410.20274)).
- **Library drift**: a 2026 preprint defines it as "unbounded skill accumulation without outcome-driven lifecycle management" causing retrieval degradation and stagnation ([Zhang et al. 2026](https://arxiv.org/abs/2605.19576)). `[UNVERIFIED] No peer-reviewed demonstration in symbolic program-synthesis libraries was found; cap the library and retire low-use abstractions.`

### 2.6 What is implementable in a few hundred lines

A Stitch-lite: canonicalize solved programs; mine subtrees up to S_max≈7 with typed holes; score gain ≈ (freq−1)·(size−1) − app_cost·arity − 1; take the best positive-gain abstraction, rewrite, repeat. Cost is O(corpus_nodes × S_max) hashing per round plus one rewrite. It misses refactoring-requiring abstractions (e.g. map) and cannot invent bodies not already subtrees; full body synthesis is P2. Gate on held-out ΔDL and minimum use.

## 3. Memory

### 3.1 Hyperdimensional computing / vector-symbolic architectures

HDC/VSA encodes symbols as high-dimensional random vectors and structure via **superposition** (bundling; addition or majority), **binding** (XOR for BSC, elementwise multiply for MAP, circular convolution for HRR, complex multiply for FHRR), and **permutation** for order ([Kleyko et al. survey](https://arxiv.org/abs/2111.06077); [Kanerva 2009](https://doi.org/10.1007/s12559-009-9009-8); [Plate 1995](https://doi.org/10.1109/72.377968)). Role–filler encoding: S = ⊕_i bind(role_i, filler_i), with cleanup memory (codebook nearest-neighbor search) to recover constituents. On a bundle, recovered items carry crosstalk.

Dense binary/bipolar vectors (D=1,024–4,096) are cheapest (XOR/bit-count or multiply/sign, Hamming/cosine) and right for laptop scale; real HRR is more expressive but needs FFT convolution or O(D²), unnecessary for a few thousand items `[CLAIM]`. Capacity theory treats retrieval as detection with hit/reject similarity distributions; capacity depends on D, item-memory size N, superposed items m, and model ([survey §II-D](https://arxiv.org/abs/2111.06077)). Their worked example uses D=256, N=64; advanced recovery reaches 1.2 bits/component ([Hersche et al., via survey](https://arxiv.org/abs/2111.06077)). Failures: crosstalk grows with m and N; large bundles dilute similarity until cleanup fails; quantization and correlated patterns break quasi-orthogonality. Keep bundles to 5–20 terms; use HDC only to rank.

### 3.2 Modern Hopfield networks

Ramsauer et al.'s continuous-state Hopfield network has an update equivalent to transformer attention, three energy-minimum types, one-update retrieval, exponentially small retrieval errors, and capacity exponential in associative dimension ([Ramsauer et al. 2020](https://arxiv.org/abs/2008.02217)). `[CLAIM] It is an associative denoiser, not an exact database: metastable states return blends. Exact dict/AST plus kNN is simpler; Hopfield is P2 only if HDC retrieval proves noisy.`

### 3.3 Sparse distributed memory

SDM writes at "hard locations" selected by Hamming distance r from an address, accumulates ±1 counters, and reads thresholded sums ([Kanerva 1988 book; patent WO1990004830A1](https://patents.google.com/patent/WO1990004830A1/en)).  `[CLAIM] Skip it at PRAXIS scale: tuning burden without a clear advantage over an HDC codebook.`

### 3.4 Nearest-neighbor task retrieval

kNN-LM interpolates a pretrained LM with a nearest-neighbor datastore, improving perplexity by 2.9 points with no additional training ([Khandelwal et al. 2020](https://arxiv.org/abs/1911.00172)); Matching Networks attend over a small support set for one-shot learning without fine-tuning ([Vinyals et al. 2016](https://arxiv.org/abs/1606.04080)). PRAXIS can store (task encoding, solved program, cost) and retrieve programs as search seeds. `[CLAIM] With thousands of traces brute-force kNN over 1,024–2,048-bit vectors is milliseconds; the baseline to beat is a hash/feature kNN.`

## 4. Learned search heuristics

### 4.1 DeepCoder and attribute prediction

DeepCoder's LIPS has a DSL, a data generator, a model predicting program attributes from I/O, and search ordered by those predictions ([Balog et al., ICLR 2017](https://arxiv.org/abs/1611.01989)). A C×K decoder (C=34 DSL functions) trained on enumerated programs with equivalence pruning guides DFS function order, or "sort and add" expansion. On 500 semantically disjoint test programs with 5 examples each it gave an order-of-magnitude speedup over non-augmented baselines ([§4–5](https://arxiv.org/abs/1611.01989)). Supervision is generated programs, not human solutions—an important precedent.

### 4.2 Neural-guided symbolic synthesis

DreamCoder's recognition model is trained on self-solved programs plus fantasies; it reduces search breadth (difficulty ≈ breadth^depth) while library learning reduces depth ([§3](https://arxiv.org/abs/2006.08381)). Nye et al. learn a sketch model deciding when to trust pattern recognition vs symbolic search ([Nye et al., ICML 2019](https://arxiv.org/abs/1902.06349)); Ellis et al. use policy/value with SMC ([arXiv](https://arxiv.org/abs/1906.04604)). In all three the model orders or prunes search; it is not the source of correctness.

### 4.3 Supervision signal and self-solved traces

Expert Iteration shows a planner generates targets for a learned policy that then improves the planner ([Anthony, Tian & Barber 2017](https://arxiv.org/abs/1705.08439)); STaR iteratively samples rationales, keeps correct ones, fine-tunes, repeats ([Zelikman et al. 2022](https://arxiv.org/abs/2203.14465)); Failure mode: training only on self-generated data erases distribution tails ([Shumailov et al. 2023](https://arxiv.org/abs/2305.17493)). `[CLAIM] Train the prior as a ranking model over productions, keep an exploration floor and replay across libraries, and evaluate held-out families after every update.`

### 4.4 A concrete prior for PRAXIS

A 2-layer MLP with 64 hidden units, a fixed-size task feature vector (per-example type-tagged summaries, clip/pad to ~512 dims) and output logits per (parent, argument-slot) is ~50k parameters `[CLAIM: arithmetic]`; Score = log Q(production | context) − λ·cost(production) in a best-first frontier, λ tuned on held-out tasks. Expected 2–10× node reduction at tiny DSL scale `[CLAIM]`.

## 5. Curriculum, self-play, continual learning

### 5.1 Autotelic / self-proposed tasks

Autotelic learning is represent/generate/select/solve goals under intrinsic motivation ([Colas et al. 2022](https://arxiv.org/abs/2012.09830)); POET co-evolves environments and agents and transfers stepping-stone solutions ([Wang et al. 2019](https://arxiv.org/abs/1901.01753)); Absolute Zero proposes tasks and solves them, with a code executor validating tasks/answers and learnability reward 1 − average solve rate (zero if all or none solved) ([Zhao et al. 2025](https://arxiv.org/abs/2505.03335)); DreamCoder's fantasy phase is the symbolic version—sample programs, make tasks, solve, train Q.

`[CLAIM] A cheap exact version: sample a typed program from the library, generate inputs, execute, and keep the task only if (a) not one-step solvable, (b) solved with 10–90% success over repeated trials, and (c) novel under task-memory distance. Held-out inputs catch overfitting to proposals.`

### 5.2 Self-play with verifiers

AlphaZero shows self-play against an exact environment plus search and a learned policy/value can exceed human level ([Silver et al., Science 2018](https://doi.org/10.1126/science.aar6404)); CodeT does a weaker code version via generated tests and execution agreement ([Chen et al. 2022](https://arxiv.org/abs/2207.10397)). `[CLAIM] The DSL verifier is exact but only on tested inputs; re-check tasks on fresh randomized inputs.`

### 5.3 Continual learning without forgetting

EWC slows learning on weights important for earlier tasks ([Kirkpatrick et al., PNAS 2017](https://doi.org/10.1073/pnas.1611835114)); replay substantially reduces forgetting in sequential RL ([Rolnick et al., NeurIPS 2019](https://arxiv.org/abs/1811.11682)); when task identity must be inferred, EWC fails and replay appears necessary ([van de Ven & Tolias 2019](https://arxiv.org/abs/1904.07734)). `[CLAIM] For a small from-scratch MLP, reservoir replay plus periodic retraining is the right default; track a forgetting matrix over old families.`

### 5.4 What is demonstrated at small compute

DreamCoder demonstrated the full loop at CPU scale but needed ~20–100 CPUs for about a day per domain ([§5](https://arxiv.org/abs/2006.08381)); Absolute Zero is a 7B-parameter LLM system ([Zhao et al. 2025](https://arxiv.org/abs/2505.03335)). `[UNVERIFIED] No published demonstration of the full closed loop (library + learned prior + self-proposed verified curriculum) at single-laptop compute on a tiny DSL was found; that is PRAXIS's opening if ablations are clean.`

## 6. Honest novelty assessment

**Established prior art (do not claim as new):** bottom-up enumeration with observational equivalence and goal graphs; type-directed search; execution-guided pruning; version-space algebra; MDL/compression library learning (DreamCoder); corpus-compression synthesis (Stitch); learned production orderings (DeepCoder, DreamCoder, LAPS); HDC/VSA; modern Hopfield; SDM; kNN retrieval; replay/EWC/adapters; self-proposed verifiable curricula (Absolute Zero, POET); self-training from search traces (Expert Iteration, STaR).

**Possibly new combinations, all [UNVERIFIED] (no direct citation found):**
1. **HDC episodic recall of programs as synthesis seeds.** VSA encodes trees/sequences ([survey §III-C/III-E](https://arxiv.org/abs/2111.06077)), but no synthesis system storing solved programs as structured HVs and retrieving them to seed/repair search was found.
2. **Abstraction-conditioned prior.** DreamCoder retrains Q each library revision and LAPS conditions on language, but no explicit conditioning of the production prior on current abstraction inventory/usage statistics was found; a prior taking library-usage features as input, evaluated across revisions, would be a genuine mechanism claim if it transfers.
**Assessment:** PRAXIS is an integration project; its defensible contribution is a controlled ablation showing the four loops (MDL library, episodic HDC memory, self-trained prior, self-proposed verified curriculum) compose and each pays for itself at small compute. Stronger claims need a new mechanism and a head-to-head baseline.

## 7. Recommended algorithms

### P0: typed enumerator (core)

```
best = {}  # (type, output_tuple) -> (cost, term)
frontier = {input vars: (0, var)}
for bound in 0..MAX_COST:
  for f in productions_with_cost_leq(bound):      # type-indexed
    for args in typed_arg_tuples(f, frontier, bound - cost(f)):
      t = apply(f, args)                          # typecheck first
      key = (type_of(t), tuple(eval(t, x) for x in examples))
      if key in best: continue                    # observational equivalence
      best[key] = (cost(t), t)
      if outputs_match(key): return t
  frontier = cheapest_per_class(best)
```

Complexity `[CLAIM]`: O(C·(m·eval + typecheck)), memory O(#classes·m); C grows like Σ_f Π_i B_{τ_i}, so cap terms/type (thousands) and cost (≤6). Start non-recursive.

### P0: Stitch-lite library

```
for round in 1..MAX_ROUNDS:
  counts = Counter()
  for p in solved_corpus:
    for st in subtrees(p, size<=S_max):
      counts[canonical_with_holes(st)] += 1
  cand = argmax_{pat: freq>=2, arity<=3} (freq-1)*(size(pat)-1) - app_cost*arity - 1
  if gain(cand) <= 0: break
  library.add(cand); solved_corpus = rewrite(cand, solved_corpus)
```

Complexity `[CLAIM]`: O(N·S_max) hashing per round plus one O(N) rewrite; require held-out compression gain.

### P0: replay + evaluation harness

Reservoir-buffer solved (task, program, cost) tuples; evaluate held-out families every round; report solve rate vs nodes, library ΔDL, and retention. Without it every component is self-referential.

### P1: small production prior

```
features = task_features(examples)              # fixed-size, ~512 dims
h = relu(W1 @ features + b1)                    # H=64
logits = W2 @ h + b2                            # per (parent, slot)
train: cross_entropy(logits, production_id) on replay + fantasy traces
search: priority = log Q(prod | context) - lambda * cost(prod)
```

### P1: HDC episodic memory

```
task_hv = bundle(bind(role_in_i, hv(x_i)) for i, bind(role_out, hv(y)))
memory.append((task_hv, program, cost))
seeds = top_k_by_hamming(task_hv, memory, k=5); verify(seeds)
```

### P1: self-proposed curriculum

Sample program; generate inputs; execute; keep if not one-step solvable, success rate ∈ [0.1, 0.9], and HDC-novel; verify on held-out inputs; add to replay.

## IMPLEMENTATION RECOMMENDATIONS

**P0.1 — Typed cost-bounded bottom-up synthesizer with per-type observational-equivalence dedupe and type indexing.** *Payoff:* baseline/substrate; dedupe removes orders of magnitude of redundant terms. *Risk:* combinatorial blowup; per-type caps, cost ≤ 6. *Effort:* ~200–300 lines.

**P0.2 — Stitch-lite library compression (subtree mining, pay-for-itself, one abstraction/round, hard cap).** *Payoff:* shorter programs, lower search depth, compositional curriculum. *Risk:* misses refactoring-requiring abstractions; corpus overfit. *Effort:* ~150–250 lines. Gate on held-out ΔDL.

**P0.3 — Replay buffer + held-out evaluation harness.** *Payoff:* makes later results interpretable; catches self-deception from self-generated data. *Risk:* low. *Effort:* ~100 lines.

**P1.1 — 2-layer MLP production prior trained on search traces + fantasies, used as a ranking heuristic.** *Payoff:* plausible 2–10× node reduction at tiny scale. *Risk:* prior bias/entropy collapse; ε-greedy, replay, held-out evaluation. *Effort:* ~150 lines + training loop.

**P1.2 — HDC episodic memory (D≈1,024–2,048, binary/bipolar, role–filler encoding, top-k Hamming retrieval) as search seeds.** *Payoff:* cheap cross-task transfer. *Risk:* may be no better than hash/feature kNN; ablate against exact kNN and random seeds. *Effort:* ~100–150 lines.

**P1.3 — Self-proposed curriculum (sample from library, execute, filter by novelty/learnability, verify on held-out inputs).** *Payoff:* data engine for the prior. *Risk:* task-distribution collapse; cap proposals, require measured improvement. *Effort:* ~100–150 lines.

**P2 — Full Stitch body synthesis/refactoring; modern Hopfield or SDM; VSA for structured domains; EWC/adapters.** *Risk:* machinery that does not beat P0/P1; defer until ablations identify the bottleneck.

**Sequencing:** P0.1 → P0.3 → P0.2 → P1.1 → P1.3 → P1.2. Evaluator before library, library before prior, prior before self-proposal, retrieval last (easiest to fake with a hash table). Measure solve rate vs nodes, held-out compression, prior speedup at matched solve rate, and forgetting; report all four even where negative.
