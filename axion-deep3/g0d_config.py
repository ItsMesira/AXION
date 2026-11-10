"""G0d configuration (draft harness v0.1) -- AXION-deep3 depth-3 composition
family admissibility gate.

This file is the frozen-once configuration for the *draft* G0d harness that
implements section 1-3 of ``G0D-NF1-DRAFT-PRE-REGISTRATION.md`` (G0d part only;
the NF1 learning arms are NOT implemented here).  It is written from the draft
and the owner's implementation brief; the draft pre-registration is NOT frozen
and authorizes nothing.  A confirmatory run additionally requires:

  * a final, owner-approved pre-registration at
    ``axion-deep3/G0D-PRE-REGISTRATION.md`` (absent at harness-writing time),
  * a manifest at ``axion-deep3/manifest-g0d1.json`` bound to the hashes of
    this file, the harness, the frozen axion-lgs dependencies, and that
    pre-registration,
  * explicit owner authorization naming interpreter, cap, output directory,
    and stop conditions.

The harness refuses confirmatory seeds (11201-11203) when those markers are
absent or mismatched; only dev seeds (11101-11103) may be exercised pre-freeze,
and such a dev report is disclosed as ``dev_mode: true`` (never gate evidence).

Design source (read-only): ``G0D-NF1-DRAFT-PRE-REGISTRATION.md`` sections 1-3.
Frozen dependencies (read-only, never edited): ``axion-lgs/{config,dsl,structured}.py``.
The DSL is the frozen human-authored 12-operator binary DSL over Z_16; the
8-motif library is the frozen human-authored atom library.

All numeric values below are *draft* values copied from the pre-registration
and the implementation brief.  They are frozen only once the final
pre-registration and manifest are written; no value here may be moved after
seeing gate results.
"""

PACKAGE_VERSION = "0.1.0"
HARNESS_VERSION = "G0d-draft-harness-v0.1"

# ---------------------------------------------------------------------------
# Frozen read-only dependency imports (paths relative to the workspace root).
# ---------------------------------------------------------------------------
WORKSPACE_DIR_NAME = "AXION"
DSL_IMPORT_DIR = "axion-lgs"                    # read-only; never edited
FROZEN_DEPENDENCY_PATHS = (
    "axion-lgs/config.py",
    "axion-lgs/dsl.py",
    "axion-lgs/structured.py",
)

# ---------------------------------------------------------------------------
# Family: depth-3 chain over the frozen 12-op DSL and the 8-motif library.
#   T = op3(op2(op1(m_i, m_j), m_k), m_l)
#   11 internal nodes, program depth 5, 24 visible examples, Z_16 inputs.
# IMPORTANT (non-forcedness condition (b) of the draft): operators are drawn
# uniformly from the FULL 12-operator set at all three levels.  There is NO
# invertibility restriction anywhere in generation or filtering.
# ---------------------------------------------------------------------------
FAMILY_NAME = "G0d-depth3-chain-full-12op"
CHAIN_DEPTH = 3
N_MOTIFS = 8
N_OPERATORS = 12
N_LEAVES = 2
OPERATOR_SET = tuple(range(N_OPERATORS))
EXAMPLE_COUNT = 24
PROGRAM_NODES = 11        # 1 + (1 + 2 + 2) + 2 + 2
PROGRAM_DEPTH = 5         # over the leaf-level DSL tree

# ---------------------------------------------------------------------------
# Seeds (fresh per draft section 4; disjoint from G0/G0c/L1/L2 and their dev
# ranges: 7001-7003, 8401-8403, 8501-8503, 9401-9403, 9501-9503, 9601-9703,
# 9801-9803, 9901-9903, ...).
# ---------------------------------------------------------------------------
DEV_SEEDS = (11101, 11102, 11103)
CONFIRMATORY_SEEDS = (11201, 11202, 11203)
SEEDS = CONFIRMATORY_SEEDS          # confirmatory; refused pre-freeze

