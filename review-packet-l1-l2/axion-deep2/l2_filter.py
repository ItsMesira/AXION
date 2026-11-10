"""L2 deterministic degeneracy filter (same rationale as G0c-v2).

A candidate depth-3 task is admissible iff the brute-force composition arm at
2,000,000 elementary ops (4x the evaluation budget) cannot solve it. Candidates
are drawn deterministically as make_depth3_task(seed, index*stride + attempt).
"""

from __future__ import annotations

import l2_engine
import l2_family


def make_admissible_task(seed, index, filter_op_budget, filter_seconds, max_attempts, candidate_stride):
    for attempt in range(max_attempts):
        candidate = l2_family.make_depth3_task(seed, index * candidate_stride + attempt)
        program, ops, reason = l2_engine.brute_lookup_solve(candidate, filter_op_budget, filter_seconds)
        if program is None:
            candidate["filter"] = {
                "attempts": attempt + 1,
                "filter_op_budget": filter_op_budget,
                "filter_reason": reason,
                "filter_ops": ops,
            }
            return candidate
    raise RuntimeError(f"no admissible task for seed={seed} index={index} within {max_attempts} attempts")
