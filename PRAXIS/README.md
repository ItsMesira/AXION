# PRAXIS 3.1.0 — "English"

**A self-learning engine that reads a bounded fragment of English and answers from verified execution — no transformer, no pretraining, no cloud.**

PRAXIS writes small typed programs from input/output examples, executes them to
check correctness, and *learns from its own practice*: it mines reusable
abstractions, generates its own practice tasks, remembers solved problems in a
hyperdimensional episodic memory, trains its own search heuristic, and ships
verified Python files. V1.0 added natural-language input, code repair,
persistent learning and a dashboard; V1.2 added repository-level repair; V2.0
consolidates the evidence (five seeds, confidence intervals, a published
transfer study), expands the natural-language front end to 85 verified
phrases, and adds a self-contained evidence dashboard and reproducible demo
artifact. V2.1 adds a calibrated transfer audit, a real-code repair benchmark
and deterministic evaluation tooling; both headline results are negative and
are reported as such. V3.1 adds the English wave: a compositional parser from
English to typed executable terms, a sealed comprehension instrument, a
calibrated honesty policy, discourse, closed-world reasoning, and verified
vocabulary learning. The measured claim is on the language card.

> This is not a foundation model and does not pretend to be one. It is a
> different bet: for domains with a verifiable outcome (code), learning should
> be compression of behaviour into reusable programs, not gradient descent on
> tokens. See [DESIGN.md](DESIGN.md) and the measured
> [docs/FINDINGS_V1.md](docs/FINDINGS_V1.md).

## What it can do

```
$ python -m praxis.cli ask "sum of squares"
task: sum_of_map_square  (List[Int] -> Int)
  [1, 2, 3] -> 14
solved in 0.17s
def solve(xs):
    """PRAXIS: ['sum of squares']."""
    return sum(list(map(lambda a: (a * a), xs)))
wrote solutions/nl-sum_of_map_square.py   pytest: PASS
```

```
$ python -m praxis.cli fix --file buggy.py --tests test_buggy.py
[pytest] baseline: 1 failing test(s)
[localize] target function 'double' (8 literal assertion examples)
[search] solved cost=1: (lambda [v0:Int]. (add v0, v0))
[write] buggy.py
[pytest] after: 0 failing test(s)
repaired=True
```

```
$ python -m praxis.cli build
held-out eval: 0.611 -> 0.935 (unlocked 38/42, library 21)
...
wrote 19/19 real Python programs that pass their pytests
```


```
$ python -m praxis.cli repo experiments/fixtures/mini_ledger
python -m experiments.build_site --out docs/dashboard.html
python scripts/demo_artifact.py --out runs/demo_artifact
[repo] .../experiments/fixtures/mini_ledger
[pytest] baseline: 10 failed, 4 passed (14 test(s), returncode=1)
[localize] tests/test_core.py: 3 failing test(s), calls=['double_all', ...]
[round 1] repaired mini_ledger/core.py::double_all (3 -> 2 failing ...)
...
[round 10] repaired mini_ledger/rules.py::sorted_desc (1 -> 0 failing ...)
[pytest] after round 10: 0 failed, 14 passed
[result] all tests pass; repaired=True applied=False fixes=10
tests 14 -> 14 passing=14 fixes=10 rounds=10 elapsed=4.54s
```

## English understanding (3.1.0)

PRAXIS reads a declared fragment of English (`docs/LANGUAGE.md` v1.0) into
typed terms and answers by executing them. The fragment covers instructions,
questions, multi-sentence tasks, rules, arithmetic word problems with given
quantities, and unary finite-domain deduction; every answer is executed, a
wrong value is never guessed (ambiguity asks one question, out-of-fragment
requests are refused with a named boundary), and reasoning answers carry a
derivation.

The official claim is generated from a **sealed** 160-prompt instrument,
ECT v1 (10 categories, 96 dev / 64 heldout), and checked by `release-check`:

- **150/160 verified answers (0.938)**; heldout **58/64 (0.906)**
- **0 wrong answers** on 130 produced answers (false-answer rate 0.000)
- ambiguity 11/15 clarified, out-of-envelope 9/15 refused
- per category: instruction, composition, quantity, comparison, anaphora,
  word problems, conditionals and deduction are all 20/20, 25/25, 15/15,
  15/15, 15/15, 20/20, 10/10, 10/10

Instrument and builder share an author, so the number is an **upper bound**,
not blind generalization; the card says so. The full card, Wilson interval and
per-category tables are in [docs/LANGUAGE_CARD.md](docs/LANGUAGE_CARD.md).

```bash
python -m praxis.cli language parse "keep the numbers that are odd"
python -m praxis.cli language coverage
python -m praxis.cli language card --check
```

## PRAXIS Studio (TUI)

~~~bash
python -m praxis.cli tui
~~~

A terminal cockpit with four tabs — **TRAIN** (configure the loop and watch
live telemetry: rounds, practice solve rate, held-out eval, library and memory
growth, sparkline, round table, log), **USE** (ask in English, solve curated
tasks, repair buggy files, benchmark — with highlighted Python and pytest
verdicts — the 3.1.0 English fragment plus the legacy 85-phrase front end
and locally taught paraphrases),
**LIBRARY** (the learned Python vocabulary), and **HELP**.

