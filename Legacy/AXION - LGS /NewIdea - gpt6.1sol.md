# AXION — First-Principles Intelligence Research

## 1. Executive conclusion

**There is a scientifically defensible path toward a bounded, cumulatively learning coding system. There is not, in the material verified here, a demonstrated solution to unrestricted self-learning intelligence.**

The strongest starting point is not a particular neural architecture. It is a **closed learning loop in which executable hypotheses are tested, failures eliminate hypotheses, and reusable knowledge makes subsequent search more efficient**.

However, three requirements need qualification:
- **“Absolute zero” cannot mean no initial structure.** A learner needs some mechanism for representing observations, changing its state, selecting actions, and interpreting feedback. An interpreter, learning rule, prior, or instruction set is already an inductive bias.
- **An exhaustive investigation of the entire scientific landscape is not achievable in one response.** The source retrieval available here covered several relevant research clusters but reached its limit before the broader landscape could be verified.
- **“Prove everything before you run it” is impossible if “everything” includes empirical learning effectiveness.** We can prove bounded correctness, soundness, invariants, and some complexity claims before execution. Whether a learner actually generalizes efficiently requires experiments.

**Nothing has been built, trained, benchmarked, or purchased for this report. No experimental outcomes are claimed.**

This is therefore a **first-pass research dossier and falsification plan**, not a completed scientific discovery.

---

## 2. What was actually verified

The retrieved material supports four research clusters. It does **not** establish complete literature coverage.

| Research cluster | Retrieved evidence | What it establishes | What it does not establish |
|---|---|---|---|
| Universal algorithmic intelligence | Hutter’s theoretical treatments and a paper on computability | Solomonoff induction and AIXI provide formal reference models; their exact forms are incomputable | A practical, resource-efficient, universally successful learner |
| Cumulative program synthesis | DreamCoder publication records and paper extracts | Learning libraries of program components and a learned search policy can bootstrap synthesis on structured task collections | Bias-free learning, unrestricted coding competence, or success without a supplied language and task distribution |
| Inductive logic programming | ILP review, Popper paper, MagicPopper paper | Logic programs, recursive structures, and some reusable predicates can be learned from examples under specified biases | General software engineering from unrestricted experience |
| Equality saturation and abstraction learning | `egg` materials and the `babble` paper | Equivalent expressions can be represented compactly; abstraction learning can exploit equivalence and anti-unification | Autonomous discovery of correct semantics or a complete intelligence architecture |

