# PRAXIS — a self-learning coding intelligence

PRAXIS is not a transformer and it does not use one. It is a from-scratch
learning system whose knowledge is **executable code**, whose learning signal is
**execution**, and whose memory grows while it runs. It is built for one
domain — writing small programs from examples — and it is designed to run well
on a laptop (this build targets an Apple M5, 16 GB, via MLX/Metal for the neural
parts).

The thesis: for domains with a verifiable outcome, **treat learning as
compression of behaviour into reusable programs**, not as gradient descent on
tokens. A frozen network cannot learn at test time, cannot retain a skill
without retraining, and cannot guarantee that what it produced is correct.
PRAXIS can do all three, and it compounds.

---

## 1. Why not a transformer?

The bottlenecks that motivate this design (sources in
`docs/RESEARCH-BOTTLENECKS.md` and `docs/RESEARCH-PRIOR-ART.md`):

1. **Weights are frozen at inference.** In-context learning is transient state;
   the same knowledge must be re-derived next session and never becomes
   permanent. Nothing in the transformer loop optimises for *retention*.
2. **Catastrophic forgetting.** Continual training overwrites old skills;
   replay/EWC mitigate but do not solve it. Append-only memory is the only
   known safe structure.
3. **Systematic/compositional generalisation is fragile.** Trained networks
   collapse on OOD compositions; symbolic programs generalise by construction.
4. **Unverifiability.** A token-probability model cannot certify its output.
   For code, execution is an exact oracle — the strongest supervision signal
   available, and transformers rarely exploit it in the loop.
5. **Compute/data hunger.** Scaling laws are language-modelling laws; at
   laptop scale they leave no room for a system that must improve itself.

PRAXIS inverts the assumptions: **learning happens during use**, **knowledge is
append-only code**, **correctness is checked by execution**, and **the model is
small enough to train and run on the machine you own**.

## 2. Architecture

```
          self-proposed curriculum (family, depth)
                        |
                        v
   +-----------------------------------------------+
   |  WAKE: solve one task                          |
   |                                                |
   |  episodic memory ----> candidate program       |
   |        |                    |                  |
   |        v                    v                  |
   |  typed program synthesis <--- learned prior    |
   |        |                                       |
   |        v                                       |
   |  execute on visible examples                   |
   |        |                                       |
   |        v                                       |
   |  hidden unit tests (holdout) -> pass / fail    |
   +-----------------------------------------------+
                        |
                        v
   +-----------------------------------------------+
   |  SLEEP (every K rounds)                        |
   |  * abstraction mining (MDL compression)        |
   |  * retrain neural prior on own traces          |
   |  * replay hardest earlier failures             |
   +-----------------------------------------------+
```

### 2.1 The language

A small, **typed lambda calculus** over Python values:

* base types `Int`, `Bool`, `Str` and one level of `List`;
* ~80 monomorphic primitives: arithmetic, comparisons, list map/filter/all/any,
  sort/reverse/take/drop/cons/append, string ops, conditionals;
* programs are unary functions, `lam xs. expr`; lambdas are free in the cost
  model, so `map(f)` costs `1 + cost(body of f)`.

Programs are executable Python semantics (the interpreter is the evaluator; the
renderer emits Python source). Every solution the system ships has passed
execution on held-out examples — no generated code is trusted without running.

### 2.2 Search: type-directed bottom-up enumeration + observational equivalence

`synthesize(problem)` enumerates well-typed terms by increasing operation
cost:

* **type-directed**: only well-typed applications are constructed;
* **observational equivalence**: every intermediate term gets a signature — its
  values on all visible example inputs (or probe inputs for function-valued
  terms). Two terms with the same signature are interchangeable for this task,
  so only the cheapest is kept. This is the single biggest pruning lever
  (Escher-style);
* **reachability + same-family type restriction**: only types that can appear on
  a path from input to output, within the problem's family, are enumerated;
* **value-size guards** keep pathological exponential terms out of the tables;
* **deadline and candidate budgets** are deterministic and honest — the solver
  is anytime.

The result is a solver that finds shallow programs in milliseconds and is
budget-bounded on deeper ones — leaving room for learning to make deep
problems shallow.

### 2.3 Library: learning by compression

Every solved program is a trace. Periodically PRAXIS mines **abstractions**:

* candidates are open subterms that occur in more than one solved task (the
  shape of a reusable stage, e.g. `map(lambda a: a*a, xs)`);
