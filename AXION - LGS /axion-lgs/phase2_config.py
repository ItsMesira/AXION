"""Frozen configuration for the redesigned structured-skill family (Phase-2 E2).

This addresses the E1 diagnosis: the random-program family was hard but not
learnable/reusable. Here tasks are built from a small human-authored motif
library; training and eval use *different motif pair combinations* of the same
motifs, so learning reusable sub-skills is possible and recombination is tested.

Do not tune after the G0b/E2 run begins. All values are pre-registered in
PHASE2-PRE-REGISTRATION.md and hashed in manifest-phase2.json.
"""

PACKAGE_VERSION = "0.3.0"

# Evaluation seeds (disjoint from all Phase-0/1 seeds).
SEEDS = (9001, 9002, 9003)

# Tasks: 100 self-solved training tasks per seed, 200 fresh eval tasks per seed.
TRAIN_TASK_COUNT = 200
EVAL_TASK_INDEX_START = 1000
EVAL_TASK_COUNT = 200

# Expert iteration from self-solved structured tasks.
EXPERT_ROUNDS = 2
MACRO_MIN_SIZE = 2      # motifs in this family are size-2 subtrees
MACRO_MAX_SIZE = 2
MACRO_MIN_COUNT = 3
MACRO_MAX_COUNT = 8
OP_PRIOR_PSEUDOCOUNT = 1.0

# Equal counted budget for all conditions.
NODE_BUDGET_PER_TASK = 20_000
SECONDS_PER_TASK = 2.0

# ---------- G0b: hardness AND learnability gate (pre-registered) ----------
# Hardness: plain bounded search on held-out motif-pair tasks must not solve too many.
G0B_MAX_PLAIN_SOLVE_RATE = 0.50
# Learnability ceiling: with the *oracle* motif library, the task family must be
# solvable (proves the structure is real and the gate is meaningful). This is a
# ceiling check, not a learned result.
G0B_MIN_ORACLE_MACRO_SOLVE_RATE = 0.80

# ---------- E2 decision rule (pre-registered) ----------
E2_PASS_MARGIN_OVER_PLAIN = 0.15          # learned C3 - C0 >= this
E2_PASS_MAX_GAP_TO_ORACLE = 0.15          # C3 >= oracle_rate - this
E2_FAIL_MARGIN_OVER_PLAIN = 0.05          # C3 - C0 <= this -> FAIL

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "phase2-output"