# ---------------------------------------------------------------------------
# Scale and equal counted evaluation budget (draft section 2).
# One elementary DSL operation = one DSL primitive applied to one visible
# example.  Equal budget: 20,000 created nodes x 24 examples = 480,000.
# ---------------------------------------------------------------------------
EVAL_TASK_COUNT = 100               # admitted tasks per confirmatory seed
DEV_TASK_COUNT = 20                 # reduced dev-smoke count per dev seed
NODE_BUDGET_PER_TASK = 20_000
OP_BUDGET_PER_TASK = NODE_BUDGET_PER_TASK * EXAMPLE_COUNT      # 480,000
SECONDS_PER_TASK = 2.0              # per-task wall-clock cap, every arm
MAX_GENERATION_ATTEMPTS = 1000      # deterministic candidate draw budget/task
CANDIDATE_STRIDE = 1000             # candidate_id = index*stride + attempt

# ---------------------------------------------------------------------------
# Generation-time admission filters (draft section 2, applied to every
# candidate before admission):
#   1. non-degenerate: the target's FULL 256-input function is not
#      representable by a shallower program.  Because the draft's phrase
#      "program of depth <= 2" admits two readings, BOTH are implemented as
#      generic full-domain brute checks (a candidate is degenerate if either
#      fires; see DEGENERACY_CHECK_MODES):
#        (a) DSL-level reading: program_depth <= DEGENERACY_DEPTH_LIMIT;
#        (b) G0c-v2-mirroring reading: <= DEGENERACY_DEPTH_LIMIT composition
#            levels above the frozen atom library (a collapsed depth-3 chain).
#   2. brute-resistant: brute-force composition at BRUTE_FILTER_OP_BUDGET
#      (4x the gate budget) cannot solve it;
#   3. structured-solvable: the hand-coded generic structured-search arm (C2)
#      solves it at the gate budget (headroom requirement).
# Admission is the conjunction; the filter evaluation ORDER is
# FILTER_EVALUATION_ORDER below (cheapest/most selective first).  Reordering a
# conjunction cannot change the admitted set; it is done for runtime and the
# report records the order plus per-reason rejection counts.
# ---------------------------------------------------------------------------
DEGENERACY_DEPTH_LIMIT = 2
DEGENERACY_CHECK_MODES = (
    "dsl_program_depth_le_2",
    "compound_levels_le_2_over_atoms",
)
BRUTE_FILTER_OP_BUDGET = 2_000_000          # 4x gate budget
BRUTE_FILTER_MAX_ROUNDS = 3                 # same composition arm as eval C1
BRUTE_FILTER_SECONDS = 3.0
FILTER_EVALUATION_ORDER = (
    "degenerate_full_domain",               # full 256-input shallowness checks
    "structured_unsolvable",                # C2 at gate budget
    "brute_solvable",                       # C1 at 4x gate budget
)

# ---------------------------------------------------------------------------
# Generic solver bounds.
# C2 is a generic bounded search with a compound-depth bound measured in
# "operator levels above the atom library"; 3 is the bound needed to reach the
# 11-node tasks without the chain template being supplied (the solver is not
# told the shape, op positions, or motif roles; it only receives the frozen
# atom library behaviors, as every G0c/C arm did).
# ---------------------------------------------------------------------------
C2_MAX_COMPOUND_DEPTH = 3
P1_MAX_COMPOUND_DEPTH = 3           # template-given probe (report-only)

# ---------------------------------------------------------------------------
# Frozen-once gate thresholds (proposed in draft section 2; NOT movable after
# a confirmatory gate run; dev outcomes cannot move them).
# ---------------------------------------------------------------------------
GATE_MAX_PLAIN_SOLVE_RATE = 0.20            # C0 hardness
GATE_MAX_BRUTE_SOLVE_RATE = 0.10            # C1 non-forcedness (filter-guaranteed)
GATE_MIN_STRUCTURED_SOLVE_RATE = 0.80       # C2 headroom
# Forcedness probe P1 (template-given + complete exact tables).  Reported, not
# a pass criterion in draft section 1, BUT draft section 3 says: if P1 >= 0.95
# the family is rejected upstream in G0d and NF1 is not registered.
P1_TEMPLATE_FORCED_THRESHOLD = 0.95

