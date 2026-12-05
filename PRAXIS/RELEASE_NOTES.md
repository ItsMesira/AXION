# PRAXIS 3.1.0 — release notes

**A self-learning engine that reads a bounded fragment of English and answers
from verified execution — no transformer, no pretrained weights, no network.**

PRAXIS writes typed programs from examples, verifies them by execution, and
learns from corrections. 3.1.0 adds the English wave: a compositional parser
from English to the engine's typed lambda calculus, a frozen comprehension
instrument, a calibrated honesty policy, discourse, closed-world reasoning,
and verified vocabulary learning.

## New in 3.1.0 — English understanding

- **English to typed meaning.** A monomorphic lexicon and a typed chart
  parser turn instructions, questions, multi-sentence tasks, rules, word
  problems and unary deductions into `praxis.term.Term`s, executed by the
  existing interpreter. The fragment is declared in `docs/LANGUAGE.md` v1.0.
- **Honesty by construction.** Ambiguity that changes the answer becomes one
  clarifying question with named readings; out-of-fragment requests are
  refused with a named boundary; a wrong value is never guessed. The
  measured false-answer rate is on the language card.
- **Discourse and reasoning.** Typed discourse state resolves pronouns,
  ellipsis and repairs; word-problem quantity frames and finite-domain
  deduction produce answers with replayable derivations.
- **Verified vocabulary learning.** A correction is admitted only after its
  rewritten examples execute; invalid corrections are rejected; learned
  rules persist with evidence.
- **The official claim.** The English Comprehension Tribunal v1 is a sealed
  160-prompt instrument; `docs/LANGUAGE_CARD.md` is generated from its
  report and `release-check` fails if the card drifts from the measurement.
  `praxis language parse|coverage|card` exposes the layer.
- **Chat adapters.** The Studio/CLI chat reasoner, intent and context are
  adapters over the language layer; the detailed voice discloses the chosen
  reading.

The release claim is bounded: this is not open-domain English, has no world
knowledge, no translation and no free prose, and the ECT v1 instrument is
agent-authored and non-independent. Read `docs/LANGUAGE_CARD.md` for the
measured numbers and `docs/LANGUAGE.md` for the envelope.

## Earlier: 2.1.0

## New in 2.1.0 — calibrated transfer audit and real-code repair

Two questions, two honest negatives, plus the tooling to keep asking them.

- **A calibrated transfer benchmark.** Tasks are now selected by rebuildable
  reference cost (praxis/reference.py) and audited for headroom
  (experiments/check_transfer_headroom.py). The 21-task pool across str, slist
  and iint has reference costs 1-12 and no identity-degenerate tasks.
- **The pooled study.** Four paired arms x five seeds: frozen (no learning, no
  chain search), chain_only, transfer (trained on ilist/iagg/ipred only) and
  mixed. Transfer solved 2/21 tasks in one seed (0.019 [0.000, 0.057]);
  frozen and chain_only solved 0. That is a suggestive signal, not evidence.
- **Why it is still unmeasured.** The attainability check was corrected on
  2026-12-03: the mixed learner had been trained on five of six families
  (`iint` omitted). With all families it solves 2/25 of the frozen-failure
  candidates — exactly the two tasks transfer solved in seed 4. A two-task
  base cannot measure cross-family transfer.
- **Real-code repair benchmark.** Real standard-library functions with identity
  stubs: 0/6 testable functions repaired from literal examples. The synthetic
  mini_ledger fixture remains 10/10. This quantifies the DSL expressiveness gap
  instead of hiding it.
- **Evaluation rigor.** Explicit eval pools, deterministic candidate-capped
  evaluation, the chain_only ablation, and a pre-registered follow-up protocol
  (docs/PREREG_v2.1.md).

The five-seed headline evidence (0.933 [0.917, 0.956] full, 0.611 frozen) is
unchanged.

## New in 2.0.1 — correction release



- **Identity programs are now searchable.** A correct implementation that is
  the identity function (typed X -> X) is returned as a verified cost-0
  program instead of being missed by cost-driven enumeration.
- **The 2.0.0 transfer result is retracted.** The post-hoc audit showed the
  unseen evaluation set was saturated: identity-degenerate tasks failed for
  every arm, and after the identity fix the learning-free solver already
  solves 15/16 tasks. There is no headroom in which a transfer effect could
  appear, so the null is uninformative. FINDINGS_V3, RESULTS_TRANSFER, the
  README and the dashboard now say so.
- New reproducible audit tool: `experiments/check_transfer_headroom.py`.
- The five-seed main evidence is unaffected (0 identity-degenerate tasks in
  its evaluation split); the headline numbers do not change.

## New in 2.0.0 — "Phoenix"



The consolidation release. Everything below is measured on this machine and
reproducible from committed code.

