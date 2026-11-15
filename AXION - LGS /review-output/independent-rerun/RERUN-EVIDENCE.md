# AXION-LGS E2 / E2b — Independent Re-execution Evidence (task-6)

**Runner:** Teammate `replication-runner` (DeepSeek Harness), independent of the invoking agent
that produced the archived reports. **Date:** 2026-11-10 (Asia/Bangkok; UTC times below).
**Scope:** reproducibility check only. No thresholds moved, no frozen file edited, no other
experiment run, no network/installs/commits. This is a same-machine independent re-execution —
**not** the project's designated external independent review, and no capability claim follows.

## 1. Commands and exit codes

| # | Experiment | Command | Exit | Wall time |
|---|---|---|---|---|
| 1 | E2b (seeds 9101–9103) | `cd /Users/blue/Projects/AXION && /opt/homebrew/bin/python3.14 axion-lgs/phase2_replication.py --output-dir /Users/blue/Projects/AXION/review-output/independent-rerun/e2b-rerun --cap-seconds 1800` | **0** | 60.339 s |
| 2 | E2 (seeds 9001–9003) | `PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/python3.14 review-output/independent-rerun/run_e2_rerun.py` | **0** | 226.674 s |

Run 2 uses scratch runner `run_e2_rerun.py` (this directory): inserts
`/Users/blue/Projects/AXION/axion-lgs` on `sys.path`, imports frozen `phase2_config`,
sets `C2.SEEDS = (9001, 9002, 9003)`, calls
`phase2_experiment.main(["--output-dir", ".../e2-rerun", "--cap-seconds", "1800"])`.
It edits no frozen file. `PYTHONDONTWRITEBYTECODE=1` only prevents `.pyc` writes into
`axion-lgs/`; all frozen `.pyc` caches were already valid, so computation is unchanged.

Both runs: stdout exactly as expected (below), **stderr empty (0 bytes)**, no retry needed
(each run succeeded first attempt; no experiment was run more than once).

```
# run 1 (E2b) stdout
report: .../e2b-rerun/phase2-g0b-e2-20261110T000328Z.json
G0b hardness=0.3000 (max 0.50) learnability_ceiling=1.0000 (min 0.80) passed=True
E2 status=pass decision=pass rates={'C0_plain': 0.3, 'C1_prior_only': 0.3, 'C2_macros_only': 1.0, 'C3_prior_macros': 1.0} gain=+0.7000
elapsed=60.3s | dev=False

# run 2 (E2) stdout
scratch-runner: frozen_package=/Users/blue/Projects/AXION/axion-lgs
scratch-runner: C2.SEEDS=(9001, 9002, 9003) argv=['--output-dir', '.../e2-rerun', '--cap-seconds', '1800']
report: .../e2-rerun/phase2-g0b-e2-20261110T000447Z.json
G0b hardness=0.2750 (max 0.50) learnability_ceiling=1.0000 (min 0.80) passed=True
E2 status=pass decision=pass rates={'C0_plain': 0.275, 'C1_prior_only': 0.275, 'C2_macros_only': 1.0, 'C3_prior_macros': 1.0} gain=+0.7250
elapsed=226.7s | dev=False
```

Interpreter: `/opt/homebrew/bin/python3.14` → `sys.executable` recorded in both rerun and
archived reports as `/opt/homebrew/opt/python@3.14/bin/python3.14`, Python 3.14.7
(identical `environment.platform` string too).

## 2. Frozen-provenance hash verification (before AND after both runs — all match)

Current on-disk SHA-256 vs archived reports' `artifacts` block vs `manifest-phase2.json`
recorded hashes — all three agree:

| File | SHA-256 | Match |
|---|---|---|
| `config.py` | `f08fe71c…2fa9` | OK |
| `dsl.py` | `9b258e85…5549` | OK |
| `generator.py` | `51a21aa6…2667c` | OK |
| `baselines.py` | `847a0f5d…23e6` | OK |
| `engine.py` | `8f879b91…0785` | OK |
| `structured.py` | `2c79dd4c…b01c` | OK |
| `phase2_config.py` | `34868399…ebf9` | OK |
| `phase2_experiment.py` | `28f94d86…ecb7` | OK |
| `PHASE2-PRE-REGISTRATION.md` | `e1a3ec32…e50d0` | OK |
| `manifest-phase2.json` (report `manifest_sha256`) | `c0bf092d…4034` | OK |

