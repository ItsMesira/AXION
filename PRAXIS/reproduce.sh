#!/usr/bin/env bash
# Reproduce every measured PRAXIS result on this machine.
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate

python -m pytest tests/ -q
# v2 headline matrix: dreams, library, memory, prior
python -m experiments.run_matrix --out runs/exp_v2 \
  --arms full no_dream no_library frozen --rounds 140 --seeds 0 1
# transformer foil on the same self-generated traces
python -m experiments.exp_baseline --rounds 70 --seed 0
# auto-generated tables and plots
python -m experiments.report --results runs/exp_v2 \
  --baseline runs/exp_baseline/result.json \
  --out-dir docs/figures_v2 --report docs/RESULTS_V2.md
# prototype: learn, then write real Python files and run their pytests
python -m praxis.cli build --rounds 100 --out solutions
# demo the v1.0 surfaces
python -m praxis.cli ask "sum of squares" --out solutions
python -m praxis.cli dashboard --dir runs/exp_v3/full_seed0 --out dashboard.html
# release gate (docs/version + full test suite)
python -m praxis.cli release-check
echo "done: see docs/RESULTS_V1.md and docs/FINDINGS_V1.md"
