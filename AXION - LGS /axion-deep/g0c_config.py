"""Frozen configuration for AXION G0c: deep-composition family admissibility gate.

G0c is the admission gate for a future *guidance-learning* test on a task family
where the E2d-style brute-force composition lookup is NOT sufficient at the frozen
budget. It is not a learning experiment itself.

All numeric values are frozen before the confirmatory run and must not be moved
afterwards. Pre-registered in G0C-PRE-REGISTRATION.md and hashed in
manifest-g0c.json.
"""

PACKAGE_VERSION = "0.5.0"

# Confirmatory seeds (fresh; never used in any prior AXION run).
SEEDS = (9401, 9402, 9403)
# Development-only seeds, disjoint from every confirmatory seed.
DEV_SEEDS = (8401, 8402, 8403)

# Tasks: 100 fresh depth-3 tasks per seed, 24 visible examples each.
EVAL_TASK_COUNT = 100
EXAMPLE_COUNT = 24

# Equal counted budget for every arm: 20,000 created nodes x 24 examples =
# 480,000 elementary DSL operations per task.
NODE_BUDGET_PER_TASK = 20_000
OP_BUDGET_PER_TASK = NODE_BUDGET_PER_TASK * EXAMPLE_COUNT
SECONDS_PER_TASK = 2.0

# Frozen gate thresholds (all three must hold for the family to be admissible).
GATE_MAX_PLAIN_SOLVE_RATE = 0.20        # hardness
GATE_MIN_PLANNER_SOLVE_RATE = 0.80      # guidance headroom (hand-coded planner)
GATE_MAX_BRUTE_LOOKUP_SOLVE_RATE = 0.10 # non-forcedness (brute composition at same budget)

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "g0c-output"