E2b-specific freeze (not in either report's artifacts block; verified directly against
`manifest-phase2b.json`): `phase2_replication.py` = `4cdc63de…472f` ✔,
`PHASE2B-REPLICATION-PRE-REGISTRATION.md` = `28c48caa…23f1` ✔.
`report.config.seeds = [9101, 9102, 9103]` proves the seed override actually took effect.

Re-hashing after both runs returns the identical values: **`axion-lgs/` was not modified**
(no `.pyc` or source mtime changes attributable to these runs).

## 3. Comparison methodology

`compare_reports.py` (this directory) flattens both JSON reports and compares every leaf,
excluding only `started_at_utc`, `finished_at_utc`, `elapsed_seconds`,
`authorization.output_dir`, `authorization.interpreter` (timestamps/elapsed/paths).
Per-seed `train_seconds` are compared separately as timing statistics, not used for the
match verdict. Lists (`seeds`, `op_order`, `macro_reprs`, round history) are compared as
whole ordered values. Full diff: `comparison.log`.

## 4. E2b (seeds 9101–9103): EXACT MATCH

Rerun `e2b-rerun/phase2-g0b-e2-20261110T000328Z.json` vs archived
`phase2-output/phase2-g0b-e2-20261109T141903Z.json`:

| Item | Result |
|---|---|
| Payload leaf fields compared (non-excluded, non-timing) | **158 / 158 exact** |
| Artifacts hash block (`pre_registration`, `manifest`, 8 code hashes) | **identical** |
| config (seeds 9101–9103, all budgets/thresholds/family) | identical |
| g0b per-seed plain (0.270/0.305/0.325) and oracle (1.000) rates, counts, mean_nodes | identical |
| E2 training rounds / op_order / macro_reprs (ordered) / solved counts | identical |
| all 4 conditions × 3 seeds counts, rates, mean_nodes | identical |
| summary C0 0.300, C1 0.300, C2 1.000, C3 1.000; gain +0.700 | identical |
| decision `pass`, status `pass`, exit_code 0 | identical |
| only differences | timestamps/elapsed/output_dir (excluded); per-seed `train_seconds` (timing) |

## 5. E2 (seeds 9001–9003): 157 / 158 exact; ONE divergence

Rerun `e2-rerun/phase2-g0b-e2-20261110T000447Z.json` vs archived
`phase2-output/phase2-g0b-e2-20261109T141741Z.json`:

| Item | Result |
|---|---|
| Payload leaf fields compared | **157 / 158 exact; 1 mismatch** |
| Artifacts hash block | **identical** |
| config (seeds 9001–9003, all budgets/thresholds/family) | identical |
| g0b per-seed plain (0.310/0.280/0.235) and oracle (1.000) rates, counts, mean_nodes | identical |
| E2 training rounds / op_order / macro_reprs (ordered) / solved counts | identical |
| **all decision-relevant fields** (per-seed + pooled counts/rates, summary, gain, oracle rate, decision/status/exit_code) | **identical** — C0 0.275, C1 0.275, C2 1.000, C3 1.000, gain +0.725, `pass`, exit 0 |
| sole divergence | `e2.per_seed.9002.conditions.C1_prior_only.mean_nodes`: archived **15148.975** → rerun **14963.665** (−185.31 nodes/task over 200 tasks = −1.22 %; total nodes 3,029,795 → 2,992,733) |

All other 11 condition cells' `mean_nodes` — including `C0_plain` for the same seed and the
same 200 tasks — matched exactly. No count, solve rate, macro, op-order, or decision differs.

### Mechanism (static analysis, not speculation about missing fields)
`engine.guided_enumeration_solve` bounds each task both by created nodes (`max_nodes`,
20,000) **and by wall-clock** (`max_seconds`, `SECONDS_PER_TASK = 2.0 s`; checked every 128
created nodes at `engine.py:150-151` and `:174-175`). `evaluate_condition` aggregates
`mean_nodes = nodes_total / tasks` (`engine.py:280`). Node counts are otherwise fully
deterministic (integer counters; dict insertion order; no RNG; `sorted` ties deterministic).
Therefore **`mean_nodes` is load-sensitive by construction**: an execution starved of CPU can
hit the 2.0 s per-task cap and stop a search early, lowering that task's counted nodes without
changing the pre-registered solve-rate/gain/decision outcomes.

