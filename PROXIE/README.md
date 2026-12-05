# Proxie

Documentation-grounded coding, extracted from the AXION/PRAXIS research line on 2026-12-06.

Proxie turns local documentation into execution-validated cards, mines coding
tasks from them, and studies three things: a documentation prior for API
selection, composition search over documented calls, and AST edit repair on
real code with real tests as the oracle.

## What exists

- proxie/docs/ - cards, extraction/validation, task mining, solvers, AST repair
- experiments/doc_*.py - every stage and measurement
- tests/test_doc_*.py - 16 unit/integration tests
- docs/PLAN_DOC_GROUNDED.md - the plan and every measured stage D0-D11
- runs/ - evidence artifacts (corpora, task manifests, evaluations, repair
  runs, regression, consolidated report)

## Headline results (see runs/docs/FINAL.md)

| stage | result |
|---|---|
| corpus | 435 cards, 1,782 execution-validated examples (86.6%) |
| depth-1 tasks | doc prior 27/27 vs random 9/27 vs identity 0/27 |
| depth-2 composition | 24/38 at 1k attempts; **37/38 at 25k sandboxed** |
| budget sweep | failures are ranking, not candidate coverage |
| real-repo call repair | 5/5, 3.0 vs 5.4 attempts (numpy tests as oracle) |
| argument-order repair | 6/6 at 1 attempt (spread only above 2 permutations) |
| repair-idiom memory | 5/5 at 1.0 attempt vs doc 3.0 |
| corpus growth | 631 cards, validation gate falls to 0.771; v2 rejected |
| curated corpus | 426 cards, 0.928 validation, gate PASS; composition subset weaker |
| learned re-ranker | 25/38, null over the plain candidate union |
| multi-fault repair | 7 attempts doc vs 16 random |

Research readings with limits recorded in the reports; not a general capability
claim. There is no LLM comparison arm.

## Quickstart

The AXION/PRAXIS virtualenv already has numpy, matplotlib, pytest and
hypothesis; it is the fastest path:

    PY=/Users/blue/Projects/AXION/PRAXIS/.venv/bin/python
    cd /Users/blue/Projects/AXION/proxie
    $PY -m pytest tests -q
    $PY -m experiments.doc_demo --corpus runs/docs --split sealed --index 13 --arm b2
    $PY -m experiments.doc_compose_demo --corpus runs/docs --split sealed --index 3 --arm c2
    $PY -m experiments.doc_regression --tier fast

Or create a local venv:

    cd /Users/blue/Projects/AXION/proxie
    python3.12 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt

Full pipeline (rebuilds reports; the repair stage uses a numpy copy at
/tmp/npd4 and installs hypothesis to /tmp/hyp, leaving the venv untouched):

    ./scripts/doc_pipeline.sh          # full rebuild
    ./scripts/doc_pipeline.sh --eval   # reuse the existing corpus

The script uses PYTHON if set, otherwise the AXION/PRAXIS venv if present,
otherwise python3.


## TUI

    python -m proxie.tui          # interactive
    python -m proxie.tui --auto   # short training -> coding -> repair run

Tabs: Environment (corpus, manifests, sandbox), Training (depth-1 dev tasks
solved live with attempt counts), Coding (a sealed one-call task and a sealed
composition streamed attempt by attempt), Repair (a real numpy call fault
injected and repaired against its pytest node), Solve (give a path to an
examples JSON; the verified expression, attempts and holdout are logged),
Fix (repo + file + pytest node; argument order, literal and callee
repairs against the real test), Fill (file + function + examples JSON; the
function body is written from a verified expression), Bench (measured sealed
results, including the composition budget curve and the D12 correction).
Keys: 1-8 tabs (5 = Bench, 6 = Solve, 7 = Fix, 8 = Fill), t train,
c code, r repair, s solve, f fix, a apply fix, m fix two sites, p fill, g apply fill,
e reload environment, q quit.

A captured screenshot lives at docs/tui.svg (and docs/tui.svg.png).

 The Repair tab needs the numpy
sandbox at /tmp/npd4 (python -m experiments.doc_repo --setup).


## CLI

    python -m proxie prove    # pytest + scoreboard + solve/fix/fill demos

    python -m proxie solve --pairs examples.json --array
    python -m proxie bench
    python -m proxie demo
    python -m proxie fix --repo PATH --file mod.py --test test_mod.py::test_x [--apply] [--multi]
    python -m proxie fill --file mod.py --function shift2 --pairs examples.json [--apply]
    python -m proxie prove

solve takes a JSON list of {"in": ..., "out": ...} pairs; the last pair is
held out. It searches documented single calls (or two-call compositions with
--depth 2) and prints the first expression that matches the search pairs and
the held-out pair. With --array, JSON lists become numpy arrays. bench prints
the measured sealed scoreboard (including the deep-budget correction), and
fill solves an expression from examples, rewrites the named function's body to
return it, verifies the patched function on every example, and (with --apply)
writes it. demo solves a sealed task from its pairs. fix copies the repo, confirms the test fails, scans documented call sites, permutes their arguments against the real test, and (with --apply) writes the repair; without it, dry run.

## Caveats

- Research prototype. Real-repo repair handles injected call faults and
  argument swaps in code whose tests pin the interface; not general program
  repair.
- Priors are retrieval over a local, homogeneous documentation corpus; the
  growth experiment shows a bigger corpus is not automatically better.
- Sealed sets are small (27-38 tasks, 5-6 repair faults); confidence intervals
  are in the artifacts.
- The consolidated report is generated from artifacts, never hand-typed:
  python -m experiments.doc_final_report --corpus runs/docs

## Provenance

Built in the AXION repo during the PRAXIS documentation-grounded coding
session. The files were moved here on 2026-12-06; PRAXIS no longer contains
them. proxie/stats.py is copied from praxis/stats.py (Wilson intervals,
bootstrap) so this project can stand alone. Nothing has been committed; this
is a plain folder, not yet a git repository.
