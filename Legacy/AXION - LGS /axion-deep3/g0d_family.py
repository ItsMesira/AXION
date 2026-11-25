"""G0d deterministic depth-3 family generator + admission filter
(draft harness v0.2; FAMILY_VERSION switch for v1/v2).

v1 (``G0d-v1``) fixed chain (kept verbatim for reruns):

    T = op3(op2(op1(m_i, m_j), m_k), m_l)     -- 11 nodes, DSL depth 5

v2 (``G0d-v2``) variable shape: any full binary tree over 4 motif leaves and 3
composition ops (5 shapes: left_comb, mixed_left, balanced, mixed_right,
right_comb; balanced is DSL depth 4, the rest depth 5).

v3 (``G0d-v3``, default) equal-depth variable shape: only the four
composition-depth-3 shapes (left_comb, mixed_left, mixed_right, right_comb),
so DSL program depth is homogeneous 5; admission tier is 2x the gate budget
(960,000 ops) and a bounded shallow-representation probe is added.  11 internal nodes (4 motifs x 2 + 3 ops), 24
visible examples over Z_16; the shape is drawn uniformly from the 5 shapes and
all 3 composition operators are drawn uniformly from the FULL frozen
12-operator set (NO invertibility restriction at any position); motifs are
drawn from the frozen 8-motif library.  Human-authored DSL / motif library /
composition grammar; no external data, no pretrained components, no learning.

Deterministic candidate draw (same scheme in both versions): candidate
``candidate_id = index * CANDIDATE_STRIDE + attempt`` for attempts
0..MAX_GENERATION_ATTEMPTS-1; the first candidate that passes every admission
filter is used.  No per-seed cherry-picking; repeated calls return identical
tasks.

Deterministic candidate draw (draft section 2, item 4): for logical task
``index`` the candidates are ``candidate_id = index * CANDIDATE_STRIDE +
attempt`` for attempts 0..MAX_GENERATION_ATTEMPTS-1; the first candidate that
passes every admission filter is used.  There is no per-seed cherry-picking and
repeated calls return identical tasks.

Admission filters (draft section 2; conjunctive):
  1. ``degenerate_full_domain`` -- reject when the target's FULL 256-input
     function is representable by a DSL program of ``program_depth <= 2`` (a
     generic full-domain brute check over all such programs; mirrors the G0c-v2
     degeneracy lesson at full-domain level).
  2. ``structured_unsolvable`` -- reject unless the hand-coded generic
     structured-search arm (C2) solves the candidate at the version's filter
     tier: v1 = the equal gate budget (480,000 ops; this made C2@gate
     filter-guaranteed -- a documented v1 pilot failure), v2 = 4x the gate
     budget (1,920,000 ops).  In v2 the tier is an existence filter only, so
     C2's solve rate at the gate budget is MEASURED, not guaranteed, and the
     admitted set is not restricted to gate-budget-solvable tasks.
  3. ``brute_solvable`` -- reject when the brute-force composition arm at 4x the
     gate budget (2,000,000 elementary ops) solves the candidate (this is the
     same solver as evaluation arm C1, so C1's gate-budget rate on admitted
     tasks is filter-guaranteed to be ~0 -- a construction fact, not an
     independent measurement).

Evaluation ORDER of the conjunctive filters is ``FILTER_EVALUATION_ORDER``
(degeneracy -> structured-solvable -> brute-resistant), cheapest/most
selective first, for runtime only; the admitted set is identical to the order
listed in the draft.  The order and per-reason rejection counts are recorded in
the report.

Provenance returned per admitted task: candidate index, attempts, per-reason
rejection counts, filter evaluation order, structured/brute check diagnostics,
task SHA-256, and the target-function SHA-256 (hash of the full 256-input
function).
"""

from __future__ import annotations