This is the only nondeterminism source in the frozen code path, and this lone divergence
occurred in the only run executed under heavy machine load (see §6). This explains the
direction (rerun lower node count) and why the other 157 E2 payload leaves (and all 158 E2b
leaves) matched.

**Caveat:** because only the *aggregate* `mean_nodes` is stored (no per-task `reason`), this
run cannot prove whether the rerun was truncated or the archived E2 value was; distinguishing
the two would require an additional E2 execution on a quiet machine — not performed, as the
task authorized one rerun and forbids other experiments.

## 6. Anomalies / environment

1. **Heavy exogenous load during the E2 rerun (not caused by the task).** For the E2 window
   (07:04:47–07:08:34 local) load average was ~8.5–8.8 on a 10-core / 16 GiB Mac, with
   `Cyberpunk2077` at ~166 % CPU plus ChatGPT/Codex ~34 %, fileproviderd ~30 %. Archived E2
   elapsed 46.59 s → rerun 226.67 s (+387 %). E2b window (07:03:28–07:04:28) was lighter:
   load ~3.7, archived 43.99 s → rerun 60.34 s (+37 %), and E2b matched 158/158 including all
   `mean_nodes`.
2. **Report does not bind the E2b-specific freeze.** `phase2_experiment.CODE_FILES` omits
   `phase2_replication.py`, and the E2b report hashes `PHASE2-PRE-REGISTRATION.md` /
   `manifest-phase2.json` (the E2 freeze), not `PHASE2B-REPLICATION-PRE-REGISTRATION.md` /
   `manifest-phase2b.json`. Consequence: from the report alone one cannot confirm the E2b
   runner/prereg hashes; they were verified here externally against `manifest-phase2b.json`
   (both match). Also `manifest-phase2b.json.prepared_at_utc` (14:19:03.303164Z) is ~0.1 s
   before the archived E2b run start (14:19:03.400699Z) — frozen at launch, not earlier.
3. **Concurrent agent activity in `axion-lgs/`.** A different teammate created
   `phase2c_config.py`, `phase2c_experiment.py` and `.pyc` files at 07:04 (during this task).
   They were ignored and never executed by this runner; frozen E2/E2b files remain
   byte-identical. Note `axion-lgs/` is untracked in git, so git status cannot attest this —
   the before/after SHA-256 checks above can.
4. **Timing fields:** per-seed `train_seconds` differ in both experiments (expected; excluded
   from comparison). No retries were used; no other experiment was executed.

## 7. Determinism assessment

- E2b: two separate executions (archived 2026-11-09T14:19:03Z, rerun 2026-11-10T00:03:28Z,
  different days/loads) produced an **identical** payload (158/158). Deterministic in
  decision-relevant and descriptive fields under non-pathological load.
- E2: two separate executions identical in 157/158 fields; the single differing field is a
  wall-clock-capped descriptive statistic, so E2 is **deterministic modulo load-induced
  time-cap truncation of `mean_nodes`** (in principle also of solve counts, though in this
  rerun all solve counts/rates were unchanged).

## 8. Verdict

| Experiment | Verdict |
|---|---|
| E2b (9101–9103) | **REPRODUCED (exact)** |
| E2 (9001–9003) | **REPRODUCED-WITH-DIVERGENCE** — one descriptive `mean_nodes` cell (−1.22 %), zero decision-relevant divergence |
| Overall | **REPRODUCED-WITH-DIVERGENCE** |

The archived E2 and E2b results replicate on this machine under the same frozen code hashes:
C0 0.275→C3 1.000 (+0.725) and C0 0.300→C3 1.000 (+0.700), both `pass`, with all
macro libraries, op-orders, per-seed counts and rates identical. The only divergence is a
load-sensitive node-count mean that does not enter the pre-registered decision rule.
No capability, efficiency, novelty, or frontier claim follows; designated independent review
is still absent.

## 9. Files (all under `review-output/independent-rerun/`)

- `run_e2_rerun.py` — scratch E2 runner (imports frozen modules; sets SEEDS 9001–9003)
- `compare_reports.py` — field-by-field comparator; `comparison.log` — its full output
- `e2-rerun/phase2-g0b-e2-20261110T000447Z.json`, `e2-rerun.stdout.log`, `e2-rerun.stderr.log` (empty)
- `e2b-rerun/phase2-g0b-e2-20261110T000328Z.json`, `e2b-rerun.stdout.log`, `e2b-rerun.stderr.log` (empty)
