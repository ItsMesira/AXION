"""Frozen-once configuration for AXION-deep4: a DESCRIPTIVE data-efficiency
curve for the existing L1 learned inverse-table mechanism.

WHAT THIS STUDY IS
  A purely descriptive curve of how the *existing* L1 learned-decomposition
  mechanism behaves as a function of N, the number of self-solved depth-1 tasks
  used to build the per-operator ``(target, right) -> left`` inverse tables.
  Everything load-bearing is imported read-only and reused verbatim from the
  frozen artifacts:

    * task family ......... G0c-v2 admissible depth-3 family
                            (``axion-deep/deep_family.py`` + ``g0c_filter.py``),
                            100 degeneracy-filtered eval tasks per seed;
    * arms ................ C0 plain (``deep_engine.plain_solve``), C2 hand-coded
                            inversion planner (``deep_engine.inversion_planner_solve``),
                            C3 learned tables (``learned_decomp.solve_learned``),
                            C4 randomized tables (``learned_decomp.solve_random_tables``);
    * equal eval budget ... 480,000 elementary DSL ops/task (20,000 nodes x 24
                            examples; same convention as G0c-v2 and L1);
    * training solver ..... ``learned_decomp.solve_depth1_task`` (the frozen L1
                            bounded composition search, 480,000 ops/task);
    * table learner ....... ``learned_decomp.learn_inverse_tables``;
    * learning control .... ``learned_decomp.shuffle_tables`` (same usable-op
                            set / table shape, random values, deterministic RNG).

WHAT THIS STUDY IS NOT (claim boundary; see ``NON_CLAIMS``)
  It makes NO non-forcedness, capability, guidance, novelty, or efficiency
  claim. In particular the 2026-11-10 independent-context audit correction of
  L1/L2 remains authoritative: the depth-3 1.000 solve rate is
  architecture-forced once the learned tables are complete, the family is
  non-forced only against brute-force composition (generation-filter-
  guaranteed), fresh seeds are deterministic-pipeline reruns, and the clean
  learned-content contrast is C3 - C4 (not C3 - C0). The curve is a descriptive
  measurement of one frozen mechanism on one frozen synthetic family, nothing
  more. No PASS/FAIL/HOLD rule is defined here and no threshold is moved.

DESIGN (fixed once before the dev smoke; changes after seeing output must be
disclosed rather than silently applied)
  * Per seed, the depth-1 training tasks are
    ``learned_decomp.make_depth1_task(seed, TRAIN_INDEX_START + i)`` for
    ``i in range(MAX_TRAIN_TASKS)`` -- the L1 disjoint-index convention, so no
    training task is shared with any eval task.
  * The system self-solves that fixed sequence ONCE with the frozen bounded
    search (480,000 ops/task, 2.0 s/task), recording the actual search ops spent
    per task. The model for sweep point N is learned from the NESTED PREFIX of
    the first N tasks. Because the learner is vote aggregation, a prefix model
    is bit-identical to self-solving exactly N tasks and rebuilding the tables;
    this makes the curve strictly nested (same data, more of it) and lets the
    cumulative training cost at N be reported exactly.
  * C0 and C2 are budget-independent and are evaluated ONCE per seed on the 100
    eval tasks; C3 and C4 are evaluated at every N on the SAME 100 eval tasks.
  * C4 uses ``shuffle_tables(model_N, seed)`` verbatim (same convention as L1):
    identical usable-op set, table keys, coverage, and counted cost as C3; only
    the predicted left values are randomized (deterministic RNG).

SEEDS
  Dev      : 11901-11903 (dev smoke uses DEV_SEEDS[0] = 11901 only).
  Confirm. : 12001-12003 (NOT run by this task; a confirmatory run is refused
             until a freeze manifest exists and is hash-matched).
  Both sets are verified disjoint from every prior AXION line's seeds
  (``PRIOR_SEEDS`` below) and from each other.

RUN GOVERNANCE
  Single internal wall-clock deadline from run start + effective cap; it covers
  task generation, sanity checks, self-solved training, and all arm evaluation.
  Reaching the deadline raises ``TimeoutError`` -> report ``status: incomplete``,
  exit code 3. Default cap 1800 s; dev mode is additionally ceilinged at 300 s.
  Stdlib only, network-free, no auto-scaling, writes only the report directory
  (and only a manifest when the explicit ``--write-manifest`` helper is run,
  which this document does not authorize).
"""

PACKAGE_VERSION = "0.1.0"