![TRAIN](docs/figures/tui_train.png)

![USE](docs/figures/tui_use.png)

More screenshots and details: [docs/TUI.md](docs/TUI.md).

## The learning loop

1. **Propose** — the learner chooses its own practice: tasks generated by
   composing its own learned macros ("dreams"), replays of failures, and a
   success-rate curriculum over task families/depths.
2. **Solve** — episodic recall, then composition of learned abstractions, then
   type-directed synthesis guided by a learned prior. Every candidate executes
   on the visible examples.
3. **Verify** — hidden unit tests decide success; the only reward is execution.
4. **Consolidate (sleep)** — iterated MDL compression (mine → refactor → mine),
   then retrain the 11k-parameter neural prior on its own traces.
5. **Repeat** — learned abstractions re-enter the language, so deeper programs
   get shorter and become reachable.

## Quick start

Requirements: macOS on Apple Silicon (MLX/Metal), Python 3.12.

```bash
cd PRAXIS
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
# or, for an editable install and the "praxis" console script:
#   pip install -e ".[all]"

python -m praxis.cli info
python -m praxis.cli tui
python -m praxis.cli demo
python scripts/self_learn_demo.py   # fresh vs practised learner on held-out tasks
python -m praxis.cli ask "sum of squares"
python -m praxis.cli language parse "keep the numbers that are odd"
python -m praxis.cli build
python -m praxis.cli fix --file buggy.py --tests test_buggy.py
python -m praxis.cli repo experiments/fixtures/mini_ledger
python -m praxis.cli learn --rounds 140 --max-depth 2 --state runs/my_state
python -m praxis.cli resume --state runs/my_state --rounds 60
python -m praxis.cli daemon --state runs/my_state --minutes 10
python -m praxis.cli dashboard --dir runs/my_state --out dashboard.html
python -m praxis.cli release-check
```

## Reproduce the release evidence

```bash
cd PRAXIS && . .venv/bin/activate

# headline matrix: 5 seeds for full/frozen/no_library, 3 seeds for no_dream
python -m experiments.run_matrix --out runs/exp_v3 \
    --arms full frozen no_library --rounds 140 --seeds 0 1 2 3 4 \
    --time-budget 0.8 --eval-n 3
python -m experiments.run_matrix --out runs/exp_v3 \
    --arms no_dream --rounds 140 --seeds 0 1 2 \
    --time-budget 0.8 --eval-n 3
# transfer study: 3 conditions x 5 seeds
python -m experiments.exp_transfer --out runs/exp_transfer \
    --seeds 0 1 2 3 4 --rounds 100 --time-budget 0.8 --eval-n 2 \
    --eval-budget 1.2
# transformer foil on the same self-generated traces
python -m experiments.exp_baseline --rounds 90 --seed 0 --max-depth 3
# tables with confidence intervals, transfer report, dashboard
python -m experiments.report --results runs/exp_v3 \
    --baseline runs/exp_baseline/result.json \
    --out-dir docs/figures_v1 --report docs/RESULTS_V1.md
python -m experiments.report_transfer --results runs/exp_transfer \
    --out-dir docs/figures_transfer --report docs/RESULTS_TRANSFER.md
python -m experiments.build_site --out docs/dashboard.html
```

## Evidence (5 seeds, fixed held-out split)

| arm | final held-out solve rate | 95% CI | initially-unsolved now solved |
|---|---|---|---|
| **full** | **0.933** | **[0.917, 0.956]** | **65/70 (93%)** |
| no dreams (3 seeds) | 0.861 | [0.750, 0.944] | 33/42 (79%) |
| no library | 0.644 | [0.628, 0.661] | 7/70 (10%) |
| frozen (no learning) | 0.611 | [0.611, 0.611] | 0/70 (0%) |

Trained only on depth <= 2, the full system reaches **0.98 at depth 3** and
**0.84 at depth 4** (frozen: 0.67 / 0.33). The paired full-frozen difference is
**+0.322 [+0.306, +0.344]**, p < 0.001. A from-scratch transformer trained on
the same self-generated traces scores 0.185 at depth <= 3 versus PRAXIS 0.963
(same-data comparison, not compute-normalised).

**Transfer study — retracted after audit (not evidence against transfer).**
The 2.0.0 study trained on `ilist, iagg, ipred` and evaluated on
`str, slist`; every condition scored 0.688. A post-hoc audit found why: four
of the sixteen unseen tasks were reference chains that collapse to the identity
function on the sampled inputs, which no arm could return (identity handling
was added in 2.0.1), and the rest were already solved by the learning-free
solver. The evaluation set had **no headroom**, so the null says nothing about
transfer; a calibrated transfer benchmark is the next experiment. See
[docs/FINDINGS_V3.md](docs/FINDINGS_V3.md).