- **Five-seed headline evidence with confidence intervals**: full system
  0.933 [0.917, 0.956] held-out solve rate, 65/70 initially-failed tasks
  unlocked; frozen control 0.611 (paired difference +0.322 [+0.306, +0.344],
  p < 0.001). Removing the learned library drops it to 0.644.
- **Depth generalisation**: trained only on depth <= 2, the full system reaches
  0.98 at depth 3 and 0.84 at depth 4 (frozen: 0.67 / 0.33).
- **Transfer study, reported negative**: training on three families gives
  exactly the learning-free score (0.688) on two disjoint families, while
  held-in performance reaches 0.93. No cross-family transfer at this scale;
  docs/FINDINGS_V3.md states what is and is not supported.
- **Natural language breadth**: 85 verified English phrases / 55 grammar
  patterns, up from 32, with a documented grammar and add-a-phrase recipe.
- **Evidence dashboard**: docs/dashboard.html is a single offline HTML file
  with the tables, CIs, figures and a live repository-repair benchmark.
- **Reproducible demo artifact**: one command runs natural language -> code,
  code repair, repository repair and a short learning loop, and writes a
  manifest with pass/fail for each step.
- **Packaging**: `pip install -e ".[all]"` installs the `praxis` console
  script; CONTRIBUTING.md and docs/RELEASE.md define the workflow and gates.

## New in 1.2.0 — repository repair



"python -m praxis.cli repo PATH" repairs a whole repository, not one file:

- runs the repository's own pytest suite and groups failures by test file;
- localizes each failing test to the module and function that implements it
  (imports first, then every module scored by the failing function names);
- reads the literal `assert f(x) == y` examples from the failing test file;
- synthesizes a replacement body, splices it into the function, reruns the test
  file, and keeps the edit only if the failure count strictly went down;
- reruns the full suite after every fix and repeats until green. `--scan`
  reports failures read-only, `--apply` writes verified fixes back, `--json`
  emits the full report.

Measured on the three-module mini_ledger fixture (14 tests, 10 injected bugs):
10/10 functions repaired, 4/14 -> 14/14 tests passing, 4.5 s, no transformer
and no pretrained weights. Details and limits: docs/REPO.md.

## New in 1.1.0 — PRAXIS Studio

"python -m praxis.cli tui" opens **PRAXIS Studio**, a terminal UI with:

- **TRAIN** — configure the loop, hit start, and watch live telemetry: round
  counter, practice solve rate, held-out evaluation, library and memory growth,
  a sparkline, a progress bar, a round table and a log. Pause, stop, save,
  resume, evaluate.
- **USE** — ask in English, solve curated real tasks, repair a buggy file
  against its pytest suite, or run a quick benchmark — with highlighted Python
  and pytest results.
- **LIBRARY** — browse (and load) the learned Python vocabulary.
- **HELP** — keys and metric definitions.

Screenshots: docs/figures/tui_train.png, tui_use.png, tui_library.png,
tui_help.png; details in docs/TUI.md.

## Highlights

- **Natural language → code**: `praxis ask "sum of squares"` → solver → real
  `.py` file → pytest passes.
- **Code repair**: `praxis fix --file buggy.py --tests test_buggy.py` →
  localized fix, rerun pytest passes.
- **Compounding learning**: 0.611 → 0.935 on a fixed held-out split over 3
  seeds, including depth-3/4 programs never practised.
- **Persistence**: save/resume full learner state; background daemon mode.
- **Live view**: self-contained HTML dashboard of learning progress.

## Evidence (3 seeds, fixed split, 36 held-out tasks/seed)

| arm | initial | final | unlock |
|---|---|---|---|
| full | 0.611 | **0.935** | 38/42 |
| no dreams | 0.611 | 0.861 | 33/42 |
| no library | 0.611 | 0.648 | 5/42 |
| frozen | 0.611 | 0.611 | 0/42 |
| transformer foil (same traces) | — | 0.185 | — |

Details, plots and threats to validity: `docs/FINDINGS_V1.md`,
`docs/RESULTS_V1.md`.

## Install

```bash
cd PRAXIS
python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m praxis.cli release-check
```

## Quick start

```bash
python -m praxis.cli info
python -m praxis.cli ask "sum of squares"
python -m praxis.cli fix --file buggy.py --tests test_buggy.py
python -m praxis.cli demo
python -m praxis.cli build
python -m praxis.cli learn --rounds 140 --state runs/my_state --max-depth 2
python -m praxis.cli dashboard --dir runs/my_state --out dashboard.html
```

## Known limitations

Domain-specific small typed functions; synthetic task distribution; no
natural-language understanding beyond 32 parsed patterns; search is
budget-bounded; transformer foil is small and same-data only. See
`docs/FINDINGS_V1.md` for the full threat list.

## Credits

Built as a research prototype in the AXION workspace. Core engines: typed
λ-DSL + observational-equivalence synthesis, MDL abstraction library,
hyperdimensional episodic memory, MLX neural prior, autotelic curriculum.
