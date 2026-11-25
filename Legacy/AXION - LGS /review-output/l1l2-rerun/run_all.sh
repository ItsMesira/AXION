#!/bin/bash
# Reviewer replay driver: four frozen AXION runs, strictly sequential, isolated
# output under review-output/l1l2-rerun/. No experiment code is modified.
cd /Users/blue/Projects/AXION || exit 99
OUT=review-output/l1l2-rerun
LOGS=$OUT/logs
CODES=$OUT/exit_codes.txt
: > "$CODES"
PY=/opt/homebrew/bin/python3.14

run_one() {
  name="$1"; shift
  start=$(date +%s)
  echo "=== $name START $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
  echo "CMD: $*" > "$LOGS/$name.command.txt"
  printf '%s\n' "$@" >> "$LOGS/$name.command.txt"
  env -u PYTHONPATH "$PY" "$@" > "$LOGS/$name.stdout.log" 2> "$LOGS/$name.stderr.log"
  code=$?
  end=$(date +%s)
  echo "$name exit=$code elapsed_wall=$((end-start))s"
  printf '%s exit=%s elapsed_wall=%ss\n' "$name" "$code" "$((end-start))s" >> "$CODES"
  tail -n 6 "$LOGS/$name.stdout.log"
  if [ -s "$LOGS/$name.stderr.log" ]; then
    echo "--- stderr tail ($name) ---"
    tail -n 10 "$LOGS/$name.stderr.log"
  fi
}

run_one l1b axion-deep/l1b_replication.py --output-dir "$OUT/l1b" --cap-seconds 1800
run_one l2b axion-deep2/l2b_replication.py --output-dir "$OUT/l2b" --cap-seconds 1800
run_one l1 "$OUT/l1_confirm_runner.py"
run_one l2 "$OUT/l2_confirm_runner.py"

echo "=== ALL DONE $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
cat "$CODES"
ls -l "$OUT"/l1 "$OUT"/l1b "$OUT"/l2 "$OUT"/l2b
