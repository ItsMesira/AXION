"""AXION-LGS Phase-0 frozen configuration (human-authored).

Do not tune these values after the G0 admissibility run begins. If the gate
fails, the redesign rule in PRE-REGISTRATION.md applies and a new pre-registration
must be written before any further run.
"""

PACKAGE_VERSION = "0.1.1"

# Value domain: integers modulo 16 for both inputs and outputs.
MODULUS = 16
INPUT_PAIRS = tuple((x, y) for x in range(MODULUS) for y in range(MODULUS))

# Task format: the solver sees EXAMPLE_COUNT labelled (x, y, output) examples:
# 6 core examples + 4 verification probes, all visible to every solver.
OBSERVATION_COUNT = 6
PROBE_COUNT = 4
EXAMPLE_COUNT = OBSERVATION_COUNT + PROBE_COUNT

# Target program family: binary expression trees with exactly this many
# internal nodes (operator applications), and a minimum composition depth.
PROGRAM_INTERNAL_NODES = 6
MIN_COMPOSITION_DEPTH = 5

# Gate design: fixed seeds/counts (pre-registered; do not tune after results).
GATE_SEEDS = (7001, 7002, 7003)
TASKS_PER_SEED = 200

# Easy-tier harness sanity check (verifies the baselines can solve trivial tasks).
EASY_SANITY_TASKS = 30
EASY_SANITY_MIN_TRIVIAL_RATE = 0.95
EASY_SANITY_MIN_ENUMERATION_RATE = 0.95

# Baseline budgets (counted, pre-registered).
ENUM_MAX_NODES_PER_TASK = 20_000
ENUM_MAX_SECONDS_PER_TASK = 2.0
RANDOM_MAX_SAMPLES_PER_TASK = 2_000

# G0 decision thresholds (pre-registered; no post-hoc movement).
G0_MAX_ENUMERATION_SOLVE_RATE = 0.40   # pooled
G0_MAX_ENUMERATION_SEED_RATE = 0.50    # worst single seed
G0_MAX_RANDOM_SOLVE_RATE = 0.20        # pooled
G0_MAX_TRIVIAL_SOLVE_RATE = 0.20       # pooled

# Run governance (must match the owner authorization at execution time).
DEFAULT_CAP_SECONDS = 1200.0
DEFAULT_OUTPUT_DIR = "phase0-output"
