# AXION L1/L1b + L2/L2b — Same-Machine Replay Report (2026-11-10)

**Reviewer role:** independent replication reviewer (fresh context; did not build these experiments).
**Scope:** replay four frozen runs in isolation and compare payloads to the archived reports.
**Write scope:** only `/Users/blue/Projects/AXION/review-output/l1l2-rerun/` was written.
No network, no installs, no commits, no new experiments; replays only.

**Bottom line:** all four replays exited 0, passed runtime freeze integrity, and matched
the archived payloads field-for-field with **zero divergent fields**. Verdict:
**REPRODUCED** for L1, L1b, L2, L2b; overall **REPRODUCED**.

This is same-machine independent re-execution, not external human review. It confirms
payload reproducibility only; it does not by itself validate the scientific
interpretation, forcedness, or claim boundary of the results.

---

## 1. Commands and outcomes

All commands were run from `/Users/blue/Projects/AXION`, strictly sequentially, with
`PYTHONPATH` unset for isolation. Outputs went only to `review-output/l1l2-rerun/`.

| # | Run | Command | Exit | Wall (driver) | Report elapsed | Report |
|---|---|---|---|---|---|---|
| 1 | L1b | `/opt/homebrew/bin/python3.14 axion-deep/l1b_replication.py --output-dir review-output/l1l2-rerun/l1b --cap-seconds 1800` | 0 | 79 s | 78.7 s | `review-output/l1l2-rerun/l1b/l1-20261110T023313Z.json` |
| 2 | L2b | `/opt/homebrew/bin/python3.14 axion-deep2/l2b_replication.py --output-dir review-output/l1l2-rerun/l2b --cap-seconds 1800` | 0 | 110 s | 109.7 s | `review-output/l1l2-rerun/l2b/l2-20261110T023432Z.json` |
| 3 | L1 | `/opt/homebrew/bin/python3.14 review-output/l1l2-rerun/l1_confirm_runner.py` | 0 | 156 s | 155.9 s | `review-output/l1l2-rerun/l1/l1-20261110T023622Z.json` |
| 4 | L2 | `/opt/homebrew/bin/python3.14 review-output/l1l2-rerun/l2_confirm_runner.py` | 0 | 109 s | 109.4 s | `review-output/l1l2-rerun/l2/l2-20261110T023858Z.json` |

Scratch runners (only the frozen `EVAL_SEEDS` tuple is overridden, by assignment, before
calling the frozen `main`; no experiment code was edited):

- `l1_confirm_runner.py`: sys.path-inserts `axion-deep`, imports `l1_config` /
  `l1_experiment`, sets `l1_config.EVAL_SEEDS = (9601, 9602, 9603)`, calls
  `l1_experiment.main(["--output-dir", "review-output/l1l2-rerun/l1", "--cap-seconds", "1800"])`.
- `l2_confirm_runner.py`: same pattern with `axion-deep2`, `l2_config` / `l2_experiment`,
  `EVAL_SEEDS = (9801, 9802, 9803)`, output `review-output/l1l2-rerun/l2`.

Stderr was empty (0 bytes) for all four runs. Stdout tails:

```
l1b: L1 decision=learned_guidance_pass rates={'C0_plain': 0.01, ...} learned_gain=+0.9900 ... setup_ok=True elapsed=78.7s dev=False
l2b: L2 decision=learned_domain_transfer_pass rates={'C0_plain': 0.0, ...} learned_gain=+1.0000 ... setup_ok=True elapsed=109.7s dev=False
l1:  L1 decision=learned_guidance_pass rates={'C0_plain': 0.0133, ...} learned_gain=+0.9867 ... setup_ok=True elapsed=155.9s dev=False
l2:  L2 decision=learned_domain_transfer_pass rates={'C0_plain': 0.0, ...} learned_gain=+1.0000 ... setup_ok=True elapsed=109.4s dev=False
```

Full logs: `logs/<run>.stdout.log`, `logs/<run>.stderr.log`, `logs/<run>.command.txt`;
exit codes: `exit_codes.txt`.

## 2. Freeze integrity and artifact hashes

Every replay report records `freeze_integrity.passed = true`, with
`files_matched == files_checked`, `mismatches = []`, and
`pre_registration_match = true`:

| Run | files_checked | files_matched | prereg match | archived freeze equal |
|---|---|---|---|---|
| L1 | 10 | 10 | true | yes |
| L1b | 10 | 10 | true | yes |
| L2 | 7 | 7 | true | yes |
| L2b | 7 | 7 | true | yes |

Independently recomputed SHA-256 for every path in each report's `artifacts.code_sha256`,
plus the pre-registration and manifest hashes: **0 mismatches** against current workspace
files (the reported `manifest_sha256` also matches the current manifest file), and the
replay `artifacts` block is equal (as JSON) to the archived one.
`COMPARISON.json → artifact_checks` has the per-file values.

Provenance corroboration (not required for payload equality, but checked):

- The four archived reports match `review-packet-l1-l2/review-manifest.json` and the
  packet's own copies (workspace = packet = manifest SHA-256).
- `manifest-l1b.json` / `manifest-l2b.json` hashes match the current
  `l1b_replication.py` / `l2b_replication.py` and the L1B/L2B pre-registrations.

## 3. Payload comparison (field-by-field)

