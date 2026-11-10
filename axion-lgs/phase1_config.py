"""Frozen configuration for AXION-LGS Phase-1 screen E1 (expert iteration + macro library).

Do not tune after the E1 run begins. All quantities are pre-registered in
PHASE1-SCREEN-PRE-REGISTRATION.md and hashed in manifest-phase1.json.
"""

PACKAGE_VERSION = "0.2.0"

# Evaluation seeds: each seed has its own training tasks and disjoint eval tasks.
SEEDS = (8001, 8002, 8003)
TRAIN_TASK_COUNT = 100          # training tasks use indices 0..99
EVAL_TASK_INDEX_START = 1000    # eval tasks use indices 1000..1199 (disjoint from training)
EVAL_TASK_COUNT = 200

# Expert iteration (self-solved tasks only; no external teacher/labels).
EXPERT_ROUNDS = 3

# Equal counted budget for every condition (baseline and engine).
NODE_BUDGET_PER_TASK = 20_000
SECONDS_PER_TASK = 2.0

# Learned macro library: frequent subtrees of self-solved programs.
MACRO_MIN_SIZE = 2
MACRO_MAX_SIZE = 4
MACRO_MIN_COUNT = 3
MACRO_MAX_COUNT = 12

# Op-order prior: Laplace-smoothed counts over operators in self-solved programs.
OP_PRIOR_PSEUDOCOUNT = 1.0

# E1 decision rule (pre-registered).
E1_PASS_MARGIN_OVER_BASELINE = 0.10      # C3 - C0 >= this
E1_PASS_MARGIN_OVER_ABLATIONS = 0.05     # C3 - max(C1, C2) >= this
E1_FAIL_MARGIN_OVER_BASELINE = 0.03      # C3 - C0 <= this -> FAIL

# Run governance.
DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "phase1-output"
