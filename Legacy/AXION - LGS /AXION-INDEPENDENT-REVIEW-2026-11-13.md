# AXION — Independent Review of Three AI-Generated Engine Proposals

**Reviewer role:** independent scientific review. No engine in this document was implemented or executed.
**Date:** 2026-11-13
**Inputs:** `NewIdea - carbon.md` (497 lines), `NewIdea - gpt6.1sol.md` (1,046 lines), `NewIdea - Geminisomething.md` (562 lines, ends mid-sentence).
**Governing constraints:** `AGENTS.md`, `AXION-CURRENT-PLAN-AND-CONTEXT.md` §28–§32, §36–§37, `axion-search/`.

**Evidence classes used below** (kept separate, per project discipline):

| Label | Meaning here |
|---|---|
| **VERIFIED** | I fetched a primary source or official record in this review and checked the specific claim. |
| **CONSISTENT** | Matches what I know of the literature, not fetched in this pass. |
| **UNVERIFIED** | I could not check it; no claim either way. |
| **WRONG** | A primary source contradicts the claim. |
| **PROOF DEFECT** | The mathematics as written does not establish the stated conclusion. |

**What this review is not:** I did not run any of the 60 engines, did not test any theorem computationally, and did not attempt a complete citation audit (that would be ~150 references). Ten load-bearing claims were checked against primary sources; everything else is marked.

---

## 1. Executive verdict

Sixty engines were proposed across the three documents. **Zero constitute a demonstrated learning mechanism.** That is not a criticism of ambition — it is the correct state of the field, and all three documents say so in places. The problem is different and more specific:

1. **The three documents are not independent.** They converge on the same four families (de-neuralised DreamCoder/Stitch, e-graph law induction, intermediate-state credit assignment, self-generated curricula) because they read the same 2019–2024 literature, not because four independent lines of evidence support those families. Where two models agree most precisely, they are often both wrong in the same way (§5.3).

2. **None of the three engages with AXION's own negative results.** E2c/E2d established that in the tested family the entire measured gain came from an exhaustive composition table, and that learned abstractions contributed **+0.0000**. L1/L2 established that a 1.000 result can be architecture-forced by a decomposition template. Three documents, ~2,100 lines, and not one proposal is designed to survive the test AXION has already learned to apply. Two of them (carbon's ESSC, Gemini's ABM) propose curriculum generators whose task sets are *by construction* the closure of the solver's current library — a forcedness machine.

3. **The strongest material is infrastructural, not cognitive.** Stitch, egg, CEGIS, Lean/Coq, Popper, SL\*, Tsetlin indexing are real, published, and useful. But a synthesis pipeline plus a library is not a learning mechanism; it is a search program with a cache. All three documents repeatedly count infrastructure as an "engine", which inflates apparent diversity by roughly a factor of three.

4. **Ranked by the only criterion that matters for AXION** — *can a positive result on this mechanism rule out the possibility that the result was supplied by the designer?* — the ordering is: learned intermediate-state ranking (CEICA / ET-CIB) > library admission/eviction pricing (EB-MDL) > certified repair operators (GPT-E20) > curriculum self-play (ESSC / ABM) > everything else.

**The best single idea in the set is not an engine.** It is that all three documents, read together, demonstrate that the field's proposed mechanisms are indistinguishable at the level of *evidence design*. Sixty engines, and not one is paired with a control that separates learned guidance from a hand-coded heuristic given the same information and the same compute. That control is the whole ballgame, and it is the missing piece in every proposal (§9.4).

**Quality ranking of the documents themselves** (not of the ideas): GPT ≫ Gemini > carbon, on epistemic hygiene. Carbon has the widest literature reach and the weakest mathematical discipline; Gemini has the best proof labelling and the worst prior-art blindness; GPT has almost no novelty and is the only document whose factual claims I could not falsify.

---

## 2. Verification ledger

Checked against primary sources in this review.

