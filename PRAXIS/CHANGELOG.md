# Changelog

All notable changes to PRAXIS. Version format: MAJOR.MINOR.PATCH.

## Unreleased

- **Language memory (experimental).** `praxis/paraphrase.py`: teach the
  parser a new phrasing by pairing it with a supported one
  (`praxis teach "flip the list" --as "reverse the list"`) or by giving
  input/output examples (`--example "[1,2,3,4]" "[4,3,2,1]"`). Example mode
  executes every supported plan against the demonstrations; if exactly one
  plan fits, the phrase becomes an alias to it, with safe substitutions
  derived where possible. If no plan fits and at least six examples are
  given, the synthesizer builds a new program, holds out part of the examples
  to check generalization, and binds the phrase to the term. Every rule is
  re-verified by execution and stored in the git-ignored
  `runs/language_memory.json`. The built-in grammar and the static
  85-phrase catalogue are unchanged.
- **Correction (2026-12-03).** `experiments/select_attainable_pool.py`
  trained its in-distribution reference learner on five of six families,
  omitting `iint`. The published attainability result (0/25) is therefore
  wrong; with all six families it is 2/25 (both `iint` depth 5, prior-guided
  search), exactly the two tasks the transfer arm solved in seed 4. The
  transfer conclusion is unchanged: a two-task effect is not evidence of
  transfer. See docs/FINDINGS_V4.md §3.
- **Experimental (off by default).** `praxis/strprims.py`: seven opt-in string
  primitives (`split_ws`, `join_sp`, `capwords`, `strip`, `starts_with`,
  `ends_with`, `replace`) with a scoped `string_prims_enabled()` context
  manager and 8 tests. Import has no side effects, so the 2.1.0 search space is
  unchanged.
- `praxis/repair.py`: optional trailing parameters with defaults are accepted
  when every test call passes one positional argument, so functions such as
  `capwords(s, sep=None)` can be repaired.
- `experiments.repo_mutation_bench --with-strprims`: explicit opt-in run with
  the string primitives. Measured **1/7** (`string.capwords`) vs 0/7 default;
  the remaining six are blocked by the four-symbol literal pool. See
  docs/DSL_EXTENSION.md.

## [3.1.0] — 2026-12-04 — "English"

The English wave: PRAXIS reads a bounded, declared fragment of English into
typed executable terms and answers from verified execution.

### Added

- `praxis/lang/`: a typed compositional parser for the declared fragment
  (`docs/LANGUAGE.md` v1.0): morphology, monomorphic lexicon, typed chart
  parsing with semantic actions, discourse state, ambiguity detection with a
  one-question clarification, refusal policy, arithmetic word-problem frames
  and finite-domain deduction. Answers are `praxis.term.Term`s executed by
  the existing interpreter.
- ECT: the English Comprehension Tribunal v0 (development, frozen 160 prompts)
  and v1 (sealed release instrument, 160 prompts, 10 categories, 96 dev / 64
  heldout), with `experiments.english_eval` arms `ask`, `chat` and `parse2`.
- Verified vocabulary learning: `praxis.lang.learn.LanguageMemory` admits a
  learned word only after its rewritten examples execute; invalid corrections
  are rejected; rules persist with evidence.
- English self-play: `experiments.closure_sampler` generates wording variants,
  parses them back, admits verified aliases and records the counts.
- `praxis language coverage | parse | card`; the generated language card
  (`docs/LANGUAGE_CARD.md`) is checked by `release-check` and fails on drift.
- `experiments.language_learning`, `experiments.language_report`,
  `experiments.english_eval`, `experiments.ect`.

### Changed

- The chat reasoner, intent and context are adapters over `praxis.lang`:
  legacy grammar first, then learned memory, then the language parser; chat
  refusals carry the language boundary and the detailed voice discloses the
  chosen reading.
- `praxis.chat.context` is a compatibility shim over `praxis.lang.stages`.

### Fixed

- `praxis/lang` never applies non-primitive heads: predicate composition
  merges bodies instead of building higher-order applications the interpreter
  cannot evaluate.

## [2.1.0] — 2026-12-03 — "Navigator"

The calibration release: build a transfer evaluation with verified headroom,
run it honestly, and measure real-code repair. Both headline results are
negative and are reported as such.

### Added
- praxis/reference.py: rebuild a generated task's reference program from its
  chain, so reference cost is computable without search.
- experiments/calibrate_transfer.py: build a headroom-calibrated eval pool
  (non-degenerate tasks that fail the learning-free budget but have a reference
  cost within reach). Generates a 21-task pool across str/slist/iint.
- experiments/check_transfer_headroom.py: audit an eval set for headroom
  (baseline fails, larger budget succeeds) instead of assuming it.
