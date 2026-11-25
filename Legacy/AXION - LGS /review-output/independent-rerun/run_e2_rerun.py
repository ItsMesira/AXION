#!/usr/bin/env python3
"""Scratch independent re-execution runner for frozen AXION-LGS E2 (seeds 9001-9003).

Lives OUTSIDE the frozen axion-lgs/ package and does not modify it. It:
  1. inserts /Users/blue/Projects/AXION/axion-lgs on sys.path,
  2. imports the frozen phase2_config module and overrides SEEDS in memory to the
     E2 seed tuple (9001, 9002, 9003) -- which is also the frozen default, set
     explicitly here so the rerun cannot silently inherit a different seed set,
  3. delegates to phase2_experiment.main() with the isolated output directory.

No file in axion-lgs/ is edited. Standard library only; single bounded run.
"""

from __future__ import annotations

import sys
from pathlib import Path

FROZEN_PACKAGE = Path("/Users/blue/Projects/AXION/axion-lgs")
OUTPUT_DIR = Path("/Users/blue/Projects/AXION/review-output/independent-rerun/e2-rerun")

E2_SEEDS = (9001, 9002, 9003)


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(FROZEN_PACKAGE))

    import phase2_config as C2  # noqa: E402  (import after sys.path insert)
    import phase2_experiment  # noqa: E402

    C2.SEEDS = E2_SEEDS

    if argv is None:
        argv = ["--output-dir", str(OUTPUT_DIR), "--cap-seconds", "1800"]

    print(f"scratch-runner: frozen_package={FROZEN_PACKAGE}")
    print(f"scratch-runner: C2.SEEDS={C2.SEEDS} argv={argv}", flush=True)
    return phase2_experiment.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
