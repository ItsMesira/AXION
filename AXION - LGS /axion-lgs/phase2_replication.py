#!/usr/bin/env python3
"""AXION-LGS E2b replication runner.

Identical protocol, engine, family, gates, thresholds, budgets, and code as the
confirmatory E2 run; the ONLY change is a fresh, previously unused seed set
(9101, 9102, 9103). This runner exists so the frozen E2 code need not be edited
for replication (the seed tuple is overridden at runtime).

Pre-registered in PHASE2B-REPLICATION-PRE-REGISTRATION.md. Requires the same
owner authorization and governance as E2: standard library only, 1800 s cap,
isolated output directory, single run, no network/installs/retries.
"""

from __future__ import annotations

import phase2_config as C2
import phase2_experiment

REPLICATION_SEEDS = (9101, 9102, 9103)


def main(argv: list[str] | None = None) -> int:
    C2.SEEDS = REPLICATION_SEEDS
    return phase2_experiment.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
