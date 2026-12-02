# Changelog

All notable changes to PRAXIS. Version format: MAJOR.MINOR.PATCH.

## [1.2.0] — 2026-12-02 — "Atlas"

### Added
- **Repository-level repair** (`praxis repo PATH`): runs a repository's own
  pytest suite, groups failures by test file, localizes each failing test to
  the implementation module/function across packages, extracts literal
  assertion examples, synthesizes replacement bodies, and reruns the whole
  suite after every fix.
  - `--scan` (read-only failure report), `--apply` (write fixed modules
    back), `--json`, `--out DIR`, `--max-rounds`, `--max-cost`,
    `--budget`.
  - Repairs happen in a copy of the repository; `--apply` writes back only
    modules whose fixes reduced the failure count.
- **mini_ledger benchmark fixture** (`experiments/fixtures/mini_ledger/`): a
  three-module, 14-test package with 10 injected bugs; repaired 10/10 to
  14/14 passing in 4.5 s.
- **tests/test_repo.py**: 10 tests covering scan/report, copy-on-write,
  `--apply`, multi-module localization, green and no-test repos, `out_dir`
  and the end-to-end fixture run.
- **docs/REPO.md**: pipeline, measured results, safety model and limits.

### Changed
- Version 1.2.0; README evidence and roadmap updated.

## [1.1.0] — 2026-12-02 — "Studio"

### Added
- **PRAXIS Studio** ("praxis tui"): a full terminal UI with four tabs.
  - **TRAIN** — configure the self-learning loop (families, depth, rounds,
    budget, state dir, resume/quick-start), live telemetry cards (round,
    practice solve rate, held-out eval, library, memory, wall), practice-rate
    sparkline, progress bar, recent-round table and log; start/pause/stop,
    checkpoint, evaluate.
  - **USE** — natural-language *ask* (with example chips), curated *real*
    tasks, file *repair*, and a quick *bench*, with syntax-highlighted Python
    output and pytest verdicts.
  - **LIBRARY** — browse the learned Python vocabulary; load any saved state.
  - **HELP** — keys, what the numbers mean, architecture summary.
- TUI test suite (boot, tab navigation, a real short training run, ask flow).
- Self-contained SVG screenshots in docs/figures/tui_*.svg.

### Changed
- Version 1.1.0; textual>=8.2 added to requirements.

## [1.0.0] — 2026-12-02 — "Phoenix"

First official release: a self-learning coding engine that runs on a laptop
with no transformer and no pretrained weights.

### Added
- **Natural-language front end** (`praxis ask "..."`): a hand-written semantic
  parser maps English task descriptions to executable tasks, generates
  examples, solves them, and writes real Python.
- **Code repair** (`praxis fix --file ... --tests ...`): localizes a failing
  Python function from pytest output and assert examples, synthesizes a
  replacement body, rewrites the file, and reruns the tests.
- **Persistent learner state** (`praxis learn --state DIR`,
  `praxis resume --state DIR`): library, episodic memory, neural prior and
  solved traces survive across sessions.
- **Daemon mode** (`praxis daemon`): keeps practising in the background and
  checkpoints state.
- **Live dashboard** (`praxis dashboard`): self-contained HTML with solve-rate,
  unlock-rate, library growth and the learned Python vocabulary.
- **Fixed evaluation splits** across training seeds, release-quality evidence
  across 3 seeds, and a release self-check (`tests/test_release.py`).
- Packaging: `scripts/make_release.py`, `VERSION`, this changelog.

### Changed
- Evaluation now uses one fixed held-out split for every seed, so multi-seed
  means are comparable.
- `praxis.cli learn` can checkpoint resumable state.

## [0.2.0] — 2026-12-02 — "Compounding"

### Added
- Self-generated practice ("dreams"): the learner composes its own macros into
  new verified tasks.
- Chain composer over learned macros + builtin stages; iterated compression
  (mine → refactor → mine) inside one sleep phase.
- Real-Python layer: `praxis/codegen.py` (render, write files, pytest
  subprocess oracle) and 19 curated real tasks (`praxis/tasks_real.py`).
- Delayed learned prior: initial evaluation starts from a uniform heuristic.

### Results
- 2 seeds, 72 held-out tasks, trained at depth ≤ 2: full 0.556 → 0.819,
  library ablation 0.597, frozen 0.556. Depth-3 extrapolation 8/18 → 15/18,
  depth-4 7/18 → 11/18.
- `praxis.cli build` writes and pytest-verifies 19/19 real Python solutions.

## [0.1.0] — 2026-12-02 — "Prototype"

### Added
- Typed λ-DSL (83 primitives), type-directed bottom-up synthesis with
  observational-equivalence pruning.
- MDL abstraction library, hyperdimensional episodic memory, MLX neural prior,
  autotelic curriculum, wake/sleep learning loop.
- Synthetic compositional task distribution and the original ablations.
