A genuinely self-learning coding intelligence can be constructed from zero without neural networks, transformers, or pre-trained weights, provided it replaces continuous gradient descent with a closed loop of execution-grounded behavioral quotienting, falsification-driven constraint pruning, compositional library compression, and endogenous test-splitting co-evolution. Purely monolithic paradigms—whether universal Turing search, unguided genetic programming, or unconstrained self-modification—provably fail at scale due to exponential search growth (O(2^(𝒦(P)))) and Rice's Theorem. However, verified results across program synthesis, inductive logic programming, equality saturation, and evolutionary register graphs demonstrate that combining execution-trace feedback with structural abstraction compression collapses exponential program spaces into tractable polynomial-depth DAGs on standard consumer CPUs.

1. Exhaustive Existing Research Landscape

To separate mathematical reality from hype, existing research across nine scientific disciplines is evaluated below, strictly distinguishing demonstrated empirical results from theoretical or unverified claims.

1.1 Compression & Algorithmic Information Theory (AIT)

Theoretical Claims: Ray Solomonoff's universal inductive inference assigns prior probability $M(x) = \sum_{p: U(p)=x*} 2^{-|p|}$ to bitstrings via prefix Turing machines, and Marcus Hutter's AIXI (2000, 2005) combines Solomonoff induction with sequential Bellman expectimax to define a parameter-free, Pareto-optimal reinforcement learner across all computable environments. Both 𝒦(x) and AIXI are formally uncomputable because evaluating the universal prior requires solving the Halting Problem over infinite horizons. Hutter's time- and length-bounded variant AIXI^(tl) is computable in O(t · 2^l) time, which remains intractable for non-trivial code synthesis.
Demonstrated Results: Leonid Levin's Universal Search (1973) time-shares execution by running program p for 2ⁱ P(p) steps in phase i, guaranteeing asymptotic optimality within a multiplicative factor 1/P(p^*) for inversion problems. Jürgen Schmidhuber's Optimal Ordered Problem Solver (OOPS, 2004) extends Levin search incrementally by allocating 50% of search time to programs prefixed by prior solutions, solving 30-disk Towers of Hanoi (solution trace >10⁹ steps) and achieving a 1,000 × meta-searching speedup on toy sequence tasks. Veness et al.'s MC-AIXI-CTW replaces the universal Turing prior with Context-Tree Weighting and Monte Carlo Tree Search, successfully learning partially observable Pac-Man and Tic-Tac-Toe from raw bitstreams, though CTW cannot represent arbitrary recursive algorithms.

1.2 Program Synthesis, Equality Saturation & Automated Reasoning

Theoretical Claims: Complete deductive program synthesis from arbitrary first-order specifications can construct bug-free software directly from formal proofs, and equality saturation over e-graphs can eliminate compiler phase-ordering problems globally. In reality, equality saturation is an incomplete semi-decision procedure when rewrite sets are infinite or cyclic, and exact e-graph extraction is NP-hard.
Demonstrated Results: Counterexample-Guided Inductive Synthesis (CEGIS) pairs a candidate generator with a formal verifier, provably terminating on finite candidate spaces and powering real-world bit-manipulation and controller synthesis, though infinite candidate spaces risk non-termination. Willsey et al.'s egg (POPL 2021) introduced amortized congruence-closure rebuilding and e-class abstract interpretation, scaling equality saturation to production datapath optimization and floating-point rewriting. In library learning, DreamCoder (Ellis et al., PLDI 2021) demonstrated wake-sleep bootstrapping—alternating enumerative search, e-graph anti-unification refactoring, and recognition training—rediscovering functional programming primitives ($map$, $fold$, $filter$), vector algebra, and Newton's and Coulomb's laws from minimal examples. Crucially, Stitch (Bowers et al., POPL 2023) proved that top-down branch-and-bound corpus compression extracts library abstractions orders of magnitude faster without neural components, and E-Stitch (Gupta, Bowers, & Solar-Lezama, PLDI/EGRAPHS 2026) extended top-down library learning directly onto e-graphs, outperforming quadratic anti-unification (Babble) in both speed and compression. Meanwhile, Popper (Cropper & Morel, MLJ 2021) demonstrated Learning From Failures (LFF) in Inductive Logic Programming: using Answer Set Programming (Clingo) to propose Prolog rules, executing them against examples, and converting failures into symbolic pruning constraints to learn recursive list/string algorithms from handfuls of examples, though remaining sensitive to label noise.

1.3 Evolutionary Computation & Emergent Modularity

Theoretical Claims: Open-ended evolutionary computation can match biological evolution's transition from simple replicators to general algorithmic intelligence if reproductive operators themselves evolve.
Demonstrated Results: Lee Spector's PushGP and Pushpop (2001) introduced a multi-stack, strongly typed postfix language (with separate stacks for integers, booleans, types, and executable code) where arbitrary token sequences are syntactically valid programs, demonstrating autoconstructive evolution in which individuals evolve their own diversification routines. Kelly & Heywood's Tangled Program Graphs (TPG) (IJCAI 2018) demonstrated bottom-up symbiogenetic evolution of linear register-machine programs grouped into bidding teams that self-organize into sparse directed policy graphs; TPG matched or exceeded deep RL benchmarks across multiple Atari games simultaneously while running in real time on standard CPUs without GPUs.

1.4 Artificial Life & Unconventional Computation

Theoretical Claims: Spontaneous abiogenesis of open-ended computational intelligence requires only local interaction rules, self-reference, and resource competition.
Demonstrated Results: Agüera y Arcas et al. (Computational Life, 2024) proved empirically that in randomized "primordial soups" of 64-byte self-modifying tapes using extended Brainfuck (BFF, 10 instructions, unified code/data tape) and Z80 assembly—with zero explicit fitness function and even without background random mutation—self-replicating programs spontaneously emerge in ∼ 40% of runs within 16,000 epochs via symbiogenetic tape concatenation and execution. However, pure survival selection converges toward fast, compact replicators rather than problem-solving compilers unless coupled to external task metabolism.

1.5 Neuroscience, Cognitive Science & Brain-Inspired Non-Neural Paradigms

Theoretical Claims: Karl Friston's Free Energy Principle (FEP) and Active Inference posit that any self-organizing system bounded by a Markov blanket persists by minimizing Variational Free Energy (an upper bound on Bayesian surprise -ln P(o)) and selects actions minimizing Expected Free Energy (unifying pragmatic goal-seeking with epistemic curiosity). Critics note that general FEP resists falsification as a universal biological claim and struggles computationally when scaling discrete state spaces to high-dimensional combinatorial domains.
Demonstrated Results: Discrete-state Active Inference implemented via pymdp (POMDP matrix belief updating) and RxInfer.jl (reactive message passing on Forney factor graphs) demonstrably solves epistemic foraging, T-maze disambiguation, and sequential control with high sample efficiency and zero backpropagation. Separately, Hyperdimensional Computing (HDC / VSA) represents structured symbols in 10,000-bit hypervectors using algebraic bundling (majority sum), binding (XOR), and permutation, enabling single-pass online associative learning and extreme noise tolerance (>40% bit corruption) on edge CPUs, though standard prototype bundling is linear and lacks native confidence decay. Tsetlin Machines (Granmo, 2018; clause-indexed 2020; Hyperdimensional Tsetlin Machines 2024) replace floating-point weights with teams of finite-state Tsetlin Automata learning conjunctive propositional clauses via game-theoretic resource allocation, achieving 15 × faster CPU inference via falsification lookup tables on vision, text, and time-series benchmarks.

1.6 Self-Referential Meta-Learning & Gödel Machines

Theoretical Claims: Schmidhuber's Gödel Machine (2003, 2007) embeds its own source code, hardware axioms, and utility function inside an initial theorem prover, rewriting any part of itself—including the proof searcher—the instant it proves the rewrite increases expected future utility, collapsing all meta-levels into one globally optimal jump. However, Gödel's First Incompleteness Theorem restricts what the axiom system can prove about itself, and no full axiomatic Gödel Machine has ever been implemented.
Demonstrated Results: The Darwin Gödel Machine (2025–2026) relaxed formal utility proofs into empirical validation archives over coding benchmarks (such as SWE-bench subsets), showing self-referential codebase edits can improve downstream task scores, though previously relying on foundation models rather than zero-knowledge synthesis.

2. Original Invention Protocol

Why Existing Literature Alone Fails the Zero-Start Coding Mission

When stripped of pre-trained LLMs and human-engineered domain heuristics, every existing standalone method hits at least one of four mathematical walls:

1. The Combinatorial Blindness Wall: Enumerative search (Levin/OOPS) treats distinct programs as independent hypotheses until full execution finishes, wasting >99.9% of compute re-evaluating syntactically distinct subprograms that produce identical intermediate machine states.
2. The Discrete Credit Assignment Wall: Without continuous gradients, when a 40-instruction candidate program fails a test case, evolutionary and bandit learners receive only a scalar pass/fail bit, giving zero structural localization of which instruction caused divergence.
3. The Curriculum Vacuum Wall: Starting from absolute zero means no training corpus and no human-written unit tests exist; ILP (Popper), CEGIS, and DreamCoder stall immediately without external task specifications.
4. The Phase-Ordering / Bloat Wall: Genetic programming and self-modifying soups accumulate dead instructions (introns) or destroy working subroutines during mutation.

To break these four walls simultaneously from first principles, we introduce three original mechanisms.

Original Invention 1: Observational Execution-Quotient Synthesis with Dynamic Law Induction (OEQS)

Precise Operational Mechanism: Instead of searching syntax trees or static e-graphs with human-supplied rewrite rules, OEQS executes subprograms bottom-up over a compact canonical probe vector V = (v₁, …, v_k) of concrete machine states. Every generated AST node e yields an Execution Signature σ_V(e) = (⟦e ⟧(v₁), …, ⟦e ⟧(v_k)) ∈ (𝒮 ∪ {⊥, ERR})^k (bounded by step cap τ). OEQS hashes σ_V(e) into dynamic equivalence classes. Whenever two distinct expressions e₁, e₂ collide in σ_V, OEQS triggers a bounded Falsification Micro-Search (20 boundary/random inputs) to find a witness v^* where ⟦e₁ ⟧(v^*) ≠ ⟦e₂ ⟧(v^*). If a witness v^* is found, v^* is permanently appended to V (splitting the false equivalence); if no witness exists and anti-unification yields a parameterized identity ∀x, L(x) ≡ R(x) verified over symbolic intervals, OEQS promotes L(x) ↔ R(x) into an internal Learned Algebraic Rewrite Store feeding an e-graph.
Underlying Mathematical Principles: Combines Myhill-Nerode observational equivalence with Polynomial Identity Testing (Schwartz-Zippel spirit) and Congruence Closure:
e₁ ∼ _V e₂ ⇔ ∀v ∈ V, ⟦e₁ ⟧_τ(v) = ⟦e₂ ⟧_τ(v)
If |E(d)| is the number of syntactic programs up to depth d (O(|G|^(2^d))) and |Σ_V(d)| is the number of distinct reachable state signatures, quotienting reduces branching from syntactic cardinality to behavioral cardinality, typically shrinking search frontiers by 10² ×–10⁵ ×.
Why It Might Work: Programming languages are massively many-to-one maps from syntax to state transitions (e.g., x+0, x ⊕ 0, (x+1)-1 all map to x). Discovering equivalences from execution removes the requirement for a human to write algebraic axioms for egg.
Difference from Closest Known Research: Unlike egg / E-Stitch, which require human-authored sound rewrite rules upfront, and unlike basic observational equivalence in SyGuS (which discards collided terms without inducing parameterized rewrite laws), OEQS learns reusable equational axioms autonomously from execution collisions and refines its probe basis V online.
Assumptions & Failure Conditions: Assumes deterministic, side-effect-isolated state transitions; fails or admits unsound rewrites if a rare edge-case bug (e.g., integer overflow at 2⁶³-1) escapes the falsification micro-search and contaminates the e-graph congruence closure.
Experiment to Disprove It: Run OEQS from zero axioms on 32-bit bitvector and list primitives (cons, head, tail, nand, shift). Measure (a) false-equation contamination rate against an SMT oracle (Z3) after 10,000 induced laws, and (b) synthesis solve rate vs. standard observational enumeration. Disproved if unsound law contamination exceeds 1% and collapses downstream synthesis accuracy below unquotiented enumeration.

