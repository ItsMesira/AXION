#!/usr/bin/env python3
"""AXION-deep L1b replication runner.

Identical protocol, training, arms, budget, and thresholds as L1; the ONLY change
is a fresh, previously unused evaluation seed set (9701, 9702, 9703). The seed
tuple is overridden at runtime so the frozen L1 code need not be edited.

Pre-registered in L1B-REPLICATION-PRE-REGISTRATION.md. Same governance and
non-claims as L1: bounded, single run, no capability claim.
"""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parent
if str(_PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_DIR))

import l1_config as C
import l1_experiment

REPLICATION_SEEDS = (9701, 9702, 9703)


def main(argv: list[str] | None = None) -> int:
    C.EVAL_SEEDS = REPLICATION_SEEDS
    return l1_experiment.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