Protocol, per-seed tables, threats to validity and the raw reports:
[docs/RESULTS_V1.md](docs/RESULTS_V1.md),
[docs/RESULTS_TRANSFER.md](docs/RESULTS_TRANSFER.md),
[docs/dashboard.html](docs/dashboard.html) (self-contained HTML). Earlier
evidence: [docs/FINDINGS_V1.md](docs/FINDINGS_V1.md),
[docs/FINDINGS_V2.md](docs/FINDINGS_V2.md).

**Calibrated transfer audit (v2.1).** A headroom-calibrated pool of 21
unseen-family tasks was built from reference programs (praxis/reference.py)
and run with four paired arms x five seeds. Transfer solved 2/21 tasks in one
seed (0.019 [0.000, 0.057]); frozen and chain_only solved 0/21. The
attainability check was corrected on 2026-12-03: the mixed learner had been
trained on five of six families (iint omitted). With all families it finds
**2/25** attainable candidates — exactly the two tasks transfer solved in that
seed — so a two-task effect does not measure cross-family transfer, which
remains **unmeasured**, not refuted. See
[docs/FINDINGS_V4.md](docs/FINDINGS_V4.md) and
[docs/RESULTS_TRANSFER_POOL.md](docs/RESULTS_TRANSFER_POOL.md).

**Real-code repair (v2.1).** On six testable standard-library functions with
identity stubs, repair restored **0/6** from literal examples; the synthetic
mini_ledger fixture remains 10/10. This is the expressiveness limit, measured
instead of hidden: [docs/REAL_REPAIR.md](docs/REAL_REPAIR.md).

## Layout

```
praxis/
  types.py term.py prims.py interp.py dsl.py search.py   # language + synthesis
  tasks.py tasks_real.py                                # task distributions
  library.py memory.py dreams.py neural_prior.py        # learning machinery
  loop.py                                               # wake/sleep loop
  stats.py                                              # bootstrap CIs + paired tests
  codegen.py                                            # render/write/pytest oracle
  nl.py                                                 # natural-language front end
  repair.py                                             # buggy-code repair
  repo.py                                               # whole-repository repair
  state.py dashboard.py                                 # persistence + live view
  tui/                                                   # PRAXIS Studio terminal UI
  baselines.py                                          # transformer foil
  cli.py                                                # command line
experiments/   matrix runner, transfer study, reports, dashboard builder
               fixtures/mini_ledger/   multi-module repair benchmark
scripts/       release packaging + reproducible demo artifact
tests/         pytest suite
docs/          design, findings, results, NL/REPO/TUI/RELEASE guides
pyproject.toml + CONTRIBUTING.md   packaging and contribution guide
```

## Limitations

Domain-specific small typed functions; synthetic compositional distribution;
the learned library does not transfer to disjoint families (measured null, see
FINDINGS_V3); repository repair is unary-function only and needs literal `==`
assertions and at least 4 examples; the repair benchmark repo is synthetic
(see docs/REPO.md).

**English is a declared fragment, not open-domain understanding.** 3.1.0 reads
`docs/LANGUAGE.md` v1.0 and was measured on the sealed ECT v1: **150/160
verified answers, zero wrong answers on 130 produced answers, heldout 58/64**.
The instrument and the builder share an author, so this is an upper bound, not
blind generalization; ambiguity is 11/15 clarified and out-of-envelope 9/15
refused. There is no world knowledge, no translation, no free prose, and no
model in the runtime path. Learned vocabulary is a verified word substitution,
not inferred word meaning. The legacy 85-phrase front end still exists behind
`praxis ask`; see [docs/LANGUAGE_CARD.md](docs/LANGUAGE_CARD.md) and
[docs/LANGUAGE.md](docs/LANGUAGE.md).

Search is budget-bounded; depth-4 is 0.84 on this split, not solved in general;
the transformer foil is small and same-data; five seeds is a small sample, so
the confidence intervals are wide.

## License / status

Research prototype, not a product. Version 3.1.0 ("English"), 2026-12-04.

---

## Project progress

`[████████████████████]` **11 / 11 · 100%** — PRAXIS 3.1.0 "English" shipped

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
| English understanding: compositional parser, sealed ECT v1, language card | v3.1.0 | ✅ done (150/160 sealed; 0 wrong answers) |

v2.1.0 adds the calibrated transfer audit, real-code repair benchmark and
deterministic evaluation tooling on top of the same milestone set.

## Next research phase

`[███████████████░░░░░]` **3 / 4 · 75%**

- [x] calibrated transfer benchmark — built and run; 2 attainable tasks, too small a base, transfer still unmeasured
- [ ] type-schematic abstractions — deferred: element vocabularies are disjoint and the pool has only 2 attainable tasks
- [x] real-repository repair benchmark — mutation harness on real stdlib functions (0/6); synthetic control 10/10
- [x] evaluation rigor — explicit eval pools, deterministic candidate budgets, chain_only ablation, pre-registration
- [x] English understanding — compositional parser, sealed ECT v1 (150/160, 0 wrong answers), language card, v3.1.0