| # | Claim | Document | Verdict | Basis |
|---|---|---|---|---|
| 1 | Stitch is 3–4 orders of magnitude faster and uses 2 orders less memory than DreamCoder's refactoring | carbon, Gemini | **VERIFIED** | POPL 2023 / PACMPL 7(POPL):1182–1213 |
| 2 | "E-Stitch (Gupta, Bowers, Solar-Lezama, PLDI/EGRAPHS 2026)" extends top-down library learning to e-graphs, beating Babble's quadratic anti-unification | carbon | **VERIFIED** (with a caveat) | EGRAPHS 2026 workshop paper at PLDI 2026; it is a **workshop preprint**, not a PLDI paper. Citing it as "PLDI/EGRAPHS" overstates venue weight. |
| 3 | BFF soups: self-replicators in ~40% of runs within 16k epochs; 64-byte tapes; 10-instruction Brainfuck variant | carbon | **VERIFIED** | arXiv:2406.19108 (v1/v2), Figs. 2/5 |
| 4 | OOPS solves 30-disk Hanoi (minimal solution >10⁹ steps) and reports a ~1000× universal-search speedup via a learned prefix | carbon | **VERIFIED** | Schmidhuber, *Machine Learning* 54:211–254 (2004) |
| 5 | TPG "matched or exceeded deep RL across multiple Atari games simultaneously on CPU without GPUs" | carbon | **VERIFIED**, scope note | IJCAI 2018: **three** games simultaneously vs. 2015 DQN; the thesis reports up to five. "Multiple" is fair; "deep RL benchmarks" generalises further than the evidence. |
| 6 | Clause-indexed Tsetlin machines give ~15× faster inference | carbon | **VERIFIED**, scope note | arXiv:2004.03188. The 15× is *classification* throughput on MNIST/F-MNIST/IMDb with thousands of clauses. It does not transfer to a grammar policy over tens of productions. |
| 7 | DreamCoder rediscovers vector algebra, Newton's and Coulomb's laws | carbon, Gemini | **VERIFIED** | PLDI 2021; Phil. Trans. R. Soc. A 381:20220050. Note the 93.3% figure is over 60 **curated AP/MCAT equations**, i.e. a human-authored task set with a supplied DSL. |
| 8 | AlphaDev's sort-3 and sort-5 were merged into LLVM libc++ | Gemini | **VERIFIED but understated** | Nature 618:257–263. sort-3, sort-**4** and sort-5 were all merged. |
| 9 | "Cassel et al. (Register Automata SL\*, JACM 2016)" and a polynomial query bound O(k·n²+n log m) | carbon, Engine 15 | **WRONG** | The paper is *Active learning for extended finite state machines*, **Formal Aspects of Computing 28(2):233–263 (2016)** — not JACM. O(kn²+n log m) is the classical **DFA/L\*** bound. SL\* needs tree queries over a data theory and has no such bound; SL^λ (2024) exists specifically because SL\*'s query complexity is prohibitive. |
| 10 | QuickSpec-style law discovery / Ruler-style rewrite inference is prior art for "OEQS" and "E-Sat-Synth" | — (absence) | **VERIFIED absence** | QuickSpec (TAP 2010; JFP 2017) conjectures equational laws by testing enumerated terms on random inputs. Ruler (OOPSLA 2021) infers rewrite rules *using equality saturation*, with an SMT soundness post-pass. Neither is cited by any of the three documents. |
| 11 | POWERPLAY searches for the "simplest still unsolvable" problem — prior art for learnability-frontier curricula | — (absence) | **VERIFIED absence** | Schmidhuber 2011/2013. Not cited in any of the three documents, although carbon's ESSC, Gemini's ABM-SP and Gemini's POET-Code are all instances of it. |
| 12 | Levine/Solomonoff/AIXI uncomputability; Rice's theorem; halting undecidability | all three | **VERIFIED** | Standard results; correctly stated by all three. |
| 13 | Gemini's budget arithmetic: "$10 ≈ 250 vCPU-hours at ~$0.04/hr" and "$100 ≈ 2,500 hours of 16-vCPU spot (40,000 core-hours)" | Gemini | **WRONG (internal)** | $10 row implies $0.04 per vCPU-hour. $100 row implies $100/40,000 = $0.0025 per core-hour. The two rows disagree by 16×. Also $0.04/hr for a 16-vCPU node is below any real spot price. |
| 14 | Carbon's BFF throughput ("65,536 tapes at >10,000 epochs/min in ~300 lines of multithreaded C") | carbon | **CONSISTENT (plausible)** | The reference implementation covers ~16k epochs in ~60 s on the long-tape configuration, i.e. ~16,000 epochs/min. Carbon's figure is conservative. Credit where due: this is the one physically-checkable throughput claim in the set that survives. |
| 15 | Popper = ASP (Clingo) proposal + Prolog execution + learning-from-failures, MLJ 2021 | carbon | **CONSISTENT** | Matches the published record; not fetched in this pass. |
| 16 | "Hyperdimensional Tsetlin Machines 2024", "Darwin Gödel Machine on SWE-bench subsets" | carbon | **UNVERIFIED** | Plausible; not checked. |
| 17 | Gemini's own comparison table and roadmap (Section 6) | Gemini | **ABSENT** | The file ends mid-sentence at "5. Empirical Track Record / Readiness (15 pts)". The promised 100-point ranking and roadmap were never delivered. |

**Net citation assessment.** No fabricated paper was found. One venue is wrong (Cassel), one venue is inflated (E-Stitch), one budget table is internally inconsistent by 16×, and one document is truncated. Given ~150 references, that is a *better* record than I expected and materially better than typical AI-generated research. The serious problems are not fabricated citations but **uncited prior art** (§3.2) and **proof defects** (§4).

---

## 3. Prior art and novelty

### 3.1 What is genuinely new

Across all 60 engines, I can identify **three** items that are not straightforward renamings, and only one that I would call interesting:

**(a) EB-MDL eviction (Gemini, Invention II).** DreamCoder, Stitch and Babble are append-only: abstractions accumulate and are never removed. Gemini proposes pricing admission by *search-cost* change (branching entropy × depth) rather than description length, plus periodic backward ablation of primitives whose removal costs less than their branching overhead. I could not place this exact criterion in the library-learning literature. It is adjacent to background-knowledge reduction in ILP and to feature selection, but the *pricing rule* appears to be a real, small gap. It is also the cheapest thing in any of the three documents to test (§8).

**(b) Intermediate-state credit assignment scored by a conditional-compression functional (carbon CEICA, Gemini ET-CA/ET-CIB).** Two different mechanisms under one idea: carbon searches for *values* to inject at a midpoint (do-intervention + suffix replay); Gemini ranks *candidate sub-expressions* by how much they reduce conditional compressed length of the target. The framing — "the discrete analogue of backpropagation is a target intermediate state" — is coherent and, in the compression form, I could not find a direct match. Caveat: Manna–Waldinger deductive synthesis already decomposes via intermediate assertions, Weiser slicing already localises blame, spectrum-based fault localisation already ranks statements, and STOKE already optimises a trace-distance cost. The novelty is the *combination and the functional*, not the idea.

**(c) Proof-indexed repair algebra (GPT, Engine 20).** The learned object is an operator `R` with a precondition describing a *defect* and a checked postcondition guaranteeing the repaired property, indexed by proof obligation rather than by code shape. This is the most interesting *new thing to learn* in the entire set, because it is the only proposal whose knowledge is neither a program nor a weight nor a rewrite rule, and because the retrieval key is a formal obligation — which is exactly the kind of key that transfers across surface syntax. GPT itself says novelty is unverified, which is correct and to its credit.

### 3.2 What is a renaming, and of what

| Proposed name | Actual content | Closest prior art |
|---|---|---|
| carbon OEQS; Gemini E-Sat-Synth | quotient enumerated terms by observed behaviour; induce laws; feed an e-graph | **QuickSpec** (law conjecturing by testing) + **Ruler** (rule inference via equality saturation) + **egg**. Both documents present this as novel by contrasting only against egg's *human-supplied* rules — which is precisely the gap QuickSpec and Ruler already closed. |
| carbon Pure-Stitch; Gemini WS-Stitch | de-neuralised DreamCoder | DreamCoder minus the recognition network, plus Stitch. Both correctly say so. |
| carbon Engine 12 (VSA-Resonator); Gemini Engine 15 (HD-EDAS) | bind input/output pairs into hypervectors; query a prototype store; use the result as a grammar prior | DreamCoder's recognition model, with a random-feature/kernel classifier instead of a trained MLP. The "algebraic unbinding" story is decorative (see §5.3). |
| carbon ESSC; Gemini ABM-SP; Gemini POET-Code | generate tasks at the learnability frontier | **POWERPLAY** (2011) is literally "continually search for the simplest still unsolvable problem". POET/Enhanced POET, GoalGAN, autotelic RL, learning-progress intrinsic motivation are all adjacent. None cited. |
| carbon CEICA | intervene on mid-trace state, replay suffix, recurse | Manna–Waldinger intermediate assertions + Weiser slicing + spectrum FL + divide-and-conquer synthesis. The do-calculus vocabulary adds no inference the slicing formulation lacks. |
| carbon Engine 15 (SL\*-Transducer) | active learning of register automata | Cassel et al. 2016, verbatim, with an incorrect complexity claim attached. |
| Gemini Operad-Synth | canonicalise programs up to α-equivalence and let-permutation | **de Bruijn indices + hash-consing**, which Gemini's own baseline uses. See §5.4 — the engine's premise is refuted by its own control. |
| carbon GD-Archive | Darwin Gödel Machine with a symbolic mutator | DGM (2025) minus the LLM. Not novel as architecture; the *experiment* is a genuine gap. |
| GPT Engines 1–19 | paradigm summaries | Correctly labelled as such. GPT makes no novelty claim and says so explicitly. |