Compared exactly, via recursive JSON diff after excluding only: `started_at_utc`,
`finished_at_utc`, `elapsed_seconds`, nested `train_seconds` (timing), and
`authorization.interpreter` / `authorization.output_dir` / `environment` (paths,
interpreter, environment). All other fields were compared, including `mean_ops` and
`reasons` histograms, which are counted (not wall-clock) quantities.

| Run | Config seeds/counts/budgets | Sanity | Per-seed arms (solved/rate/mean_ops/reasons) | Summary | learned_gain | minus handcoded / random | Setup per-seed coverage + usable/conflict sets | Decision/status/exit | Divergent fields | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| L1 | match | match | match | match | +0.9867 = | match | match | pass / learned_guidance_pass / 0 | **0** | **REPRODUCED** |
| L1b | match | match | match | match | +0.9900 = | match | match | pass / learned_guidance_pass / 0 | **0** | **REPRODUCED** |
| L2 | match | match | match | match | +1.0000 = | match | match | pass / learned_domain_transfer_pass / 0 | **0** | **REPRODUCED** |
| L2b | match | match | match | match | +1.0000 = | match | match | pass / learned_domain_transfer_pass / 0 | **0** | **REPRODUCED** |

Replay/archived key numbers (identical in both):

| Run | Seeds | C0 plain | C1 brute | C2 hand-coded | C3 learned | C4 random | Gain | Per-seed C0 solved |
|---|---|---|---|---|---|---|---|---|
| L1 | 9601–9603 | 4/300 = 0.0133 | 0/300 | 300/300 | 300/300 | 0/300 | +0.9867 | 2, 0, 2 |
| L1b | 9701–9703 | 3/300 = 0.0100 | 0/300 | 300/300 | 300/300 | 0/300 | +0.9900 | 0, 1, 2 |
| L2 | 9801–9803 | 0/300 | 0/300 | 300/300 | 300/300 | 0/300 | +1.0000 | 0, 0, 0 |
| L2b | 9901–9903 | 0/300 | 0/300 | 300/300 | 300/300 | 0/300 | +1.0000 | 0, 0, 0 |

Learned-table setup (all seeds identical to archived):

- L1: 3000/3000 training tasks solved/seed; learned-usable ops `[0,1,3,8,9,11]`,
  contradictory ops `[2,4,5,6,7,10]`; outer-op coverage 1.0 for all six outer ops.
- L1b: same usable/conflict sets and 3000/3000 solved per seed.
- L2: 3000/3000 solved/seed; `usable_arg1=[0..7]`, `usable_arg2=[0..7,10]`,
  `conflict_arg1=[8,9,10,11]`, `conflict_arg2=[8,9,11]`; coverage 1.0 for all eight
  invertible ops in both directions.
- L2b: same learned sets and 3000/3000 solved per seed.

One divergence was observed **only** at the raw-file level and is expected by contract:
the JSON file SHA-256 differs because timestamps, output path, and elapsed values differ.
After removing only the excluded fields, the payloads are identical.

## 4. Determinism

Same machine, same frozen code, same seeds (and replayed across the archived run time and
this run): the compared payload is identical, including per-seed solved counts,
`mean_ops`, and reason histograms. No `time_cap` termination occurred in any replay arm.
This indicates deterministic behavior for these four runs on this machine. It is not a
general determinism guarantee (only wall-clock-capped faults were not exercised).

## 5. Anomalies / notes

1. **Wall-clock changed, counts did not.** L1 replay took 155.9 s vs 76.6 s archived
   (~2.0×); L1b 78.7 vs 78.2 s; L2 109.4 vs 99.7 s; L2b 109.7 vs 102.6 s. Since all
   counted fields (including `mean_ops` and `reasons`) match and no `time_cap` reason
   appears, this is host-load/scheduling noise, not a payload difference. Wall-clock is
   excluded and is not a comparable metric.
2. **L1b/L2b runtime freeze scope (pre-disclosed).** Their `freeze_integrity` checks the
   hardcoded L1/L2 manifests and pre-registrations; the replication runners themselves are
   not part of the report's attested hashes. The external `manifest-l1b.json` /
   `manifest-l2b.json` do hash the current runners and pre-registrations, and those hashes
   match now. This is the known provenance gap in packet §2.6, not a replay divergence.
3. **`--cap-seconds` is recorded but not used for the internal deadline.** In
   `l1_experiment.run_l1` and `l2_experiment.run_l2`, the deadline is
   `time.monotonic() + C.DEFAULT_CAP_SECONDS` (1800), not the parsed CLI value. Both the
   archived run and this replay used 1800, so there is no effect here; a non-default
   `--cap-seconds` would not shorten the run despite appearing in `authorization`.
   Minor code/metadata issue only.
4. This reviewer replay used scratch seed-override runners for L1/L2 (the frozen package
   ships replication runners only). They contain no experimental logic beyond the seed
   assignment and the documented `main` call.
5. No stderr, no timeouts, no retries needed. No frozen file was modified.

## 6. Evidence files in this directory

- `COMPARISON.json` — full per-run comparison, divergences, artifact checks, verdicts.
- `COMPARISON.md` — human-readable version.
- `compare_payloads.py` — comparator.
- `run_all.sh`, `l1_confirm_runner.py`, `l2_confirm_runner.py` — replay drivers.
- `logs/` — exact commands, stdout/stderr.
- `provenance-checks.txt` — archived-report and replication-manifest hash checks.