**Sources:**
- The computability paper explicitly identifies Solomonoff induction and AIXI as incomputable. [hutter1](http://www.hutter1.net/publ/aixicplexx.pdf)
- Hutter’s broader treatment describes universal algorithmic intelligence and its theoretical foundations. [hutter1](http://www.hutter1.net/publ/uaigentle.pdf)
- DreamCoder learns a component library and a neural search policy from synthesis problems specified by examples. Its neural component is important: the paper is not evidence for a wholly non-neural architecture. [acm](https://dl.acm.org/doi/10.1145/3453483.3454080)
- The ILP review covers recursive program learning, predicate invention, search methods, and the role of background knowledge. [springer](https://link.springer.com/article/10.1007/s10994-021-06089-1)
- Popper learns programs using constraints derived from failures, within its specified hypothesis language. [andrewcropper](http://andrewcropper.com/pubs/popper.pdf)
- MagicPopper investigates learning programs containing essential constants and reports comparisons on selected tasks. [springer](https://link.springer.com/article/10.1007/s10994-022-06274-w)
- The `egg` project describes e-graphs and their applications to optimization and synthesis. [github](https://egraphs-good.github.io/)
- `babble` investigates abstraction learning using e-graphs and anti-unification. [ucsd](https://cseweb.ucsd.edu/~npolikarpova/publications/popl23.pdf)

**Verification limitation:** These were retrieved publication records and extracts, not a full audit of every proof, experimental configuration, repository, and dependency.

For mechanisms outside these clusters, I distinguish **first-principles analysis** from **literature-verified evidence**. I will not invent citations or treat unverified recollections as verified research.

---

## 3. Define the target before selecting an architecture

### 3.1 Operational definition of self-learning coding intelligence

A candidate qualifies as self-learning only if it can:
1. Begin without pretrained task solutions or a pretrained intelligence service.
2. Interact with a local executable environment.
3. Generate and revise programs using feedback.
4. Retain acquired knowledge across tasks.
5. Improve on held-out tasks because of that retained knowledge.
6. Develop reusable representations rather than merely memorize answers.
7. Detect when its knowledge is insufficient or contradicted.
8. Operate within a declared compute, memory, and interaction budget.

An initial interpreter and primitive operations are allowed, but **every supplied capability must be disclosed**.

### 3.2 What “from zero” should mean

| Starting condition | Interpretation | Scientifically usable? |
|---|---|---|
| No pretrained parameters or task solutions | Knowledge must be acquired during the experiment | Yes |
| No manually supplied high-level coding strategies | Strategies must emerge from interaction | Yes, with careful auditing |
| Minimal primitives and an execution environment | Arithmetic, branching, memory access, or equivalent operations are supplied | Yes, but these are biases |
| No representation, update rule, feedback, or prior structure | There is no mechanism by which observations can change behavior | No |

A good experiment should distinguish **capability supplied by the designer** from **capability acquired by the learner**.

### 3.3 Coding is not one problem

The initial target should be small executable tasks with precise specifications. Later stages can introduce:
- Compositional functions and recursion.
- Stateful protocols.
- Debugging and repair.
- Resource constraints.
- Partial specifications.
- Larger modules and interacting interfaces.
- Natural-language requirements.

Success on arithmetic synthesis does **not** establish autonomous software engineering.

---

## 4. What can be proved before execution

### 4.1 Finite evidence cannot establish arbitrary program correctness

Suppose a learner observes a finite set of inputs \(S\). Choose an unobserved input \(x^\*\).

Two programs can agree on every input in \(S\) and disagree at \(x^\*\).

Therefore:

> Passing finitely many examples cannot, by itself, prove correctness on an unrestricted input domain.

Additional assumptions, exhaustive finite-domain checks, or formal specifications are necessary.

**Status: PROVEN**, by this construction.

### 4.2 Arbitrary termination cannot have a universally correct terminating decider

Assume a total procedure \(H(p,x)\) decides whether any program \(p\) halts on input \(x\).

Construct a program \(D(p)\) that:
- Loops if \(H(p,p)\) predicts termination.
- Terminates if \(H(p,p)\) predicts nontermination.

Evaluating \(D(D)\) contradicts either prediction.

Therefore no such total decider exists for an unrestricted universal programming language.

**Status: PROVEN**, under the usual assumptions of effective program encoding and universal computation.

**Consequence:** “Prove every generated program terminates” requires a restricted language, accepted proof certificates, or rejection of programs that cannot be certified.

### 4.3 Bounded exhaustive synthesis is decidable

Let:
- \(H\) be a finite candidate set.
- \(X\) be a finite input domain.
- Every execution be limited to \(T\) steps.
- The specification provide a decidable acceptance condition.

Testing every candidate on every input takes at most:

\[
O(|H|\,|X|\,T)
\]

execution steps, ignoring representation overhead.

This procedure can prove that a candidate satisfies the **bounded specification**, or that no candidate in \(H\) does.

**Status: PROVEN.**

It says nothing about programs outside \(H\), inputs outside \(X\), or executions beyond \(T\).

### 4.4 Enumeration becomes expensive quickly

With \(b\) choices at each of \(d\) construction steps, an unconstrained search contains approximately:

\[
b^d
\]

candidates.

For example, \(b=10\) and \(d=12\) gives \(10^{12}\) sequences before type checking or pruning.

**Status: PROVEN for this search model.**

The central research question is therefore not whether brute force can discover tiny programs. It is:

> Can acquired knowledge reduce future search enough to offset the cost of acquiring and maintaining it?

### 4.5 Statistical validation is not universal correctness

For one fixed candidate with true failure probability \(p\), the probability of passing \(n\) independent tests is:

\[
(1-p)^n
\]

If \(p\geq 0.01\), passing 299 independent tests has probability below 0.05.

This supports a distribution-specific statistical statement—not universal correctness.

The calculation does not apply unchanged when:
- Tests are dependent.
- The candidate is selected using those same tests.
- Many candidates are evaluated without selection correction.
- The deployment distribution changes.

**Status: PROVEN under the stated sampling assumptions.**

---

# 5. Exactly 20 candidate engines

**Important:** These are 20 distinct computational mechanisms, not 20 proven intelligence architectures.

For each engine, the status of its **bounded mathematical core** is separated from the status of its **self-learning intelligence claim**.

Hardware estimates below are **prototype planning envelopes**, not measured requirements.

---

## Engine 1 — Bounded Universal Program Search

**Core concept:** Acquire executable knowledge by systematically searching a declared program space.

- **Operational mechanism:** Enumerate well-typed programs in increasing description length. Execute them with step limits. Reject candidates inconsistent with feedback. Retain successful programs and their certificates.
- **Foundation:** Finite search, description-length ordering, computability, and bounded execution. The exact universal-induction reference models are not executable in general; this engine is explicitly a bounded approximation.
- **Knowledge from zero:** Start with a minimal instruction set and no solved tasks. Discover programs solely through execution and specifications.
- **Abstraction and reasoning:** Search can discover reusable functions if the language permits definitions. However, discovering an abstraction does not automatically make later enumeration efficient.
- **Coding feedback:** Input-output mismatches, runtime errors, and certified specification violations eliminate candidates.
- **Memory:** Store solutions, task descriptions, failed candidates, and reusable functions. Keep the original search language available so a bad library cannot exclude solutions.
- **Hardware:** CPU-friendly for very small languages; approximately 0.5–4 GB RAM with streaming enumeration. Time, rather than RAM, is the dominant limit.
- **Strengths and limits:** Transparent, reproducible, and independent of pretraining. Exponential search growth rapidly overwhelms practical budgets.
- **Research connection:** Bounded search is a practical contrast to universal algorithmic models, not an implementation of exact AIXI. [hutter1](http://www.hutter1.net/publ/aixicplexx.pdf)
- **Falsification experiment:** Increase minimum solution depth while holding primitives fixed. Test whether retained programs improve search over an otherwise identical fresh enumerator.
- **Required evidence:** Held-out solutions found with fewer total execution steps, including the cost of library construction.
- **Status:** **PROVEN** completeness for finite, fully searched, bounded spaces. **HYPOTHETICAL** as scalable cumulative intelligence.

---

## Engine 2 — Bayesian Executable Hypothesis Learning

**Core concept:** Maintain uncertainty over competing executable explanations rather than keeping only the current best program.

- **Operational mechanism:** Maintain a finite weighted set of candidate programs. Update weights after observations. Choose queries on which high-weight candidates disagree. Resample or expand the candidate set when evidence is poorly explained.
- **Foundation:**

\[
P(h\mid D)\propto P(D\mid h)P(h)
\]

A deterministic program can have likelihood zero after a contradiction; a noise model permits graded updates.
- **Knowledge from zero:** Begin with a disclosed prior over primitive programs—not a learned prior.
- **Abstraction and reasoning:** Shared latent functions can explain multiple tasks. Reasoning consists of predicting consequences across hypotheses and selecting informative experiments.
- **Coding feedback:** Execute candidate programs, compare predictions, and update posterior weights from outcomes.
- **Memory:** Preserve hypotheses, weights, observations, and reusable latent components. Approximate posterior pruning must be reversible where possible.
- **Hardware:** CPU prototype, roughly 2–16 GB RAM. Cost grows with hypothesis count and the number of executions per query.
- **Strengths and limits:** Handles ambiguity explicitly. Vulnerable to wrong priors, missing hypotheses, posterior collapse, and expensive query selection.
- **Research connection:** The retrieved universal-induction literature provides an idealized probabilistic reference, but does not validate this finite implementation.
- **Falsification experiment:** Use tasks with several initially indistinguishable programs. Compare active Bayesian querying with random querying and deterministic candidate selection.
- **Required evidence:** Better calibrated predictions and fewer interactions without hidden access to the target.
- **Status:** **PROVEN** algebraic update properties within a specified finite model. **HYPOTHETICAL** general intelligence claim.

**Distinct from Engine 1:** The learned state is a distribution of explanations, and action selection is driven by uncertainty—not only enumeration order.

---

## Engine 3 — Minimum-Description-Length Library Induction

**Core concept:** Learn reusable concepts by compressing previously discovered programs.

- **Operational mechanism:** Solve tasks, identify recurring parameterized structures, introduce candidate functions, and refactor the corpus. Accept a library change only if the combined library and corpus encoding improves.
- **Foundation:**

\[
J(L,D)=\ell(L)+\ell(D\mid L)
\]

A library is useful only if its definition cost is outweighed by savings in representing the data.
- **Knowledge from zero:** Begin with primitive operations and an empty learned library.
- **Abstraction and reasoning:** Parameterized repeated structures become abstractions. Subsequent reasoning composes those abstractions into new programs.
- **Coding feedback:** Execute refactored programs to check preservation of behavior. Use learned functions in future synthesis.
- **Memory:** Versioned libraries, source programs, provenance, and usage statistics. Preserve older definitions when semantics change.
- **Hardware:** Approximately 2–16 GB RAM on a consumer CPU for small corpora. Refactoring and abstraction search can dominate cost.
- **Strengths and limits:** Directly targets cumulative learning. Compression can favor accidental regularities, and a shorter representation need not produce faster search or better transfer.
- **Research connection:** DreamCoder demonstrates library/search-policy bootstrapping; `babble` demonstrates abstraction learning with equivalence-aware methods. Neither proves arbitrary coding intelligence. [acm](https://dl.acm.org/doi/10.1145/3453483.3454080) [ucsd](https://cseweb.ucsd.edu/~npolikarpova/publications/popl23.pdf)
- **Falsification experiment:** Compare learned libraries with primitive-only search, random libraries of equal size, and libraries learned from shuffled task structure.
- **Required evidence:** Held-out transfer gains after charging abstraction discovery, library loading, and expanded branching costs.
- **Status:** **SUPPORTED** for bounded abstraction learning. **HYPOTHETICAL** for open-ended intelligence.

---

## Engine 4 — Inductive Logic and Predicate Invention

**Core concept:** Learn executable relational rules, including recursive rules and intermediate predicates.

- **Operational mechanism:** Generate candidate clauses, test positive and negative examples, derive constraints from failures, and search for compact consistent programs.
- **Foundation:** Logical entailment, constrained hypothesis search, clause semantics, and explicitly defined language bias.
- **Knowledge from zero:** Start with primitive relations and no learned clauses. Background relations must be disclosed because they can supply substantial competence.
- **Abstraction and reasoning:** Invented predicates represent reusable subproblems. Recursion supports generalization across input sizes when the learned rule is correct.
- **Coding feedback:** Run the induced logic program against examples and queries. Counterexamples eliminate or revise clauses.
- **Memory:** Clause libraries, predicate dependencies, rejected hypothesis classes, and proof or execution traces.
- **Hardware:** Approximately 1–8 GB RAM on a CPU for small bounded programs. Search complexity increases sharply with clause count, predicate arity, and recursion.
- **Strengths and limits:** Interpretable and naturally relational. Sensitive to supplied predicates, noisy examples, and an overly restrictive hypothesis language.
- **Research connection:** ILP, Popper, and related predicate-invention research are directly relevant. [springer](https://link.springer.com/article/10.1007/s10994-021-06089-1) [andrewcropper](http://andrewcropper.com/pubs/popper.pdf)
- **Falsification experiment:** Learn recursive list and relation transformations, then test substantially larger inputs and unseen compositions.
- **Required evidence:** Correct learned recursion, independently checked semantics, and reduced effort on later tasks without supplying target-specific rules.
- **Status:** **SUPPORTED** for bounded logic-program induction. **HYPOTHETICAL** for unrestricted coding intelligence.

---

## Engine 5 — Counterexample-Guided Constraint Synthesis

**Core concept:** Alternate program construction with adversarial verification.

- **Operational mechanism:** Encode candidate programs as constraints. Solve for a candidate satisfying known requirements. Search for an input that violates the specification. Add that counterexample and repeat.
- **Foundation:** Decidable constraint fragments and finite candidate elimination.
- **Knowledge from zero:** Begin with a grammar, executable semantics, and specifications—not solved programs.
- **Abstraction and reasoning:** In its basic form, this engine reasons through constraints but does not automatically invent reusable abstractions. Persistent parameterized constraints can support cross-task learning.
- **Coding feedback:** A verifier supplies counterexamples. Runtime observations can supplement verification when a complete formal specification is unavailable.
- **Memory:** Counterexample sets, solver clauses, candidate templates, and verified fragments.
- **Hardware:** Approximately 2–16 GB RAM on a CPU. Solver behavior can be highly irregular; difficult instances may consume the entire budget.
- **Strengths and limits:** Can deliver strong bounded correctness. Requires useful specifications and a tractable encoding. “Verifier timed out” is not equivalent to “program correct.”
- **Research connection:** Relevant constraint-synthesis literature was not verified in this retrieval pass. No specific external empirical claim is made here.
- **Falsification experiment:** Compare against enumeration on identical finite grammars, including deliberately weak or redundant counterexamples.
- **Required evidence:** Independently checked solutions and measurable reduction in total synthesis cost.
- **Status:** **PROVEN** finite elimination and bounded correctness when verification is complete. **HYPOTHETICAL** cumulative intelligence claim.

---

## Engine 6 — Equality-Saturation Concept Learning

**Core concept:** Learn over classes of equivalent programs rather than separate syntax trees.

- **Operational mechanism:** Represent equivalent expressions in an e-graph. Apply certified rewrites, saturate within resource limits, extract inexpensive programs, and identify reusable patterns across equivalence classes.
- **Foundation:** Equivalence relations, congruence, sound rewriting, and cost-based extraction.
- **Knowledge from zero:** Start with primitive semantics and a minimal sound rewrite set. New rewrites require certificates or explicit finite-domain validation.
- **Abstraction and reasoning:** Different surface forms can reveal the same underlying computation. This avoids learning duplicate concepts merely because syntax differs.
- **Coding feedback:** Verify rewrites against the execution semantics, then test extracted programs.
- **Memory:** Equivalence classes, rewrite certificates, abstractions, and versioned cost models.
- **Hardware:** Approximately 2–16 GB RAM. E-graph growth can become the principal bottleneck.
- **Strengths and limits:** Powerful for semantic normalization and abstraction. Unsound rewrites contaminate many conclusions; saturation does not guarantee tractable growth.
- **Research connection:** Directly supported by `egg` and `babble`. [github](https://egraphs-good.github.io/) [ucsd](https://cseweb.ucsd.edu/~npolikarpova/publications/popl23.pdf)
- **Falsification experiment:** Compare abstraction discovery on raw syntax with equivalence-aware discovery under identical execution and memory budgets.
- **Required evidence:** Fewer redundant abstractions and better held-out synthesis, with independently checked rewrite soundness.
- **Status:** **SUPPORTED** as representation and abstraction machinery. **PROVEN** equivalence preservation conditional on sound rules. **HYPOTHETICAL** as autonomous intelligence.

---

## Engine 7 — Active Finite-State Model Discovery

**Core concept:** Learn the behavior of stateful systems through carefully chosen interaction sequences.

- **Operational mechanism:** Issue action sequences, record outputs, split histories that behave differently, and construct a state-transition model. Search for sequences that distinguish competing state assignments.
- **Foundation:** Finite transition systems and behavioral distinguishability.
- **Knowledge from zero:** Begin without a model of the target, but with the ability to reset or otherwise control experiments.
- **Abstraction and reasoning:** Histories become equivalent when no permitted continuation distinguishes them. Planning operates over the resulting state model.
- **Coding feedback:** Learn APIs, parsers, or protocols, then synthesize implementations or test generators matching the discovered behavior.
- **Memory:** Observation tables, distinguishing sequences, transition models, and counterexamples.
- **Hardware:** Often approximately 0.5–4 GB RAM for small finite systems. Interaction cost may exceed compute cost.
- **Strengths and limits:** Well matched to stateful coding tasks. Hidden unbounded state, nondeterminism, and unavailable resets can break the formulation.
- **Research connection:** Specific active-automata literature was not verified here.
- **Falsification experiment:** Learn hidden bounded protocols while increasing state count and introducing controlled nondeterminism.
- **Required evidence:** Exact finite-model recovery or explicitly bounded predictive error, followed by correct generated implementations.
- **Status:** **PROVEN** correctness can be established by exhaustive finite-domain comparison. **HYPOTHETICAL** broader self-learning claim.

---

## Engine 8 — Abstract-State and Invariant Discovery

**Core concept:** Learn compact properties of program states instead of reproducing every execution.

- **Operational mechanism:** Gather traces, propose predicates or numerical regions, and check whether they hold initially and are preserved by transitions. Refine the abstraction when a counterexample invalidates it.
- **Foundation:** Inductive invariants. For invariant \(I\):

\[
\text{Init}\Rightarrow I,\qquad I\land T\Rightarrow I'
\]

A safety property follows if \(I\Rightarrow \text{Safe}\).
- **Knowledge from zero:** Begin with a restricted vocabulary of state properties or a mechanism that generates new predicates.
- **Abstraction and reasoning:** Learned invariants summarize infinitely many executions when induction conditions are proved.
- **Coding feedback:** Use invariant violations to locate bugs or reject candidate implementations.
- **Memory:** Verified invariants, applicability conditions, counterexamples, and dependencies.
- **Hardware:** Approximately 1–16 GB RAM; numerical fragments can be inexpensive, while richer reasoning can become intractable.
- **Strengths and limits:** Strong fit for correctness reasoning. Observed regularities are not invariants until checked; the chosen property language may exclude necessary facts.
- **Research connection:** Relevant formal-analysis literature was not verified in this pass.
- **Falsification experiment:** Infer invariants from short traces and test whether they certify unseen loop lengths and boundary cases.
- **Required evidence:** Independent checking of initiation, preservation, and safety implications.
- **Status:** **PROVEN** conditional invariant rule. **HYPOTHETICAL** automatic discovery and cumulative intelligence claim.

---

## Engine 9 — Proof-Constructing Learning

**Core concept:** Learn by constructing proofs, and obtain programs from constructive proof objects where the formal system permits it.

- **Operational mechanism:** Search proof trees in a restricted formal calculus. Reuse successful lemmas. Mine recurring proof structures into candidate lemmas or tactics.
- **Foundation:** Formal deduction and a small trusted proof checker.
- **Knowledge from zero:** Begin with axioms, inference rules, and definitions. These are substantial disclosed biases.
- **Abstraction and reasoning:** Lemmas summarize reusable reasoning; proof composition supports increasingly complex constructions.
- **Coding feedback:** Extract or associate executable programs with proofs, then compare actual execution with the formal semantics.
- **Memory:** Checked lemmas, proof terms, failed obligations, and dependency graphs.
- **Hardware:** Approximately 1–8 GB RAM for restricted theories. Proof search may still be combinatorial.
- **Strengths and limits:** Excellent auditability. Formalization effort, specification quality, and proof-search complexity can dominate.
- **Research connection:** No theorem-learning implementation was verified here.
- **Falsification experiment:** Evaluate whether self-discovered lemmas reduce proof search on held-out theorems compared with no-lemma and random-lemma controls.
- **Required evidence:** All proofs accepted by an independent checker, plus net transfer after counting lemma discovery.
- **Status:** **PROVEN** correctness relative to sound rules and accurate semantics. **HYPOTHETICAL** autonomous useful lemma learning.

---

## Engine 10 — Causal Intervention Learning

**Core concept:** Learn what changes outcomes by intervening on executable environments.

- **Operational mechanism:** Vary inputs, state variables, or program fragments. Compare controlled outcomes. Build structural models and choose interventions that distinguish alternative causal explanations.
- **Foundation:** Explicit intervention semantics and identifiable causal models under declared assumptions.
- **Knowledge from zero:** Begin without the environment’s causal graph, but with permitted intervention operations.
- **Abstraction and reasoning:** Reusable causal mechanisms support counterfactual predictions and targeted repairs.
- **Coding feedback:** Intervene on suspected bug locations, dependencies, or inputs; test whether predicted effects occur.
- **Memory:** Causal models, experiment provenance, uncertainty, and scope conditions.
- **Hardware:** Approximately 1–8 GB RAM for small discrete systems. Experiments and combinatorial variable interactions dominate cost.
- **Strengths and limits:** More informative than passive correlation for debugging. Confounding, incomplete intervention access, and state interactions can prevent identification.
- **Research connection:** Causal-learning literature was not verified here; this is a mechanism-level proposal.
- **Falsification experiment:** Use synthetic environments with known causal structure and compare intervention-driven discovery with passive trace analysis.
- **Required evidence:** Correct held-out intervention predictions and lower debugging cost—not merely correlation fit.
- **Status:** **PROVEN** only for explicitly derived, restricted identification cases. **HYPOTHETICAL** coding-intelligence claim.

---

## Engine 11 — Model-Based Reinforcement Learning with Learned Skills

**Core concept:** Learn a transition model and reusable action sequences through reward-guided interaction.

- **Operational mechanism:** Begin with empty transition counts. Explore a bounded environment, estimate action outcomes, plan over the learned model, and consolidate useful sequences into callable skills.
- **Foundation:** Finite-state decision processes, estimated transition probabilities, and bounded planning.
- **Knowledge from zero:** No pretrained policy or value function. The action vocabulary and reward definition remain supplied.
- **Abstraction and reasoning:** Skills compress action sequences; state abstraction can reduce planning size.
- **Coding feedback:** Actions edit programs or assemble syntax trees. Reward reflects verified progress, correctness, and resource use.
- **Memory:** Transition estimates, skill definitions, outcomes, and uncertainty.
- **Hardware:** Approximately 1–8 GB RAM for small tabular spaces. Program-edit state spaces become enormous.
- **Strengths and limits:** Learns through interaction and can optimize sequential decisions. Sparse reward, reward loopholes, and state explosion are fundamental problems.
- **Research connection:** Specific RL implementations and convergence results were not verified here.
- **Falsification experiment:** Compare learned models and skills against random exploration and direct search on identical program-construction environments.
- **Required evidence:** Reduced interactions and transfer of skills to new tasks without reward exploitation.
- **Status:** **HYPOTHETICAL** as a coding engine in this report; any formal guarantee would require a fully specified algorithm and assumptions.

---

## Engine 12 — Evolutionary Program Search

**Core concept:** Improve executable populations through variation and selection.

- **Operational mechanism:** Generate programs, execute tests, select candidates, mutate syntax or structure, and preserve diversity. Reusable modules may enter subsequent generations.
- **Foundation:** Stochastic optimization over program spaces.
- **Knowledge from zero:** Begin with random valid programs and primitive operations.
- **Abstraction and reasoning:** Modules can become reusable building blocks, but selection does not guarantee interpretable abstraction or systematic reasoning.
- **Coding feedback:** Fitness derives from execution, correctness checks, and complexity penalties.
- **Memory:** Populations, elite archives, module repositories, and behavioral diversity records.
- **Hardware:** Approximately 1–8 GB RAM; easily parallelized across CPU cores. Candidate execution is usually the principal cost.
- **Strengths and limits:** Requires no gradients and tolerates irregular objectives. Vulnerable to bloat, deceptive fitness landscapes, and enormous evaluation counts.
- **Research connection:** Evolutionary-programming literature was not verified in this pass.
- **Falsification experiment:** Compare evolution with random search using equal candidate-execution budgets; include a no-inheritance control.
- **Required evidence:** Better held-out correctness and cumulative module reuse, not merely higher training fitness.
- **Status:** **HYPOTHETICAL** for the specified self-learning objective. No empirical success rate is asserted.

---

## Engine 13 — Competitive Computational Ecology

**Core concept:** Learn through interactions among persistent specialist processes rather than one candidate program at a time.

- **Operational mechanism:** Maintain agents that propose solutions, tests, decompositions, or repairs. Give them finite execution credits based on independently verified contributions. Permit composition and replacement.
- **Foundation:** Distributed search and explicit resource-allocation dynamics.
- **Knowledge from zero:** Agents begin with simple random or enumerated behaviors, not pretrained expertise.
- **Abstraction and reasoning:** Stable interfaces and successful collaborations can form higher-level modules.
- **Coding feedback:** Contributions earn credit only when an external evaluator verifies them.
- **Memory:** Persistent agents, interface contracts, collaboration histories, and a verified result ledger.
- **Hardware:** Approximately 4–16 GB RAM. Communication and evaluation overhead can exceed useful computation.
- **Strengths and limits:** Potential specialization and resilience. Credit assignment, collusion, freeloading, and ecological instability are serious obstacles.
- **Research connection:** Artificial-life and multi-agent antecedents require verification before novelty or efficacy claims.
- **Falsification experiment:** Compare interacting agents with independent search processes under identical total budgets. Remove contribution accounting as an ablation.
- **Required evidence:** Gains caused by interaction and persistent specialization, not simply more parallel search.
- **Status:** **HYPOTHETICAL**.

**Distinct from Engine 12:** The unit of learning is a persistent interacting process with a role and interface—not merely a genotype evaluated independently.

---

## Engine 14 — Locally Plastic Recurrent Networks

**Core concept:** Learn internal dynamics through local changes rather than global supervised optimization.

- **Operational mechanism:** Initialize a recurrent network randomly. Update connections using local activity, timing, and a disclosed feedback signal. Stabilize dynamics with bounded weights or homeostatic constraints.
- **Foundation:** Dynamical systems and locally computable update rules.
- **Knowledge from zero:** No pretrained weights. Connectivity, neuron model, and plasticity rule are initial biases.
- **Abstraction and reasoning:** Repeated interaction may produce stable internal representations. Systematic symbolic reasoning is not guaranteed.
- **Coding feedback:** Encode observations and candidate actions; reward or error signals influence local updates.
- **Memory:** Connection strengths and persistent internal state.
- **Hardware:** Approximately 1–8 GB RAM for small networks on CPU. Simulated timing and sparse-event overhead matter.
- **Strengths and limits:** Could support continual adaptation without storing every example. Stability, credit assignment, forgetting, and precise code generation remain unresolved.
- **Research connection:** Neuroscience-inspired mechanisms require primary-source review and should not be justified by “the brain does it.”
- **Falsification experiment:** Test whether learned internal structure transfers beyond trained sequences; compare plastic, frozen, and randomly updated networks.
- **Required evidence:** Repeatable held-out improvement, stability across task sequences, and causal benefit from the learning rule.
- **Status:** **HYPOTHETICAL** for self-learning coding intelligence.

---

## Engine 15 — Fixed Dynamics with Adaptive Readout

**Core concept:** Use a fixed dynamical system to transform histories, while learning a smaller output mechanism.

- **Operational mechanism:** Feed observations into a fixed recurrent state system. Train a readout to predict outcomes or select actions. Reset and state-retention policies are explicit.
- **Foundation:** Feature construction through dynamics and supervised or online optimization of the readout.
- **Knowledge from zero:** Random fixed dynamics and untrained output weights.
- **Abstraction and reasoning:** Temporal patterns may become separable in state space. Compositional reasoning is limited unless supplied or learned elsewhere.
- **Coding feedback:** Learn to predict execution traces, errors, or useful edits.
- **Memory:** Readout parameters and, temporarily, recurrent state.
- **Hardware:** Approximately 0.5–4 GB RAM for small systems. Dense recurrent updates can become expensive.
- **Strengths and limits:** Low training overhead. Fixed features may be badly matched to tasks; precise algorithmic generalization is uncertain.
- **Research connection:** Reservoir-computing literature was not verified here.
- **Falsification experiment:** Train on short traces and test longer sequences, altered variable names, and unseen compositions. Compare against simple linear features.
- **Required evidence:** Improvement beyond superficial sequence interpolation and beyond the simple-feature baseline.
- **Status:** **HYPOTHETICAL** for coding competence.

**Distinct from Engine 14:** Internal dynamics do not learn; only the readout does.

---

## Engine 16 — Energy-Based Associative Constraint Learning

**Core concept:** Represent compatible program structures as low-energy configurations.

- **Operational mechanism:** Encode syntax choices, types, and behavioral constraints as variables. Learn compatibility terms from experience. Search by reducing energy, with exact validation of the resulting program.
- **Foundation:** Discrete optimization over an energy function:

\[
E(z)=\sum_i \phi_i(z_i)+\sum_{i,j}\psi_{ij}(z_i,z_j)+\cdots
\]

- **Knowledge from zero:** Begin with structural constraints and untrained empirical compatibility terms.
- **Abstraction and reasoning:** Learned higher-order factors can capture reusable patterns of compatible substructures.
- **Coding feedback:** Correct executions reinforce useful configurations; failures revise factors or add hard constraints.
- **Memory:** Learned factors, associated patterns, and validated solutions.
- **Hardware:** Approximately 1–8 GB RAM. Higher-order factors and combinatorial minimization can be costly.
- **Strengths and limits:** Supports completion from partial information. Local minima, spurious associations, and mixing syntactic validity with semantic correctness are major risks.
- **Research connection:** Relevant associative and energy-model literature was not verified here.
- **Falsification experiment:** Compare learned factors with hard constraints alone and shuffled compatibility factors.
- **Required evidence:** Faster discovery of independently correct programs, not merely lower internal energy.
- **Status:** **PROVEN** descent only for update schemes explicitly constructed to decrease energy. **HYPOTHETICAL** useful semantic learning.

---

## Engine 17 — Adaptive Cellular Computation

**Core concept:** Discover computation through local rules operating over a spatial state system.

- **Operational mechanism:** Define a grid or graph of cells. Search local transition rules and input/output encodings. Retain rules or motifs that realize useful transformations.
- **Foundation:** Discrete dynamical systems and finite local-state computation.
- **Knowledge from zero:** Begin with an untrained rule population and a disclosed topology.
- **Abstraction and reasoning:** Reusable spatial motifs may implement subcomputations. Reliable composition requires interfaces and timing conventions.
- **Coding feedback:** Evaluate transformations and optionally compile validated motifs into a restricted executable representation.
- **Memory:** Transition rules, motifs, encoding conventions, and validated compositions.
- **Hardware:** Approximately 0.5–8 GB RAM for bounded grids; CPU bit-parallel implementations may be feasible.
- **Strengths and limits:** Explores genuinely different computational substrates. Representation learning and reliable credit assignment are difficult; computational expressiveness does not imply learnability.
- **Research connection:** Artificial-life and unconventional-computation sources remain unverified in this pass.
- **Falsification experiment:** Require transfer of learned motifs to larger compositions; compare with fresh rule search at every task.
- **Required evidence:** Stable compositional computation and lower total search cost.
- **Status:** **HYPOTHETICAL**.

---

## Engine 18 — Differentiable Program Induction from Random Initialization

**Core concept:** Learn program choices through differentiable relaxations, then recover discrete executable programs.

- **Operational mechanism:** Represent operation choices with continuous weights. Execute a relaxed interpreter, optimize against generated tasks, discretize, and verify the result.
- **Foundation:** Continuous optimization of a surrogate objective.
- **Knowledge from zero:** Random parameters, no pretrained language model, and a supplied interpreter.
- **Abstraction and reasoning:** Internal representations or callable latent modules may emerge. Their correspondence to reusable algorithms must be tested.
- **Coding feedback:** Gradients derive from execution-related losses; final correctness requires discrete execution.
- **Memory:** Parameters, learned modules, and replay data.
- **Hardware:** Approximately 2–16 GB RAM for small CPU experiments. GPUs are optional, not assumed.
- **Strengths and limits:** Can exploit dense learning signals. Relaxation mismatch, unstable gradients, and poor length generalization can prevent reliable program recovery.
- **Research connection:** The retrieved DreamCoder paper establishes that a learned neural search policy can assist a synthesis system, but does not validate this differentiable-interpreter design. [acm](https://dl.acm.org/doi/10.1145/3453483.3454080)
- **Falsification experiment:** Compare relaxed training with direct discrete search and a frozen random model under equal compute.
- **Required evidence:** Correct discrete programs on held-out tasks and sizes, not only low relaxed loss.
- **Status:** **HYPOTHETICAL** for this engine.

---

## Engine 19 — Learning to Allocate Computation

**Core concept:** Learn which reasoning procedure to run, for how long, and when to stop.

- **Operational mechanism:** Treat search procedures as available actions. Record their cost and outcomes on task features. Allocate future computation using estimated success probability, uncertainty, and expected value.
- **Foundation:** Sequential decision-making over computational actions. A basic objective is:

\[
\text{expected verified progress}-\lambda\,\text{compute cost}
\]

- **Knowledge from zero:** Begin with no learned performance model. Primitive procedures must be disclosed; they cannot conceal pretrained intelligence.
- **Abstraction and reasoning:** Learn task families and which computational strategies work for them.
- **Coding feedback:** Verified solutions and measured search costs update the allocation policy.
- **Memory:** Task descriptors, procedure outcomes, cost models, and failure histories.
- **Hardware:** Approximately 0.5–4 GB RAM for the scheduler, excluding the procedures it invokes.
- **Strengths and limits:** Can avoid wasting compute. Cannot create competence absent from its available procedures; misleading task features and nonstationary costs can undermine transfer.
- **Research connection:** Algorithm-selection and computational-metareasoning literature must be verified before novelty claims.
- **Falsification experiment:** Compare against the best fixed allocation, uniform allocation, and an oracle allocation reported only as an unattainable upper bound.
- **Required evidence:** Lower total cost on untouched tasks, including exploration and scheduler overhead.
- **Status:** **HYPOTHETICAL** as a cumulative coding architecture.

**Distinct learned object:** A policy over reasoning computations, rather than a program, world model, or representation.

---

## Engine 20 — Proof-Indexed Repair Algebra

**Core concept:** Learn composable transformations from incorrect programs to correct ones, indexed by formal descriptions of failure.

**This is a proposed original construction, not an established invention. Its global novelty has not been verified.**

- **Operational mechanism:** Represent a failure as a violated contract plus a localized execution witness. Search for a repair operator with explicit preconditions and a postcondition guarantee. Store the operator together with its checked proof. On later tasks, match proof obligations rather than surface code and compose applicable operators.
- **Foundation:** Partial-function composition and contract implication. For operator \(R\):

\[
A(p,s)\Rightarrow B(R(p),s)
\]

Here \(A\) describes the defect and applicability conditions; \(B\) describes the guaranteed repaired property.
- **Knowledge from zero:** Begin with primitive edits, a restricted contract language, and no repair library.
- **Abstraction and reasoning:** Parameterized defect-to-repair transformations become abstractions. Reasoning consists of finding a sequence whose preconditions and guarantees compose.
- **Coding feedback:** Execution exposes defects; formal checking validates the general scope of a repair.
- **Memory:** Repair operators, proof certificates, applicability indices, counterexamples, and composition dependencies.
- **Hardware:** Approximately 2–16 GB RAM for a restricted language; proof search and operator synthesis dominate cost.
- **Strengths and limits:** Could learn transferable debugging knowledge. Preconditions may become so specific that no transfer remains. Repairs may interfere, and useful operators may be difficult to prove.
- **Closest verified connections:** Failure-derived constraints in Popper and library induction in DreamCoder. Those connections make novelty uncertain. [andrewcropper](http://andrewcropper.com/pubs/popper.pdf) [acm](https://dl.acm.org/doi/10.1145/3453483.3454080)
- **Falsification experiment:** Learn repair operators on one family of programs, then test structurally different programs with the same formal defect. Compare with ordinary edit search, unproved repair templates, and syntax-matched repair memory.
- **Required evidence:** Independently checked transferable contracts, successful composition, and net savings including operator discovery.
- **Status:** **PROVEN** repair composition only where the contracts and proofs establish it. **HYPOTHETICAL** acquisition, transfer, efficiency, and novelty.

**Potential distinguishing contribution:** The retained knowledge is a **proof-indexed algebra of repair transformations**, rather than a library of solutions or a cache of patches. Whether that distinction amounts to meaningful scientific novelty requires a dedicated prior-art investigation.

---

# 6. Originality assessment

The requirement to invent something genuinely new cannot be satisfied honestly by assigning new names to familiar mechanisms.

| Category | Engines | Assessment |
|---|---|---|
| Established mechanism families or direct adaptations | 1–12, 14–19 | No originality claim |
| Exploratory architecture requiring closer prior-art comparison | 13 | Interaction and contribution accounting need precise differentiation from existing distributed approaches |
| Concrete proposed construction | 20 | Mechanism specified, but meaningful novelty and effectiveness remain unestablished |

**No engine in this report should yet be announced as a proven original invention.**

For Engine 20, a legitimate novelty investigation would need to compare:
- What exactly is learned: patches, transformations, contracts, or proof strategies.
- Whether operator preconditions are learned or supplied.
- Whether proofs generalize beyond the observed repair.
- How operators compose without invalidating earlier guarantees.
- Whether the same construction already exists under another terminology.

If prior art already contains the mechanism, it should be reclassified—not defended by renaming it.

---

# 7. Resource evaluation

## 7.1 Budget assumptions

Dollar budgets cannot be converted into trustworthy compute quantities without local hardware and electricity prices.

The evaluations below assume:
- An already-owned consumer computer.
- No purchases made.
- No paid model APIs or outsourced intelligence.
- Free software, subject to license review.
- Human labor excluded from monetary cost but recorded separately.
- Electricity and hardware wear are not magically free.

**If the user has no usable computer, $0 cannot support execution.**

### Suggested experiment caps

These are conservative **planning caps**, not claims about what each amount of money purchases.

| Budget | Illustrative cap on an existing machine | Main purpose |
|---|---|---|
| $0 | Static analysis; optionally ≤1 CPU-hour if existing resources are allowed | Check definitions and tiny bounded cases |
| $10 | ≤10 CPU-hours; use available RAM | Identify obvious failures |
| $100 | ≤100 CPU-hours; controlled sequential experiments | Baselines, ablations, and transfer |
| $1,000 | ≤1,000 CPU-hours if actual costs permit | Replication, larger spaces, independent checking |

The actual cap must be reduced if measured costs exceed the budget.

For incremental power \(P\) watts, runtime \(t\) hours, and electricity price \(r\) per kWh:

\[
C_{\text{electricity}}=\frac{Pt}{1000}r
\]

Illustratively, 30 W for 100 hours consumes 3 kWh. That is an arithmetic example, **not a measured AXION power estimate**.

## 7.2 Per-engine budget fit

| # | Engine | $0 | $10 | $100 | $1,000 | Main bottleneck |
|---:|---|---|---|---|---|---|
| 1 | Bounded search | Prove tiny finite cases | Shallow enumeration | Transfer test | Larger bounded spaces | Exponential time |
| 2 | Bayesian hypotheses | Finite posterior example | Small hypothesis sets | Query-policy comparison | Broader replication | Hypothesis execution |
| 3 | MDL library induction | Analyze compression objective | Tiny corpus | Transfer and ablations | Multi-domain replication | Abstraction search |
| 4 | Logic induction | Inspect finite clause space | Tiny relational tasks | Recursive transfer | Larger clause spaces | Combinatorial search |
| 5 | Constraint synthesis | Verify encoding | Small finite problems | Counterexample comparisons | Solver stress tests | Solver complexity |
| 6 | Equality saturation | Check rewrite soundness | Small e-graphs | Abstraction comparison | Larger corpora | RAM growth |
| 7 | Finite-state discovery | Tiny exhaustive model | Small protocols | State-scaling study | More varied protocols | Query count |
| 8 | Invariant discovery | Prove simple rules | Small loops | Refinement ablations | Richer bounded theories | Property-language search |
| 9 | Proof learning | Check calculus | Small proof tasks | Lemma-transfer study | Larger restricted theories | Proof search |
| 10 | Causal learning | Analyze identifiability | Tiny controlled systems | Intervention comparison | Broader causal structures | Experiment count |
| 11 | Model-based RL | Inspect state/action model | Tiny tabular environment | Skills and transfer | Larger bounded environments | State explosion |
| 12 | Evolutionary search | Analyze encoding | Toy population | Equal-budget comparisons | Replicated scaling | Evaluations |
| 13 | Computational ecology | Analyze accounting | Tiny interacting pool | Interaction ablations | Multi-run ecosystem tests | Coordination overhead |
| 14 | Local plasticity | Analyze stability rule | Small network | Learning-rule controls | Continual-learning study | Credit assignment |
| 15 | Fixed dynamics/readout | Inspect feature model | Small trace tasks | Length-transfer tests | Multiple dynamics/settings | Feature inadequacy |
| 16 | Associative constraints | Check energy updates | Tiny completion tasks | Factor ablations | Larger constraint systems | Optimization traps |
| 17 | Cellular computation | Analyze finite rules | Tiny grids | Motif-transfer study | Broader composition tests | Rule-space search |
| 18 | Differentiable induction | Check relaxation | Tiny interpreter | Discretization comparisons | Larger controlled tasks | Optimization mismatch |
| 19 | Compute allocation | Analyze cost objective | Small portfolio | Held-out allocation study | Broader task mixtures | Exploration overhead |
| 20 | Repair algebra | Prove toy composition | Primitive repair cases | Cross-structure transfer | Independent replication | Contract synthesis |

**No budget listed establishes general intelligence.** More compute can strengthen a bounded experiment; it does not remove undecidability or guarantee generalization.

## 7.3 RAM, storage, and hardware discipline

- **Low-RAM candidates:** Streaming enumeration, small finite-state learning, small tabular models, and scheduling.
- **RAM-sensitive candidates:** E-graphs, solvers, large hypothesis populations, and proof archives.
- **Storage risk:** Saving every execution trace can cost more than retaining the learned model.
- **Recommended accounting:** Record peak RAM, CPU time, wall time, executions, stored bytes, and measured power where available.
- **Consumer-GPU dependence:** None is assumed. Engine 18 may benefit from one, but CPU-only testing should remain the baseline.
- **Time disclosure:** Report both learning time and later inference/search time. A fast final solver can conceal expensive acquisition.

---

# 8. Rigorous verification protocol

## 8.1 The pre-execution gate

Before running any engine, require:
1. **An exact algorithm:** “Discover useful abstractions” is not an algorithm.
2. **A disclosed initial state:** Primitives, priors, templates, and supplied examples.
3. **A restricted first domain:** Prefer decidable semantics and bounded execution.
4. **Explicit resource bounds:** Including timeouts and memory limits.
5. **A feedback model:** Define what the evaluator knows and reveals.
6. **Soundness arguments:** For every pruning rule, rewrite, certificate, or claimed guarantee.
7. **A falsifiable prediction:** State what observation would count against the mechanism.
8. **A reproducible experimental specification:** Seeds, task generation, stopping rules, and metrics.
9. **An independent acceptance checker:** Where feasible.
10. **No uncontrolled execution:** Generated code should have no network access or unrestricted filesystem access.

Passing this gate authorizes a controlled experiment. It does **not** prove the experiment will succeed.

## 8.2 Shared task protocol

Use task families separated by underlying structure, not just random example splits.

| Stage | Task type | What it tests |
|---|---|---|
| Primitive acquisition | Small finite arithmetic and Boolean transformations | Basic hypothesis learning |
| Structural learning | Lists, trees, and bounded recursion | Reusable algorithms |
| Composition | New combinations of previously acquired operations | Abstraction transfer |
| Stateful learning | Bounded protocols and APIs | Memory and dynamics |
| Repair | Incorrect programs with independently specified behavior | Error-driven learning |
| Distribution shift | New sizes, syntax, and structural combinations | Generalization limits |

The evaluator may possess a hidden reference implementation. The learner must not receive it.

### Avoid the closed-world trap

Generating both tasks and tests from the same narrow grammar can make a learner look broadly intelligent when it has only mastered that grammar.

Mitigations include:
- Independently authored held-out tasks.
- Structural splits.
- Different task generators.
- Adversarial boundary cases.
- Tests outside the training size range.
- Explicit claims restricted to the covered domain.

## 8.3 Baselines and negative controls

Every candidate needs:
- Fresh learning on each task, with no cumulative memory.
- A simple direct-search baseline.
- Randomized or shuffled learned knowledge.
- Equal total compute and interaction budgets.
- A supplied-knowledge baseline, clearly labeled as such.
- Engine-specific controls described above.

**Do not compare a cumulative learner’s test-time cost with a baseline’s total cost.** Both must pay for acquisition, storage, and maintenance.

## 8.4 Required ablations

| Claimed capability | Remove or alter | Question |
|---|---|---|
| Cumulative learning | Persistent memory | Does prior experience causally help? |
| Abstraction | Learned modules or representations | Is transfer more than memorization? |
| Active experimentation | Informative query selection | Do chosen experiments matter? |
| Formal reliability | Certificates or exact checking | What accuracy is lost without verification? |
| Efficient search | Learned ordering/allocation | Is improvement caused by better search? |
| Continual learning | Revisit earlier tasks after later learning | What is forgotten or corrupted? |

## 8.5 Evidence ladder

| Label | Permissible claim |
|---|---|
| **PROVEN** | A theorem with explicit assumptions, or exhaustive verification of a stated finite scope |
| **SUPPORTED** | Credible empirical evidence for a stated mechanism and domain |
| **HYPOTHETICAL** | A specified mechanism awaiting adequate proof or experiments |
| **FAILED** | A specified claim contradicted under declared test conditions |

A failed parameter setting does not refute an entire mechanism family. Conversely, a successful toy task does not support general intelligence.

**No engine receives a new FAILED designation here because no new experiments were conducted.** The exact universal-computation route is ruled out as an executable general solution, not experimentally “failed.”

---

# 9. Objective comparison and evidence ranking

A strict numerical ranking of all 20 would imply a level of comparability the evidence does not support.

The defensible ranking is **tiered and objective-specific**.

## 9.1 Ranking by evidence available in this investigation

| Evidence tier | Engines | Reason |
|---|---|---|
| **1 — Verified relevant empirical research** | 3, 4, 6 | Retrieved work directly addresses program learning, cumulative abstractions, or semantic representation |
| **2 — Strong bounded formal foundations; empirical audit incomplete** | 1, 2, 5, 7, 8, 9 | Clear restricted mathematical cores, but implementations and broader performance were not verified here |
| **3 — Serious candidate mechanisms; insufficient verified evidence for this objective** | 10, 11, 12, 14, 15, 16, 17, 18, 19 | Mechanisms can be specified, but this investigation cannot substantiate coding-intelligence claims |
| **4 — Exploratory architecture/construction** | 13, 20 | Both efficacy and architectural differentiation need substantial investigation |

This ranks **available support**, not ultimate potential.

Engine 18 could outperform others empirically; this report simply has not established that.

## 9.2 Strongest theoretical foundations

**Best for bounded correctness:**
- **Engine 5:** Finite constraint synthesis with complete verification.
- **Engine 8:** Inductive invariants.
- **Engine 9:** Checked formal proofs.
- **Engine 1:** Exhaustive finite search.
- **Engine 6:** Sound equivalence reasoning.

**Best as idealized reference theory:**
- **Engine 2**, connected to algorithmic probabilistic modeling.

But theoretical elegance does not establish computational feasibility. Exact universal models are explicitly incomputable. [hutter1](http://www.hutter1.net/publ/aixicplexx.pdf)

## 9.3 Most computationally efficient approaches

There is no domain-independent winner.

| Domain | Plausible efficient candidate | Qualification |
|---|---|---|
| Small finite protocols | 7 | Requires suitable interaction access |
| Restricted relational programs | 4 | Depends strongly on language bias |
| Algebraic equivalence and normalization | 6 | RAM growth can dominate |
| Tractable constraint fragments | 5, 8 | Hard instances may defeat solvers |
| Temporal prediction | 15 | Prediction is not full coding |
| Choosing among existing procedures | 19 | Savings must exceed exploration overhead |

These are **mechanistic expectations**, not measured comparative outcomes.

## 9.4 Most promising zero-pretraining approaches

The clearest auditable starts are:
- **1:** Primitive program enumeration.
- **4:** Primitive relations and empty learned rule sets.
- **5:** Grammar plus formal specification.
- **7:** Empty state model plus interaction access.
- **9:** Axioms and proof rules.
- **12:** Random valid programs.
- **20:** Primitive edits and no repair library.

None is bias-free.

## 9.5 Best candidates for cumulative learning

**Highest priority from the retrieved evidence:**
- **3 — Library induction:** Directly learns reusable executable abstractions.
- **4 — Predicate invention:** Learns reusable relational decompositions.
- **6 — Equivalence-aware abstraction:** Reduces syntactic fragmentation of knowledge.

**Promising but less established here:**
- **9 — Lemma learning.**
- **19 — Search-allocation learning.**
- **20 — Proof-indexed repair transformations.**

---

# 10. Most promising combinations

These are **combinations of the 20 engines**, not additional engines.

| Combination | Why it deserves investigation | Main risk |
|---|---|---|
| 4 + 3 | Learn relational programs, then consolidate reusable predicates and functions | Library growth may worsen search |
| 5 + 6 | Synthesize against specifications while sharing equivalent representations | Unsound rewrite or encoding assumptions |
| 3 + 19 | Learn abstractions and learn when using them is worthwhile | Overfitting to familiar task families |
| 7 + 5 | Learn a bounded state model, then synthesize a matching implementation | Learned model may miss behavior |
| 8 + 20 | Characterize defects with invariants and reuse certified repair transformations | Contracts may be too narrow |
| 9 + 3 | Learn reusable proof/program components | Formalization cost may overwhelm benefit |

**Do not combine everything initially.** A large hybrid can make it impossible to determine which mechanism caused improvement.

Each combination should first beat its components under equal total cost.

---

# 11. Biggest unsolved obstacles

### 11.1 Useful abstraction

Compression, repeated patterns, and semantic equivalence do not automatically identify abstractions that help future tasks.

The missing criterion is **future usefulness under a changing task distribution**.

### 11.2 Search versus learning cost

A learner may spend more discovering a reusable concept than it ever saves.

The decisive metric is:

\[
\text{net benefit}=\text{future savings}-\text{acquisition and maintenance cost}
\]

### 11.3 Specification acquisition

Correct code for the wrong specification is still wrong for the user.

Learning requirements from ambiguous language is a separate challenge from synthesis against exact tests.

### 11.4 Credit assignment

When a long generated program fails, which earlier choice should change?

This affects symbolic search, evolution, reinforcement learning, local plasticity, and differentiable approaches alike.

### 11.5 Continual learning without corruption

Retained knowledge can:
- Become obsolete.
- Conflict with newer knowledge.
- Increase branching.
- Spread unsound conclusions.
- Cause forgetting.
- Encode misleading correlations.

Cumulative memory needs provenance, scope, revision, and retirement.

### 11.6 Open-ended generalization

Larger input sizes, new compositions, and new domains can expose failures hidden by ordinary test splits.

No bounded benchmark settles unrestricted competence.

### 11.7 Autonomous curriculum quality

A system can generate endless tasks that exercise what it already knows.

The important question is whether it discovers **informative, learnable challenges that expand capability**, rather than producing self-confirming activity.

### 11.8 Verification cost

Formal checking is valuable, but the specifications, semantics, checker implementation, and hardware assumptions all matter.

A proof is only as applicable as its model.

---

# 12. A scientifically defensible discovery path

**Do not build AXION yet. The next step is a sharper investigation, not architecture commitment.**

### Step 1 — Complete the missing literature audit

Prioritize primary papers and implementations covering:
- Constraint-guided synthesis and program repair.
- Active state-machine learning.
- Invariant and theorem discovery.
- Evolutionary program synthesis.
- Causal representation learning.
- Continual and meta-learning.
- Local plasticity and dynamical computation.
- Artificial life and cellular computation.
- Algorithm selection and computational metareasoning.

For each paper, record:
- Supplied prior knowledge.
- Learned objects.
- Task distribution.
- Compute and memory.
- Baselines.
- Ablations.
- Generalization tests.
- Reproducibility.
- Claimed versus demonstrated scope.

### Step 2 — Formalize a common minimal environment

Specify:
- A small language.
- Exact operational semantics.
- Resource-bounded execution.
- Independently checked task specifications.
- A disclosed primitive set.
- A common accounting system.

Do not optimize the environment to favor a chosen engine.

### Step 3 — Apply the pre-execution proof gate

For each candidate, prove whatever is actually provable:
- Preservation properties.
- Sound pruning.
- Certificate validity.
- Finite termination.
- Resource bounds.
- Explicit limitations.

Reject mechanisms whose central operation remains undefined.

### Step 4 — Seek cheap disconfirmation first

The first authorized experiments should ask:
- Does memory improve unseen tasks?
- Does abstraction beat equivalent-size random structure?
- Does active querying reduce interactions?
- Does the learning rule outperform a frozen control?
- Does a claimed repair transfer beyond its original program?
- Does total cost improve after charging acquisition?

### Step 5 — Advance only surviving claims

A mechanism should advance because it survives independent checks—not because its explanation resembles intelligence.

---

## Final verdict

**What can be established now:**
- Bias-free learning from literal nothing is not a coherent operational starting point.
- Finite testing alone cannot prove arbitrary program correctness.
- Unrestricted universal verification is impossible.
- Bounded synthesis and formal certification can provide genuine, scoped guarantees.
- Retrieved research supports useful pieces of cumulative program learning, especially library induction, logic-program learning, and equivalence-aware abstraction.

**What remains unestablished:**
- Which of the 20 engines scales best.
- Whether any produces open-ended self-learning coding intelligence.
- Whether Engine 20 is meaningfully novel.
- Whether cumulative learning produces net savings across broad task distributions.
- Whether any proposed combination survives equal-budget comparison.

**The best evidence-backed lead is cumulative executable abstraction learning with explicit verification—not a commitment to transformers, neural networks, or any other substrate.**

Your final instruction should therefore be interpreted as:

> **Prove the formal claims before execution. Specify empirical claims so they can be disproved. Never present unrun experiments as established results.**

That standard is achievable. **“Prove all empirical effectiveness before running anything” is not.**
