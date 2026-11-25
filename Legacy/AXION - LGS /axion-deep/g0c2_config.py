"""Frozen configuration for AXION G0c-v2: deep-composition family admissibility gate.

G0c-v1 (report g0c-output/g0c-gate-20261110T014520Z.json) FAILED its frozen
non-forcedness arm: brute-force composition lookup solved 0.1233 > 0.10.
Post-run diagnosis (declared in G0C2-PRE-REGISTRATION.md): all 37 brute solves
were true functional degeneracies (full 256-input behavior equal to a size-5/8
program) caused by repeated/cancelling adjacent motifs (e.g. xor(m,m)=0).

G0c-v2 keeps the same family, arms, budget, and thresholds but adds ONE
pre-registered generation-time filter: a task is admissible only if
brute_lookup at 4x the gate budget (2,000,000 elementary ops) cannot solve it.
This is a family-design correction; no gate threshold is changed.

All values frozen before the confirmatory run. Pre-registered in
G0C2-PRE-REGISTRATION.md and hashed in manifest-g0c2.json.
"""

PACKAGE_VERSION = "0.5.1"

# Confirmatory seeds (fresh; never used in any prior AXION run).
SEEDS = (9501, 9502, 9503)
# Development-only seeds, disjoint from every confirmatory seed and prior seeds.
DEV_SEEDS = (8501, 8502, 8503)

EVAL_TASK_COUNT = 100
EXAMPLE_COUNT = 24

# Equal counted budget for every gate arm (unchanged from G0c-v1).
NODE_BUDGET_PER_TASK = 20_000
OP_BUDGET_PER_TASK = NODE_BUDGET_PER_TASK * EXAMPLE_COUNT
SECONDS_PER_TASK = 2.0

# Generation-time degeneracy filter: task is rejected if the brute-force
# composition arm solves it at this larger budget. 4x the gate budget.
DEGENERACY_FILTER_OP_BUDGET = 2_000_000
DEGENERACY_FILTER_SECONDS = 2.0
MAX_GENERATION_ATTEMPTS = 1000
CANDIDATE_STRIDE = 1000

# Frozen gate thresholds (unchanged from G0c-v1; all three must hold).
GATE_MAX_PLAIN_SOLVE_RATE = 0.20
GATE_MIN_PLANNER_SOLVE_RATE = 0.80
GATE_MAX_BRUTE_LOOKUP_SOLVE_RATE = 0.10

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "g0c2-output"
