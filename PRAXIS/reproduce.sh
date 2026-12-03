#!/usr/bin/env bash
# Reproduce every measured PRAXIS result on this machine.
# Total runtime is roughly 1.5 hours on an Apple M5 (mostly the matrices).
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate

python -m pytest tests/ -q

# headline matrix: 5 seeds for full/frozen/no_library; no_dream was added later
python -m experiments.run_matrix --out runs/exp_v3 \
  --arms full frozen no_library --rounds 140 --seeds 0 1 2 3 4 \
  --time-budget 0.8 --eval-n 3
python -m experiments.run_matrix --out runs/exp_v3 \
  --arms no_dream --rounds 140 --seeds 0 1 2 \
  --time-budget 0.8 --eval-n 3

# transfer study: train on ilist/iagg/ipred, evaluate on str/slist
python -m experiments.exp_transfer --out runs/exp_transfer \
  --seeds 0 1 2 3 4 --rounds 100 --time-budget 0.8 --eval-n 2 \
  --eval-budget 1.2

# transformer foil on the same self-generated traces
python -m experiments.exp_baseline --rounds 90 --seed 0 --max-depth 3

# tables, confidence intervals, figures, public dashboard
python -m experiments.report --results runs/exp_v3 \
  --baseline runs/exp_baseline/result.json \
  --out-dir docs/figures_v1 --report docs/RESULTS_V1.md
python -m experiments.report_transfer --results runs/exp_transfer \
  --out-dir docs/figures_transfer --report docs/RESULTS_TRANSFER.md
python -m experiments.build_site --out docs/dashboard.html

# calibrated transfer audit (v2.1): headroom pool, pooled study, attainable check
python -m experiments.calibrate_transfer --out runs/transfer_pool.json \
  --families str slist iint --depths 1 2 3 4 5 6 --n 6
python -m experiments.exp_transfer --out runs/exp_transfer_pool \
  --seeds 0 1 2 3 4 --rounds 100 --time-budget 0.8 --eval-n 2 \
  --eval-budget 1.2 --eval-every 100 --pool runs/transfer_pool.json
python -m experiments.report_pool --results runs/exp_transfer_pool \
  --out docs/RESULTS_TRANSFER_POOL.md
python -m experiments.select_attainable_pool \
  --calibration runs/transfer_pool.json --out runs/attainable_pool.json
python -m experiments.check_transfer_headroom
# real-code mutation-repair benchmark
python -m experiments.repo_mutation_bench --out docs/REAL_REPAIR.md

# end-to-end demo artifact (NL -> code, repair, repo repair, learning)
python scripts/demo_artifact.py --out runs/demo_artifact --rounds 30

# release gate (version + docs + full test suite)
python -m praxis.cli release-check
echo "done: docs/RESULTS_V1.md, docs/RESULTS_TRANSFER.md, docs/FINDINGS_V3.md"
