# Repository repair — working across a whole codebase

PRAXIS 1.2 adds **repository-level repair**: point it at a repository with a
failing pytest suite, and it repairs functions across several modules until the
suite passes.

The engine is the same from-scratch synthesizer as `praxis fix` — no
transformer, no pretrained weights, pytest is the only oracle. The new part is
localization and orchestration: the tool has to find *which* module and function
each failing test is about, repair it, and re-check the whole suite.

## Quick start

```bash
cd PRAXIS && . .venv/bin/activate

# read-only: run the suite and list the failures
python -m praxis.cli repo experiments/fixtures/mini_ledger --scan

# repair into a scratch copy and report (the source tree is untouched)
python -m praxis.cli repo experiments/fixtures/mini_ledger

# repair and write the fixed modules back into the repository
python -m praxis.cli repo experiments/fixtures/mini_ledger --apply

# machine-readable report
python -m praxis.cli repo experiments/fixtures/mini_ledger --json
```

Options: `--max-rounds` (attempts across the repo, default 24), `--max-cost`
(synthesis cost limit, default 7), `--budget` (seconds per function, default
3.0), `--out DIR` (keep the repaired copy somewhere).

## Pipeline

1. **Copy and baseline.** The repository is copied without `.git`, `.venv`,
   caches or build outputs. `python -m pytest -q --tb=short` runs in the copy;
   PRAXIS never modifies the original tree unless `--apply` is given.
2. **Localize.** `FAILED` test ids are grouped by test file. For one file,
   pytest is rerun and the failing assertion lines are parsed. Modules imported
   by the test file are tried first, then every other module is scored by how
   many failing/asserted function names it defines. This is what makes
   multi-module repositories work.
3. **Extract examples.** Literal `assert f(<literal>) == <literal>` assertions
   become input/output examples (at least 4 are required). Module-qualified and
   reversed comparisons are understood.
4. **Synthesize and splice.** For each candidate function, PRAXIS infers the
   input/output types, runs the synthesizer, splices the rendered Python body
   into the function (signature, imports and the rest of the file preserved),
   and reruns the test file. The edit is kept only if the failure count strictly
   decreased; otherwise the original module text is restored.
5. **Repeat.** The full suite is rerun after each accepted fix. Repair continues
   until the suite is green, no failing file can be improved, or the round
   budget is exhausted.

`scan_repo` / `fix_repo` are importable API, not just CLI:

```python
from praxis.repo import fix_repo, scan_repo

scan = scan_repo("path/to/repo")
print(scan.failed, scan.failed_ids, scan.ok)

res = fix_repo("path/to/repo", apply=False)
print(res.ok, res.failed_before, res.failed_after, len(res.fixes))
print(res.log)
```

## Measured on the mini_ledger fixture

`experiments/fixtures/mini_ledger/` is a 14-test, three-module ledger package
with 10 injected bugs (wrong operator, off-by-one, identity, missing suffix,
wrong sort order, inverted comparison, ...). Each buggy function has exactly 4
literal assertion cases; the four correct functions have one test each.

Command:

```bash
python -m praxis.cli repo experiments/fixtures/mini_ledger
```

Result (measured, this machine):

| metric | before | after |
|---|---|---|
| tests passing | 4 / 14 | **14 / 14** |
| failing tests | 10 | **0** |
| modules touched | — | 3 (`core.py`, `format.py`, `rules.py`) |
| functions repaired | — | 10 / 10 |
| wall clock | — | **4.5 s** |

Per-function repairs (synthesis cost = operations in the learned program):

| module | function | cost | repaired body | failures |
|---|---|---|---|---|
| core | `double_all` | 2 | `map(x + x)` | 3 → 2 |
| core | `is_negative` | 1 | `-1 >= value` | 2 → 1 |
| core | `score` | 2 | `2 + value * 3` | 1 → 0 |
| format | `quiet` | 1 | `lower(text)` | 3 → 2 |
| format | `shout` | 2 | `upper(text) + '!'` | 2 → 1 |
| format | `spin` | 1 | `text[::-1]` | 1 → 0 |
| rules | `half` | 1 | `value // 2` | 4 → 3 |
| rules | `is_zero` | 1 | `value == 0` | 3 → 2 |
| rules | `penalty` | 1 | `value - 3` | 2 → 1 |
| rules | `sorted_desc` | 2 | `reversed(sorted(values))` | 1 → 0 |

The repairs are ordinary Python source edits — the fixed files are readable by a
human and pass the unchanged test suite. Example of the applied diff:

```diff
 def double_all(values: list[int]) -> list[int]:
-    return [value + 1 for value in values]
+    return list(map(lambda a: (a + a), values))
```

## Safety model

- Default is **copy-on-write**: `fix_repo` repairs a scratch copy and returns
  `repo_copy`; the original repository is not modified.
- `--apply` copies back only the module files that were actually repaired with a
  verified failure-count decrease. Tests are never rewritten.
- Every accepted edit is re-validated with a real pytest subprocess; there is no
  "generated code is probably fine" step.
- A repo with no tests reports `ok=False` and `no tests collected` rather than
  pretending to succeed.

## Limitations (honest)

- Functions must be **unary** (one positional parameter). Methods,
  `*args`/`**kwargs`, multi-argument functions and classes are skipped.
- Examples must appear as literal `assert f(<literal>) == <literal>` assertions.
  Tests that compute expected values, use fixtures, `parametrize`, or compare
  objects yield no examples.
- Supported example types are Int, Bool, Str, List[Int], List[Bool], List[Str].
  Floats, dicts, tuples and nested lists are out of scope.
- At least 4 literal examples per function are required.
- Only function bodies are replaced; imports, module structure, side effects and
  I/O are never synthesized.
- The benchmark fixture is repository-shaped but synthetic. Repairing arbitrary
  open-source repositories (real bug datasets, fixture-heavy suites) is the next
  milestone, not a measured claim yet.

## Repository layout additions

| path | what it is |
|---|---|
| `praxis/repo.py` | repository scan, localization, multi-round repair |
| `experiments/fixtures/mini_ledger/` | three-module, 14-test repair benchmark |
| `tests/test_repo.py` | unit + multi-module + fixture end-to-end tests |

## What this milestone shows

Prior milestones showed that a from-scratch learner can synthesize new functions
and repair a single buggy file. This one shows the repair loop operating at
repository scope: many failing tests, many modules, correct localization, and a
green suite — all without a language model and all verified by execution.