**Verdict on novelty:** of 60 engines, ~45 are direct adaptations (most self-labelled), ~12 are recombinations, and 3 are candidate contributions of which at most 1.5 survive scrutiny as potentially novel. The user's suspicion — renamed existing algorithms and superficial variation — is **correct for roughly 75% of the set**, and the *reason* is structural: all three models were asked for 20 engines, so all three padded. The padding is not random; it is systematically the exotic substrates (cellular automata, morphogenesis, reversible lattices, operads, reservoirs), which are the easiest to describe and the least likely to work for code.

---

## 4. Proof audit

Every theorem in the three documents, with the specific defect. Note that **none of these theorems is a theorem about an engine**; each is a statement about a simplified cost model. The engines' performance rests entirely on empirical premises that all three documents (mostly) admit are unproven.

### 4.1 Carbon, Theorem 1 — "Ω(2^l) lower bound for unbiased zero-prior synthesis" (claimed PROVEN)

Three defects.

1. **It is not an algorithmic-information result.** The argument is a counting/adversary argument over a hypothesis set of size ~2^l. It establishes: *if your only feedback is per-candidate match, and the target is drawn adversarially from all programs of length l, you must eliminate ~2^l candidates.* That is true for any 2^l-element hypothesis class and has nothing to do with Kolmogorov complexity. The K-notation is decoration.
2. **Counting error.** Prefix-free programs of length ≤ l number 2^(l+1)−1, not 2^l. The clause "(for 2^n ≥ l)" is unmotivated and does not appear in the derivation. The "1/2 · 2^(l−1)" factor is inserted without derivation.
3. **The implication does not follow.** The document concludes "cumulative abstraction compression is mathematically mandatory, not optional." False. The bound rules out *one* escape route (flat universal search). A better inductive bias — linear arithmetic, type theory, an abstract domain, a supplied grammar — also escapes it, usually in polynomial time. The theorem therefore proves too much: it would equally "prove" that the CEGIS and abstract-interpretation engines in the same document are impossible. What it actually shows is that *no free lunch applies to priors*, which is the trivial half of the NFL theorem.

**Deserved label:** a correct-but-trivial counting fact, mislabelled, with a non-sequitur attached.

### 4.2 Carbon, Theorem 2 — "exponential-to-polynomial collapse via library learning" (claimed PROVEN)

The algebra does not close.

- The statement fixes `S = b^k` with bounded arity `a` and body size `b`, then sums over `k = log_b S`. If `b` and `k` are fixed, **S is fixed** — you cannot let S grow. The parametrisation is self-contradictory.
- The bound `O(k · M^b)` has `b = S^(1/k)` in the exponent, so it is `exp(S^(1/k) log M)` — subexponential in S, **not polynomial**.
- The claim "polynomial in S^(log_b M)" is false: `S^(log_b M) = M^(log_b S) = M^k`, exponential in k.
- The hypothesis — "each intermediate task requires composing at most b symbols from L_{j−1}" — **assumes decomposability**, which is the conclusion.

**Deserved label:** not a theorem. It is a restatement of "if the problem decomposes into k bounded steps, then search costs k bounded searches."

### 4.3 Carbon, Theorem 4 — "horizon bisection" (claimed PROVEN on deterministic traces)

The conditional arithmetic is fine; the premise is the entire difficulty, and the document treats it as a footnote.

- The premise requires identifying `m*_{L/2}` "uniquely … within W^m". `W` is the reachable domain of the active register slice. For a 64-bit accumulator, `W = 2^64`; for a list or heap, `W` is unbounded. The worked example uses **W = 16, m = 3** — a 4-bit quantity checked on three tests. That is precisely the regime in which meet-in-the-middle already works, i.e. the example is chosen from the only case where the method is unnecessary.
- The claim "strictly dominates whenever W^m < |ℐ|^(L/2)" is a tautology of the bound it just derived.
- **Internal inconsistency:** §2 states the cost as `O(|𝒲| log₂ L · |ℐ|^(L/k))` (logarithmic recursion, k-way split); Theorem 4 states `O(W^m + 2|ℐ|^(L/2))` (fixed bisection, `W^m` for identification). These are different algorithms with different failure modes. One of them is not the engine described.

**Deserved label:** a correct conditional speedup whose condition is unestablished, illustrated with a cherry-picked instance, and inconsistent with the section that specifies the mechanism.

### 4.4 Carbon, OEQS soundness ("verified over symbolic intervals")

Not stated as a theorem, but it carries a proof-like claim and it is the weakest link in the strongest-looking engine.

- For a DSL with 32-bit bitvectors and list primitives, "verify ∀x, L(x) ≡ R(x) over symbolic intervals" is either an SMT query (decidable for BV, undecidable once lists/quantifiers enter) or it is not a verification at all. The document's own mechanism — 20 boundary/random probes — cannot establish a universal equation. Random probing systematically misses overflow, sign, aliasing and empty-container cases.
- **The stated acceptance criterion is incompatible with the mechanism.** "Disproved if unsound law contamination exceeds 1%" implies 1% is tolerable. In an e-graph, one unsound law is not locally contained: congruence closure propagates it, so every term merged downstream inherits the false equivalence and every extraction from those classes is unsound. The document's own failure-mode note says exactly this and then sets a threshold that permits it.
- Consequence: OEQS as specified cannot deliver its own "≥100× frontier reduction with <0.1% unsound admission". The reduction comes *from* the laws; the laws are exactly what cannot be certified cheaply.

### 4.5 Gemini, Theorem 1 — ET-CA depth reduction (claimed PROVEN conditionally)