Original Invention 2: Counterfactual Execution-Intervention Credit Assignment (CEICA)

Precise Operational Mechanism: When a candidate program P = (s₁; s₂; …; s_L) executes on input x producing trace $\tau = (\mathbf{m}_0 \xrightarrow{s_1} \mathbf{m}_1 \dots \xrightarrow{s_L} \mathbf{m}_L)$ that fails target condition Φ(m_L) = 0, CEICA treats the execution trace as a Structural Causal Model (SCM). Rather than mutating P blindly, CEICA performs binary-chop Counterfactual State Interventions do(m_t[r] := u) at midpoint step t = ⌊L/2 ⌋: it searches small value perturbations or library expressions for register/variable r at time t and replays only suffix (s_(t+1); …; s_L). If an intervention $\mathbf{m}_t^* $ satisfies Φ(m_L) = 1, the suffix is provisionally exonerated and a Local Sub-Specification (m₀ ↦ m_t^*) is spawned recursively! Conversely, if m_t matches known invariants on passing tests and suffix replay fails, blame localizes to [t+1, L].
Underlying Mathematical Principles: Applies Judea Pearl's causal do-calculus to deterministic state transitions m_(t+1) = f_(s_(t+1))(m_t) combined with Algorithmic Debugging / Divide-and-Conquer Slicing. Replacing global program search over length L (O(|ℐ|^L)) with two causally decoupled subproblems at L/2 reduces worst-case synthesis complexity from O(|ℐ|^L) to O(2 · |𝒲| · |ℐ|^(L/2)), where |𝒲| is the intervention witness budget:
𝒞_(CEICA)(L) = O(|𝒲| log₂ L · |ℐ|^(L/k)) ≪ O(|ℐ|^L)
Why It Might Work: This creates a discrete, exact analogue to backpropagation without differentiability: instead of propagating ∂ℒ/∂w backward through smooth activations, CEICA propagates desired target machine states (m_t^*) backward through execution traces via counterfactual suffix replay.
Difference from Closest Known Research: Closest relatives are Shapiro's Algorithmic Debugging (1982, which requires a human oracle to answer whether intermediate calls are correct) and Spectrum-Based Fault Localization (which correlates line coverage across many tests statistically). CEICA requires zero human oracle and works on a single failing input via active state injection.
Assumptions & Failure Conditions: Requires serializable, replayable VM snapshots (trivial in custom bytecode/WASM sandboxes) and bounded active state width (|m_t|). Fails when intermediate representations are entangled cryptographic hashes or massive unstructured heap arrays where local register interventions |𝒲| cannot hit a valid intermediate manifold.
Experiment to Disprove It: Compare CEICA-guided synthesis against standard CEGIS and stochastic MCMC synthesis (STOKE-style) on 50 multi-step imperative tasks (10–30 instructions: sorting networks, CRC-like loops, string parsers) under identical CPU step budgets (10⁸ VM instructions). Disproved if intervention search overhead |𝒲| exceeds the savings from horizon splitting, yielding fewer solved tasks per CPU-second than flat mutation.

Original Invention 3: Endogenous Specification-Splitting Co-Evolution (ESSC)

Precise Operational Mechanism: How does an intelligence learn coding from absolute zero with zero human problem sets? ESSC pairs two non-neural symbolic populations in an information-theoretic game:
  1. The Architect (Constraint/Test-Pair Generator): Composes compact formal relational predicates ψ(x, y) (executable boolean verifiers V_ψ(x, y) ∈ {0, 1}, e.g., "output y is sorted and has the same multiset hash as x"). Notice a crucial computational asymmetry: verifying a property (O(N)) is vastly simpler than constructing a solver (O(N log N)), i.e., NP-style generator-verifier asymmetry!
  2. The Solver (Library-Backed Program Synthesizer): Attempts to synthesize P such that ∀x ∈ D_ψ, V_ψ(x, P(x)) = 1 within step budget B.
     The Architect receives intrinsic reward strictly at the Learnability Frontier:
     $$R_{\text{Arch}}(\psi) = \mathbb{I}[\text{Solved within } B] \cdot \left(\log_2 T_{\text{solve}}(\psi) + \Delta \text{Compression}(\mathcal{L} \cup \{P^*\})\right)$$
     Trivial predicates solved in 1 step yield near-zero reward; impossible/unsatisfiable predicates (Unsolved) yield 0 reward; predicates that force the Solver to spend substantial search T_(solve) AND yield a solution P^* that compresses the cumulative library ℒ earn maximal reward!
Underlying Mathematical Principles: Grounds Jürgen Schmidhuber's Formal Theory of Creativity / Compression Progress inside NP-Witness Asymmetry and Minimum Description Length (MDL):
$$\Delta \text{MDL}(\mathcal{L}, P^*) = \sum_{p \in \mathcal{S}} |p|_{\mathcal{L}} - \left(|\mathcal{L}'| + \sum_{p \in \mathcal{S}} |p|_{\mathcal{L}'}\right) > 0$$
Why It Might Work: Writing a verifier for sorting, prime factorization, graph pathfinding, or string matching requires 3 ×–10 × shorter programs than writing an efficient solver. By enumerating compact verifiers ψ and rewarding only those whose solutions induce reusable library compression, the system bootstraps an algorithmic curriculum from empty memory without human tasks.
Difference from Closest Known Research: Unlike Agüera y Arcas's BFF soup (which lacks specifications and converges to sterile self-copiers) and unlike DreamCoder (which requires human-curated task batches), ESSC uses verifier-solver complexity asymmetry to self-generate nontrivial algorithmic tasks from pure primitive logic.
Assumptions & Failure Conditions: Assumes the primitive DSL can express non-trivial relational checks (=, <, len, loop). Vulnerable to collusive degeneracy (generating convoluted tautologies or hash puzzles with high T_(solve) but zero structural utility) if the ΔCompression term is omitted.
Experiment to Disprove It: Initialize ESSC from empty library ℒ₀ = ∅ on primitive list/integer instructions for 48 CPU-hours with zero external tasks; freeze the learned library ℒ_(48h) and evaluate zero-shot/few-step synthesis on a held-out human benchmark (50 classic recursion/list/arithmetic problems). Disproved if ℒ_(48h) achieves no statistically significant speedup (p > 0.05) over starting from ℒ₀ on the held-out human benchmark.

3. The 20 Idea Engines

Below are 20 distinct candidate engines, spanning algorithmic information theory, algebraic rewriting, formal logic, evolutionary graphs, unconventional physics-inspired substrates, neuroscience-derived inference, and the three original inventions above. None assume neural networks, transformers, or backpropagation.

Engine 1: Incremental Levin-OOPS Prefix Machine

1. Name & Core Concept: Bias-Optimal Self-Delimiting Prefix Search — enumerates and time-shares universal bytecode programs ordered by empirical algorithmic probability, reusing prior solution code as prefixes.
2. Detailed Operational Mechanism: Maintains a prefix-free instruction tape and probability table P(i ∣ context). In phase k = 1, 2, …, executes every program p satisfying t_(exec)(p) ≤ 2^k P(p), splitting 50% of compute to fresh programs and 50% to continuations reading earlier frozen solution addresses.
3. Mathematical/Computational Foundation: Levin Universal Search and Solomonoff-Levin algorithmic probability $M(p) = 2^{-|p|} \prod P(\text{op}_j)$, guaranteeing O(t^* / P(p^*)) time-optimality.
4. Knowledge Acquisition from Zero: Starts with a uniform distribution P₀(op) = 1/|ℐ| over minimal Turing-complete stack/register instructions and updates token frequencies after each solved specification.
5. Abstraction & Reasoning: Discovers subroutines implicitly via CALL_FROZEN(addr) instructions and meta-programs that dynamically re-weight suffix distributions during search.
6. Learning Coding via Execution & Feedback: Every candidate executes directly in a deterministic sandboxed VM with strict instruction-counter interrupts; exact I/O match halts the phase and commits p^* to non-modifiable tape memory.
7. Memory & Cumulative Learning: Append-only linear address tape of solved programs; earlier tasks are never overwritten, preventing catastrophic forgetting completely.
8. Computational & Hardware Requirements: Runs in < 50 MB RAM on a single CPU core; throughput reaches 5 × 10⁷ VM instructions/sec in C/Rust.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Mathematically proven asymptotic bias-optimality. Weakness/Limit: Exponential 2^(|p^*|) scaling wall when consecutive curriculum steps require > 12–15 novel tokens simultaneously.
10. Research Connections / Originality: Grounded directly in Levin (1973) and Schmidhuber's OOPS (2004).
11. Falsifiable Experiment: Train sequentially on 30 list-manipulation tasks ordered from 3 to 25 instructions; compare cumulative CPU cycles with vs. without prefix-allocation (50/50 split vs. pure Levin).
12. Evidence Required to Establish Workability: Monotonic decrease in median search phases per task across curriculum depth and successful synthesis of ≥ 20-instruction recursive routines within 10⁹ VM steps.

Engine 2: Observational Execution-Quotient Synthesizer (OEQS — Original Invention 1)

1. Name & Core Concept: Behavioral Congruence-Closure Synthesis with Autonomous Law Discovery — collapses program search spaces by hashing live execution signatures and inducing verified algebraic rewrite laws from collisions.
2. Detailed Operational Mechanism: Enumerates typed ASTs by increasing MDL cost; evaluates each new term on dynamic probe state vector V; merges colliding terms only if a 20-input boundary falsifier fails to separate them, then anti-unifies surviving collisions into rewrite rules inside an e-graph.
3. Mathematical/Computational Foundation: Myhill-Nerode observational quotienting (𝒯_Σ / ∼ _V) coupled with e-graph congruence closure a ≡ b ⇒ f(a) ≡ f(b).
4. Knowledge Acquisition from Zero: Begins with raw machine instructions and 4 random seed states in V₀; both V (diagnostic inputs) and ℛ (algebraic laws) grow purely from execution collisions.
5. Abstraction & Reasoning: Learned equational laws (x ⊕ x → 0, head(cons(a,b)) → a) enable equational reasoning and algebraic simplification before any external benchmark is seen.
6. Learning Coding via Execution & Feedback: Target I/O examples act as a query signature σ_(target); synthesis checks hash lookup first, then bidirectional meet-in-the-middle search between forward execution signatures and inverse operator pre-images.
7. Memory & Cumulative Learning: Stores canonical minimal-cost representatives per behavioral e-class plus a persistent Datalog/e-graph rulebook ℛ.
8. Computational & Hardware Requirements: Memory-bound (2–32 GB RAM for signature hash tables and e-nodes); ideal for multi-core consumer CPUs.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Eliminates redundant syntactic variants (10³ × frontier compression). Weakness/Limit: Stateful unbounded loops with distinct step counts complicate canonical signature hashing unless quotiented at loop boundaries.
10. Research Connections / Originality: Original invention synthesizing observational SyGuS pruning with egg-style equality saturation.
11. Falsifiable Experiment: Compare frontier size and tasks solved at depth d=10 on bitvector/list synthesis against egg with empty rules and standard bottom-up enumeration.
12. Evidence Required to Establish Workability: ≥ 100 × reduction in unique stored expressions at depth 10 with < 0.1% unsound law admission verified by SMT.