- experiments/select_attainable_pool.py: select tasks that an in-distribution
  learner actually solves but the frozen baseline does not.
- experiments/exp_transfer.py --pool / --eval-every / --deterministic-eval.
- experiments/report_pool.py: calibrated-pool report with bootstrap CIs and
  paired comparisons.
- experiments/repo_mutation_bench.py: mutation-repair benchmark on real
  standard-library functions, with honest exclusion of non-discriminating
  targets.
- docs/FINDINGS_V4.md, docs/RESULTS_TRANSFER_POOL.md, docs/REAL_REPAIR.md,
  docs/PREREG_v2.1.md.

### Changed
- LoopConfig.eval_pool: explicit held-out task triples replace the generated
  eval grid for calibration studies.
- LoopConfig.eval_deterministic: candidate-capped evaluation budget (60 s
  wall-clock safety valve).
- LoopConfig.use_chain_search plus the chain_only arm: separates the learner's
  generic search procedure from learned content.
- Transfer remains unmeasured: on the calibrated pool transfer solved 2/21
  tasks in one of five seeds, frozen and chain_only solved 0; an attainability
  check showed even a family-trained learner solves 0/25 of the candidates, so
  the pool has no attainable headroom (corrected 2026-12-03 — see Unreleased).
- Real-code repair: 0/6 testable standard-library functions repaired (the
  synthetic mini_ledger fixture remains 10/10).

## [2.0.1] — 2026-12-03 — "Phoenix" patch

### Fixed
- **Identity functions are now synthesizable.** Cost-driven enumeration never
  produced a bare variable, so any task whose reference collapses to the
  identity on the sampled inputs was unsolvable for every learner.
  `search.synthesize` now returns a verified cost-0 identity program when the
  function is typed X -> X and the examples (and holdout) are consistent with
  identity. Tests: `tests/test_search.py`.

### Changed
- **The 2.0.0 transfer result is retracted.** A post-hoc audit found that four
  of the sixteen unseen evaluation tasks were identity-degenerate and that the
  learning-free solver already solves 15/16 after the identity fix, so the
  benchmark had no headroom. The null result is uninformative about transfer;
  docs/FINDINGS_V3.md and docs/RESULTS_TRANSFER.md now say so, and an
  `experiments/check_transfer_headroom.py` audit tool is committed.
- Main five-seed evidence is unaffected: none of its 36 evaluation tasks are
  identity-degenerate (the affected families were `str`/`slist` in the
  transfer study).

## [2.0.0] — 2026-12-02 — "Phoenix"

The consolidation release: five-seed evidence with confidence intervals, a
published transfer study (negative), a broadened natural-language front end, a
self-contained evidence dashboard, packaging and a reproducible demo artifact.

### Added
- **praxis/stats.py** — percentile bootstrap CIs, Wilson intervals and paired
  bootstrap arm comparisons (pure Python, tested in tests/test_stats.py).
- **Five-seed evidence** for the headline matrix: full 0.933 (95% CI
  [0.917, 0.956]), 65/70 initially-failed tasks unlocked; no_library 0.644;
  frozen 0.611. Paired full-frozen difference +0.322 [+0.306, +0.344].
  Regenerated docs/RESULTS_V1.md with CIs, paired tests, per-seed table.
- **Transfer study** (experiments/exp_transfer.py, experiments/report_transfer.py):
  train on ilist/iagg/ipred, evaluate on str/slist, 3 conditions x 5 seeds.
  Result: no measurable transfer (all conditions 0.688); reported as a negative
  result in docs/FINDINGS_V3.md and docs/RESULTS_TRANSFER.md.
- **Natural-language breadth**: 32 -> 85 verified English phrases and 55
  grammar patterns, including triple/decrement maps, int triple/decrement,
  odd predicate, "last k", and removal phrasings; docs/NL.md documents the
  grammar, adding a phrase, and the advertised-only-if-solvable rule.
- **Evidence dashboard** (experiments/build_site.py): self-contained
  docs/dashboard.html with embedded figures, CI tables, transfer results and a
  fresh repository-repair benchmark card.
- **Reproducible demo artifact** (scripts/demo_artifact.py): natural language,
  code repair, repository repair and a short learning run, each executed and
  checked; writes runs/demo_artifact/{manifest.json,DEMO.md}.
- **Packaging**: pyproject.toml with a "praxis" console script, optional
  mlx/tui/viz/test extras, CONTRIBUTING.md and docs/RELEASE.md with the
  release checklist.
- **docs/FINDINGS_V3.md**: new evidence document with protocol, CIs, transfer
  null result, threats to validity and reproduction commands.

### Changed
- Version 2.0.0 ("Phoenix"); README evidence, roadmap and progress bar updated.
- reproduce.sh now reproduces the 5-seed matrix, the transfer study and the
  dashboard.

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
