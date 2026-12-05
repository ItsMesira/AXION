#!/usr/bin/env bash
# Documentation-grounded coding pipeline: D0 corpus -> D1 tasks/prior -> D2 eval -> demo.
#
#   ./scripts/doc_pipeline.sh            # full rebuild
#   ./scripts/doc_pipeline.sh --eval     # skip census, reuse runs/docs corpus
#
# All outputs land in proxie/runs/docs/. Nothing is committed.
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-}"
if [ -z "$PYTHON" ]; then
  if [ -x /Users/blue/Projects/AXION/PRAXIS/.venv/bin/python ]; then
    PYTHON=/Users/blue/Projects/AXION/PRAXIS/.venv/bin/python
  elif [ -x .venv/bin/python ]; then
    PYTHON=.venv/bin/python
  else
    PYTHON=python3
  fi
fi

if [[ "${1:-}" != "--eval" ]]; then
  echo "== D0: documentation census =="
  "$PYTHON" -m experiments.doc_census --out runs/docs \
    --packages numpy,stdlib,matplotlib --jobs 12 --quiet

  echo "== D1a: freeze the corpus =="
  "$PYTHON" -m experiments.doc_freeze --corpus runs/docs

  echo "== D1b: mine programming-by-example tasks =="
  "$PYTHON" -m experiments.doc_tasks --corpus runs/docs --quiet

  echo "== D1c: annotate documented io kinds =="
  "$PYTHON" -m experiments.doc_annotate --corpus runs/docs --quiet

  echo "== D3a: mine composition tasks =="
  "$PYTHON" -m experiments.doc_compose --corpus runs/docs --quiet

  echo "== D3e: annotate documented io shapes =="
  "$PYTHON" -m experiments.doc_shapes --corpus runs/docs --quiet
fi

echo "== D2: sealed arm evaluation =="
"$PYTHON" -m experiments.doc_eval --corpus runs/docs --split sealed --arms b0,b1,b2

echo "== D3c: sealed composition evaluation =="
"$PYTHON" -m experiments.doc_compose_eval --corpus runs/docs --split sealed \
  --arms c0,c1,c2,c2s --cap 1000 --time-cap 25

echo "== D9: learned composition re-ranker =="
"$PYTHON" -m experiments.doc_ranker --corpus runs/docs --cap 400 \
  --attempts 800 --negatives 60 || true

echo "== D3f: composition budget sweep =="
"$PYTHON" -m experiments.doc_budget_sweep --corpus runs/docs --split sealed \
  --max-cap 1000 --caps 250,500,1000 || true

echo "== D3d: practice prior (dev -> sealed) =="
"$PYTHON" -m experiments.doc_practice --corpus runs/docs

if [[ "${1:-}" != "--eval" ]]; then
  echo "== D4 setup: numpy source copy + test deps =="
  "$PYTHON" -m experiments.doc_repo --setup || true
fi
echo "== D4: real-repo call repair =="
"$PYTHON" -m experiments.doc_repo --corpus runs/docs --budget 30 || true
echo "== D4b: argument-order repair =="
"$PYTHON" -m experiments.doc_repo_argswap --corpus runs/docs || true
echo "== D4b-scan: discovered argument-order sites =="
"$PYTHON" -m experiments.doc_repo_argswap_scan --corpus runs/docs --limit 12 || true
echo "== D4c: repair-idiom memory (leave-one-out) =="
"$PYTHON" -m experiments.doc_repair_memory --corpus runs/docs || true
echo "== D11: multi-fault repair bundle =="
"$PYTHON" -m experiments.doc_repo_multi --corpus runs/docs || true

echo "== demo: watch one sealed task solved =="
"$PYTHON" -m experiments.doc_demo --corpus runs/docs --split sealed --index 0 --arm b2 || true
"$PYTHON" -m experiments.doc_compose_demo --corpus runs/docs --split sealed \
  --index 3 --arm c2 --cap 300 || true

echo "== D7: sandboxed candidate sweep =="
"$PYTHON" -m experiments.doc_safe_sweep --corpus runs/docs --split sealed \
  --max-cap 1000 || true

echo "== D6: regression sweep =="
"$PYTHON" -m experiments.doc_regression --corpus runs/docs --tier fast || true

echo "== D8: consolidated report =="
"$PYTHON" -m experiments.doc_final_report --corpus runs/docs

echo
echo "reports:"
echo "  runs/docs/census.md       corpus supply and validation"
echo "  runs/docs/tasks.md        task yield"
echo "  runs/docs/eval/eval.md              D2 sealed arm results"
echo "  runs/docs/eval_compose/eval_compose.md  D3 composition results"
echo "  runs/docs/practice/practice.md          D3d practice prior (null)"
echo "  runs/docs/repo/repo.md                  D4 real-repo call repair"
echo "  runs/docs/repo_argswap/argswap.md       D4b argument-order repair"
echo "  runs/docs/repo_argswap_scan/scan.md     D4b scanned sites"
echo "  runs/docs/repo_memory/memory.md         D4c repair-idiom memory"
echo "  runs/docs/regression/regression.md      D6 regression sweep"
echo "  runs/docs/eval_sandbox/safe_sweep.md    D7 sandboxed sweep"
echo "  runs/docs/ranker/ranker.md              D9 learned re-ranker (null)"
echo "  runs/docs/repo_multi/multi.md           D11 multi-fault bundle"
echo "  runs/docs/FINAL.md                      D8 consolidated report"