# ---------------------------------------------------------------------------
# Training-count sweep (self-solved depth-1 tasks per seed).
# ---------------------------------------------------------------------------
SWEEP_N = (50, 100, 250, 500, 1000, 2000, 3000)
DEV_SWEEP_N = (50, 500, 3000)          # reduced dev-smoke subset
MAX_TRAIN_TASKS = max(SWEEP_N)         # 3000: the longest prefix is solved once

# ---------------------------------------------------------------------------
# Seeds. Dev seeds are disjoint from every confirmatory seed and from all
# prior lines; confirmatory seeds are fresh for this line (never used before).
# ---------------------------------------------------------------------------
DEV_SEEDS = (11901, 11902, 11903)
CONFIRMATORY_SEEDS = (12001, 12002, 12003)
DEV_SEED_COUNT = 1                     # dev smoke: one seed only (11901)

# Prior AXION seed blocks (read from the frozen/committed configs on
# 2026-11-10); used only for a no-overlap sanity check.
PRIOR_SEEDS = {
    "axion-engine-next-prototype": (101, 102, 103),
    "lgs-phase0-gate": (7001, 7002, 7003),
    "lgs-phase1": (8001, 8002, 8003),
    "lgs-phase2d-dev": (8301, 8302, 8303),
    "g0c-dev": (8401, 8402, 8403),
    "g0c2-dev": (8501, 8502, 8503),
    "l1-dev": (8601, 8602, 8603),
    "l2-dev": (8801, 8802, 8803),
    "lgs-phase2": (9001, 9002, 9003),
    "lgs-phase2-replication": (9101, 9102, 9103),
    "lgs-phase2c": (9201, 9202, 9203),
    "lgs-phase2d": (9301, 9302, 9303),
    "g0c": (9401, 9402, 9403),
    "g0c2": (9501, 9502, 9503),
    "l1": (9601, 9602, 9603),
    "l1b": (9701, 9702, 9703),
    "l2": (9801, 9802, 9803),
    "l2b": (9901, 9902, 9903),
    "g0d-dev": (11101, 11102, 11103),
    "g0d-confirmatory-draft": (11201, 11202, 11203),
}

# ---------------------------------------------------------------------------
# Reused G0c-v2 / L1 values. These MUST equal the frozen modules' values; the
# experiment checks equality at runtime (``frozen_alignment``) and refuses to
# run on any mismatch (harness error, exit 2). The values are restated here so
# this config is self-contained and auditable without importing frozen code.
# ---------------------------------------------------------------------------
EXAMPLE_COUNT = 24
NODE_BUDGET_PER_TASK = 20_000
EVAL_OP_BUDGET = NODE_BUDGET_PER_TASK * EXAMPLE_COUNT      # 480,000
EVAL_TASK_COUNT = 100
EVAL_SECONDS_PER_TASK = 2.0

DEGENERACY_FILTER_OP_BUDGET = 2_000_000                    # 4x gate budget
DEGENERACY_FILTER_SECONDS = 2.0
MAX_GENERATION_ATTEMPTS = 1000
CANDIDATE_STRIDE = 1000

TRAIN_OP_BUDGET = 480_000
TRAIN_SECONDS_PER_TASK = 2.0
TRAIN_INDEX_START = 200_000            # L1 disjoint-index convention

OUTER_OPS = (0, 1, 3, 8, 9, 11)        # deep_family.INVERTIBLE_FIRST_ARG_OPS
N_OPS = 12
N_MOTIFS = 8
TABLE_KEY_SPACE = 16 * 16              # (target, right) -> left keys per operator
INPUT_PAIR_COUNT = 16 * 16             # axion-lgs config.INPUT_PAIRS

# Arms reported by the curve. C0/C2 are per-seed constants (budget-independent);
# C3/C4 are evaluated at every N. There is deliberately no C1 here: this study
# is descriptive, not an admissibility or non-forcedness gate.
ARMS = ("C0_plain", "C2_handcoded", "C3_learned", "C4_random_tables")
CONSTANT_ARMS = ("C0_plain", "C2_handcoded")
CURVE_ARMS = ("C3_learned", "C4_random_tables")

# ---------------------------------------------------------------------------
# Run governance.
# ---------------------------------------------------------------------------
DEFAULT_CAP_SECONDS = 1800.0
DEV_CAP_SECONDS = 300.0
DEFAULT_OUTPUT_DIR = "dataeff-output"
REPORT_PREFIX = "dataeff"
DEV_REPORT_PREFIX = "dataeff-dev"
REPORT_JSON_INDENT = 2