import hashlib
import random
import sys
import time
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
_WORKSPACE_DIR = _PKG_DIR.parent
_LGS_DIR = _WORKSPACE_DIR / "axion-lgs"
for _path in (str(_LGS_DIR), str(_PKG_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import INPUT_PAIRS  # noqa: E402
from dsl import evaluate, node, program_depth, program_repr, program_size  # noqa: E402
from structured import MOTIFS  # noqa: E402

import g0d_config as C  # noqa: E402
import g0d_engine as E  # noqa: E402

N_MOTIFS = C.N_MOTIFS


def _rng(seed: int, index: int, salt: int) -> random.Random:
    return random.Random((seed * 1_000_003) ^ (index * 9_176) ^ (salt * 65_537))


def shapes_for(family_version: str) -> tuple:
    """The shape set drawn by the generator for a family version."""
    if family_version in ("G0d-v1",):
        return ("left_comb",)
    if family_version == "G0d-v2":
        return C.SHAPES
    if family_version == "G0d-v3":
        return C.V3_SHAPES
    raise ValueError(f"unknown family_version {family_version!r}")


def _build_v1_chain(motifs, ops):
    """v1 fixed left-comb chain: op[2](op[1](op[0](m0,m1),m2),m3)."""
    level1 = node(ops[0], motifs[0], motifs[1])
    level2 = node(ops[1], level1, motifs[2])
    program = node(ops[2], level2, motifs[3])
    return program, {
        "root": [ops[2]],
        "middle": [ops[1]],
        "inner": [ops[0]],
    }


def _build_v2_tree(shape: str, motifs, ops):
    """Build one of the five full-binary-tree shapes over 4 motif leaves.

    Operator roles by shape (a=ops[0], b=ops[1], c=ops[2]; tree depth from root):
      left_comb    (((m0 a m1) b m2) c m3)  root=c, middle(d1)=b, inner(d2)=a
      mixed_left   ((m0 a (m1 b m2)) c m3)  root=c, middle(d1)=a, inner(d2)=b
      balanced     ((m0 a m1) b (m2 c m3))  root=b, middle(d1)={a,c}
      mixed_right  (m0 a ((m1 b m2) c m3))  root=a, middle(d1)=c, inner(d2)=b
      right_comb   (m0 a (m1 b (m2 c m3)))  root=a, middle(d1)=b, inner(d2)=c
    """
    a, b, c = ops
    m0, m1, m2, m3 = motifs
    if shape == "left_comb":
        program = node(c, node(b, node(a, m0, m1), m2), m3)
        positions = {"root": [c], "middle": [b], "inner": [a]}
    elif shape == "mixed_left":
        program = node(c, node(a, m0, node(b, m1, m2)), m3)
        positions = {"root": [c], "middle": [a], "inner": [b]}
    elif shape == "balanced":
        program = node(b, node(a, m0, m1), node(c, m2, m3))
        positions = {"root": [b], "middle": [a, c], "inner": []}
    elif shape == "mixed_right":
        program = node(a, m0, node(c, node(b, m1, m2), m3))
        positions = {"root": [a], "middle": [c], "inner": [b]}
    elif shape == "right_comb":
        program = node(a, m0, node(b, m1, node(c, m2, m3)))
        positions = {"root": [a], "middle": [b], "inner": [c]}
    else:
        raise ValueError(f"unknown shape {shape!r}")
    return program, positions


def make_candidate(
    seed: int, candidate_id: int, family_version: str = C.FAMILY_VERSION
) -> dict:
    """Create one deterministic candidate task (no filters applied)."""
    if family_version not in C.SUPPORTED_FAMILY_VERSIONS:
        raise ValueError(f"unknown family_version {family_version!r}")
    rng = _rng(seed, candidate_id, 0x60D)
    if family_version == "G0d-v1":
        # Kept VERBATIM (v1 committed draw order: motifs, then ops, then data).
        shape = "left_comb"
        motif_indices = [rng.randrange(N_MOTIFS) for _ in range(4)]
        ops = [rng.randrange(len(C.OPERATOR_SET)) for _ in range(3)]
        program, ops_by_position = _build_v1_chain(
            [MOTIFS[index] for index in motif_indices], ops
        )
    else:
        shapes = shapes_for(family_version)
        shape = shapes[rng.randrange(len(shapes))]
        motif_indices = [rng.randrange(N_MOTIFS) for _ in range(4)]
        ops = [rng.randrange(len(C.OPERATOR_SET)) for _ in range(3)]
        program, ops_by_position = _build_v2_tree(
            shape, [MOTIFS[index] for index in motif_indices], ops
        )

    data_rng = _rng(seed, candidate_id, 0x6D9)
    pairs = data_rng.sample(INPUT_PAIRS, C.EXAMPLE_COUNT)
    target_behavior = tuple(evaluate(program, x, y) for x, y in pairs)
    examples = tuple((x, y, out) for (x, y), out in zip(pairs, target_behavior))
    return {
        "seed": seed,
        "candidate_index": candidate_id,
        "family_version": family_version,
        "shape": shape,
        "motif_indices": motif_indices,
        "ops": ops,
        "ops_by_position": {position: list(values) for position, values in ops_by_position.items()},
        "program": program,
        "program_repr": program_repr(program),
        "program_size": program_size(program),
        "program_depth": program_depth(program),
        "examples": examples,
        "target_behavior": target_behavior,
    }


# ---------------------------------------------------------------------------
# Full-domain (256-input) degeneracy checks: reject a candidate when its full
# function is representable by a "shallower" program.  Two generic full-domain
# brute checks are implemented; a candidate is degenerate if EITHER fires.
#
# (1) ``dsl_program_depth_le_2``: the literal DSL-level reading -- the target's
#     full function equals that of a DSL program with program_depth <= 2
#     (i.e. size <= 3 over the two leaves).  Enumerated generically: 30,050
#     programs, 5,281 distinct full-domain behaviors, byte-level operator
#     translation tables.
#
# (2) ``compound_levels_le_2_over_atoms``: the G0c-v2-mirroring reading -- the
#     target's full function is representable with at most TWO composition
#     levels above the frozen atom library (a collapsed depth-3 chain):
#       level 1: op(atom, atom)                        1,200 programs
#       level 2: op(level1, atom) / op(atom, level1)   159,120 programs
#     Level-1 behaviors are stored exactly; level-2 membership uses a
#     BLAKE2b-64 digest set (collision probability negligible) so the one-time
#     table stays small.
#
# Both tables are fixed by the frozen DSL + motif library (independent of the
# candidate) and are built ONCE, lazily, and cached.
# ---------------------------------------------------------------------------
_OP_BYTE_TABLE = tuple(
    bytes(E.OP_VALUE_TABLE[op][a][b] for a in range(16) for b in range(16))
    for op in C.OPERATOR_SET
)
DSL_DEPTH_CACHE: dict = {}
COMPOUND_DEPTH_CACHE: dict = {}
DEGENERACY_REASON_DSL = "dsl_program_depth_le_2"
DEGENERACY_REASON_COMPOUND = "compound_levels_le_2_over_atoms"


def _as_int16(behavior: bytes) -> int:
    return int.from_bytes(bytes(value * 16 for value in behavior), "big")


def _as_int(behavior: bytes) -> int:
    return int.from_bytes(behavior, "big")


def _apply_byte_op(op_index: int, left: bytes, right: bytes) -> bytes:
    index_bytes = (_as_int16(left) + _as_int(right)).to_bytes(256, "big")
    return index_bytes.translate(_OP_BYTE_TABLE[op_index])


def _dsl_depth_le_2_behaviors() -> frozenset:
    """Full-domain behaviors of all DSL programs with program_depth <= 2."""
    cached = DSL_DEPTH_CACHE.get("behaviors")
    if cached is not None:
        return cached
    started = time.monotonic()
    x_behavior = bytes(x for x, _ in INPUT_PAIRS)
    y_behavior = bytes(y for _, y in INPUT_PAIRS)
    levels01 = [x_behavior, y_behavior]
    for op in C.OPERATOR_SET:
        for left in (x_behavior, y_behavior):
            for right in (x_behavior, y_behavior):
                levels01.append(_apply_byte_op(op, left, right))
    behaviors = set(levels01)
    programs_considered = len(levels01)
    level01_left_ints = [_as_int16(behavior) for behavior in levels01]
    level01_right_ints = [_as_int(behavior) for behavior in levels01]
    for op in C.OPERATOR_SET:
        table = _OP_BYTE_TABLE[op]
        for left_int in level01_left_ints:
            for right_int in level01_right_ints:
                index_bytes = (left_int + right_int).to_bytes(256, "big")
                behaviors.add(index_bytes.translate(table))
                programs_considered += 1
    result = frozenset(behaviors)
    DSL_DEPTH_CACHE.update(
        {
            "behaviors": result,
            "programs_considered": programs_considered,
            "distinct_behaviors": len(result),
            "build_seconds": round(time.monotonic() - started, 4),
        }
    )
    return result


def _atom_full_behaviors() -> tuple:
    """Full 256-input behaviors of the frozen atom library (leaves + motifs)."""
    behaviors = [bytes(x for x, _ in INPUT_PAIRS), bytes(y for _, y in INPUT_PAIRS)]
    for motif in MOTIFS:
        behaviors.append(bytes(evaluate(motif, x, y) for x, y in INPUT_PAIRS))
    return tuple(behaviors)


def _compound_degeneracy_index() -> dict:
    """Index of programs with at most 2 composition levels above the atoms."""
    cached = COMPOUND_DEPTH_CACHE.get("index")
    if cached is not None:
        return cached
    started = time.monotonic()
    atoms = _atom_full_behaviors()
    atom_left_ints = [_as_int16(behavior) for behavior in atoms]
    atom_right_ints = [_as_int(behavior) for behavior in atoms]
    level1 = set()
    level1_programs = 0
    for op in C.OPERATOR_SET:
        table = _OP_BYTE_TABLE[op]
        for left_int in atom_left_ints:
            for right_int in atom_right_ints:
                level1.add((left_int + right_int).to_bytes(256, "big").translate(table))
                level1_programs += 1
    level1_behaviors = frozenset(level1)
    level1_left_ints = [_as_int16(behavior) for behavior in level1_behaviors]
    level1_right_ints = [_as_int(behavior) for behavior in level1_behaviors]
    level2_digests = set()
    level2_programs = 0
    digest_of = hashlib.blake2b
    for op in C.OPERATOR_SET:
        table = _OP_BYTE_TABLE[op]
        for left_int in level1_left_ints:
            for right_int in atom_right_ints:
                behavior = (left_int + right_int).to_bytes(256, "big").translate(table)
                level2_digests.add(digest_of(behavior, digest_size=8).digest())
                level2_programs += 1
        for left_int in atom_left_ints:
            for right_int in level1_right_ints:
                behavior = (left_int + right_int).to_bytes(256, "big").translate(table)
                level2_digests.add(digest_of(behavior, digest_size=8).digest())
                level2_programs += 1
    index = {
        "level1_behaviors": level1_behaviors,
        "level2_digests": frozenset(level2_digests),
        "level1_programs": level1_programs,
        "level1_distinct_behaviors": len(level1_behaviors),
        "level2_programs": level2_programs,
        "level2_distinct_digests": len(level2_digests),
        "atoms": len(atoms),
        "build_seconds": round(time.monotonic() - started, 4),
    }
    COMPOUND_DEPTH_CACHE["index"] = index
    return index


def full_domain_behavior(program) -> bytes:
    """The program's complete 256-input function (bytes; Z_16 values)."""
    return bytes(evaluate(program, x, y) for x, y in INPUT_PAIRS)


def program_behavior_is_target(program, task: dict) -> bool:
    """Verify a solver's returned program against the task's visible examples."""
    return E.program_behavior(program, task["examples"]) == tuple(task["target_behavior"])


def is_degenerate_full_domain(full_behavior: bytes) -> tuple:
    """Return ``(is_degenerate, reason)`` under the generic full-domain checks."""
    if full_behavior in _dsl_depth_le_2_behaviors():
        return True, DEGENERACY_REASON_DSL
    compound = _compound_degeneracy_index()
    if full_behavior in compound["level1_behaviors"]:
        return True, DEGENERACY_REASON_COMPOUND
    if hashlib.blake2b(full_behavior, digest_size=8).digest() in compound["level2_digests"]:
        return True, DEGENERACY_REASON_COMPOUND
    return False, None


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def task_canonical(task: dict) -> str:
    examples = ";".join(f"{x},{y},{out}" for x, y, out in task["examples"])
    family_version = task.get("family_version", C.FAMILY_VERSION)
    if family_version == "G0d-v1":
        # v1 canonical form kept verbatim (back-compatible hashes for reruns).
        return (
            f"family={C.V1_FAMILY_NAME};seed={task['seed']};index={task['index']};"
            f"candidate={task['candidate_index']};program={task['program_repr']};"
            f"examples={examples}"
        )
    return (
        f"family={family_version};shape={task['shape']};seed={task['seed']};"
        f"index={task['index']};candidate={task['candidate_index']};"
        f"program={task['program_repr']};examples={examples}"
    )


def task_sha256(task: dict) -> str:
    return hashlib.sha256(task_canonical(task).encode("ascii")).hexdigest()


# ---------------------------------------------------------------------------
# Admission filter for one logical task index.
# ---------------------------------------------------------------------------
def structured_filter_op_budget(family_version: str) -> int:
    """Admission-tier counted budget for the structured-solvability filter."""
    if family_version == "G0d-v1":
        return C.V1_C2_FILTER_OP_BUDGET
    if family_version == "G0d-v2":
        return C.C2_FILTER_OP_BUDGET
    if family_version == "G0d-v3":
        return C.C3_FILTER_OP_BUDGET
    raise ValueError(f"unknown family_version {family_version!r}")


def make_admissible_task(
    seed: int, index: int, family_version: str = C.FAMILY_VERSION, deadline=None
) -> dict:
    if family_version not in C.SUPPORTED_FAMILY_VERSIONS:
        raise ValueError(f"unknown family_version {family_version!r}")
    tier_budget = structured_filter_op_budget(family_version)
    structured_solver = E.structured_solver_for(family_version)
    brute_solver = E.brute_solver_for(family_version)
    rejections = {reason: 0 for reason in C.FILTER_EVALUATION_ORDER}
    degenerate_detail = {DEGENERACY_REASON_DSL: 0, DEGENERACY_REASON_COMPOUND: 0}
    attempted_ids = []
    for attempt in range(C.MAX_GENERATION_ATTEMPTS):
        if deadline is not None and time.monotonic() > deadline:
            raise TimeoutError(
                f"wall-clock cap reached while generating seed={seed} index={index}"
            )
        candidate_id = index * C.CANDIDATE_STRIDE + attempt
        candidate = make_candidate(seed, candidate_id, family_version)
        attempted_ids.append(candidate_id)

        # Filter 1: full-domain degeneracy, generic full-domain brute checks
        # (both readings implemented; a candidate is degenerate if either fires).
        full_behavior = full_domain_behavior(candidate["program"])
        degenerate, degenerate_reason = is_degenerate_full_domain(full_behavior)
        if degenerate:
            rejections["degenerate_full_domain"] += 1
            degenerate_detail[degenerate_reason] += 1
            continue

        # Filter 1b (v3 only): shallow-representation probe -- reject candidates
        # whose 24-example behavior is matched by a bounded plain enumeration
        # over the atom library up to size C.SHALLOW_PROBE_MAX_SIZE within the
        # declared sub-budget C.SHALLOW_PROBE_OP_BUDGET (cheaper proxy; the
        # probe covers size 1 fully and only the deterministic size-2 prefix).
        shallow_info = None
        if family_version == "G0d-v3":
            shallow_program, shallow_ops, shallow_reason, shallow_info = E.shallow_probe(
                candidate,
                C.SHALLOW_PROBE_OP_BUDGET,
                C.SHALLOW_PROBE_SECONDS,
                C.SHALLOW_PROBE_MAX_SIZE,
            )
            if shallow_program is not None:
                rejections["shallow_representable"] += 1
                continue

        # Filter 2: structured-solvable at the version's budget TIER
        # (v1: gate budget -> filter-guaranteed; v2/v3: existence tiers only,
        # so C2@gate is measured rather than guaranteed).
        structured_program, structured_ops, structured_reason = structured_solver(
            candidate, tier_budget, C.C2_FILTER_SECONDS
        )
        if structured_program is None:
            rejections["structured_unsolvable"] += 1
            continue

        # Filter 3: brute-resistant at 4x the gate budget (same solver as C1).
        brute_program, brute_ops, brute_reason = brute_solver(
            candidate, C.BRUTE_FILTER_OP_BUDGET, C.BRUTE_FILTER_SECONDS
        )
        if brute_program is not None:
            rejections["brute_solvable"] += 1
            continue

        if len(attempted_ids) > 60:
            attempted_ids = attempted_ids[:30] + [-1] + attempted_ids[-30:]
        candidate["index"] = index
        candidate["target_function_sha256"] = _sha256_bytes(full_behavior)
        candidate["filter"] = {
            "family_version": family_version,
            "attempts": attempt + 1,
            "evaluation_order": list(C.FILTER_EVALUATION_ORDER),
            "candidate_ids_attempted": attempted_ids,
            "rejections": dict(rejections),
            "degenerate_detail": dict(degenerate_detail),
            "shallow_check": shallow_info,
            "gate_op_budget": C.OP_BUDGET_PER_TASK,
            "structured_filter_op_budget": tier_budget,
            "shallow_probe": (
                {
                    "op_budget": C.SHALLOW_PROBE_OP_BUDGET,
                    "max_size": C.SHALLOW_PROBE_MAX_SIZE,
                    "seconds": C.SHALLOW_PROBE_SECONDS,
                }
                if family_version == "G0d-v3"
                else None
            ),
            "brute_filter_op_budget": C.BRUTE_FILTER_OP_BUDGET,
            "degeneracy_checks": list(C.DEGENERACY_CHECK_MODES),
            "degeneracy_depth_limit": C.DEGENERACY_DEPTH_LIMIT,
            "structured_check": {"reason": structured_reason, "ops": structured_ops},
            "brute_check": {"reason": brute_reason, "ops": brute_ops},
        }
        return candidate
    raise RuntimeError(
        f"no admissible G0d task for seed={seed} index={index} within "
        f"{C.MAX_GENERATION_ATTEMPTS} deterministic candidate draws; "
        f"rejections={rejections}"
    )


def make_eval_tasks(
    seed: int,
    count: int,
    family_version: str = C.FAMILY_VERSION,
    deadline=None,
) -> tuple:
    """Build ``count`` admitted tasks for one seed + aggregate filter stats."""
    tasks = []
    attempts_total = 0
    rejection_totals = {reason: 0 for reason in C.FILTER_EVALUATION_ORDER}
    degenerate_detail_totals = {DEGENERACY_REASON_DSL: 0, DEGENERACY_REASON_COMPOUND: 0}
    shallow_probe_ops_total = 0
    shallow_explored_creations_total = 0
    for index in range(count):
        task = make_admissible_task(
            seed, index, family_version=family_version, deadline=deadline
        )
        tasks.append(task)
        attempts_total += task["filter"]["attempts"]
        for reason, value in task["filter"]["rejections"].items():
            rejection_totals[reason] += value
        for reason, value in task["filter"]["degenerate_detail"].items():
            degenerate_detail_totals[reason] += value
        if task["filter"].get("shallow_check"):
            shallow_probe_ops_total += task["filter"]["shallow_check"]["explored_creations"] * C.EXAMPLE_COUNT
            shallow_explored_creations_total += task["filter"]["shallow_check"]["explored_creations"]
    drawn = len(tasks) + sum(rejection_totals.values())
    stats = {
        "seed": seed,
        "family_version": family_version,
        "structured_filter_op_budget": structured_filter_op_budget(family_version),
        "tasks": len(tasks),
        "generation_attempts": attempts_total,
        "mean_attempts_per_task": attempts_total / len(tasks) if tasks else 0.0,
        "rejections": rejection_totals,
        "degenerate_detail": degenerate_detail_totals,
        "shallow_probe": (
            {
                "op_budget": C.SHALLOW_PROBE_OP_BUDGET,
                "max_size": C.SHALLOW_PROBE_MAX_SIZE,
                "seconds": C.SHALLOW_PROBE_SECONDS,
                "admitted_task_probe_ops_total": shallow_probe_ops_total,
                "admitted_task_probe_creations_total": shallow_explored_creations_total,
            }
            if family_version == "G0d-v3"
            else None
        ),
        "candidates_drawn": drawn,
        "admitted_fraction_of_draws": len(tasks) / drawn if drawn else 0.0,
        "max_generation_attempts": C.MAX_GENERATION_ATTEMPTS,
        "candidate_stride": C.CANDIDATE_STRIDE,
        "filter_evaluation_order": list(C.FILTER_EVALUATION_ORDER),
        "degeneracy_checks": list(C.DEGENERACY_CHECK_MODES),
        "degeneracy_depth_limit": C.DEGENERACY_DEPTH_LIMIT,
        "brute_filter_op_budget": C.BRUTE_FILTER_OP_BUDGET,
        "gate_op_budget": C.OP_BUDGET_PER_TASK,
    }
    return tasks, stats


def op_histograms(tasks) -> dict:
    """Distribution of drawn operators among admitted tasks (forcedness audit)."""
    histograms = {"op1": {}, "op2": {}, "op3": {}}
    for task in tasks:
        for name, op in zip(("op1", "op2", "op3"), task["ops"]):
            histograms[name][str(op)] = histograms[name].get(str(op), 0) + 1
    invertible = set(E.FIRST_INVERTIBLE_OPS)
    invertible_counts = {
        "op1_first_invertible": 0,
        "op2_first_invertible": 0,
        "op3_first_invertible": 0,
    }
    for task in tasks:
        for name, op, key in zip(
            ("op1", "op2", "op3"),
            task["ops"],
            ("op1_first_invertible", "op2_first_invertible", "op3_first_invertible"),
        ):
            if op in invertible:
                invertible_counts[key] += 1
    return {
        "op_counts": histograms,
        "first_invertible_ops": list(E.FIRST_INVERTIBLE_OPS),
        "invertible_counts": invertible_counts,
    }


def structural_stats(tasks, family_version: str = C.FAMILY_VERSION) -> dict:
    """Structural distribution of the ADMITTED set (non-forcedness audit)."""
    expected_shapes = shapes_for(family_version)
    shapes = {}
    depth_distribution = {}
    root_ops = {}
    middle_ops = {}
    inner_ops = {}
    all_composition_ops = set()
    first_invertible = set(E.FIRST_INVERTIBLE_OPS)
    non_first_inv_root = 0
    for task in tasks:
        shapes[task["shape"]] = shapes.get(task["shape"], 0) + 1
        depth_distribution[str(task["program_depth"])] = (
            depth_distribution.get(str(task["program_depth"]), 0) + 1
        )
        positions = task["ops_by_position"]
        for position, histogram in (
            ("root", root_ops),
            ("middle", middle_ops),
            ("inner", inner_ops),
        ):
            for op in positions[position]:
                histogram[str(op)] = histogram.get(str(op), 0) + 1
                all_composition_ops.add(op)
        if positions["root"][0] not in first_invertible:
            non_first_inv_root += 1
    count = len(tasks)
    return {
        "tasks": count,
        "shapes": shapes,
        "shapes_seen": sorted(shapes),
        "shapes_expected": list(expected_shapes),
        "all_shapes_present": sorted(shapes) == sorted(expected_shapes),
        "program_depth_distribution": depth_distribution,
        "root_ops": root_ops,
        "middle_ops": middle_ops,
        "inner_ops": inner_ops,
        "ops_at_composition_positions": sorted(all_composition_ops),
        "all_12_ops_at_composition_positions": sorted(all_composition_ops)
        == list(C.OPERATOR_SET),
        "first_invertible_ops": list(E.FIRST_INVERTIBLE_OPS),
        "non_first_invertible_root_count": non_first_inv_root,
        "non_first_invertible_root_fraction": (
            non_first_inv_root / count if count else 0.0
        ),
    }


def depth_le_2_diagnostics() -> dict:
    """Sanity evidence for the generic full-domain degeneracy checks."""
    dsl_behaviors = _dsl_depth_le_2_behaviors()
    compound = _compound_degeneracy_index()
    size1_program = node(0, (0, "X"), (0, "Y"))  # add(X, Y): dsl depth 1
    sample = make_candidate(DEV_SANITY_SEED, 0)
    size1_in_dsl_table = full_domain_behavior(size1_program) in dsl_behaviors
    sample_degenerate, sample_reason = is_degenerate_full_domain(
        full_domain_behavior(sample["program"])
    )
    passed = bool(
        size1_in_dsl_table
        and len(dsl_behaviors) > 0
        and compound["level1_distinct_behaviors"] > 0
        and compound["level2_distinct_digests"] > 0
    )
    return {
        "passed": passed,
        "checks": [DEGENERACY_REASON_DSL, DEGENERACY_REASON_COMPOUND],
        "dsl_program_depth_le_2": {
            "programs_considered": DSL_DEPTH_CACHE["programs_considered"],
            "distinct_behaviors": DSL_DEPTH_CACHE["distinct_behaviors"],
            "build_seconds": DSL_DEPTH_CACHE["build_seconds"],
        },
        "compound_levels_le_2_over_atoms": {
            "atoms": compound["atoms"],
            "level1_programs": compound["level1_programs"],
            "level1_distinct_behaviors": compound["level1_distinct_behaviors"],
            "level2_programs": compound["level2_programs"],
            "level2_distinct_digests": compound["level2_distinct_digests"],
            "level2_membership": "blake2b-64 digest set",
            "build_seconds": compound["build_seconds"],
        },
        "size1_program_in_dsl_table": size1_in_dsl_table,
        "sample_raw_candidate_degenerate": sample_degenerate,
        "sample_raw_candidate_degenerate_reason": sample_reason,
        "sample_candidate_id": sample["candidate_index"],
        "note": (
            "both full-domain tables are fixed by the frozen DSL + motif library and "
            "are independent of candidates; a raw depth-3 candidate is expected NOT to "
            "be degenerate unless the chain collapsed (repeated/cancelling motifs)"
        ),
    }


DEV_SANITY_SEED = C.DEV_SEEDS[0]