# ---------------------------------------------------------------------------
# Run governance.
# ---------------------------------------------------------------------------
DEFAULT_CAP_SECONDS = 1800.0        # --cap-seconds default (confirmatory)
DEV_CAP_SECONDS = 300.0             # dev-mode ceiling (small smoke)
DEFAULT_OUTPUT_DIR = "g0d-output"
REPORT_PREFIX = "g0d-gate"
DEV_REPORT_PREFIX = "g0d-gate-dev"

# ---------------------------------------------------------------------------
# Freeze / manifest machinery.  The confirmatory run REQUIRES both markers and
# verifies the manifest's file hashes plus the pre-registration hash.  The
# draft pre-registration and this harness were not frozen when written, so a
# confirmatory run refuses to start until the owner supplies them.
# ---------------------------------------------------------------------------
MANIFEST_PATH = "axion-deep3/manifest-g0d1.json"
FROZEN_PREREGISTRATION_PATH = "axion-deep3/G0D-PRE-REGISTRATION.md"
DRAFT_PREREGISTRATION_PATH = "axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md"
MANIFEST_PATHS = (
    "axion-deep3/g0d_config.py",
    "axion-deep3/g0d_engine.py",
    "axion-deep3/g0d_family.py",
    "axion-deep3/g0d_gate.py",
) + FROZEN_DEPENDENCY_PATHS

# ---------------------------------------------------------------------------
# Op accounting declaration (see g0d_engine.py for the exact implementation).
# CHARGED (1 op = one DSL primitive applied to one visible example):
#   * every created node in every forward search (C0/C1/C2 fallback/P1): 24 ops;
#   * each exact-inverse table application (C2/P1 decomposition move): 24 ops
#     (1 op/example -- the same convention as the frozen G0c inversion planner);
#   * every candidate verification: program_size(program) * 24 ops;
#   * the C2/P1 single-op atom-composition table build: 1200 creations = 28,800.
# UNCHARGED:
#   * precomputed motif/leaf atom behaviors on the 24 examples (same convention
#     as E2 macro atoms and every G0c arm; identical for every arm);
#   * the exact inverse tables themselves (hand-coded exact math, generated by
#     code from the 16x16 operator tables at import, identical for C2 and P1);
#   * set/dict lookups, control flow, and bookkeeping.
# All arms get the SAME counted budget; no arm may exceed OP_BUDGET_PER_TASK.
# ---------------------------------------------------------------------------
OP_ACCOUNTING = {
    "unit": "one DSL primitive applied to one visible example",
    "charged": {
        "created_node": EXAMPLE_COUNT,
        "inverse_table_application": EXAMPLE_COUNT,
        "candidate_verification": "program_size * %d" % EXAMPLE_COUNT,
        "atom_composition_table_build": (N_LEAVES + N_MOTIFS) ** 2 * N_OPERATORS * EXAMPLE_COUNT,
    },
    "uncharged": (
        "precomputed motif/leaf atom behaviors (same convention as E2 macro atoms); "
        "code-generated exact inverse tables; dict/set lookups and control flow"
    ),
    "enforcement": "checked before each spend; no arm may exceed OP_BUDGET_PER_TASK",
}

# ---------------------------------------------------------------------------
# Non-claims / status markers repeated in every report.
# ---------------------------------------------------------------------------
STATUS_NOTE = (
    "DRAFT harness v0.1 implementing the G0d design of "
    "axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md. The draft is NOT frozen, "
    "no confirmatory run is authorized, and a dev smoke is disclosed dev-only "
    "evidence (never a gate verdict). No learning arm (NF1) is implemented."
)
NON_CLAIMS = (
    "No learning, guidance, transfer, capability, novelty, efficiency, "
    "robustness, language, or frontier claim is made or implied.",
    "A dev smoke result is not gate evidence and cannot move thresholds.",
    "G0d would only establish family admissibility for a future separately "
    "pre-registered NF1 test; it is not a learning result.",
)