# ---------------------------------------------------------------------------
# Paths (workspace-relative; the experiment resolves them against the workspace
# root = parent of this package directory).
# ---------------------------------------------------------------------------
CODE_PATHS = (
    "axion-deep4/dataeff_config.py",
    "axion-deep4/dataeff_experiment.py",
)
FROZEN_DEPENDENCY_PATHS = (
    "axion-deep/g0c2_config.py",
    "axion-deep/l1_config.py",
    "axion-deep/deep_family.py",
    "axion-deep/deep_engine.py",
    "axion-deep/g0c_filter.py",
    "axion-deep/g0c2_gate.py",
    "axion-deep/learned_decomp.py",
    "axion-lgs/config.py",
    "axion-lgs/dsl.py",
    "axion-lgs/structured.py",
)
MANIFEST_PATHS = CODE_PATHS + FROZEN_DEPENDENCY_PATHS
MANIFEST_PATH = "axion-deep4/manifest-dataeff.json"
PRE_REGISTRATION_PATH = "axion-deep4/DATAEFF-PRE-REGISTRATION.md"

# ---------------------------------------------------------------------------
# Counted-op accounting (restated for the report; the arms' own frozen code is
# the single source of truth and is reused verbatim).
# One elementary DSL op = one DSL primitive applied to one visible example.
# ---------------------------------------------------------------------------
OP_ACCOUNTING = {
    "unit": "one DSL primitive applied to one visible example (24 examples)",
    "eval_budget_per_task_per_arm": EVAL_OP_BUDGET,
    "training": (
        "actual search ops returned by the frozen bounded composition search "
        "(created nodes * 24) for each self-solved depth-1 task; per-N value is "
        "the cumulative sum over the first N tasks (nested prefix). Training ops "
        "are OUTSIDE the 480k eval budget, as in L1."
    ),
    "C0_plain": (
        "frozen deep_engine.plain_solve: every created enumeration node costs 24 ops "
        "(same arm/accounting as G0c-v2 and L1)"
    ),
    "C2_handcoded": (
        "frozen deep_engine.inversion_planner_solve: 768-entry level-1 table build "
        "(18,432 ops) + 24 ops per hand-coded inversion + program_size*24 per candidate "
        "verification (same arm/accounting as G0c-v2 and L1)"
    ),
    "C3_learned": (
        "frozen learned_decomp.solve_learned / table_planner_solve: 768-entry level-1 "
        "table build (18,432 ops) + 24 ops per learned-table application + "
        "program_size*24 per candidate verification (identical architecture and "
        "accounting to C2 and to L1's C3)"
    ),
    "C4_random_tables": (
        "frozen learned_decomp.solve_random_tables: identical code path and counted-op "
        "accounting to C3; only the table values are randomized"
    ),
    "uncharged": (
        "precomputed motif-atom behaviors (same convention as every G0c/L1 arm: equal "
        "for every arm); table construction/lookups and control flow"
    ),
    "determinism_note": (
        "no arm is expected to hit its 2.0 s/task time cap at these budgets; any "
        "time_cap reason is reported verbatim so a degraded run is visible"
    ),
}

# ---------------------------------------------------------------------------
# Claim boundary (every report repeats these verbatim).
# ---------------------------------------------------------------------------
STATUS_NOTE = (
    "DESCRIPTIVE data-efficiency curve for the existing L1 learned inverse-table "
    "mechanism on the frozen G0c-v2 admissible family. This is dev-scope output unless "
    "explicitly labelled confirmatory; it establishes no non-forcedness, capability, "
    "guidance, novelty, or efficiency result. The 2026-11-10 L1/L2 audit correction "
    "(architecture-forced 1.000; C3-C4 is the clean learned-content contrast) remains "
    "authoritative. No confirmatory seed is run here, no manifest is written, and "
    "nothing is frozen by this study."
)
NON_CLAIMS = (
    "No non-forcedness claim: the L1 audit correction applies -- the family is "
    "non-forced only against brute-force composition (generation-filter-guaranteed), "
    "and the complete-table depth-3 solve rate is architecture-forced.",
    "No capability, learned-guidance, novelty, efficiency, robustness, language, or "
    "frontier claim is made or implied by the curve.",
    "C3 - C4 is the clean learned-content contrast convention from the L1/L2 audit; "
    "C3 - C0 and C3 - C4 are reported as descriptive arithmetic only, never as a "
    "decision rule.",
    "The curve is a deterministic-pipeline measurement on a human-designed synthetic "
    "family; fresh seeds would be reruns of a deterministic pipeline, not independent "
    "evidence of a contingent effect.",
    "No PASS/FAIL/HOLD rule is defined; no threshold exists or is moved; the dev smoke "
    "is not confirmatory evidence and cannot be promoted to one.",
)
