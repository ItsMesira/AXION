"""Frozen configuration for AXION-LGS Phase-2C (E2c): composition-only curriculum.

E2c asks whether the E2 mechanism (self-solved expert iteration -> function-keyed
macro library -> reuse pass) still transfers when the training curriculum contains
**only composed train-split tasks** and never exposes an isolated motif. The E2
result used a human-designed isolating curriculum; E2c removes that scaffold.

All numeric values are copied unchanged from the frozen E2 configuration
(phase2_config.py, package 0.3.0) so that no threshold or budget is moved; only
the curriculum and the fresh seed set are new. Do not tune after the G0b/E2c run
begins. Pre-registered in PHASE2C-PRE-REGISTRATION.md and hashed in
manifest-phase2c.json.
"""

PACKAGE_VERSION = "0.4.0"

# Fresh evaluation seeds, never used in any prior Phase-0/1/2/2b run
# (7001-7003 G0, 8001-8003 Phase-1/E1, 9001-9003 E2, 9101-9103 E2b).
SEEDS = (9201, 9202, 9203)

# Training curriculum: composed tasks from the TRAIN motif-pair split only.
# No isolated-motif ("easy") tasks are used anywhere in training.
CURRICULUM = "composition_only"

# Tasks: 200 self-solved composition train tasks per seed, 200 fresh eval tasks.
TRAIN_TASK_COUNT = 200
EVAL_TASK_INDEX_START = 1000
EVAL_TASK_COUNT = 200

# Expert iteration from self-solved structured tasks (identical to E2).
EXPERT_ROUNDS = 2
MACRO_MIN_SIZE = 2      # motifs are size-2 subtrees
MACRO_MAX_SIZE = 2
MACRO_MIN_COUNT = 3
MACRO_MAX_COUNT = 8
OP_PRIOR_PSEUDOCOUNT = 1.0

# Equal counted budget for all conditions (identical to E2).
NODE_BUDGET_PER_TASK = 20_000
SECONDS_PER_TASK = 2.0

# ---------- G0b: hardness AND learnability gate (unchanged from E2) ----------
G0B_MAX_PLAIN_SOLVE_RATE = 0.50
G0B_MIN_ORACLE_MACRO_SOLVE_RATE = 0.80

# ---------- E2c decision rule (unchanged thresholds from E2) ----------
E2C_PASS_MARGIN_OVER_PLAIN = 0.15          # C3 - C0 >= this
E2C_PASS_MAX_GAP_TO_ORACLE = 0.15          # C3 >= oracle_rate - this
E2C_FAIL_MARGIN_OVER_PLAIN = 0.05          # C3 - C0 <= this -> FAIL

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "phase2c-output"
