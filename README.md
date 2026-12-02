# AXION

**AXION : Codename Phoenix** — a research workspace building a self-learning AI engine that runs on a laptop.

AXION is not another model download and not another transformer. The bet is
different: for domains with a verifiable outcome (code), learning should be
**compression of behaviour into executable programs** — not gradient descent on
tokens. A system should write code, run it, learn from the result, and keep what
it learns permanently.

The engine built here is **PRAXIS**.

## PRAXIS — the engine

> A self-learning coding intelligence. No transformer, no pretraining, no cloud.

PRAXIS synthesises typed programs from input/output examples, verifies them by
execution, and improves through its own practice:

- **execution-guided synthesis** — typed lambda DSL, observational-equivalence
  pruning, ~300k candidates/s on one M5 core;
- **learning by compression** — MDL abstraction mining turns solved programs
  into reusable Python functions, including macros over macros;
- **append-only memory** — hyperdimensional episodic recall of solved programs;
- **learned search heuristic** — an 11k-parameter MLX/Metal prior trained only
  on its own traces;
- **autotelic curriculum** — the learner proposes its own practice tasks,
  including self-generated ones;
- **real Python output** — solutions are written as .py files and verified with
  pytest in a subprocess;
- **repository-level repair** — runs a repo's own pytest suite, localizes
  failing tests to modules/functions, synthesizes fixes and re-checks the
  whole suite;
- **PRAXIS Studio** — a terminal UI for training, asking, repairing and
  inspecting the learned vocabulary.

### Measured (3 seeds, fixed held-out split)

| arm | initial | final | initially-failed now solved |
|---|---|---|---|
| full | 0.611 | **0.935** | 38/42 (90%) |
| no library | 0.611 | 0.648 | 5/42 |
| frozen | 0.611 | 0.611 | 0/42 |

Trained only on depth-≤2 compositions; evaluated on depth 3–4 programs it never
practised: **0.67 → 0.96** and **0.33 → 0.85**. Details:
PRAXIS/docs/FINDINGS_V1.md (local working tree).

Repository repair (v1.2): on a three-module, 14-test benchmark package with
10 injected bugs, PRAXIS repaired **10/10 functions** and went from 4/14 to
**14/14 tests passing in 4.5 s** — no transformer, no pretrained weights,
every fix verified by pytest. Details: PRAXIS/docs/REPO.md (local working tree).

## Quick start

The engine source currently lives in the local `PRAXIS/` working tree
(git-ignored while it stabilises).

~~~bash
cd PRAXIS
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python -m praxis.cli tui          # Studio: train, ask, repair, library
python -m praxis.cli demo         # self-learning loop, visible improvement
python -m praxis.cli ask "sum of squares"
python -m praxis.cli fix --file buggy.py --tests test_buggy.py
python -m praxis.cli repo experiments/fixtures/mini_ledger
python -m praxis.cli build        # learn, then write + pytest-verify real .py
python -m praxis.cli release-check
~~~

## Repository map

| path | what it is |
|---|---|
| `PRAXIS/` | the active engine, Studio TUI, experiments, tests, release artifacts |
| `Legacy/` | archived earlier research lines (FIR-003 microtest, LGS, AXION-SEED) |
| `README.md` | this file |

## Research notes

- Transformer bottlenecks: in-context learning is transient, forgetting is
  unsolved, compositional generalisation is fragile, and frozen weights cannot
  learn at test time.
- The counter-design: symbolic program core + execution oracle + append-only
  learned library + episodic memory + a small learned heuristic.
- Prior art that informed the design: DreamCoder, Stitch, Escher, DeepCoder,
  hyperdimensional computing, Bayesian program learning.
- What is genuinely new is the integrated loop and a measured, laptop-scale
  demonstration that compression-based learning compounds across compositional
  depth.

## Roadmap

- [x] research: transformer bottlenecks and candidate architectures
- [x] engine prototype: synthesis, library, memory, prior, curriculum
- [x] v1.0.0 release with 3-seed evidence and packaging
- [x] v1.1.0 PRAXIS Studio terminal UI
- [x] v1.2.0 repository-level repair and a multi-module repair benchmark
- [ ] multi-seed scale-up, transfer study, confidence intervals
- [ ] natural-language breadth beyond the 32 parsed patterns
- [ ] public dashboard and reproducible demo artifacts
- [ ] packaging, docs polish, contribution guide
- [ ] AXION Praxis 1.0

---

### Project progress

`[██████████░░░░░░░░░░]` **5 / 10 · 50%**

```
research        [done]
prototype       [done]
v1.0 release    [done]
Studio TUI      [done]
repo tasks      [done]
scale + transfer [next]
NL breadth
dashboard
docs + packaging
Axion : Praxis 1.0
```