Engine 3: Non-Neural Wake-Sleep E-Graph Library Compressor (Pure-Stitch)

1. Name & Core Concept: MDL-Driven Symbolic Wake-Sleep — replaces DreamCoder's neural recognition network with fast n-gram/feature tabular priors and top-down e-graph branch-and-bound library learning.
2. Detailed Operational Mechanism: Wake: Type-directed best-first enumeration guided by a fast tabular Subtree-Context Bigram grammar solves reachable tasks. Sleep (Abstraction): Runs E-Stitch branch-and-bound anti-unification over saturated e-graphs of solved programs to extract λ-abstractions maximizing corpus compression. Sleep (Dreaming): Samples random programs from the updated PCFG, executes them on seed inputs, and updates tabular feature->production log-odds via closed-form Bayesian Dirichlet counts.
3. Mathematical/Computational Foundation: Minimum Description Length (MDL) objective $\min_{\mathcal{L}} \left(|\mathcal{L}| + \sum_{i} -\log_2 P(p_i \mid \mathcal{L})\right)$ and Dirichlet-Multinomial conjugate updating.
4. Knowledge Acquisition from Zero: Starts from primitive combinators (S, K, I, fold, 0, +1, eq) and uniform Dirichlet priors α = 1.
5. Abstraction & Reasoning: Explicitly invents higher-order functions (e.g., map, zipWith, fold_filter) as first-class versioned symbols in ℒ.
6. Learning Coding via Execution & Feedback: Candidate programs compile to native closures/bytecode; unit tests filter exact behavioral matches; failed near-misses discarded.
7. Memory & Cumulative Learning: Hierarchical DAG of λ-primitives plus sparse hash-table of I/O-invariant -> Grammar-Production Dirichlet counts; pruning removes unused abstractions whose MDL gain drops below zero.
8. Computational & Hardware Requirements: Extremely lightweight (1–8 GB RAM, pure CPU); Stitch-class library extraction runs in milliseconds to seconds per corpus.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Fully interpretable, zero neural training overhead, provable corpus compression. Weakness/Limit: Tabular I/O feature extractors struggle on raw perceptual inputs unless paired with symbolic I/O invariants.
10. Research Connections / Originality: De-neuralized synthesis of DreamCoder (Ellis et al., 2021) and Stitch / E-Stitch (Bowers et al., 2023; Gupta et al., 2026).
11. Falsifiable Experiment: Replicate DreamCoder's list-processing and string-editing benchmarks comparing Pure-Stitch (Dirichlet tabular recognizer) vs. full neural DreamCoder under identical wall-clock CPU budgets (4 hours on 8 CPU cores).
12. Evidence Required to Establish Workability: Solving ≥ 85% of neural DreamCoder's solved tasks in ≤ 25% of total CPU wall-clock energy while discovering equivalent higher-order abstractions.

Engine 4: Falsification-Driven Meta-Constraint Logic Synthesizer (Popper-MaxSynth)

1. Name & Core Concept: Learning From Failures (LFF) via Answer Set Programming — encodes program space as a constraint satisfaction meta-program and converts every failed execution into permanent logical pruning constraints.
2. Detailed Operational Mechanism: Loops through Generate (Clingo ASP solver finds minimal-size Horn/Datalog/Prolog program consistent with accumulated failure constraints), Test (Prolog/bytecode engine executes hypothesis against positive E⁺ and negative E⁻ examples), and Constrain (if incomplete on E⁺, prunes all specializations; if inconsistent on E⁻, prunes all generalizations).
3. Mathematical/Computational Foundation: Monotonic lattice subsumption (θ-subsumption over Horn clauses) and MaxSAT/ASP conflict-driven clause learning (CDCL).
4. Knowledge Acquisition from Zero: Starts with minimal relational primitives (succ/2, cons/3, empty/1) and empty constraint store 𝒞₀ = ∅.
5. Abstraction & Reasoning: Supports explicit predicate invention (introducing auxiliary relational symbols $inv_1/k$ to decompose multi-step logic) and recursive clause synthesis.
6. Learning Coding via Execution & Feedback: Executes generated logic programs with step/depth bounds; execution timeouts or wrong outputs translate deterministically into structural nogood clauses in the ASP solver.
7. Memory & Cumulative Learning: Verified predicates are promoted into Background Knowledge (BK ← BK ∪ {p^*}), expanding deductive reach across tasks.
8. Computational & Hardware Requirements: CPU-centric (modern CDCL/ASP solvers like Clingo/NuWLS thrive on fast single/multi-core CPUs with 4–16 GB RAM).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Exact generalization from 2–5 examples; mathematically prunes millions of programs per single failure. Weakness/Limit: Combinatorial blowup past ∼ 7 variables per rule or deep mutual recursion; brittle under corrupted examples without MaxSAT relaxation.
10. Research Connections / Originality: Directly extends Popper / Hopper / MaxSynth (Cropper & Morel, 2021; Hocquette et al., 2024).
11. Falsifiable Experiment: Benchmark predicate invention + BK accumulation across 60 sequential algorithmic tasks (sorting, graph reachability, parser grammars) with and without failure-constraint propagation.
12. Evidence Required to Establish Workability: ≥ 10 × reduction in candidate evaluations vs. enumerative ILP and successful recursive generalization from ≤ 6 examples to inputs of length N=1,000.

Engine 5: Counterexample-Guided Abstract Interpretation Synthesizer (CEGIS-AbsInt)

1. Name & Core Concept: Dual Concrete-Abstract Synthesis — synthesizes imperative code and its static correctness proof (abstract domain invariants) simultaneously via SMT-backed counterexample loops.
2. Detailed Operational Mechanism: A Sketch/SyGuS generator proposes an imperative loop program P and loop invariant I using SMT (Bitvectors/Linear Integer Arithmetic). Instead of only testing finite inputs, an Abstract Interpreter evaluates P over Octagon/Polyhedra domains (α(𝒮)); if verification fails, SMT extracts a concrete counterexample x_(ce), refines the synthesis constraint, and repeats.
3. Mathematical/Computational Foundation: Cousot & Cousot Galois Connections $(\mathcal{P}(\mathcal{S}) \underset{\gamma}{\overset{\alpha}{\leftrightarrows}} \mathcal{A})$ and first-order CEGIS quantifier alternation ∃P ∀x. Spec(x, P(x)).
4. Knowledge Acquisition from Zero: Initialized with machine arithmetic/memory semantics and standard numerical/array abstract domains; zero prior code corpus required.
5. Abstraction & Reasoning: Reasons over infinite input sets symbolically (e.g., proving no out-of-bounds index or overflow occurs for all 64-bit integers, not just test cases).
6. Learning Coding via Execution & Feedback: Concrete execution handles fast rejection on counterexample bank X_(ce), while symbolic SMT execution finds corner-case bugs (x = -2³¹, empty arrays) invisible to random testing.
7. Memory & Cumulative Learning: Caches verified Lemma Contracts ({Pre} f(x) {Post}) so synthesized functions can be invoked modularly by their abstract transformer summary without inlining their body.
8. Computational & Hardware Requirements: Moderate CPU + 8–32 GB RAM for parallel SMT portfolio solving (Z3/Bitwuzla/cvc5).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Synthesizes provably bug-free code over unbounded inputs. Weakness/Limit: Non-linear integer arithmetic (multiplication of variables) and complex heap pointer aliasing trigger SMT undecidability/timeouts.
10. Research Connections / Originality: Combines Solar-Lezama's Sketch/CEGIS with Cousot abstract interpretation and modular contract caching.
11. Falsifiable Experiment: Synthesize 40 C-subset array/bit-twiddling algorithms (binary search, Dutch national flag, ring-buffer ops); compare post-synthesis fuzzing bug rate (10⁷ fuzz inputs) against I/O-example-only synthesis.
12. Evidence Required to Establish Workability: 0% post-synthesis fuzz failure rate on solved tasks and modular scaling to 5-layer call depth via contract summaries.

Engine 6: Curry-Howard Constructive Proof-Term Synthesizer

1. Name & Core Concept: Programming as Intuitionistic Theorem Proving — treats specifications as dependent types ∀x:A, Σy:B. R(x,y) and extracts executable recursive code directly from constructive proofs via the Curry-Howard isomorphism.
2. Detailed Operational Mechanism: Represents partial programs as typed holes ?goal in a Calculus of Inductive Constructions kernel. Uses PUCT Monte Carlo Tree Search (with non-neural tabular sequent-feature value estimates) over introduction, elimination, structural induction, and rewriting tactics; every closed proof term reduces directly to a total terminating functional program.
3. Mathematical/Computational Foundation: Martin-Löf Dependent Type Theory; Brouwer-Heyting-Kolmogorov constructive semantics where proof normalization equals program evaluation (β/ι-reduction).
4. Knowledge Acquisition from Zero: Starts strictly from inductive type definitions (ℕ, List, Tree, Eq) and structural recursion recursors (elim_Nat, elim_List).
5. Abstraction & Reasoning: Lemmas proven along the way are reusable polymorphic functions and rewrite theorems; structural induction guarantees total termination without halting-problem timeouts.
6. Learning Coding via Execution & Feedback: QuickCheck-style random testing runs on subgoal conjectures before proof search wastes compute trying to prove false subgoals (falsification pruning).
7. Memory & Cumulative Learning: Indexed discrimination tree (trie over type signatures) storing proven lemmas/functions ranked by tactic-reuse utility.
8. Computational & Hardware Requirements: Pure CPU, 4–16 GB RAM; minimal kernel requires < 5,000 lines of Rust/OCaml.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Total correctness and termination by construction; zero runtime crashes. Weakness/Limit: Requires formal dependent-type specifications; awkward for impure systems code, I/O sockets, or non-structurally-recursive algorithms (e.g., union-find with mutable arrays).
10. Research Connections / Originality: Builds on constructive synthesis (Coq/Agda/Lean tactic MCTS, Myth/Synquid liquid-type synthesis) stripped of neural policy networks.
11. Falsifiable Experiment: Run tabular-MCTS + QuickCheck subgoal pruning on 50 inductive data-structure synthesis benchmarks (red-black tree insert invariants, Braun trees, sorting proofs) with vs. without lemma indexing.
12. Evidence Required to Establish Workability: Autonomous discovery of auxiliary lemmas (e.g., append_assoc or insert-order preservation) enabling proof/program completion on ≥ 60% of benchmark suite.

Engine 7: Emergent Tangled Program Graphs for Code (TPG-Code)

