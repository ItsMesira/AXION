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
- **evidence dashboard** — one self-contained HTML page with confidence-interval
  tables, figures and a live repository-repair benchmark;
- **85 verified English phrases** (55 grammar patterns) with a documented,
  test-enforced grammar;

### Measured (5 seeds, fixed held-out split)

| arm | final held-out solve rate | 95% CI | initially-unsolved now solved |
|---|---|---|---|
| full | **0.933** | **[0.917, 0.956]** | **65/70 (93%)** |
| no library | 0.644 | [0.628, 0.661] | 7/70 (10%) |
| frozen | 0.611 | [0.611, 0.611] | 0/70 (0%) |

Trained only on depth <= 2, the full system reaches **0.98 at depth 3** and
**0.84 at depth 4** (frozen: 0.67 / 0.33). Paired full-frozen difference:
**+0.322 [+0.306, +0.344]**, p < 0.001. A from-scratch transformer foil on the
same traces scores 0.185 at depth <= 3 vs PRAXIS 0.963 (same-data comparison,
not compute-normalised).

**Transfer study — retracted after audit:** the 2.0.0 claim that learning does
not transfer across families was an artefact. Four of the sixteen unseen
evaluation tasks were identity-degenerate (identity was not searchable by any
arm; fixed in 2.0.1) and the remaining ones were already solved by the
learning-free solver, so the benchmark had no headroom. The null is
uninformative; a calibrated transfer benchmark is the next experiment. Details:
PRAXIS/docs/FINDINGS_V3.md (local working tree).

Repository-level repair (v1.2): 10/10 injected bugs across 3 modules, 4/14 ->
14/14 tests passing in 4.5 s, every fix verified by pytest.

**Calibrated transfer audit (v2.1).** A 21-task headroom pool across unseen
families, four paired arms x five seeds: transfer solved 2/21 tasks in one seed
(0.019 [0.000, 0.057]), frozen and chain_only 0/21. An attainability check
showed even a learner trained on the unseen families solves 0/25 candidate
tasks at the evaluation budget, so the pool is beyond every arm and transfer
remains unmeasured. Details: PRAXIS/docs/FINDINGS_V4.md (local working tree).

**Real-code repair (v2.1).** 0/6 testable standard-library functions repaired
from literal examples (synthetic mini_ledger fixture: 10/10). The measured
expressiveness gap is in PRAXIS/docs/REAL_REPAIR.md (local working tree).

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
python -m experiments.build_site --out docs/dashboard.html
python scripts/demo_artifact.py --out runs/demo_artifact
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

### Project progress

`[████████████████████]` **10 / 10 · 100%** — PRAXIS 2.1.0 "Navigator" shipped

| milestone | version | status |
|---|---|---|
| research: transformer bottlenecks, candidate architectures | — | ✅ done |
| engine prototype: synthesis, library, memory, prior, curriculum | — | ✅ done |
| first release + 3-seed evidence and packaging | v1.0.0 | ✅ done |
| PRAXIS Studio terminal UI | v1.1.0 | ✅ done |
| repository-level repair + multi-module repair benchmark | v1.2.0 | ✅ done |
| five-seed evidence with confidence intervals + transfer study | v2.0.0 | ✅ done (transfer retracted in 2.0.1) |
| natural-language breadth: 85 verified phrases / 55 patterns | v2.0.0 | ✅ done |
| public evidence dashboard + reproducible demo artifact | v2.0.0 | ✅ done |
| packaging, docs polish, contribution guide, release process | v2.0.0 | ✅ done |
| AXION Praxis 2.0 "Phoenix" | v2.0.0 | ✅ done (2.0.1 correction) |

v2.1.0 adds the calibrated transfer audit, real-code repair benchmark and
deterministic evaluation tooling on top of the same milestone set.

### Next research phase

`[███████████████░░░░░]` **3 / 4 · 75%**

- [x] calibrated transfer benchmark — built and run; no attainable headroom yet, transfer still unmeasured
- [ ] type-schematic abstractions — deferred: element vocabularies are disjoint and the pool has no attainable headroom
- [x] real-repository repair benchmark — mutation harness on real stdlib functions (0/6); synthetic control 10/10
- [x] evaluation rigor — explicit eval pools, deterministic candidate budgets, chain_only ablation, pre-registration
