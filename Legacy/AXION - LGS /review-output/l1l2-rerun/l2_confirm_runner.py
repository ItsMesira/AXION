#!/usr/bin/env python3
"""Reviewer scratch runner for the L2 confirmatory-seed replay only.

Mirrors axion-deep2/l2b_replication.py: overrides the frozen EVAL_SEEDS at runtime
and calls the frozen experiment main. No experiment code is modified.
"""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_DIR = Path("/Users/blue/Projects/AXION/axion-deep2")
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import l2_config as C  # noqa: E402
import l2_experiment  # noqa: E402

CONFIRMATORY_SEEDS = (9801, 9802, 9803)


def main() -> int:
    C.EVAL_SEEDS = CONFIRMATORY_SEEDS
    return l2_experiment.main(
        ["--output-dir", "review-output/l1l2-rerun/l2", "--cap-seconds", "1800"]
    )


if __name__ == "__main__":
    raise SystemExit(main())