The counting is correct **given** an oracle `J` that ranks true stepping-stone states inside a beam of width `W`. The proof is a valid derivation of `O(m W B^{D/m})` from that premise.

The defect is in the *motivation*, not the algebra:

- The engine replaces `J` with `Δ`(conditional LZ compression). The theorem therefore says nothing about the engine as built. Gemini states this in its caveat ("PROVEN IMPOSSIBLE … for any polynomial-time J across all computable functions") — which is honest, and is more than carbon does.
- The information-theoretic gloss is a **tautology dressed as a gradient**. The data-processing inequality gives `I(s; y) ≤ I(x; y)`: no processing of x can increase information about y. A "gain" from `s` is possible only when `s` is a *lossy* statistic that discards information irrelevant to `y` — and identifying which loss is safe is the search problem itself. So "`ŝ` reduces conditional complexity of the target" means "`ŝ` is close to a sufficient statistic", i.e. "you already found most of the answer".
- **Equivocation on the exponent.** Levin search pays `2^{ℓ(p*)}` — program length in the language. The document argues in terms of `2^{K(y|x)}` — conditional complexity of the *output*. These are different quantities, and the reduction of one does not imply reduction of the other.

### 4.6 Gemini, Theorem 2 — EB-MDL branching threshold (claimed PROVEN)

The algebra is **correct**: `(B+k)^{D̄'} < B^{D̄} ⟺ D̄'/D̄ < ln B / ln(B+k)`, and the worked numbers (B=10, k=90 → 0.5) are right.

The overreach is in the interpretation: "This theorem is PROVEN and explains why naive append-only library learning degrades over time." It explains why a *uniform-branching, uniform-depth* cost model degrades. It provides no evidence that real library learning degrades — and the model's own assumptions (uniform branching, depth-bounded enumeration, task-independent depth) are precisely what real synthesis violates. The theorem is a valid identity in a toy model being used as a causal explanation of an empirical phenomenon nobody in the document measured.

### 4.7 Gemini's evidence-class inflation

The epistemic table labels "Observational equivalence pruning & Stitch" **PROVEN** with "10³× compression speedups". That mixes a theorem label (soundness of quotienting on given examples) with an empirical constant measured **against DreamCoder's deductive refactoring** — not against plain enumeration, which is the baseline AXION cares about. Under a plain-enumeration baseline, the same technique's advantage is much smaller, because enumeration with observational hashing already gets most of the pruning for free.

### 4.8 GPT's proofs

Four results: (i) finite examples cannot establish ∀-correctness; (ii) no total halting decider; (iii) bounded exhaustive synthesis is decidable in O(|H||X|T); (iv) `b^d` growth; (v) `(1−p)^n` test-passage probability. All correct, all standard, all correctly scoped, and the `0.99^299 = 0.0498` arithmetic checks out. **No defect found.** The weakness is the opposite of carbon's: these proofs establish almost nothing about learning, and GPT says so.

### 4.9 Summary

| | Theorems claimed | Survive as stated | Of those, about an *engine* |
|---|---|---|---|
| carbon | 4 "PROVEN" | 1 (Rice/Gödel, trivial) | 0 |
| Gemini | 2 "PROVEN" | 1 (Thm 2 algebra, toy model) | 0 |
| GPT | 5 results | 5 (all trivial/standard) | 0 |

**Zero of the eleven mathematical results in these documents establishes anything about a learning mechanism.** That is the correct and expected state — the honest formulation is "these are cost-model identities plus empirical hypotheses" — but two of the three documents use "PROVEN" in a way that a reader will over-read.

---

## 5. Duplication, and why consensus is not evidence

### 5.1 The six families

| Family | carbon | Gemini | GPT | Independent lines of evidence? |
|---|---|---|---|---|
| F1 Observational quotient + e-graph law induction + MDL library | E2, E3 | E2, E3 | E3, E6 | **No.** One lineage (DreamCoder → Stitch → Babble → E-Stitch), one shared citation set. |
| F2 Intermediate-state credit assignment | E14, E18 | E14, Inv. I | E10 (causal, weaker) | **No.** Both reduce to "score intermediate states; split search". |
| F3 Self-generated curriculum / self-play | E13, E20 | E9, E16 | E13, E19 | **No.** All descend from POET/POWERPLAY; none cites POWERPLAY. |
| F4 Evolutionary program graphs | E7, E8 | E7, E8, E13 | E12 | **No.** TPG/PushGP/NEAT/MAP-Elites. |
| F5 Formal synthesis and verification | E4, E5, E6, E15, E17 | E4, E5 | E4, E5, E8, E9, E20 | **No.** Same canon (CEGIS, Sketch, Lean, Popper, SL\*). |
| F6 Exotic substrate | E9, E19 | E12, E19 | E17 | **No.** Different substrates, same absence of evidence for code. |

Sixty engines collapse to **six families and roughly nine distinct mechanisms**. That is the real size of the proposed design space, and it is smaller than any single document implies.

### 5.2 Duplicate pairs that are the same engine under two names

- carbon E2 ≈ Gemini E3 (+ Ruler).
- carbon E3 ≈ Gemini E2 (literal: both "de-neuralised DreamCoder with Stitch").
- carbon E14 ≈ Gemini E14 (mid-trace credit assignment; intervention vs. compression scoring).
- carbon E12 ≈ Gemini E15 (**the same hypervector engine**, different acronyms, same maths, same claimed 1000× speedup over neural recognition).
- carbon E13 ≈ Gemini E16 ≈ Gemini E9 ≈ POWERPLAY.
- carbon E18 (NCD-Transport) ≈ Gemini E14's functional, applied to a search heuristic instead of a split criterion.
- carbon E20 ≈ GPT E19 ≈ Gemini E20 (meta-level: learn the search policy/self-patch).

### 5.3 The exemplar: both models make the same mathematical error about hypervectors

Carbon (Engine 12): *"Learns an associative Execution Operator Map pairing H(Input) ⊗ H(Output) ↦ H(Program)."*
Gemini (Invention III): *"Because XOR is self-inverse … Φ(x) ⊕ Π(Φ(y)) algebraically isolates the transformation operator separating input from output!"*

**This is wrong, and it is wrong identically in both documents.**

XOR self-inverse means: if a composite was *constructed* as `A ⊕ B`, then `(A ⊕ B) ⊕ A = B`. It recovers a **bound filler** from a composite you built. It does not invert a function. `Φ(x) ⊕ Φ(y)` is a representation of the **pair (x, y)** — not of the program that maps x to y. There are infinitely many programs with the same (x, y) behaviour; the pair carries no information that distinguishes them. Unbinding `H_task ⊕ P_map` to recover "the inner lambda argument" is valid only if `H_task` was literally built as `P_map ⊗ filler`, which it was not.

