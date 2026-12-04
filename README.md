# AXION

**AXION : Codename Phoenix** — a research workspace building a self-learning
AI engine that runs on a laptop.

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
  pruning, on the order of 300k candidates/s on one M5 core;
- **learning by compression** — MDL abstraction mining turns solved programs
  into reusable stages, including macros over macros;
- **append-only memory** — episodic recall of solved programs, holdout-checked;
- **learned search heuristic** — an ~11k-parameter MLX/Metal prior trained only
  on its own traces;
- **autotelic curriculum** — the learner proposes its own practice tasks,
  including self-generated ones;
- **real Python output** — solutions are written as .py files and verified with
  pytest in a subprocess;
- **repository-level repair** — runs a repo's own pytest suite, localizes
  failing tests, synthesizes fixes and re-checks the whole suite;
- **natural language** — 85 verified English phrasings (55 grammar patterns),
  with "did you mean" suggestions, plus a local memory that learns verified
  vocabulary from corrections or input/output examples and, when no known
  plan fits, synthesizes a new program from the demonstrations
  (`praxis teach`).

### Latest measured state

Release evidence (v2.1.0, tag `v2.1.0`, five seeds, fixed held-out split):

| arm | solve rate | 95% CI | initially-unsolved now solved |
|---|---|---|---|
| full | **0.933** | **[0.917, 0.956]** | **65/70 (93%)** |
| no library | 0.644 | [0.628, 0.661] | 7/70 (10%) |
| frozen | 0.611 | [0.611, 0.611] | 0/70 (0%) |

Trained only on depth <= 2, the full system reaches **0.98 at depth 3** and
**0.84 at depth 4** (frozen: 0.67 / 0.33). Paired full-frozen difference:
**+0.322 [+0.306, +0.344]**, p < 0.001.

The working tree carries unreleased engine fixes (holdout-checked memory,
chain-search stages, base-language fallback). With them, the 36-task held-out
grid reaches **36/36 = 1.000** in all five seed runs. Training is wall-clock
budgeted, so an individual run can still land at 35/36; the next fix is
candidate-capped training. The released 0.933 is the frozen five-seed evidence
and remains the number to cite for v2.1.0.

Current suite: **145 tests passing**; `release-check` green.

**Transfer study — retracted after audit (2.0.0), still unmeasured (2.1).**
The 2.0.0 null was an artefact: identity-degenerate tasks and no headroom. The
2.1 calibrated pool solved 2/21 tasks in one seed (0.019 [0.000, 0.057]); the
corrected attainability check finds 2/25 attainable candidates — the same two
tasks. Two tasks is not a transfer measurement. Details:
`PRAXIS/docs/FINDINGS_V4.md`, `PRAXIS/docs/RESULTS_TRANSFER_POOL.md`.

**Real-code repair (v2.1).** 0/6 testable standard-library functions repaired
from literal examples; the synthetic mini_ledger fixture is 10/10. The gap is
DSL expressiveness, not search budget. With the experimental string vocabulary
and optional-argument repair, `string.capwords` is repaired (1/7 targets);
the rest need a richer literal pool. Details: `PRAXIS/docs/REAL_REPAIR.md`,
`PRAXIS/docs/DSL_EXTENSION.md`.

## PRAXIS Studio — desktop app

A native desktop cockpit, not a website. Built with customtkinter; every screen
is wired to the real engine.

- **Overview** — held-out mastery rail (baseline 0.611 to the latest score),
  library/memory counts, reference five-seed table, recent rounds.
- **Train** — start/stop self-practice (120/240/400 rounds) with a live round
  counter, solve-rate sparkline, library/memory growth and log. State saves to
  `runs/gui_state` and reloads next launch.
- **Chat** — a real request: parse -> typed task -> synthesize -> write .py ->
  pytest. Shows the program in monospace and the test result. Close phrasings
  get "did you mean" suggestions; unsupported asks say so.
- **Library** — every abstraction the engine invented, with type, body, uses.

```bash
cd PRAXIS
. .venv/bin/activate
pip install -r requirements-gui.txt
python -m gui.main
```

