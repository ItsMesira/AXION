#!/usr/bin/env python3
"""AXION-deep2 L2b replication runner.

Identical protocol, domain, training, arms, budget, and thresholds as L2; the ONLY
change is a fresh, previously unused evaluation seed set (9901, 9902, 9903).
The seed tuple is overridden at runtime so the frozen L2 code need not be edited.

Pre-registered in L2B-REPLICATION-PRE-REGISTRATION.md. Same governance and
non-claims as L2: bounded, single run, no capability claim.
"""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parent
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import l2_config as C
import l2_experiment

REPLICATION_SEEDS = (9901, 9902, 9903)


def main(argv: list[str] | None = None) -> int:
    C.EVAL_SEEDS = REPLICATION_SEEDS
    return l2_experiment.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