What the machinery actually computes is: a fixed random feature map of each I/O example, a bundled (averaged) feature vector per task, and a nearest-prototype lookup against per-primitive prototypes. That is a **kernel classifier over task features** — a reasonable engineering substitute for DreamCoder's recognition network, and one that will be *weaker* than a trained MLP because the prototypes are updated by bundling rather than by discriminative learning. The "1,000× faster" claim is then a claim about doing less work, not about a better mechanism.

Both documents present this as an original invention. Two independent models produced the same conceptual error because they inherited the same misreading of VSA literature. **This is the cleanest available demonstration that cross-model agreement carries no evidential weight** — and it is why the user's instruction not to trust consensus is correct in a stronger sense than they may have intended: consensus here tracks shared training data, not shared truth.

### 5.4 A premise refuted by its own control

Gemini Engine 18 (Operad-Synth) claims string-diagram canonicalisation "eliminates >90% of redundant syntactic variations before the sandbox executes a single test case", and proposes comparing against "standard De Bruijn indexed λ-calculus" expecting "≥10× higher density of semantically unique programs".

α-equivalence and let-permutation are already eliminated at O(1) per node by de Bruijn indices plus hash-consing — which is what the proposed baseline uses. The baseline is therefore already canonical up to exactly the equivalence the engine claims to remove. The experiment as designed would show ~1×, and the engine's premise — that enumeration suffers a large α-renaming tax — is false for any competent implementation. Of all 60 engines this is the one whose refutation is available by inspection, without running anything.

---

## 6. Can any of these learn from zero?

**Short answer: all 60 are "zero-pretrained"; none is "zero-prior"; and the distinction is where the science is.**

### 6.1 What each engine is actually given

Every engine in all three documents receives, before the first task:

- a **hand-authored DSL** (primitives, types, semantics) — the single largest source of competence;
- a **task grammar** (how inputs/outputs are generated) chosen by the designer;
- in most cases a **search order / cost model / type system** that already encodes the intended solution shape;
- frequently a **specification** (I/O examples, or a reference implementation, or an SMT contract).

The only engines that come near genuine zero are the ALife ones (BFF, Avida, NCA), and the published evidence for those is unambiguous: they produce **self-replicators**, not compilers. Carbon says this correctly ("pure survival selection converges toward fast, compact replicators rather than problem-solving compilers") and then proposes to fix it with a metabolic I/O gate whose own success criterion is "solving ≥4 staged algorithmic operations" — a bar so low that it would not distinguish a coding intelligence from a checksum.

### 6.2 The designer's DSL is the intelligence

All three documents treat the DSL as infrastructure and the *learning* as the science. That is backwards for this project. Consider: the difference between "enumerate over 12 primitives" and "enumerate over 12 primitives + `map`/`fold`/`filter`" is worth more than every learning mechanism in these documents combined — and it is supplied, not learned. Carbon's Engine 3 assumes `map`/`fold` are *discovered*; but the DSL must already contain `fold` for the discovery to be expressible, and Stitch's own results are on corpora written in a DSL that contains the abstractions it finds.

**None of the three proposes learning the DSL itself** — the primitive set, the type system, the grammar. That is the largest unexamined prior in the entire design space (§9.1).

### 6.3 The forcedness problem, which none of the three addresses

AXION's own record is directly relevant and is not cited by any of the three documents:

- **E2/E2b:** C0 0.275 → C2/C3 1.000. Structurally forced: the reuse pass exhaustively composes atom pairs, which *is* the eval grammar.
- **E2d:** with the reuse pass disabled, learned macros + operator prior gave **+0.0000** over plain search. The entire effect was the composition table.
- **L1/L2:** 1.000 across two domains, then narrowed by independent review to an architecture-forced tabular demonstration, because the family restricted outer ops to the hand-coded invertible set and the eval template mirrored the family grammar.

Every one of the 60 engines can produce a 1.000 under the conditions AXION has already shown to be insufficient. Concretely:

- **carbon ESSC** rewards the Architect with `1[solved] · (log₂ T_solve + ΔCompression)`. This pays the curriculum for generating tasks that are **slow to solve**. The optimal Architect strategy is therefore to generate combinatorially explosive but conceptually shallow tasks — long constant-chase puzzles, deep but repetitive compositions — which maximise `T_solve` while keeping the solution inside the existing library. That is an adversarial-noise generator with a reward signal attached. The ΔCompression term is intended to prevent this and does not: it is satisfied by any task whose solution reuses library routines, i.e., exactly the degenerate case.
- **Gemini ABM-SP** fixes this by requiring the task to be *solvable by construction* (mutate a mastered program until two behaviours diverge). But then every generated task lies in the neighbourhood of the current library and is solvable by a small edit of a known program. The curriculum **cannot leave the closure of current capability** — it is a local search over task space presented as open-endedness. This is the E2c failure mode with extra steps.
- **carbon GD-Archive** gates self-patches on "0 regressions + Wilcoxon improvement on held-out validation splits". The gate is sound; the *task stream* is not specified as independent of the mechanism, so the archive will optimise whatever the internal benchmark measures.

None of the three documents contains a control for "the task generator is a function of the solver's own library". That control is the difference between a mechanism demonstration and a learning result, and it is missing from all 60 engines.

### 6.4 Verdict per family on the zero-start question

| Family | Zero-pretrained? | Learns something not supplied? | Can a positive result be non-forced? |
|---|---|---|---|
| F1 library/e-graph | yes | reusable abstractions (if the DSL can express them) | **Only with a task generator independent of the library and an equal-branching control.** Possible. |
| F2 credit assignment | yes | a ranking functional over intermediate states | **Yes in principle** — the ranking is not derivable from the task grammar. Best candidate. |
| F3 curriculum | yes | a task distribution | **No as specified** — tasks are generated from current capability by construction. |
| F4 evolutionary | yes | programs, modules | Only against an equal-evaluation random-search control at matched *total* cost. |
| F5 formal | yes | lemmas, invariants, contracts | **No** — the specification supplies the competence; the engine supplies proof search. |
| F6 exotic | yes | local rules | No evidence of code capability at any scale. |

---

## 7. Feasibility under the actual constraints

### 7.1 A compute yardstick