* candidate value = `uses * (nodes - 1) - 1` — the description length saved
  minus the one-slot definition cost, the Stitch-style pay-for-itself rule;
* each candidate is validated by execution on every applicable trace input,
  deduplicated behaviourally, and registered as a new primitive with
  `kind="abstraction"`.

This is the compounding mechanism: a chain that needed 4 operations now needs 3,
then 2. **Learning moves the frontier of what is solvable, it does not just make
the solver faster.**

### 2.4 Episodic memory (hyperdimensional recall)

Solved problems are stored in a bipolar hyperdimensional vector (D = 2048)
built from role–filler binding of type/value tokens, plus an exact-signature
index for O(1) recall. For a new task, the top-k nearest stored programs are
retrieved and **executed**; a hit must pass the visible examples. Memory is
append-only, so nothing is forgotten when new skills arrive.

### 2.5 Neural prior (and the transformer foil)

A tiny MLX model (11k parameters) reads problem-only features (types, output
structure, input statistics) and scores primitives; the synthesizer uses the
scores to order candidate applications. It is trained on **nothing but the
system's own solved traces** — a learned search heuristic, not a knowledge base.
On Metal it trains in under a second on tens of traces.

For comparison, `praxis/baselines.py` contains a genuinely from-scratch
transformer policy (123k parameters) trained on the same traces, which samples
programs and executes them. It is the foil, not a strawman: same data, same
task distribution, no pretraining.

### 2.6 Self-generated practice ("dreams")

The environment gives a task *space*; the learner decides what to practise.
Once abstractions exist, it composes them into new tasks, computes the target
outputs by executing the composition, filters degenerate/duplicate tasks, and
practises the rest. Those solved traces are chains of macros; after refactoring
they become single subterms, so the next compression pass can learn a macro
*over* macros. Dreams are how the library climbs its own ladder.

### 2.7 Autotelic curriculum

The learner chooses its own practice: a success-rate bandit over
`(family, depth)` buckets, with depth unlocked only when a family's recent solve
rate crosses a threshold, plus replay of past failures. The only input from
the environment is a *task space*; the curriculum — what to practise, in what
order — is produced by the learner from its own statistics.

### 2.8 Real-Python verification (codegen)

A synthesized program is not just interpreted: it is rendered to standalone
Python source, written to a `.py` file, and executed in a subprocess with
pytest against hidden unit tests. The runtime thus ships actual code and checks
it the way a human would. `praxis.cli build` learns for a while, then writes
one verified Python file per curated real task.

## 3. What is novel here, honestly

* **Integration**: search + MDL library + HDC recall + learned prior + autotelic
  curriculum, all from scratch, all on-device. Each part has prior art
  (DreamCoder, Stitch, Escher, HDC, DeepCoder); the loop and the evaluation
  protocol are the contribution.
* **Abstraction-conditioned search**: learned abstractions are injected into the
  enumerator as primitives, so compression directly changes search reachability.
* **Episodic program recall with execution verification** in an HDC memory.
* **Measured on a laptop**: every number in `docs/RESULTS.md` is reproducible
  with the scripts in `experiments/` on this machine.

We do **not** claim PRAXIS beats transformers at language modelling, general
code generation, or open-ended chat. We claim — and measure — that on a
verifiable compositional coding distribution it learns continuously, retains
skills append-only, and turns practice into abstractions, at a scale that fits
in 16 GB.

## 4. Falsifiable claims

| # | claim | measurement |
|---|---|---|
| C1 | practice improves held-out solve rate | eval curve, full arm vs frozen arm |
| C2 | improvement generalises past the practised depth | train depth<=2, evaluate depth 3–4 |
| C3 | abstractions are what unlock depth | `no_library` ablation |
| C4 | episodic recall is used and correct | memory-hit counts, verified hits |
| C5 | learned prior improves search | `no_prior` ablation |
| C6 | the transformer foil does not match this | same traces, same eval, equal-ish wall clock |
| C7 | all of it runs on this Mac | wall-clock numbers, `synth-bench` |

## 5. Limitations

* Domain-specific: it writes small typed functions, not arbitrary software.
* The DSL bounds what is expressible; the abstraction miner can only reuse what
  the DSL can express.
* Deep problems remain search-bound until enough abstractions exist; the
  learning curve is steepest early.
* The neural prior is a heuristic; its value is ordering, not capability.
* No natural-language input; specs are input/output examples.
* PRAXIS is not a foundation model and is not claimed to be one.
