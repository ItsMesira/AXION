# Contributing to PRAXIS

PRAXIS is a research prototype, not a product. Contributions are welcome if
they preserve the core bet: **learning is compression of behaviour into
executable programs, execution is the only oracle, and there is no transformer
and no pretrained weights anywhere in the runtime.**

## Setup

```bash
cd PRAXIS
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e ".[all]"        # or: pip install -r requirements.txt
python -m praxis.cli info
```

`pip install -e .` also installs the `praxis` console script (equivalent to
`python -m praxis.cli`).

## What to run before sending a change

```bash
python -m pytest tests/ -q                 # full suite
python -m praxis.cli release-check         # version + docs + tests
python scripts/demo_artifact.py            # end-to-end demo, ~1 min
```

If you touched the experiment code, regenerate the reports and the dashboard:

```bash
python -m experiments.report --results runs/exp_v3 \
    --baseline runs/exp_baseline/result.json \
    --out-dir docs/figures_v1 --report docs/RESULTS_V1.md
python -m experiments.report_transfer --results runs/exp_transfer \
    --out-dir docs/figures_transfer --report docs/RESULTS_TRANSFER.md
python -m experiments.build_site --out docs/dashboard.html
```

Those runs require the experiment output under `runs/` (git-ignored); the
checked-in docs/figures are the committed copies.

## Where things live

| path | responsibility |
|---|---|
| `praxis/types.py`, `term.py`, `prims.py`, `interp.py`, `dsl.py` | typed lambda language and builtin primitives |
| `praxis/search.py` | type-directed bottom-up synthesis, observational-equivalence pruning |
| `praxis/tasks.py`, `tasks_real.py` | task distributions and curated real tasks |
| `praxis/library.py`, `memory.py`, `dreams.py`, `neural_prior.py` | MDL abstraction mining, HDC memory, self-generated practice, learned heuristic |
| `praxis/loop.py` | wake/sleep learning loop and held-out evaluation |
| `praxis/codegen.py`, `nl.py`, `repair.py`, `repo.py` | Python generation, natural language, file repair, repository repair |
| `praxis/state.py`, `dashboard.py`, `tui/` | persistence, HTML dashboard, PRAXIS Studio TUI |
| `experiments/` | matrix runner, transfer study, reports, dashboard builder |
| `docs/` | design, findings, results, TUI/NL/repo guides |

## How to add things

### A natural-language phrase
1. Add a regex rule in `praxis/nl.py` (`_base_table()` or an aggregate /
   predicate table) that builds a `_Plan` from supported operations.
2. Add the operation to `_MAP_EXPR` / `_INT_EXPR` / `_pred_expr` if new.
3. Check `python -m praxis.cli ask "<phrase>"` really solves it. Advertise
   only phrases where the synthesizer passes the holdout examples.
4. Add the canonical phrase to `_SUPPORTED_PHRASES`; `pytest tests/test_nl.py`
   parses and solves every advertised phrase.

### A primitive
1. Register it in `praxis/prims.py` with a monomorphic type, arity and Python
   source template.
2. Add it to the evaluation tasks only if it is genuinely learnable; keep the
   DSL small.
3. Add tests that the interpreter executes it and the renderer round-trips it.

### A repair target
Repair requires a unary top-level function, literal `assert f(x) == y`
examples (>= 4), and a type in Int/Bool/Str/List[Int]/List[Bool]/List[Str].
See `docs/REPO.md`.

## Evidence rules

Keep evidence classes separate and label them:

- **measured** — a command was run and the output is reported (include the
  command, seeds and budget);
- **claim** — an assertion from a document or the author;
- **UNVERIFIED** — not checked here.

Do not tune on the fixed held-out split (`eval_seed_base = 900_000_000`) or
report a projection as a measurement. Multi-seed results need confidence
intervals (`praxis/stats.py`).

## Hard rules

- No pretrained models, no transformer in the runtime path, no network calls at
  solve time.
- Execution decides correctness; never ship a "probably correct" program.
- Keep the task / experiment / report chain reproducible from the committed
  code and a fixed seed.
- Do not delete or rewrite archived result artifacts or release tarballs.

## Release process

See `docs/RELEASE.md`.
