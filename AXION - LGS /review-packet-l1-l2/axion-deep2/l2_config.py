"""Frozen configuration for AXION-deep2 L2: domain-transfer test.

L2 asks whether the L1 result is a property of the learning mechanism or of the
particular designed DSL. It keeps the self-supervised inverse-table mechanism,
the equal 480,000-elementary-op budget, the randomized-table control, the
hand-coded ceiling, and the frozen decision thresholds, but moves to:

  * a different value domain: Z_13 (prime) instead of Z_16;
  * an entirely different operator set: 12 affine/multiplicative forms with
    constants and invertible coefficients -- no bitwise, and/or/max/min ops;
  * a new human-authored 8-motif library;
  * a flipped composition orientation: depth-1 = op1(m_i,m_j); depth-3 =
    op3(op2(m_k, op1(m_i,m_j)), m_l), so the inner decomposition requires
    SECOND-argument inversion (L1 only required first-argument inversion).

No file, operator, motif, or task from L1 is imported or reused by the learned
arm. Hand-coded inverses exist only in the ceiling arm and are never used in
training.

All values frozen before the confirmatory run. Pre-registered in
L2-PRE-REGISTRATION.md and hashed in manifest-l2.json.
"""

PACKAGE_VERSION = "0.7.0"

# Fresh confirmatory evaluation seeds (never used in any prior AXION run).
EVAL_SEEDS = (9801, 9802, 9803)
# Development-only seeds, disjoint from every confirmatory seed.
DEV_SEEDS = (8801, 8802, 8803)

# Evaluation: degeneracy-filtered depth-3 tasks in the new domain.
EVAL_TASK_COUNT = 100
EVAL_OP_BUDGET = 480_000
EVAL_SECONDS_PER_TASK = 2.0
DEGENERACY_FILTER_OP_BUDGET = 2_000_000
DEGENERACY_FILTER_SECONDS = 2.0
MAX_GENERATION_ATTEMPTS = 1000
CANDIDATE_STRIDE = 1000

# Training: self-solved depth-1 tasks in the new domain (no teacher, no labels,
# no hand-coded inverses). Solved by the system's own bounded composition search.
TRAIN_TASK_COUNT = 3000
TRAIN_OP_BUDGET = 480_000
TRAIN_SECONDS_PER_TASK = 2.0
TRAIN_INDEX_START = 200_000

# Learned-inverse coverage sanity: for each of the eight invertible operators,
# both the first-argument and second-argument tables must cover at least this
# fraction of the 169 possible value pairs, and the operator must be usable in
# both directions (no contradictory observations).
REQUIRED_OP_COVERAGE = 0.98

# Frozen decision rule (copied UNCHANGED from L1; no movement).
PASS_MARGIN_OVER_PLAIN = 0.30
PASS_MIN_LEARNED_RATE = 0.50
FAIL_MARGIN_OVER_PLAIN = 0.10

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "l2-output"