`python -m gui.main train` opens a page directly;
`python -m gui.main chat --ask "sum of squares"` runs a demo question.

## Progress site

`site/` is a static, publishable progress report in the same design language:
cream paper, one teal accent, a 640px reading column, and a learning rail that
fills from the baseline. All facts live in `site/data.js`; edit that one file.

```bash
cd site && python3 -m http.server 8000     # preview at localhost:8000
```

Publish by uploading `site/` to any static host. The site deliberately keeps
two measurements separate: five-seed release **0.933** and latest local
**1.000** on the 36-task grid.

## Quick start

```bash
cd PRAXIS
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python -m praxis.cli info
python -m praxis.cli demo          # learning loop, visible improvement
python -m praxis.cli ask "sum of squares"
python -m praxis.cli fix --file buggy.py --tests test_buggy.py
python -m praxis.cli repo experiments/fixtures/mini_ledger
python -m praxis.cli build         # learn, then write + pytest-verify real .py
python scripts/demo_artifact.py --out runs/demo_artifact
python scripts/self_learn_demo.py  # fresh vs practised, same held-out tasks
python -m praxis.cli release-check
```

## Repository map

| path | what it is |
|---|---|
| `PRAXIS/` | active engine: language, learning loop, experiments, tests, releases |
| `PRAXIS/gui/` | PRAXIS Studio desktop app |
| `site/` | static progress site (publishable, no build step) |
| `design.md` | visual system for the app and site |
| `design/shots/` | verified screenshots of the app and site |
| `Legacy/` | archived research lines (FIR-003 microtest, LGS, AXION-SEED) |

## Research notes

- Transformer bottlenecks: in-context learning is transient, forgetting is
  unsolved, compositional generalisation is fragile, frozen weights cannot
  learn at test time.
- The counter-design: symbolic program core + execution oracle + append-only
  learned library + episodic memory + a small learned heuristic.
- Prior art: DreamCoder, Stitch, Escher, DeepCoder, hyperdimensional computing,
  Bayesian program learning.
- What is new here is the integrated loop and a measured, laptop-scale
  demonstration that compression-based learning compounds across depth.

### Project progress

`[####################]` **10 / 10 · 100%** — PRAXIS 2.1.0 "Navigator" shipped

| milestone | version | status |
|---|---|---|
| research: transformer bottlenecks, candidate architectures | — | done |
| engine prototype: synthesis, library, memory, prior, curriculum | — | done |
| first release + 3-seed evidence and packaging | v1.0.0 | done |
| PRAXIS Studio terminal UI | v1.1.0 | done |
| repository-level repair + multi-module repair benchmark | v1.2.0 | done |
| five-seed evidence with confidence intervals + transfer study | v2.0.0 | done (transfer retracted in 2.0.1) |
| natural-language breadth: 85 phrases / 55 patterns | v2.0.0 | done |
| public evidence dashboard + reproducible demo artifact | v2.0.0 | done |
| packaging, docs, contribution guide, release process | v2.0.0 | done |
| AXION Praxis 2.0 "Phoenix" | v2.0.0 | done (2.0.1 correction) |

v2.1.0 adds the calibrated transfer audit, real-code repair, deterministic
evaluation tooling, the desktop Studio and the progress site.

### Next research phase

`[###############-----]` **3 / 4 · 75%**

- [x] calibrated transfer benchmark — built and run; 2 attainable tasks, too
  small a base, transfer still unmeasured
- [ ] type-schematic abstractions — deferred: element vocabularies are disjoint
  and the pool has only 2 attainable tasks
- [x] real-repository repair benchmark — 0/6 stdlib functions; synthetic 10/10;
  `string.capwords` recovered with the experimental string vocabulary
- [x] evaluation rigor — explicit eval pools, deterministic candidate budgets,
  chain_only ablation, pre-registration


For anyone that wants to to see /Legacy Comes back to life,
It WILL come back. But we will be retiring /Legacy on 1 Jan 2026.
We will improve it and it will come backs as a new model.