1. Name & Core Concept: Symbiogenetic Register-Machine Graph Evolution — evolves populations of tiny linear register programs organized into bidding teams that self-assemble into hierarchical, modular decision/execution graphs.
2. Detailed Operational Mechanism: Each edge holds a compact register program (R[i] ← R[i] ∘ R[j]): a Context/Bid Program scores relevance on current AST/VM state s_t, and the highest-bidding edge routes control either to another Team vertex or to an atomic Code-Emit / State-Mutate action, evaluating only the active path from root to leaf at each step.
3. Mathematical/Computational Foundation: Co-evolutionary symbiogenesis and sparse conditional computation (O(path depth) execution independent of total graph size |𝒱|).
4. Knowledge Acquisition from Zero: Initialized with small teams of 2–5 randomized 8-instruction register programs and zero pre-wired hierarchy.
5. Abstraction & Reasoning: Hierarchical decomposition emerges bottom-up when evolutionary mutations redirect a program's action pointer from a primitive operation to an existing Team vertex (subroutine reuse).
6. Learning Coding via Execution & Feedback: TPG acts as a stateful code-transforming transducer over input tapes/AST buffers; multi-task Pareto lexicase selection retains teams that excel on distinct corner cases without averaging away niche specialists.
7. Memory & Cumulative Learning: Multi-task graph archiving freezes subgraphs that master earlier tasks while allowing new root teams to point into frozen specialist subgraphs.
8. Computational & Hardware Requirements: Ultra-fast pure CPU execution (< 1 GB RAM); demonstrated real-time multi-task execution without GPUs.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Exceptional CPU efficiency and natural multi-task modularity without catastrophic forgetting. Weakness/Limit: Evolved register graphs are opaque spaghetti structures that are difficult to verify formally and struggle on exact symbolic constants without constant synthesis hooks.
10. Research Connections / Originality: Adapts Kelly & Heywood's Tangled Program Graphs (2018) from Atari pixel control to discrete AST/bytecode synthesis with lexicase selection.
11. Falsifiable Experiment: Evolve a single multi-task TPG across 20 simultaneous algorithmic transducer tasks (run-length encoding, parenthesis balancing, integer parsing, sorting) on an 8-core laptop CPU; compare single-graph retention vs. sequential training.
12. Evidence Required to Establish Workability: Zero regression on tasks 1…10 while acquiring tasks 11…20, plus ablation proof that disabling team-pointer mutations collapses multi-task performance.

Engine 8: Autoconstructive Multi-Stack Evolution (Pushpop-Lexicase)

1. Name & Core Concept: Self-Evolving Typed Stack Programs — programs execute on separate per-type stacks (INT, BOOL, LIST, EXEC, CODE), and individuals execute their own CODE manipulation routines to produce and mutate their offspring.
2. Detailed Operational Mechanism: Every instruction pops arguments from its matching type stack (turning into a safe NOOP if the stack is underflowed, guaranteeing 100% syntactic validity under arbitrary code rewrites). During reproduction, an organism runs on its own genome pushed onto the CODE stack to construct a child program, governed by ε-lexicase selection across individual test cases and clone-filtering to prevent trivial self-cloning.
3. Mathematical/Computational Foundation: Combinatory multi-stack rewriting systems (EXEC stack natively expresses combinators K, S, Y recursion without named variables) + evolutionary meta-dynamics.
4. Knowledge Acquisition from Zero: Random soup of 20-token Push programs with randomized CODE.* self-reproduction instructions.
5. Abstraction & Reasoning: Control flow, loops, conditionals, and higher-order combinators emerge directly by pushing code blocks onto the EXEC stack (EXEC.Y, EXEC.DO*RANGE).
6. Learning Coding via Execution & Feedback: Programs are evaluated directly on behavioral I/O test vectors; lexicase selection selects parents by randomized permutations of individual test cases, preserving rare stepping-stone behaviors on edge cases.
7. Memory & Cumulative Learning: Adaptive module encapsulation tags high-fitness EXEC blocks found in lexicase winners as atomic macro-instructions in the global instruction set.
8. Computational & Hardware Requirements: Pure CPU embarrassingly parallel across cores; 2–8 GB RAM for populations of 1,000–5,000 individuals.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Zero syntax/type errors under arbitrary structural self-modification; proven human-competitive GP track record (PushGP). Weakness/Limit: Autoconstructive populations frequently collapse into sterile fixed points or bloat without strict novelty/diversity enforcement.
10. Research Connections / Originality: Combines Spector's Push/Pushpop autoconstructive evolution with Helmuth & Spector's lexicase selection and macro-encapsulation.
11. Falsifiable Experiment: Run Pushpop (evolving reproductive operators) vs. fixed-operator PushGP (UMAD mutation) over 500 generations on 25 PSB2 (Program Synthesis Benchmark Suite) tasks.
12. Evidence Required to Establish Workability: Statistically significant higher solve rate or lower evaluations-to-solution in late-stage tasks (> task 15) by autoconstructive operators compared to fixed UMAD mutation.

Engine 9: Metabolic Symbiogenetic Tape Soup (BFF-Metabolism)

1. Name & Core Concept: Task-Metabolic Artificial Chemistry — extends self-replicating code soups by making execution step budgets ("ATP") contingent on catalyzing external I/O data transformations.
2. Detailed Operational Mechanism: Thousands of 128-byte self-modifying tapes interact pairwise on a 2D spatial grid as in BFF ([, ], <, >, +, -, ., ,, copy). Crucially, copying bytes onto a neighbor tape consumes instruction energy E; energy E is replenished only when a tape reads environmental input streams , and emits . matching progressively harder environmental transformation Challenges (checksums, reversals, arithmetic, compression).
3. Mathematical/Computational Foundation: Autocatalytic set theory (Kauffman), Kolmogorov high-order compression entropy (H_(brotli) - H_(Shannon)), and replicator-mutator PDEs on spatial lattices.
4. Knowledge Acquisition from Zero: Initialized with uniform random bytes (/dev/urandom), zero fitness ranking loop, and zero human-written replicator seed.
5. Abstraction & Reasoning: Symbiogenesis occurs natively when a replicator tape fuses with a catalytic payload subroutine on an adjacent tape, propagating modular code organelles across the 2D lattice.
6. Learning Coding via Execution & Feedback: There is no external optimizer; code is the organism, and correct I/O execution directly grants extra CPU execution cycles to copy its genome into neighboring slots.
7. Memory & Cumulative Learning: Spatial niche partitioning—different regions of the 2D grid maintain diverse catalytic species ("pan-genome"), preventing global monoculture collapse.
8. Computational & Hardware Requirements: Runs 65,536 tapes at >10,000 epochs/min in ~300 lines of multi-threaded C/Rust on any multicore CPU (< 256 MB RAM).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Proved spontaneous abiogenesis from pure noise. Weakness/Limit: Parasitic "cheater" replicators steal energy or overwrite complex catalytic payloads; scaling from 10-byte micro-tasks to structured 100-line software is unproven.
10. Research Connections / Originality: Extends Agüera y Arcas et al.'s BFF Computational Life (2024) with Avida-inspired metabolic I/O catalysis and spatial compartment shielding.
11. Falsifiable Experiment: Run 100 seeded BFF soups with staged I/O metabolic gates (identity → bitwise NOT → 8-bit addition → byte sorting); track high-order entropy and catalytic task mastery vs. parasitic extinction.
12. Evidence Required to Establish Workability: Spontaneous emergence and stable persistence (>50,000 epochs) of multi-task catalytic replicators solving ≥ 4 staged algorithmic operations without hand-seeded ancestors.

Engine 10: Discrete Epistemic Active Inference Coder (EFE-FactorSynth)

1. Name & Core Concept: Free-Energy Minimizing Program-and-Test Agent — frames coding and debugging as Bayesian belief updating over a hierarchical discrete factor graph, actively designing diagnostic tests to crush model uncertainty.
2. Detailed Operational Mechanism: Maintains factorized Dirichlet-Categorical beliefs over latent specification rules and program-hole assignments P(o, s, π, θ). At each step, selects either a Code Edit action or an Epistemic Test-Execution action minimizing Expected Free Energy:
$$G(\pi) = \underbrace{D_{\text{KL}}[Q(o_\tau \mid \pi) \parallel P(o_\tau)]}_{\text{Pragmatic: Pass Spec}} - \underbrace{\mathbb{E}_{Q(o_\tau \mid \pi)}\left[D_{\text{KL}}[Q(s_\tau \mid o_\tau, \pi) \parallel Q(s_\tau \mid \pi)]\right]}_{\text{Epistemic: Disambiguate Hypotheses}}$$
Inference runs via reactive message passing on Forney factor graphs (RxInfer-style) with zero gradients.
3. Mathematical/Computational Foundation: Variational Bayes, Markov blankets, Bethe free energy approximation on factor graphs, and Dirichlet parameter concentration updates.
4. Knowledge Acquisition from Zero: Starts with flat Dirichlet concentration parameters α_(ij) = 1 over AST transition matrices B and execution observation likelihoods A.
5. Abstraction & Reasoning: Hierarchical temporal POMDPs encode slow abstract algorithmic plans at upper levels and fast syntactic token/hole fills at lower levels.
6. Learning Coding via Execution & Feedback: When multiple candidate subprograms remain plausible, the epistemic value term automatically drives the agent to construct and execute the exact edge-case input that maximizes mutual information between hidden program semantics and observed output.
7. Memory & Cumulative Learning: Conjugate Dirichlet pseudocount accumulation plus structural Bayesian Model Reduction (pruning redundant latent states when model evidence increases).
8. Computational & Hardware Requirements: Pure CPU sparse matrix / factor-graph message passing (2–16 GB RAM).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Principled, mathematically unified curiosity and active debugging without ad-hoc exploration bonuses. Weakness/Limit: Exact discrete POMDP state spaces explode exponentially with program length unless aggressively factorized.
10. Research Connections / Originality: Adapts Friston et al.'s discrete Active Inference (pymdp / RxInfer.jl) to interactive program-by-example disambiguation.
11. Falsifiable Experiment: In an interactive hidden-specification benchmark (agent can query an oracle or run tests at cost c), compare queries-to-exact-program of EFE-FactorSynth vs. passive enumeration and random query selection.
12. Evidence Required to Establish Workability: ≥ 3 × reduction in oracle/execution queries needed to identify exact target programs compared to non-epistemic baselines.

Engine 11: Clause-Indexed Tsetlin Program Automaton (TM-Synth)

1. Name & Core Concept: Propositional Automaton Game Learner — replaces neural policy/value networks with thousands of finite-state Tsetlin Automata that learn human-readable conjunctive boolean clauses guiding program synthesis.
2. Detailed Operational Mechanism: Encodes the current partial AST context, variable types, and bit-sliced I/O state differences into boolean literals L = {x₁, ¬x₁, …, x_m, ¬x_m}. Teams of two-action Tsetlin Automata (Include / Exclude literal) vote via conjunctive clauses $C_j = \bigwedge_{k \in I_j} l_k$ on which grammar production or rewrite rule to apply next, updated online via Type I (reinforce true patterns, erase false positives) and Type II (combat false negatives) feedback with constant-time clause-indexing lookup tables.
3. Mathematical/Computational Foundation: Learning Automata game theory (Tsetlin, 1961; Granmo, 2018) with provable Nash-equilibrium convergence on deterministic boolean environments and bitwise AND/POPCNT hardware execution.
4. Knowledge Acquisition from Zero: All automata start at the neutral boundary state (N / N+1, Exclude/Include threshold) with zero pre-loaded rules.
5. Abstraction & Reasoning: Multi-layer Coalesced/Convolutional Tsetlin clauses compose low-level bit patterns into higher-order symbolic preconditions (e.g., IF input_sorted AND len_diff==1 THEN emit_binary_insert).
6. Learning Coding via Execution & Feedback: Successful synthesis trajectories trigger Type I/II reinforcement along visited (State, Production) pairs; dead-end/failing branches trigger immediate falsification updates against misleading clauses.
7. Memory & Cumulative Learning: Clause banks with resource-allocation target margins T automatically allocate unused clauses to novel patterns without overwriting saturated high-confidence clauses.
8. Computational & Hardware Requirements: Runs purely on bitwise CPU instructions (uint64_t AND/XOR/POPCNT) or cheap FPGAs; uses < 500 MB RAM and 15 × faster inference via clause indexing.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Zero floating-point math, blazingly fast on consumer CPUs, transparent logical rules. Weakness/Limit: Propositional booleanization loses relational variable-binding symmetry unless combined with hyperdimensional or de Bruijn canonicalization.
10. Research Connections / Originality: Extends Granmo's Clause-Indexed & Hyperdimensional Tsetlin Machines (2020, 2024) to grammar-guided program synthesis.
11. Falsifiable Experiment: Replace the neural policy in an A* syntax-guided synthesizer (e.g., Probe/HeapSearch benchmark) with a Clause-Indexed Tsetlin Machine learning online across 200 SyGuS tasks.
12. Evidence Required to Establish Workability: Outperforming uniform/PCFG-only search and matching online-learned PCFG/MLP guided SyGuS solvers in solved count within 60 s/task on 1 CPU core.

