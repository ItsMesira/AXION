"""Frozen configuration for AXION-deep L1: learned decomposition from self-solved
shallow tasks.

L1 asks the line's central learning question on the G0c-v2 admissible family:
can a learner acquire decomposition knowledge (per-operator inverse relations)
from the system's OWN solved shallow tasks, and use it to solve depth-3 tasks
where plain search and brute-force composition fail at the frozen budget?

The learned arm has the same search architecture as the hand-coded planner
(level-1 composition table + outer decomposition + verification) but the
inverse relation is learned as a table from self-solved depth-1 tasks; no
hand-coded inverse formulas, no teacher, no oracle answers.

All values frozen before the confirmatory run. Pre-registered in
L1-PRE-REGISTRATION.md and hashed in manifest-l1.json.
"""

PACKAGE_VERSION = "0.6.0"

# Fresh confirmatory evaluation seeds (never used in any prior AXION run).
EVAL_SEEDS = (9601, 9602, 9603)
# Development-only seeds, disjoint from every confirmatory seed.
DEV_SEEDS = (8601, 8602, 8603)

# Evaluation: G0c-v2 degeneracy-filtered depth-3 tasks.
EVAL_TASK_COUNT = 100
EVAL_OP_BUDGET = 480_000          # equal elementary DSL ops for every arm
EVAL_SECONDS_PER_TASK = 2.0
DEGENERACY_FILTER_OP_BUDGET = 2_000_000
DEGENERACY_FILTER_SECONDS = 2.0
MAX_GENERATION_ATTEMPTS = 1000
CANDIDATE_STRIDE = 1000

# Training: self-solved depth-1 tasks (op1(m_i, m_j), size 5, 24 examples).
# Solved by the system's own bounded composition search, never by human labels.
TRAIN_TASK_COUNT = 3000
TRAIN_OP_BUDGET = 480_000
TRAIN_SECONDS_PER_TASK = 2.0
# Training tasks are generated from the evaluation seed with a disjoint index
# block; the depth-1 generator uses its own salts, so no task is shared.
TRAIN_INDEX_START = 200_000

# Learned-inverse coverage sanity: for each operator that the family generator
# uses at the outer levels, the learned (t, right) -> left table must cover at
# least this fraction of the 256 possible input pairs, and the operator must be
# learned-usable (no contradictory observations).
REQUIRED_OP_COVERAGE = 0.98
REQUIRED_OUTER_OPS_USABLE = True

# Frozen decision rule (primary learned arm vs plain search, equal budget).
PASS_MARGIN_OVER_PLAIN = 0.30     # learned - plain >= this
PASS_MIN_LEARNED_RATE = 0.50      # learned absolute floor (hand-coded ceiling is 1.0)
FAIL_MARGIN_OVER_PLAIN = 0.10     # learned - plain <= this -> FAIL

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "l1-output"
