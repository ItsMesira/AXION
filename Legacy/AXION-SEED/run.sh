#!/usr/bin/env bash
# End-to-end offline local runner for AXION-SEED (C4, C5, C6, C8, C9).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

RUN_ID="${RUN_ID:-axion-seed-001}"
REPO_ROOT="/Users/blue/Projects/AXION"

# C9: the brief permits exactly one edit in the parent repo (ignore the seed line).
# Disabled by default: this tree lives at AXION-SEED/ and the parent repo is left untouched.
if [ "${AXION_SEED_EDIT_ROOT_GITIGNORE:-0}" = "1" ] && [ -d "$REPO_ROOT/.git" ] && [ -f "$REPO_ROOT/.gitignore" ]; then
  if ! grep -qxF "AXION-SEED/" "$REPO_ROOT/.gitignore"; then
    printf "\nAXION-SEED/\n" >> "$REPO_ROOT/.gitignore"
  fi
fi

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export PYTHONHASHSEED=0

mkdir -p logs "runs/$RUN_ID"

# C8: Single sandbox-root venv. The torch wheel is opt-in: the runtime substrate is
# pure stdlib and never imports torch, so the default path stays offline and small.
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
if [ "${AXION_SEED_INSTALL_TORCH:-0}" = "1" ]; then
  if ! .venv/bin/pip install --quiet --disable-pip-version-check "torch==2.15.0" 2>>logs/venv_install.log; then
    printf -- "- %s: torch==2.15.0 wheel unavailable or offline; proceeding with deterministic CPU stdlib substrate in .venv.\n" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> deviations.md
  fi
fi

PY=".venv/bin/python"

# Fixed order (C6): 1. Freeze harness -> 2. Probe machine -> 3. Prereg + G0a (only session hard stop) -> G0b..G4
"$PY" -m harness freeze >> logs/bootstrap.log
"$PY" -m seed.run.probe_env --run-id "$RUN_ID"

"$PY" -m seed.run --gate G0a --run-id G0a --seed 998 --budget-s 600
G0A_RC=$?
if [ "$G0A_RC" -ne 0 ]; then
  echo "G0a failed with exit $G0A_RC — session hard stop per §3/§6." >&2
  exit "$G0A_RC"
fi

# G0b..G4: record FAIL/INVALID and continue (never hard-stop after G0a)
"$PY" -m seed.run --gate G0b --run-id G0b --seed 998 --budget-s 1500 || true
"$PY" -m seed.run --gate G1  --run-id G1  --seed 998 --budget-s 3600 || true
"$PY" -m seed.run --gate G2  --run-id G2  --seed 998 --budget-s 3600 || true
"$PY" -m seed.run --gate G3  --run-id G3  --seed 998 --budget-s 2100 || true
"$PY" -m seed.run --gate G4  --run-id G4  --seed 998 --budget-s 2100 || true

cp -f runs/G4/result.json "runs/$RUN_ID/result.json" 2>/dev/null || true
