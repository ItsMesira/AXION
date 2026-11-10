"""Frozen configuration for AXION-LGS Phase-2D (E2d): reuse-pass ablation.

E2 (and its E2b replication) reported a large gain from a learned function-keyed
macro library on the structured motif family. A 2026-11-10 independent-context
audit showed that gain is structurally forced by the engine's **reuse pass**: it
exhaustively composes atom pairs, which is exactly the eval task grammar
op_root(motif_i, motif_j). E2d therefore asks the line's central question:

    Do learned abstractions measurably guide generic bounded search *without*
    the exhaustive reuse shortcut, or does all of the E2 effect come from the
    composition table that the reuse pass builds?

Design: identical family, isolated-motif curriculum, engine revision, training,
budgets, seeds style and four-way macro/prior structure as E2; the ONLY change is
that evaluation disables the reuse pass for the test conditions. This is a
mechanism attribution test, not a capability claim.

All numeric values are copied unchanged from the frozen E2 configuration; fresh
seed sets are used. Do not tune after the G0b/E2d run begins. Pre-registered in
PHASE2D-PRE-REGISTRATION.md and hashed in manifest-phase2d.json.
"""

PACKAGE_VERSION = "0.4.2"

# Confirmatory evaluation seeds (fresh; never used in any prior run:
# 7001-7003 G0, 8001-8003 Phase-1/E1, 9001-9003 E2, 9101-9103 E2b,
# 9201-9203 E2c).
SEEDS = (9301, 9302, 9303)

# Development-only seeds, disjoint from every confirmatory seed above. Used only
# with --dev for harness validation BEFORE the pre-registration is frozen.
DEV_SEEDS = (8301, 8302, 8303)

# Tasks: 200 self-solved isolated-motif training tasks and 200 fresh held-out
# motif-pair eval tasks per seed (same as E2).
TRAIN_TASK_COUNT = 200
EVAL_TASK_INDEX_START = 1000
EVAL_TASK_COUNT = 200

# Expert iteration, identical to E2 (training always uses the frozen full engine).
EXPERT_ROUNDS = 2
MACRO_MIN_SIZE = 2
MACRO_MAX_SIZE = 2
MACRO_MIN_COUNT = 3
MACRO_MAX_COUNT = 8
OP_PRIOR_PSEUDOCOUNT = 1.0

# Equal counted budget for all conditions (identical to E2).
NODE_BUDGET_PER_TASK = 20_000
SECONDS_PER_TASK = 2.0

# ---------- Stage A: G0b family-admissibility gate (unchanged from E2) ----------
G0B_MAX_PLAIN_SOLVE_RATE = 0.50
G0B_MIN_ORACLE_MACRO_SOLVE_RATE = 0.80

# ---------- E2d setup sanity (pre-registered; failure => no attribution) ----------
# E2/2b recovered 8/8 motif functions in every seed; the ablation is only
# interpretable if acquisition still reproduces that.
SETUP_REQUIRED_PER_SEED_COVERAGE = 7
SETUP_REQUIRED_POOLED_COVERAGE = 8
# Reference condition (learned macros + reuse pass) must reproduce the E2-style
# mechanism on fresh seeds.
SETUP_MIN_REFERENCE_REUSE_RATE = 0.80

# ---------- E2d primary decision rule (pre-registered) ----------
# Primary comparison: C2_macros_no_reuse - C0_plain_no_reuse (learned abstractions
# as search guidance, with the exhaustive composition shortcut disabled).
GUIDANCE_PASS_MARGIN = 0.15       # >= this -> guidance_positive
GUIDANCE_FAIL_MARGIN = 0.05       # <= this -> reuse_composition_only
# No threshold movement; both outcomes are informative.

DEFAULT_CAP_SECONDS = 1800.0
DEFAULT_OUTPUT_DIR = "phase2d-output"