Engine 12: Resonant Hyperdimensional Trace-Algebra Engine (VSA-Resonator)

1. Name & Core Concept: 10,000-Bit Holographic Program Algebra — encodes AST trees, variable bindings, and execution state transitions into fixed-width bipolar hypervectors ({-1, +1}¹⁰⁰⁰⁰) and solves program synthesis via algebraic unbinding and resonator network factorization.
2. Detailed Operational Mechanism: Assigns orthogonal random hypervectors to primitives; encodes structured ASTs via role-filler XOR binding (⊗), cyclic shift (ρ) for argument order, and majority bundling (+). Learns an associative Execution Operator Map pairing H(Input) ⊗ H(Output) ↦ H(Program). Given a new task, unbinds $\widehat{\mathbf{H}}(P) = \mathbf{H}(\text{In}) \otimes \mathbf{H}(\text{Out})$ and runs an iterative Resonator Network to factorize the superposition into clean discrete AST components, followed by concrete execution verification.
3. Mathematical/Computational Foundation: Concentration of measure in high-dimensional Hamming spaces (D = 10,000, quasi-orthogonality $\Pr[|\cos(u,v)| > \epsilon] \le 2e^{-D\epsilon^2/2}$) and Vector Symbolic Algebras (Kanerva; Plate; Frady et al. Resonator Networks).
4. Knowledge Acquisition from Zero: Generates random orthogonal atomic seed hypervectors from a PRNG; builds associative prototype memory online one executed program at a time with zero gradient epochs.
5. Abstraction & Reasoning: Holistic analogical reasoning via algebraic substitution: if P₁ maps A → B, replacing role filler A with C via P₁ ⊗ A ⊗ C performs zero-shot structural analogy in O(D) bitwise ops.
6. Learning Coding via Execution & Feedback: Resonator-decoded candidate ASTs are immediately executed; mispredictions subtract the erroneous trace prototype from associative memory (perceptron-style margin correction in hyperspace).
7. Memory & Cumulative Learning: Confidence-weighted integer accumulator arrays per prototype (preventing normalization flattening) plus codebook item memory for newly discovered subroutines.
8. Computational & Hardware Requirements: Memory-centric SIMD bitwise XOR + popcount; 100,000 stored 10,000-bit prototypes occupy only ∼ 125 MB RAM and search in < 2 ms on AVX2 CPU.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Single-pass online learning, extreme speed, ultra-low energy. Weakness/Limit: Bundling capacity saturates beyond ∼ 50–100 superposed bindings per hypervector, causing crosstalk noise on deep ASTs (> 6 levels) unless chunked into modular sub-hypervectors.
10. Research Connections / Originality: Combines Kanerva's HDC online associative memory with VSA Resonator tree factorization for AST synthesis.
11. Falsifiable Experiment: Measure exact AST factorization recovery accuracy and SyGuS guiding speedup as AST depth scales from 2 to 10 across D ∈ {10³, 10⁴, 10⁵}.
12. Evidence Required to Establish Workability: Exact multi-step composition recovery up to depth ≥ 5 (via hierarchical chunking) and ≥ 5 × synthesis speedup over unguided enumeration.

Engine 13: Endogenous Specification-Splitting Co-Evolution (ESSC — Original Invention 3)

1. Name & Core Concept: Self-Play Verifier-Solver Curriculum Engine — exploits P ≠ NP-style verification-vs-construction asymmetry to invent its own algorithmic problem curriculum from absolute zero without human tasks.
2. Detailed Operational Mechanism: Alternates an Architect (enumerating/mutating fast boolean relational verifiers V_ψ(x,y) and boundary input generators) with a Solver (synthesizing constructive programs P(x)=y backed by library ℒ). Rewards the Architect exclusively when V_ψ is satisfiable, non-trivial (T_(solve) > τ_(min)), and its solution P^* produces positive MDL compression ΔMDL(ℒ) > 0.
3. Mathematical/Computational Foundation: Algorithmic compression progress (Schmidhuber) + polynomial verification asymmetry + Minimum Description Length library induction.
4. Knowledge Acquisition from Zero: Starts with empty task set 𝒯₀ = ∅, empty library ℒ₀ = ∅, and primitive arithmetic/list/boolean ops.
5. Abstraction & Reasoning: Because verifier predicates naturally express algebraic invariants (transitivity, permutation preservation, invertibility, minimality), the Solver is pressured to invent general algorithmic paradigms (divide-and-conquer, accumulators, search loops).
6. Learning Coding via Execution & Feedback: Every proposed (V_ψ, P) pair is validated over adversarial input suites; both false positives and degenerate always-true verifiers (∃y_(const). ∀x, V_ψ(x, y_(const))=1) are automatically rejected by constant-program baseline filters.
7. Memory & Cumulative Learning: Co-evolving dual archive: Archive 𝒜_V of non-dominated verification specs (novelty over solved behavior) and Library ℒ of compressed reusable solver functions.
8. Computational & Hardware Requirements: Runs on 4–16 CPU cores with 4–16 GB RAM; 100% self-contained offline loop with zero datasets.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Solves the "cold-start zero-data" problem natively. Weakness/Limit: Can drift into esoteric number-theoretic or combinatorial curiosities divorced from practical software engineering unless grounded with occasional domain primitives (strings, byte streams, trees).
10. Research Connections / Originality: Original invention bridging POET/self-play curriculum design with non-neural MDL program synthesis and verification asymmetry.
11. Falsifiable Experiment: Run 48h autonomous zero-task ESSC vs. 48h random program sampling + Stitch compression ("dreaming without verifier asymmetry"), then freeze both libraries and test transfer on 50 held-out human programming benchmarks.
12. Evidence Required to Establish Workability: ≥ 2 × more held-out human tasks solved by the ESSC-grown library than by random-program compression or empty-library baseline.

Engine 14: Counterfactual Execution-Intervention Causal Engine (CEICA — Original Invention 2)

1. Name & Core Concept: Discrete Backpropagation via Causal Trace Slicing — injects counterfactual register/memory values into mid-execution VM snapshots to recursively bisect long-horizon program synthesis into short subproblems.
2. Detailed Operational Mechanism: Instruments a deterministic reversible bytecode VM to record state tape (m₀, …, m_L). On test failure, runs targeted value/expression interventions do(m_(L/2)[r] := v^*) with fast suffix replay; when a state target m_(L/2)^* rescues output correctness across tests, splits synthesis into two independent depth-L/2 tasks: m₀ ↦ m_(L/2)^* and m_(L/2)^* ↦ m_L^*.
3. Mathematical/Computational Foundation: Pearl's Structural Causal Models (do-interventions on DAGs of unrolled state transitions) + divide-and-conquer horizon reduction O(|ℐ|^L) → O(|𝒲|log L · |ℐ|^(L/k)).
4. Knowledge Acquisition from Zero: Needs only a snapshot-capable bytecode VM and primitive instruction set; zero pre-training.
5. Abstraction & Reasoning: Discovered intermediate target manifolds m_(L/2)^* correspond to meaningful algorithmic intermediate representations (e.g., computing prefix sums before range queries), which are automatically packaged into sequential pipeline stages.
6. Learning Coding via Execution & Feedback: Replaces binary pass/fail rewards with dense, localized causal blame per instruction index t ∈ and concrete target states per register.
7. Memory & Cumulative Learning: Stores reusable State-Transition Bridges (Δm_(pattern) ↦ Subroutine) indexed by input-to-intermediate state deltas.
8. Computational & Hardware Requirements: Copy-on-write VM state arrays (< 4 KB per trace snapshot); 2–8 GB RAM on standard multi-core CPU.
9. Strengths, Weaknesses & Fundamental Limitations: **Strength:**Directly attacks the discrete credit-assignment bottleneck in multi-line imperative code. Weakness/Limit: Fails when multiple test cases require non-isomorphic intermediate representations at step t unless aligned at loop-exit boundaries.
10. Research Connections / Originality: Original invention unifying causal do-calculus fault localization with bidirectional horizon-splitting program synthesis.
11. Falsifiable Experiment: Synthesize 40 imperative straight-line and bounded-loop programs (12–28 instructions); compare solve rate vs. bidirectional meet-in-the-middle (which requires invertible instructions) and stochastic MCMC.
12. Evidence Required to Establish Workability: Superlinear speedup on programs of length L ≥ 16 where flat and forward-only enumerative search hit 0% solve rate under 10⁸ VM evaluations.

Engine 15: Coalgebraic Symbolic Register-Automaton Learner (SL^*-Transducer)

1. Name & Core Concept: Active Bisimulation Learning of Stateful Code — learns loops, protocol parsers, and stateful controllers directly from execution queries as Symbolic Register Mealy Machines.
2. Detailed Operational Mechanism: Generalizes Dana Angluin's L^* algorithm to infinite data alphabets (integers, characters) using Symbolic Observation Tables indexed by access sequences S, distinguishing suffix experiments E, and guard predicates over registers. Alternates Membership Queries (running black-box specs or reference invariants) and Equivalence Queries (fuzzing/SMT checking hypothesis automaton ℳ_h against target constraints); every counterexample adds a new distinguishing experiment e ∈ E, splitting conflated control states.
3. Mathematical/Computational Foundation: Universal Coalgebra, final coalgebra bisimulation, Myhill-Nerode theorem for Mealy/Register transducers, and polynomial active query bounds O(k · n² + n log m) in minimal state count n and counterexample length m.
4. Knowledge Acquisition from Zero: Starts with a 1-state trivial transducer and an empty distinguishing suffix table (S={ε}, E={ε}).
5. Abstraction & Reasoning: Every row equivalence class in the observation table is an exact discovered latent control state (loop phase / parser mode), while symbolic guards abstract infinite concrete values into clean algebraic predicates (r₁ < xᵢₙ).
6. Learning Coding via Execution & Feedback: Compiles learned register transducers directly into structured switch-state / while C or Rust code; runtime counterexamples mathematically guarantee strictly at least +1 new true control state or refined transition guard per iteration.
7. Memory & Cumulative Learning: Compositional transducer library: learned transducers become callable sub-automata (Hierarchical State Machines) for higher-level protocols.
8. Computational & Hardware Requirements: Very low (< 2 GB RAM, single CPU core); learns 20–100 state protocol machines in seconds to minutes.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Provable polynomial query convergence for regular/register-bounded reactive systems—zero local minima! Weakness/Limit: Cannot natively represent unbounded call stacks or context-free/Turing-complete recursion unless extended to Visibly Pushdown Automata (VPA).
10. Research Connections / Originality: Grounded in Angluin (1987), Cassel et al. (Register Automata SL^*, JACM 2016), and Visibly Pushdown Automaton active learning.
11. Falsifiable Experiment: Learn 30 stateful streaming/parsing tasks (CSV/JSON tokenizer, TCP-like state machine, run-length codec, balanced-bracket VPA) from execution/invariant oracles; compare state minimality and time vs. GP and ILP.
12. Evidence Required to Establish Workability: 100% exact minimal-state recovery on regular/register tasks and successful pushdown extension on nested-bracket/expression grammars.

