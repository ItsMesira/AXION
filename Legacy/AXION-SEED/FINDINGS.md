# FINDINGS — first local run

Run: `bash run.sh`, Apple M5, macOS 27.2.1, Python 3.15.0, CPU-only, `OMP_NUM_THREADS=1`.
Evidence class: **VERIFIED** (command output in `runs/*/result.json`, `logs/`, `harness.lock`).

## Gate summary

| Gate | Result | Verdict |
|---|---|---|
| G0a | selftest rc=0, 0.49 s, isolation absent, network denied | PASS |
| G0b | delta=+0.20, bootstrap 95% CI [0.08, 0.34], replay byte-equal | PASS |
| G1 | C−A=+0.3834, **C−B=+0.0750** (margin 0.08) | **FAIL** |
| G2 | 0.3333 → 0.85 (+0.5167), McNemar exact p=9.31e-10, GUI 1.0 | PASS |
| G3 | spec rc=0, 3 unseen external tests rc=0, e2e rc=0 | PASS |
| G4 | clean replay golden equal, ablations present, regime shift 25/25 | PASS |

Determinism: two independent 200-tick parity runs produced the identical golden
`135fd336d6356be2d70b88096daea081d647323a42870a9c746e1d75e058bd0f`; G0b and G4
both reproduce it.

## G1 decomposition (the only failing gate)

| Seed | A (skills, no refit) | B (refit, no skills) | C (full) | D (random proposer) | C−A | C−B |
|---|---|---|---|---|---|---|
| 998 | 0.3833 | 0.7500 | 0.7500 | 0.7500 | +0.3667 | 0.0000 |
| 1009 | 0.3667 | 0.6167 | 0.7667 | 0.7500 | +0.4000 | +0.1500 |
| mean | 0.3750 | 0.6834 | 0.7584 | 0.7500 | **+0.3834** | **+0.0750** |

- 60 frozen eval tasks per arm (30 parity + 30 DSL), train∩eval hash intersection = 0.
- Skills retained: C 68/65, A 19/16, D 52/47, B 0 (skills channel disabled). All below
  the 96-entry cap, so eviction is not involved in this result.
- The weight-refit channel is the dominant effect (+0.3834). The skill-retrieval channel
  adds nothing on seed 998 and +0.15 on seed 1009, averaging +0.0750 — 0.005 below the
  frozen 0.08 margin (4.5 tasks out of 60).
- No threshold, seed, eval set, or arm definition was changed to chase the gate.

## Fixes required to make the delivered tree runnable and deterministic

1. **Missing module entrypoint.** `python -m seed.solve` fails for a package without
   `seed/solve/__main__.py`; the brief shipped only `seed/solve/__init__.py`. Added a
   two-line entrypoint. Without it every child attempt failed before writing a trace.
2. **Timing-dependent skill eviction.** `consolidate_step` ranked skills by
   `uses / (1 + 0.01*cost_ms)`, where `cost_ms` was wall-clock time. With 103 skills
   against the 96 cap and all `uses == 1`, the retained set changed every run, so the
   G0b golden replay and G4 clean replay could never match. Eviction now uses the
   deterministic `cost_tokens` (stored alongside `cost_ms`; `cost_ms` remains telemetry).
   After the fix, independent runs are byte-identical.
3. **Defensive telemetry read.** G2 read `tl["tokens"]` unconditionally; a crashed child
   trace has no `tokens`. Changed to `tl.get("tokens", 0)` so a crash is recorded as a
   failed task instead of aborting the gate.

## Operational notes

- `bash run.sh` is written for a clean tree. Re-running it without clearing `runs/G2`
  appends a second 60-tick ledger to G2; use `--reset-gate G2` or remove `runs/G2`.
- Manual gate invocations should export `PYTHONHASHSEED=0` (G2 uses `hash(task_type)`);
  `run.sh` already does.
- G2's exact McNemar p is 9.31e-10; `mcnemar.json` rounds it to `0.0` at 6 decimals.
