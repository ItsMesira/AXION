"""G0c-v2 deterministic task generator with the pre-registered degeneracy filter.

A task is admissible iff the brute-force composition arm at
``DEGENERACY_FILTER_OP_BUDGET`` elementary ops cannot solve it. Candidate tasks
are drawn deterministically from the frozen v1 generator using
``index * CANDIDATE_STRIDE + attempt`` so the family is reproducible.
The filtered-out candidates are never used as evidence; only admitted tasks are
scored by the gate.
"""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parent
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import deep_engine  # noqa: E402
import deep_family  # noqa: E402


def make_admissible_task(
    seed: int,
    index: int,
    filter_op_budget: int,
    filter_seconds: float,
    max_attempts: int,
    candidate_stride: int,
) -> dict:
    for attempt in range(max_attempts):
        candidate = deep_family.make_deep_task(seed, index * candidate_stride + attempt)
        program, ops, reason = deep_engine.brute_lookup_solve(
            candidate, filter_op_budget, filter_seconds
        )
        if program is None:
            candidate["filter"] = {
                "attempts": attempt + 1,
                "filter_op_budget": filter_op_budget,
                "filter_reason": reason,
                "filter_ops": ops,
            }
            return candidate
        # Candidate is degenerate (reachable by brute composition at filter budget): reject.
    raise RuntimeError(
        f"no admissible task for seed={seed} index={index} within {max_attempts} attempts"
    )