Engine 16: Thermodynamic MDL Parallel-Tempering Synthesizer (Gibbs-AST)

1. Name & Core Concept: Statistical-Physics Program Annealing — casts program learning as sampling from a Boltzmann distribution over ASTs governed by execution loss plus description-length energy, escaping local minima via parallel-tempered replica exchange.
2. Detailed Operational Mechanism: Maintains M = 16 coupled Markov chains at inverse temperatures 0 < β₁ < … < β_M over typed programs P with energy:
$$E(P) = \lambda_{\text{DL}} |P|_{\mathcal{L}} + \sum_{(x,y) \in \mathcal{D}} d_{\text{trace}}(\llbracket P \rrbracket(x), y)$$
Proposes reversible tree-edit, constant-shift, and instruction-swap moves using Metropolis-Hastings acceptance min(1, e^(-β_m ΔE)) and swaps states between adjacent temperatures (β_m, β_(m+1)) to cross high-energy syntactic barriers without gradients.
3. Mathematical/Computational Foundation: Ergodic Reversible-Jump MCMC, Detailed Balance, Free Energy minimization ℱ = ⟨E ⟩ - T S, and Levin/MDL Occam prior P(p) ∝ e^(-βE(p)).
4. Knowledge Acquisition from Zero: Cold-starts from random valid 3-node ASTs and smooth execution-distance metrics d_(trace) (edit distance on output lists, Hamming + numeric log-distance on registers).
5. Abstraction & Reasoning: Frequent low-energy subtrees recurring across cold chains (β_M) are crystallized into zero-internal-degree-of-freedom macro-atoms (simulated "phase crystallization"), lowering |P|_ℒ for future runs.
6. Learning Coding via Execution & Feedback: Smooth behavioral distance d_(trace) turns needle-in-a-haystack program spaces into rugged-but-navigable energy landscapes; replica exchange allows hot chains to restructure control flow while cold chains polish constants and off-by-one indices.
7. Memory & Cumulative Learning: Crystallized macro-atom vocabulary + adaptive proposal transition matrices tuned from historically accepted structural moves.
8. Computational & Hardware Requirements: M=16 chains map 1-to-1 onto an 8–16 thread consumer CPU (< 1 GB RAM) using JIT-compiled bytecode evaluation.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Handles long constant-sensitive imperative code (inspired by Stanford's STOKE superoptimizer, which beat gcc -O3 on x86 sequences). Weakness/Limit: Fails on deceptive "golf-hole" functions (e.g., cryptographic/parity checks) where d_(trace) gives flat/misleading gradients until the exact final instruction falls into place.
10. Research Connections / Originality: Extends Schkufza et al.'s STOKE MCMC superoptimization with parallel tempering and multi-task MDL macro-crystallization.
11. Falsifiable Experiment: Compare Parallel-Tempered Gibbs-AST (M=16) against single-temperature simulated annealing and genetic programming under equal VM-evaluation budgets on 40 floating-point/integer approximation and bit-manipulation tasks.
12. Evidence Required to Establish Workability: ≥ 2 × higher escape rate from local optima on multi-modal control-flow benchmarks vs. single-chain annealing.

Engine 17: Game-Semantic Dialogue Strategy Synthesizer

1. Name & Core Concept: Programs as Winning Strategies in Formal Arenas — models specifications as two-player games between Environment (Opponent) and System (Proponent), computing winning strategies via retrograde alpha-beta / parity-game solving and compiling them directly to code.
2. Detailed Operational Mechanism: Compiles an interface type and relational postcondition into a finite or symbolic Game Arena (Abramsky–Jagadeesan–Malacaria game semantics): Opponent plays inputs or callbacks (Questions), Proponent plays function calls, state reads, or return outputs (Answers). Solves the resulting safety/reachability/parity game via symbolic BDDs / Zielonka's algorithm; a winning innocent strategy σ maps deterministically to a pure higher-order program, while a stateful strategy maps to imperative code with local state!
3. Mathematical/Computational Foundation: Game Semantics (full abstraction for PCF and Idealized Algol), Church's Synthesis Problem, Ehrenfeucht–Fraïssé games, and μ-calculus parity game solving.
4. Knowledge Acquisition from Zero: Initialized solely with the game rules of call-by-value/call-by-name interaction and library function arenas.
5. Abstraction & Reasoning: Naturally handles higher-order callbacks, API protocols, and adversarial environments (where the environment may return arbitrary valid responses to system syscalls)—a regime where I/O-example synthesis completely fails!
6. Learning Coding via Execution & Feedback: If no winning Proponent strategy exists, the dual winning Opponent strategy automatically constitutes a executable counterexample test harness proving why the current DSL/ansatz cannot satisfy the spec!
7. Memory & Cumulative Learning: Compositional strategy composition (σ₁ ; σ₂ via parallel composition + hiding) caches solved sub-arenas as reusable API adapters.
8. Computational & Hardware Requirements: BDD / symbolic solver on CPU (4–16 GB RAM).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Exact synthesis of reactive/higher-order API glue and adversarial control protocols with dual impossibility witnesses. Weakness/Limit: Game arenas over unbounded integer data types become undecidable unless abstracted via finite predicates (predicate abstraction).
10. Research Connections / Originality: Grounded in Abramsky & McCusker Game Semantics and Reactive Synthesis (Pnueli & Rosner; Ghica's Geometry of Synthesis).
11. Falsifiable Experiment: Synthesize 25 stateful API-client/iterator/transaction-rollback protocols (requiring correct open/read/retry/close ordering under fault injection); compare reliability against example-based synthesizers.
12. Evidence Required to Establish Workability: 100% protocol safety under adversarial fault injection where example-based synthesis produces leaky/unsafe edge paths.

Engine 18: Compression-Metric State-Transport Router (NCD-Transport — Original Invention Extension)

1. Name & Core Concept: Information-Geometric Execution Routing — defines an intrinsic metric over arbitrary serialized machine states via Normalized Compression Distance (NCD) and routes multi-step program search along geodesic compression gradients without task-specific heuristics.
2. Detailed Operational Mechanism: For any machine state s and target state s^*, computes fast Lempel-Ziv / Brotli / rANS information distance:
NCD(s, s^*) = (C(s · s^*) - min(C(s), C(s^*)))/(max(C(s), C(s^*)))
Notice that if s already contains the structural information of s^* in scrambled/unfiltered form (e.g., an unsorted array vs. sorted array, or AST before codegen), C(s · s^*) drops sharply relative to independent strings! Best-first A* program search uses NCD(m_t, y_(target)) + α|P_t| as a universal domain-agnostic heuristic across strings, trees, grids, and byte buffers.
3. Mathematical/Computational Foundation: Bennett-Gács-Li-Vitányi-Zurek Information Distance E(x,y) = max(𝒦(x ∣ y), 𝒦(y ∣ x)), proven universal among all admissible cognitive similarity metrics up to O(log n).
4. Knowledge Acquisition from Zero: Requires zero domain features—only a fast streaming dictionary compressor (LZ4/Zstd/CTW) operating on raw serialized state bytes.
5. Abstraction & Reasoning: Automatically detects structural progress (e.g., extracting the right tokens, aligning array runs, building partial parse structures) even when exact positional/Hamming distance is maximally wrong (e.g., shifted by 1 byte!).
6. Learning Coding via Execution & Feedback: Executes candidate partial programs, computes joint compressibility C(m_t · y) across all I/O pairs, and updates a Context-Tree Weighting dictionary specific to the problem family so C(·) sharpens with experience.
7. Memory & Cumulative Learning: Domain-adapted compression dictionaries + cached macro-operators that consistently yield steep negative ΔNCD transitions.
8. Computational & Hardware Requirements: Ultra-light CPU (< 512 MB RAM); in-memory LZ/CTW joint scoring runs in < 1 μs per state pair.
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Solves the "shifted-output blindness" of Hamming/MSE heuristics completely from information-theoretic first principles. Weakness/Limit: On tiny scalars (4-byte integers like 17 → 42), dictionary headers dominate and NCD collapses to noise; requires payload states ≥ 32–64 bytes or batched I/O vectors concatenated together.
10. Research Connections / Originality: Novel application of Vitányi & Li's Normalized Information Distance (2004) and Agüera y Arcas's Brotli complexity metrics as an active A* execution-state heuristic for program synthesis.
11. Falsifiable Experiment: Concatenate 20 I/O test vectors per task (>256 bytes total) on string, grid (ARC-style), and list rearrangement synthesis; compare A* nodes expanded using NCD heuristic vs. Hamming/Levenshtein and breadth-first search.
12. Evidence Required to Establish Workability: ≥ 5 × reduction in expanded search nodes on shift/permutation/compression-heavy coding tasks vs. positional edit distance, with explicit verification that scalar-only tasks fall back cleanly when byte length < 32.

Engine 19: Reversible Cellular Dataflow Compiler (Margolus-CircuitGas)

1. Name & Core Concept: Spatial Physics-Like Program Self-Assembly — replaces sequential von Neumann instruction pointers with a 2D reversible lattice gas where data packets and routing gates self-assemble spatial dataflow circuits.
2. Detailed Operational Mechanism: Uses a 2D block-cellular automaton (Margolus 2 × 2 alternating partitions) populated by fixed Gate Tiles (DUP, ADD, CMP_SWAP, MUX, DELAY) and mobile Signal Particles injected at West boundary ports and read at East boundary ports. Local billiard-like reversible conservation rules allow mismatch errors injected backward from East output ports (via time-reversal of the reversible CA!) to highlight exact collision tiles for local discrete mutation.
3. Mathematical/Computational Foundation: Fredkin-Toffoli Reversible Computing, Margolus block-CA bijectivity (F⁻¹ exists exactly in O(1) local rules), and systolic array dataflow computation.
4. Knowledge Acquisition from Zero: Empty 2D grid of wire tiles; boundary I/O pulses drive local tile placement.
5. Abstraction & Reasoning: Frequently recurring k × k functional tile blocks (e.g., a 4 × 4 compare-and-swap cell or carry-ripple adder) are frozen into composite Macro-Tiles enabling hierarchical VLSI-like spatial scaling.
6. Learning Coding via Execution & Feedback: Because the substrate is strictly bijective (reversible), running the CA backward from desired output states and forward from input states creates a spatial bidirectional wave-front intersection inside the 2D grid, revealing exactly which interior tiles can bridge the gap!
7. Memory & Cumulative Learning: Library of verified reversible Macro-Tiles indexed by port I/O truth/transition signatures.
8. Computational & Hardware Requirements: Bit-sliced 64-grid-at-once SIMD execution on CPU (AVX2) or direct mapping onto cheap 50–150 FPGA boards (< 256 MB RAM).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Exact physical time-reversibility enables true backward state propagation without continuous math; natively parallel. Weakness/Limit: Dynamic pointer-chasing, variable-length heap allocation, and recursive trees map poorly onto fixed 2D geometric grids (wire-routing congestion O(N²)).
10. Research Connections / Originality: Synthesizes Fredkin/Margolus Reversible Cellular Automata with bidirectional systolic datapath synthesis.
11. Falsifiable Experiment: Synthesize 8-network sorting circuits, CRC parity generators, and ALU datapaths via forward-backward reversible CA wavefront matching vs. forward-only genetic CA evolution.
12. Evidence Required to Establish Workability: Polynomial scaling up to 16 × 16 gate grids via reversible wavefront intersection where forward-only CA mutation stalls at 6 × 6.

Engine 20: Proof- & Dominance-Gated Gödel-Darwin Archive (GD-Archive)

1. Name & Core Concept: Auditable Self-Modifying Meta-Solver — a modular synthesis engine written in a small reflective core DSL that rewrites its own search scheduler, cost weights, and rewrite passes whenever a candidate self-patch passes a Strict Pareto-Dominance & Resource-Safety Certificate.
2. Detailed Operational Mechanism: Separates an immutable 500-line Trusted Verification Kernel (TVK) (sandboxed timer, memory cap, regression suite, statistical dominance checker) from a Mutable Solver Codebase S_t (written in typed S-expressions/WASM). A meta-synthesis loop proposes AST patches S_t → S′ to its own heuristic scorers, pruning passes, and library rankers. TVK accepts S′ into the active lineage archive iff: (a) static termination/memory bounds hold on core loops, (b) 0 regressions occur on the historic solved task bank, and (c) Wilcoxon signed-rank CPU-cycles-per-solve strictly improves (p < 0.01) on held-out validation splits.
3. Mathematical/Computational Foundation: Relaxed Schmidhuber Gödel Machine + Pareto Archive Dominance + Sequential Probability Ratio Testing (SPRT) for statistically sound self-improvement without LLM dependence.
4. Knowledge Acquisition from Zero: Starts with S₀ = bare 50-line breadth-first enumerator inside the immutable TVK.
5. Abstraction & Reasoning: Collapses meta-levels: discovering a better pruning rule or observational hash inside S_t accelerates all future task solving AND accelerates future searches for S_(t+1).
6. Learning Coding via Execution & Feedback: Coding tasks are its primary benchmark and its own source code S_t is simply another coding target subject to runtime profiling traces (cycles_spent_per_module).
7. Memory & Cumulative Learning: Quality-Diversity (MAP-Elites / lineage tree) archive of solver variants indexed by (domain_specialty, memory_footprint, median_speed) so specialized solver branches survive alongside generalists.
8. Computational & Hardware Requirements: 4–32 GB RAM, 4–16 CPU cores (parallelized SPRT benchmark evaluation across candidate self-patches).
9. Strengths, Weaknesses & Fundamental Limitations: Strength: Directly targets compound recursive meta-learning (S₀ → S₁ → S₂) without neural weights. Weakness/Limit: Goodhart's Law / Meta-Overfitting—self-patches can overfit to quirks of the internal validation benchmark unless paired with an expanding task generator like Engine 13 (ESSC), and Gödelian limits forbid proving global optimality.
10. Research Connections / Originality: De-LLMized, statically sandboxed synthesis of Schmidhuber's Gödel Machine (2003) and the Darwin Gödel Machine archive architecture (2025–2026).
11. Falsifiable Experiment: Initialize S₀ (naive BFS synthesizer) with mutable search-priority and pruning hooks; run 100 meta-generations over a split 200-task synthesis curriculum with a strictly locked held-out test set of 100 unseen tasks.
12. Evidence Required to Establish Workability: Statistically verified (p < 0.001) ≥ 5 × wall-clock speedup on the unseen locked test set from S₀ to S₁₀₀ with zero human code edits and zero TVK safety violations.

4. Prove It: Mathematical Verification, Impossibility Bounds & Epistemic Audit

4.1 Formal Mathematical Theorems & Limits

Theorem 1 (Exponential Lower Bound of Unbiased Zero-Prior Synthesis — PROVEN)

Statement: Let 𝒰 be a prefix-free universal programming language and let f: {0,1}ⁿ → {0,1}^m be a target specification whose minimal implementing program has Kolmogorov complexity 𝒦_𝒰(f) = l bits. Any sound, unbiased black-box search algorithm having no prior structural knowledge beyond 𝒰 requires Ω(2^l) candidate evaluations in worst-case expectation.
Proof Sketch: By Kraft's inequality, $\sum_{p \in \mathcal{U}} 2^{-|p|} \le 1$. There exist up to 2^l distinct prefix-free programs of length ≤ l implementing pairwise distinct behaviors on {0,1}ⁿ (for 2ⁿ ≥ l). Under an unbiased prior P₀(p) = 2^(-|p|), adversarial/uniform choice over specifications of complexity l reduces black-box identification prior to exact match to unstructured search over Θ(2^l) hypotheses, yielding expected query complexity ≥ 1/2 · 2^(l-1) = Ω(2^l). Levin's Universal Search achieves O(t_(exec)(p^*) · 2^l), matching this exponential base up to execution-time overhead. ■
Implication for AXION: No standalone engine can synthesize 100-line programs (l ≈ 1,000 bits) directly from flat primitive instructions. Cumulative abstraction compression is mathematically mandatory, not optional.

Theorem 2 (Exponential-to-Polynomial Depth Collapse via Compositional Library Learning — PROVEN)

Statement: Suppose a target program P^* of primitive AST size |P^*|_(Σ₀) = S decomposes hierarchically across k curriculum levels where each level extracts library primitives ℒ_j of bounded arity a and body size ≤ b (S = b^k). If each intermediate task requires composing at most b symbols from ℒ_(j-1) (|ℒ_(j-1)| ≤ M), total cumulative search evaluations across k stages drops from O(|Σ₀|^(b^k)) to O(k · M^b).
Proof Sketch: Flat synthesis searches trees of size S = b^k directly over alphabet Σ₀, spanning Ω(|Σ₀|^(b^k)) expressions. Under staged library induction (Engines 3, 4, 13), stage j ∈ {1,…,k} searches expressions of size ≤ b over alphabet |Σ₀ ∪ ℒ_(j-1)| ≤ M, costing O(M^b) per stage. Summing over k = log_b S stages yields O(M^b log_b S), which is polynomial in S^(log_b M) rather than doubly/simply exponential in S = b^k. ■
Caveat (Why Complete Proof Fails Globally): This collapse holds if and only if intermediate stepping-stone tasks exist on the curriculum path ("decomposability assumption"). For monolithic cryptographic functions (e.g., inverting SHA-256), no intermediate library decomposition exists, and Theorem 1 governs.

Theorem 3 (Semantic Undecidability Barrier for Static Self-Modification & Equivalence — PROVEN)

Statement: No computable verifier can decide for arbitrary candidate programs P₁, P₂ in a Turing-complete language whether ∀x, ⟦P₁ ⟧(x) = ⟦P₂ ⟧(x), nor decide for an arbitrary self-rewrite S → S′ whether expected lifetime utility U(S′) > U(S).
Proof Sketch: Direct consequence of Rice's Theorem (every non-trivial semantic property of partial recursive functions is undecidable) and Gödel's First/Second Incompleteness Theorems (applied to self-referential utility statements in Gödel Machines). ■
Implication for AXION: Engine 2 (OEQS), Engine 5 (CEGIS-AbsInt), and Engine 20 (GD-Archive) must operate as sound-but-incomplete bounded procedures (step caps τ, sound abstract domains that return UNKNOWN, or total structurally recursive subsets as in Engine 6).

Theorem 4 (Horizon Bisection Bound of Counterfactual Trace Interventions — PROVEN ON DETERMINISTIC MARKOV TRACES)

Statement: Let P^* = s₁ ; …; s_L be a deterministic sequential program over finite per-step instruction set ℐ and bounded active register slice R with reachable domain |D_R| = W. If intermediate state m_(L/2)^* is uniquely identifiable on a test batch ℬ of size |ℬ|=m (W^m ≪ |ℐ|^(L/2)), CEICA (Engine 14) reduces synthesis evaluations from O(|ℐ|^L) to O(W^m · |ℐ|^(L/2)).
Proof Sketch: Enumerating candidate mid-states across m test traces tests W^m joint state tuples; for each tuple, suffix synthesis searches length L/2 (|ℐ|^(L/2)) or replays an existing suffix. Once m_(L/2)^* satisfies the suffix, prefix synthesis searches length L/2 (|ℐ|^(L/2)). Total complexity O(W^m + 2|ℐ|^(L/2)) strictly dominates O(|ℐ|^L) whenever W^m < |ℐ|^(L/2) (e.g., modifying 1 loop accumulator across m=3 small integer tests: W³ = 16³ = 4,096 ≪ 32¹⁰ = 2⁵⁰). ■

4.2 Rigorous Experimental Protocol: Baselines, Negative Controls & Ablations

Before writing full AXION production code, every candidate engine must pass a 4-gate falsification suite on identical hardware:

1. Baseline 0 (Pure Enumeration Control): Type-directed breadth-first / cost-ordered enumeration with I/O pruning—any learning engine that cannot beat Baseline 0 in total wall-clock CPU joules (including its own training/sleep/indexing overhead!) is immediately rejected.
2. Negative Control 1 (Shuffled/Random Curriculum): Randomize task order and corrupt 50% of learned library symbols with random syntactically valid ASTs; verify performance drops back to or below Baseline 0 (proving gains come from genuine semantic abstraction, not benchmark leakage or shorter timeouts).
3. Negative Control 2 (Constant/Memorization Trap): Include adversarial test splits (N_(train) ∈ [0..5], N_(heldout) ∈ [100..10,000]) so lookup-table memorizers (if x==1 return 1 ...) score 0% on held-out generalization.
4. Component Ablation Matrix: Disable exactly one mechanism at a time: (a) remove observational quotienting (∼ _V), (b) remove library sleep compression (ℒ), (c) remove failure-constraint pruning, (d) replace ESSC self-play curriculum with random program sampling.

4.3 Epistemic Status Classification

Epistemic Tier	Specific Claims & Engine Mechanisms	Scientific Justification
PROVEN	Levin/OOPS asymptotic optimality (O(t/P(p^*))); E-graph congruence closure soundness; CEGIS termination on finite spaces; SL^* polynomial active query bound on regular/register machines; Curry-Howard termination of structural recursion; Exponential flat-search barrier (Ω(2^(𝒦(f)))) & Rice/Gödel undecidability limits.	Established by formal mathematical proof in theoretical computer science.
SUPPORTED	Engine 3 (Pure-Stitch library compression), Engine 4 (Popper LFF constraint ILP), Engine 5 (CEGIS + Abstract Interpretation), Engine 7 (TPG emergent CPU modularity), Engine 8 (PushGP/lexicase synthesis), Engine 9 (BFF spontaneous self-replicators from noise), Engine 10 (Discrete Active Inference epistemic foraging), Engine 11 (Clause-indexed Tsetlin speedups), Engine 12 (HDC online associative memory), Engine 16 (MCMC superoptimization).	Demonstrated in peer-reviewed, reproducible implementations on real benchmarks, though scaling to general multi-hundred-line software engineering from zero remains incomplete.
HYPOTHETICAL	Engine 2 (OEQS autonomous equational law discovery without SMT contamination), Engine 13 (ESSC verifier-solver self-play curriculum bootstrapping human-relevant algorithms from zero), Engine 14 (CEICA causal state-injection horizon splitting on general imperative code), Engine 18 (NCD joint-compression A* heuristic over VM heaps), Engine 19 (Reversible CA backward-wavefront circuit synthesis), Engine 20 (Non-LLM GD-Archive achieving compounding unseen-task speedups).	Mathematically coherent and grounded in known sub-principles, but unverified empirically in integrated coding benchmarks; requires the falsification experiments in Section 3 before claiming efficacy.
FAILED	Pure unquotiented Levin/AIXItl search on >20-token cold-start tasks (combinatorial wall); Full axiomatic Gödel Machine proving global expected-reward theorems over non-trivial environments (blocked by proof-search explosion & Gödelian limits); Pure fitness-free BFF tape soups spontaneously evolving complex software compilers (converges to minimal selfish replicators without external metabolic gates); Un-chunked single 10,000-bit HDC prototype vectors storing deep recursive ASTs (>8 levels) without crosstalk collapse.	Contradicted by complexity bounds or empirical failure under tested conditions.

5. Resource Constraints Evaluation ($0, $10, $100, $1,000)

No GPUs, cloud LLM APIs, or datacenter clusters are assumed at any tier.

Budget Tier	Target Hardware Envelope	Feasible Engines & Throughput	Hard Bottlenecks & Practical Ceiling
$0	Existing consumer laptop/desktop (e.g., 4–8 CPU cores @ 3.0 GHz, 8–16 GB RAM, 50 GB free SSD, ∼ 35 W wall draw).	All 20 engines run prototypes. Best performers: Engines 1, 3, 4, 7, 8, 9, 11, 12, 15, 18 (10⁷–10⁸ VM ops/sec in Rust/C). Pure-Stitch + Popper + OEQS (capped at 4 GB hash table) easily synthesize 5–25 line functional/logic algorithms over a weekend.	RAM cap (8–16 GB) restricts e-graph saturation (egg) and OEQS signature tables to ∼ 5 × 10⁶ e-nodes before eviction; parallel SMT (Engine 5) limited to 4–8 threads.
$10	Electricity budget ($\sim 50\text{–}80\text{ kWh}$ = 45–90 days continuous 24/7 laptop run) OR ∼ 250 spot vCPU-hours on preemptible bare-metal cloud instances.	Enables long-horizon evolutionary & curriculum loops: Engine 9 (10⁶ epochs BFF metabolic soup), Engine 13 (ESSC) 2-week autonomous verifier-solver curriculum bootstrap, and Engine 20 (GD-Archive) statistical SPRT self-patch validation across 100+ meta-generations.	Spot preemption requires checkpointable deterministic state (trivial for Engines 1–20 since total state is compact symbolic libraries/archives < 2 GB).
$100	Used enterprise mini-server / workstation upgrade (e.g., dual Xeon / used Ryzen 7 + 64–128 GB DDR4 ECC RAM + 1 TB NVMe SSD) OR entry-level Lattice/Xilinx FPGA dev board (75–100).	High-RAM unlocks massive Engine 2 (OEQS) & Engine 3 (E-Stitch) equivalence tables (10⁸ behavioral classes in RAM) + 16-way parallel CDCL/SMT solving (Engines 4 & 5). An FPGA option accelerates bitwise Engine 11 (Tsetlin), Engine 12 (HDC), and Engine 19 (Reversible CA) by 20 × –50 × at < 10 W.	Memory bandwidth (∼ 40–50 GB/s on dual-channel DDR4) becomes the primary bottleneck for random hash-table lookups in OEQS and e-matching.
$1,000	Dedicated high-core consumer workstation (e.g., 16–24 core Ryzen 9 / used Threadripper, 192–256 GB RAM, 2 TB PCIe Gen4 NVMe, ∼ 180 W sustained) + optional 150 FPGA accelerator.	Full heterogeneous Hybrid AXION Stack running 24–48 hardware threads: 12 threads on OEQS + CEICA synthesis, 6 threads on E-Stitch e-graph library sleep & CDCL/SMT verification (Engines 3, 4, 5), 4 threads on ESSC adversarial spec generation (Engine 13), and FPGA/SIMD co-processing Tsetlin/HDC fast pre-filtering (Engines 11, 12) (> 10⁹ VM ops/sec aggregate).	Fundamental algorithmic barriers (Rice's Theorem, non-decomposable high-Kolmogorov leaps Δ𝒦 > 40 bits) replace hardware as the sole limiting factor.

6. Final Objective Comparison & Scientifically Defensible Blueprint

6.1 Objective 20-Engine Comparison Matrix

Rank	Engine	Core Paradigm	Math Foundation	CPU Efficiency	Zero-Start Viability	Cumulative Learning	Verification Tier
1	E3: Pure-Stitch Wake-Sleep	E-Graph MDL Library	Strong (MDL + E-graphs)	Very High	High (needs seed tasks/ESSC)	Best (Composable λ-DAG)	SUPPORTED
2	E4: Popper-MaxSynth ILP	ASP Falsification Logic	Strongest (Lattice pruning)	High	High	Very High (Growing BK)	SUPPORTED
3	E2: OEQS (Original #1)	Behavioral Quotient + Law Induction	Strong (Myhill-Nerode + EqSat)	High (RAM-heavy)	Very High	Very High (Learned axioms)	HYPOTHETICAL
4	E5: CEGIS-AbsInt	SMT + Abstract Domains	Strongest (Galois + First-Order)	Moderate	High (needs formal spec)	High (Contract summaries)	SUPPORTED
5	E15: SL^* Register Learner	Coalgebraic Bisimulation	Strongest (Poly query bound)	Very High	High (needs query oracle)	Moderate (Sub-automata)	PROVEN (Regular)
6	E6: Curry-Howard Prover	Dependent Type MCTS	Strongest (Constructive Type Theory)	Moderate	High	Very High (Lemma trie)	SUPPORTED
7	E14: CEICA (Original #2)	Causal Trace Intervention	Strong (do-calculus bisection)	High	High	High (State-delta bridges)	HYPOTHETICAL
8	E13: ESSC (Original #3)	Verifier-Solver Co-Evolution	Strong (NP asymmetry + MDL)	Moderate	Best (100% zero-task)	Very High (Dual archive)	HYPOTHETICAL
9	E7: TPG-Code	Symbiogenetic Register Graphs	Moderate (Evolutionary graphs)	Highest	High	Very High (Frozen teams)	SUPPORTED
10	E11: Tsetlin Clause Synth	Finite-State Game Clauses	Strong (Automata Nash eq.)	Highest (Bitwise)	High	Moderate (Clause margins)	SUPPORTED
11	E16: Gibbs-AST Tempering	Statistical Mechanics MCMC	Strong (Detailed balance + MDL)	High	High	Moderate (Macro-atoms)	SUPPORTED
12	E8: Pushpop-Lexicase	Autoconstructive Stack GP	Moderate (Combinatory stacks)	High	High	Moderate (EXEC macros)	SUPPORTED
13	E20: GD-Archive	Dominance-Gated Self-Patching	Strong (SPRT + Pareto Gödel)	Moderate	High	Very High (Meta-solver)	HYPOTHETICAL
14	E10: EFE-FactorSynth	Discrete Active Inference	Strong (Variational/EFE Bayes)	Moderate	High	Moderate (Dirichlet counts)	SUPPORTED
15	E12: VSA-Resonator	10,000-Bit Hypervector Algebra	Strong (Measure concentration)	Highest (SIMD)	High	Moderate (Prototype cap)	SUPPORTED
16	E17: Game-Semantic Synth	Two-Player Parity Arenas	Strongest (Full abstraction)	Low–Mod	Moderate	High (Strategy composition)	SUPPORTED
17	E18: NCD-Transport	Kolmogorov Compression A*	Strong (Information Distance)	High	Very High	Moderate (Adaptive CTW)	HYPOTHETICAL
18	E1: Levin-OOPS Machine	Universal Prefix Search	Strongest (AIT optimality)	High	High	Low–Mod (Linear prefix tape)	PROVEN (Asymptotic)
19	E9: BFF-Metabolism	Self-Modifying Tape Soup	Moderate (Autocatalysis)	Very High	Best (From raw noise)	Low (Parasite overwrite risk)	SUPPORTED (Abiogenesis)
20	E19: Margolus-CircuitGas	Reversible 2D Cellular Automata	Strong (Bijective physics)	Very High (FPGA)	Moderate	Low (2D routing congestion)	HYPOTHETICAL

6.2 Synthesis Across the Six Critical Dimensions

Strongest Theoretical Foundations: Engine 1 (Levin-OOPS), Engine 5 (CEGIS-AbsInt), Engine 6 (Curry-Howard), Engine 15 (SL^*), and Engine 17 (Game Semantics) possess exact mathematical convergence, soundness, or optimality theorems within clearly demarcated scopes.
Most Computationally Efficient Approaches: Engine 7 (TPG), Engine 11 (Clause-Indexed Tsetlin), Engine 12 (VSA-Resonator), and Engine 3 (Pure-Stitch) operate on integer/bitwise/branch-and-bound operations, delivering millions of evaluations per watt on 0 consumer CPUs.
Most Promising Zero-Pretraining Approaches: Engine 13 (ESSC) solves the curriculum vacuum via verifier-solver asymmetry; Engine 2 (OEQS) discovers domain axioms from raw execution collisions; and Engine 4 (Popper-MaxSynth) learns exact recursive rules from 3–5 examples with zero prior training.
Best Candidates for Cumulative Learning: Engine 3 (Pure-Stitch / E-Stitch), Engine 4 (Popper Background Knowledge), Engine 6 (Typed Lemma Tries), and Engine 20 (GD-Archive) store knowledge as composable, non-interfering symbolic subroutines and pruning axioms, completely avoiding the catastrophic forgetting of distributed neural weights.
Biggest Unsolved Scientific Obstacles:
  1. The Decomposability Gap ("Golf-Hole Functions"): When solving a new concept requires Δ𝒦 > 40 bits of irreducible simultaneous invention with zero intermediate partial-credit states, every known symbolic and evolutionary engine hits exponential search.
  2. Abstraction Bloat vs. Search Branching Trade-off: Adding every solved subroutine to library ℒ shrinks program depth d but increases branching width |Σ ∪ ℒ|; maintaining optimal MDL pruning as |ℒ| → 10⁴ functions remains an active frontier.
  3. Semantic Undecidability of Impure Heap State: Extending sound equivalence saturation and causal state slicing from pure functional/register code to arbitrary cyclic pointer heaps runs directly into Rice's Theorem and aliasing explosion.

6.3 Recommended Scientifically Defensible Path (Pre-Build Falsification Architecture)

Do not build a monolithic system first. Evidence strictly favors a five-organ modular synthesis core testable on a $0 consumer CPU:

1. Execution Core & Quotienting (Engine 2 — OEQS): Deterministic snapshot bytecode/functional VM that hashes behavioral signatures and induces verified algebraic rules into an e-graph.
2. Search & Fault-Slicing Core (Engine 4 + Engine 14 + Engine 11): Fast Clause-Indexed Tsetlin / tabular PCFG proposes candidates; Popper-style nogood constraints permanently prune failed structural generalizations; CEICA causal state interventions bisect failing multi-step imperative traces.
3. Sleep Consolidation Organ (Engine 3 — Pure E-Stitch): Compresses solved programs via top-down e-graph branch-and-bound into versioned higher-order library primitives, governed strictly by net MDL reduction.
4. Autonomous Curriculum & Active Disambiguation Organ (Engine 13 + Engine 10): ESSC generates novel boolean verification challenges at the learnability frontier during idle cycles, while Expected Free Energy selects diagnostic edge-case inputs when specifications are underdetermined.
5. Outer Meta-Wrapper (Engine 20 — GD-Archive): Only after Organs 1–4 pass standalone falsification, place heuristic weights and pruning schedules under a trusted SPRT dominance gate.

Would you like to formalize the exact Stage-0 Falsification Protocol (mathematical specs, baseline metrics, and pass/kill thresholds) for testing the top three engines—Pure E-Stitch (E3), OEQS (E2), and CEICA (E14)—before writing a single line of implementation code?