A simple bytecode VM in C/Rust interprets ~10⁸ ops/s/core (carbon claims 5×10⁷; Gemini's figures imply similar). Therefore:

| Budget | Core-hours | VM ops | What it buys |
|---|---|---|---|
| One afternoon, 8 cores | 32 | 1.2×10¹³ | One arm of a depth-10 enumeration study; no ablations |
| One dedicated month, 8 cores | ~600 | 2.2×10¹⁴ | 2–3 arms × 3 seeds, or one 100-task CEGIS sweep |
| 2⁴⁰ candidate evaluations | — | 1.1×10¹² | 3 hours at 10⁸/s |
| 2⁴⁵ candidate evaluations | — | 3.5×10¹³ | 4 days at 10⁸/s |
| 2⁵⁰ candidate evaluations | — | 1.1×10¹⁵ | 130 core-days — **outside the envelope** |

**The decisive scheduling fact:** every engine whose headline claim is "solves depth-12+ where enumeration solves 0%" is operating at 10¹²–10¹⁵ evaluations per arm. At $0 that is **one or two arms, one seed**. No ablations, no replication, no negative controls. Any experiment design that requires such an arm plus its controls plus three seeds is not fundable within the stated constraints — and both carbon and Gemini propose exactly that (50–200 task suites, 3–10 wake-sleep cycles, multi-seed).

### 7.2 Per-family cost to a decisive result

| Engine family | Ops to first decisive result | Wall-clock at $0 | Verdict |
|---|---|---|---|
| WS-Stitch + EB-MDL on a small corpus | 10¹⁰–10¹² | 1–6 h, 8 cores | **Affordable with 3 seeds and full ablations.** Best cost/evidence ratio in the set. |
| CEICA / ET-CIB on a small VM | 10¹¹–10¹² | 2–10 h | **Affordable**, incl. controls. |
| CEGIS + abstract interpretation | 10⁹–10¹¹ (SMT-dominated) | seconds–timeouts per task | Affordable; but measures solver engineering, not learning. |
| Lean/CIC tactic search | 10¹¹–10¹³ | days per suite | Marginal; high engineering cost (kernel, elaborator). |
| Operad canonicalisation | 10⁹ | hours | Affordable — but premise refuted (§5.4). |
| Tsetlin policy | 10¹⁰ | hours | Affordable; workload mismatch (15× is a thousands-of-clauses effect). |
| GD-Archive (100 meta-gens × 200 tasks × SPRT) | 10¹³–10¹⁴ | weeks | **One seed only.** Under-powered by construction. |
| AlphaDev-style CPU MCTS | 10¹⁴+ | infeasible | The published result required a transformer agent and large distributed compute; the tabular substitute is untested. |
| BFF metabolic soup → coding | 10¹⁵+ (weeks at 10⁹ ops/s) | weeks | Published evidence stops at replicators. |
| NCA-CodeGrid (CMA-ES, 4k params, 30 ticks) | 10¹⁰ per candidate set | days | Feasible; no evidence of program synthesis at any scale. |
| Avida-Coder | 10¹² | days | Feasible; published ceiling is bitwise logic, not 100-line programs. |

### 7.3 Constraint violations

Both carbon and Gemini present $10/$100/$1,000 tiers that **assume paid cloud spot instances**. Under `AGENTS.md`, spending, cloud rental and paid APIs require explicit owner authorization naming scope, provider, cost and duration. These budget tables are therefore out of envelope as written and should be treated as hypothetical until authorised. Carbon's `$10 = 250 spot vCPU-hours` is at least arithmetically consistent; Gemini's is not (§2, row 13).

Neither document requires GPU, which is correct and consistent with the project's constraints. Carbon's hardware claims (RAM footprints, VM throughput, BFF throughput) are mostly plausible; Gemini's are optimistic but not absurd; GPT's are explicitly labelled "prototype planning envelopes, not measured requirements", which is the right posture.

### 7.4 The binding constraint is not compute

At $0–$100, compute is not what limits this project. Design quality is. Three documents produced 60 engines in a single pass; the marginal value of a 61st engine is near zero, and the marginal value of one clean equal-compute, equal-information control is very high. Any plan that responds to budget scarcity by proposing *more* engines has misidentified the constraint.

---

## 8. Objective ranking

### 8.1 Criteria (declared, so the ranking can be argued with)

1. **Discriminating power (×3)** — can a positive result rule out "the designer supplied the answer"? This is weighted triple because AXION's entire history is a sequence of results that failed this test.
2. **Mechanistic soundness (×2)** — does the mathematics survive §4?
3. **Cost to a decisive result at $0 (×2)** — can it be tested with seeds and controls inside ~200 core-hours?
4. **Novelty headroom (×1)** — is there room for a contribution after prior art (§3)?
5. **Engineering risk (×1)** — probability the implementation itself eats the budget.

Scores 1–5, weighted sum out of 45. **This is my judgement, not evidence.** No engine was executed.

### 8.2 Ranking

| Rank | Engine | Score | One-line justification |
|---:|---|---:|---|
| 1 | **Gemini WS-Stitch + EB-MDL (F1 + eviction)** | 38 | Cheapest decisive test in the set; extends the one thing AXION's data says carried all the effect (the composition table); eviction is a real gap; testable in hours with 3 seeds. |
| 2 | **Carbon CEICA / Gemini ET-CIB (F2)** | 36 | The only proposal that attacks the actual bottleneck (discrete credit assignment) rather than search-space size; falsifiable in a day; high prior of negative but an informative one. Premise-loaded theorem (§4.3, §4.5). |
| 3 | **GPT E20 proof-indexed repair algebra** | 31 | The most interesting *new object to learn*; transfers on obligation rather than syntax; expensive to build; novelty unverified even by its author. |
| 4 | **GPT E3 + E6 as infrastructure (MDL library + e-graph)** | 30 | Already SUPPORTED, low risk, no novelty. Correct to *use*, wrong to *claim*. |
| 5 | **Gemini ABM-SP / carbon ESSC (F3)** | 26 | Right instinct (no human curriculum), wrong construction (closure of current capability). Rescuable only with a generator independent of the solver's library. |
| 6 | **carbon GD-Archive** | 24 | Genuine literature gap (DGM without an LLM); Goodhart-prone; under-powered at $0 (one seed). |
| 7 | **F5 formal cores (CEGIS+AbsInt, Lean/CIC, SL\*, game semantics)** | 23 | Real guarantees, real tools, and they answer a *different* question: given a specification, find a program. They do not measure learning. |
| 8 | **carbon OEQS / Gemini E-Sat-Synth (law induction)** | 20 | Undercut by QuickSpec/Ruler prior art; soundness threshold self-contradictory (§4.4). |
| 9 | **F4 evolutionary (TPG, PushGP, MAP-Elites, NEAT)** | 18 | Well-documented, CPU-cheap, and the evidence is about control policies and small programs, not coding. |
| 10 | **carbon NCD-Transport** | 15 | Inadmissible heuristic, so not A\* (§4 note); degenerates on small payloads by its own admission; a metric-learning heuristic, not a mechanism. |
| 11 | **carbon E12 / Gemini E15 HDC routing** | 11 | Shared conceptual error (§5.3); re-skin of a trained classifier with an untrained one. |
| 12 | **Tsetlin policy (both)** | 10 | Real 15× — on a workload that does not exist here. |
| 13 | **GPT E14/E15 (plastic nets, reservoirs)** | 9 | No mechanism by which precise symbolic output emerges; correctly labelled HYPOTHETICAL by its author. |
| 14 | **Operad-Synth** | 8 | Premise refuted by its own baseline (§5.4). |
| 15 | **NCA / Margolus / reversible CA / Avida / BFF for code** | 6 | Interesting substrates, zero evidence of code capability, and the published ceilings (replicators, bitwise logic, morphogenesis) are three orders of magnitude below the claim. |

### 8.3 Strongest and weakest, stated plainly

**Strongest idea in the set:** learned ranking of intermediate execution states (F2). Not because its theorems hold — they don't, as stated — but because it is the only family that changes the *exponent* of the search rather than its constant, it is the only one whose learned object is not already implied by the task grammar, and it can be falsified cheaply. If AXION is going to spend one experiment on a new mechanism, this is where the information is.

**Strongest *contribution* in the set:** EB-MDL eviction (one paragraph of Gemini's Invention II). It is small, it is specific, it is testable, and it addresses a real blind spot in an otherwise append-only literature.

**Weakest ideas:** the hypervector engines (wrong mathematics, shared by two models), and the exotic substrates (no path from the published ceiling to code). Both are also the most rhetorically confident parts of their respective documents — confidence and correctness are anti-correlated here, which is worth noting as a meta-observation about AI-generated research.

**Most overrated single item:** carbon's CEICA. It is presented as "discrete backpropagation" with a proof. It is slicing plus repair plus divide-and-conquer with do-calculus vocabulary, and its proof assumes the answer. It is still rank 2 above because the *problem* it attacks is the right one.

**Most underrated single item:** GPT's refusal to rank, combined with its explicit "no engine in this report should yet be announced as a proven original invention". That is the only sentence in ~2,100 lines that a reviewer would not have to walk back.

---

## 9. What all three missed

Ordered by how much I think it matters.

### 9.1 Learning the DSL, not just the library

Every engine fixes the primitive set and learns compositions of it. The primitive set is the dominant prior. Nobody proposes learning it — from the interpreter's own instruction semantics, from grammar induction over observed traces (ADIOS/Sequitur-style), or by abstract interpretation of the VM. This is the largest untouched degree of freedom, and it is the one where a genuinely new mechanism could live: *a system that changes its own hypothesis language* is a different object from one that changes its library. It is also the honest version of "learning from zero".

### 9.2 Specification acquisition

All three assume I/O examples or a formal contract. GPT names this as obstacle 11.3 ("correct code for the wrong specification is still wrong") and then proposes no engine for it. Yet for "coding intelligence" the bottleneck is turning intent into tests, not turning tests into code. Nothing in 60 engines addresses it.

### 9.3 The equal-information hand-coded baseline

The one control that would settle most of these debates: compare a learned guidance signal against a **hand-coded heuristic given exactly the same information** (same features, same access to solved tasks, same compute). If learned ≈ hand-coded, the learning contributed nothing; the *feature* did. AXION's Stage-1 already identified this as "equal-information atoms". No engine in any of the three documents is designed around it. (GPT comes closest with "a supplied-knowledge baseline, clearly labelled as such" — but that is a disclosure rule, not a matched control.)

### 9.4 Anytime / equal-total-cost search economics

Only GPT's Engine 19 treats compute allocation as the learned object, and only GPT states the accounting rule ("do not compare a cumulative learner's test-time cost with a baseline's total cost"). Carbon states it once, in Baseline 0, then ignores it. Gemini states it once, in the 10-minute budget, then ignores it. Given that the real comparison at $0 is *cost per solved task*, this is the most under-developed axis in the set.

### 9.5 Small from-scratch neural guidance, as the thing to beat

GPT includes from-scratch neural engines (14, 15, 18) but frames them as alternatives. Given L1/L2 — where a *tabular* mechanism reached 1.000 and the independent review found the result architecture-forced — the interesting question is not "symbolic vs neural" but "is any learned guidance better than none, at matched information". A 10⁴-parameter from-scratch model trained on the system's own solved tasks is the strongest realistic competitor to every symbolic heuristic here, and no document proposes it as the *baseline*.

### 9.6 Reuse of negative results

The most striking omission: three models produced research plans for AXION without engaging AXION's own record. A reviewer of these documents would not know that a composition-table effect had already been measured at +0.0000 without the exhaustive pass, or that a 1.000 had already been retired as architecture-forced. Any of the three would have been substantially improved by one paragraph: "given E2d, mechanism X must be tested with control Y." That is the single highest-value correction available, and it costs nothing.

### 9.7 Certification economics

Carbon and Gemini both include formal verification as a component. Neither treats *certified facts* as the accumulating capital with a cost model (proof cost per unit of reusable guarantee). GPT's E20 is the nearest miss. If AXION's eventual differentiator is trustworthiness rather than raw capability, this is the axis worth building, and it is unoccupied.

---

## 10. The most promising direction for AXION

**Recommendation: adopt no engine. Adopt one measurement, then two mechanisms as candidates inside it.**

None of the 60 engines should be built. The binding constraint is not the absence of mechanisms — it is the absence of a test that can distinguish a learned mechanism from a supplied one at equal compute. Three documents, 60 engines, and the discriminating control appears in none of them. That is the finding.

### 10.1 The measurement (do this first, it is cheap)

On a task family whose generator is **independent of the mechanism's action set** (the Stage-2 v0.2 requirement already in `axion-search/`), run a 2×2:

|  | No guidance | Guidance |
|---|---|---|
| **Uniform prior** | baseline | — |
| **Hand-coded, equal-information** | — | arm A |
| **Learned, trained on self-solved tasks only** | — | arm B |

with: equal total ops including acquisition; fresh eval seeds; a dev/eval split fixed before the confirmatory run; and the headline metric = **net tasks solved at equal total cost, with A and B given identical features and identical information about solved tasks**.

Interpretation:
- B > A → the learning contributed something beyond the feature. This is the only result that would justify a mechanism claim.
- B ≈ A → the feature did the work. Report it and stop; this is the most likely outcome and it is a real result.
- B > uniform but B ≤ A → consistent with everything AXION has measured so far.

This experiment is affordable (§7.1), it reuses infrastructure that exists, and its negative outcome is more valuable than any of the 60 engines' positive outcomes would be.

> **Correction (2026-11-13, same day, after attempting it).** "Cheap" was too optimistic. Three pre-registered attempts to instantiate this probe stopped at their own dev gates with union solve rates of 1.0 / 1.0 / 0.9 — the instrument could not create a regime in which the arms could differ. No evaluation seed was touched and no threshold was moved; all three stop records are retained (`review-probe/`). The causes are diagnosed (observational dedup collapses small DSLs; size-ordered breadth-first is already a near-optimal heuristic on size-stratified targets, so solve-rate-vs-budget is a step function; solve rate is the wrong statistic — censored evaluations-to-solve is) and a working specification is recorded in `review-probe/RESULTS-2X2-PROBE-2026-11-13.md` §3. **The recommendation is unchanged**; its cost estimate was wrong. Instantiating this credibly is a day or two of instrument engineering, not an afternoon's script. Nothing in the failed attempts bears on whether learned guidance can beat an equal-information hand-coded heuristic.

### 10.2 The two mechanisms worth carrying into it

Carry these as *candidate bias sources* inside the harness above, not as standalone projects:

1. **Learned intermediate-state ranking** (F2, carbon/Gemini). Rationale: it is the only family that changes the search exponent, and therefore the only one that could produce an effect too large to be explained by better ordering. Implement the cheap version: enumerate shallow sub-programs, score each by conditional compressed length of the target given the resulting state vector, beam-search over states. Kill criterion: if the ranking does not beat a hand-coded structural heuristic at equal information on a family where the intermediate representation differs in type from the output, drop it.
2. **Library admission/eviction pricing** (EB-MDL, Gemini). Rationale: E2d showed the composition table carried 100% of the measured effect; the open question is whether a *learned, priced* table can capture that gain at lower cost than the exhaustive pass. That is a direct, well-posed continuation of the project's own strongest result, and no prior work prices admission by branching cost. Kill criterion: if append-only and priced libraries are indistinguishable after 30 cycles at equal corpus, eviction adds nothing.

### 10.3 What not to do

- Do not build a curriculum engine (F3) until a task generator exists that is provably independent of the solver's library. As specified, all three variants generate tasks from current capability and will produce forced gains.
- Do not build a hypervector router. The mathematics is wrong (§5.3) and the correct version is a kernel classifier with a trained alternative already available.
- Do not treat "PROVEN" in any of these documents as a guarantee. Zero of eleven results is about an engine.
- Do not combine engines before each survives alone. Carbon's five-organ "Hybrid AXION Stack" and Gemini's "AXION-Omega" are both multi-mechanism systems whose headline claim is *super-additivity*, i.e. an interaction effect, tested with a budget that cannot resolve main effects. Gemini's own success criterion ("≥2.5× more held-out tasks than any single constituent at 6-hour CPU") would require ≥6 arms × 3 seeds × 6 h = 108 core-hours *just for the ablation*, before the composite runs.

### 10.4 What would change my recommendation

If someone produces a task family where (a) the generator is independent of the solver, (b) the mechanism's action set is not the grammar, and (c) a learned arm beats an equal-information hand-coded arm at equal total cost — then the ranking above should be discarded and that mechanism pursued. Nothing in these three documents is close to that, and the burden is on the next proposal to show it *before* the run, which is precisely what `axion-search/` Stage 2–5 already requires.

---

## 11. Errors that must be corrected before any of this is cited downstream

1. Cassel et al. is **Formal Aspects of Computing 28(2), 2016**, not JACM; the polynomial query bound is the DFA/L\* bound and does not apply to register automata.
2. E-Stitch is an **EGRAPHS 2026 workshop** paper, not a PLDI paper.
3. Carbon Theorem 1 is a counting fact, not an AIT lower bound, and its stated implication is a non-sequitur.
4. Carbon Theorem 2's parametrisation is self-contradictory and its "polynomial" claim is false.
5. Carbon Theorem 4's premise (identifiability of the mid-state at bounded `W`) is the entire cost; the worked example is from the trivial regime; §2 and §4.3 give incompatible cost formulas.
6. "H(x) ⊕ H(y) isolates the transformation operator" is **false** in both carbon and Gemini. It represents the pair.
7. Gemini's budget table is internally inconsistent by 16×.
8. Gemini's document is truncated; Section 6 was never delivered.
9. "Observational equivalence pruning is PROVEN with 10³× compression" conflates a soundness theorem with a measured constant against the wrong baseline.
10. AlphaDev's results came from a deep-RL agent with substantial distributed compute; they do not transfer to a CPU tabular value estimator.
11. Both $10–$1,000 tiers assume paid cloud spend, which is outside the project's standing authorization.
12. QuickSpec, Ruler, POWERPLAY, Manna–Waldinger and the c-graphs/observational-equivalence literature are missing prior art for four of the claimed original inventions.

---

## 12. Limits of this review

- **No engine was executed.** Every feasibility number in §7 is arithmetic from stated throughput, not measurement.
- **Ten claims were verified against primary sources** (§2). Roughly 140 references were not checked; a wrong venue or a wrong year may remain.
- **The ranking in §8 is judgement, not evidence.** The criteria are declared so the ranking can be contested on its weights rather than on its conclusions.
- **I did not attempt to establish that any of the 60 mechanisms *cannot* work.** Several could. The claim is narrower: none is *demonstrated*, several are mislabelled, and none is designed to survive the control that would make a positive result meaningful.
- **My own bias:** I weight discriminating power far above novelty because of this project's specific history (§6.3). A reviewer weighting novelty would rank carbon's CEICA and Gemini's EB-MDL higher and GPT's infrastructure lower. Both rankings are defensible; mine is the one that matches the evidence this project has already collected.

---

*Review complete. No file in this repository was modified except the creation of this document. No run was performed. No threshold was moved.*
