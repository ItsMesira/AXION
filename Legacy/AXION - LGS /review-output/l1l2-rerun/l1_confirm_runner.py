#!/usr/bin/env python3
"""Reviewer scratch runner for the L1 confirmatory-seed replay only.

Mirrors axion-deep/l1b_replication.py: overrides the frozen EVAL_SEEDS at runtime
and calls the frozen experiment main. No experiment code is modified.
"""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_DIR = Path("/Users/blue/Projects/AXION/axion-deep")
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import l1_config as C  # noqa: E402
import l1_experiment  # noqa: E402

CONFIRMATORY_SEEDS = (9601, 9602, 9603)


def main() -> int:
    C.EVAL_SEEDS = CONFIRMATORY_SEEDS
    return l1_experiment.main(
        ["--output-dir", "review-output/l1l2-rerun/l1", "--cap-seconds", "1800"]
    )


if __name__ == "__main__":
    raise SystemExit(main())
