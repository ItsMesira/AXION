# AGENTS.md — AXION

Research workspace, not a conventional app repo. The only build/test target is the Rust crate at `AXION - FIR003/FIR003 - microtest/` (path contains spaces — quote it). Git root is `/Users/blue/Projects/AXION`. There is no CI, formatter config, or task runner; `cargo test` is the verification gate.

## Read this first (state verified 2026-11-20, HEAD `1b0e4e5`)

- `HEAD` is `1b0e4e5` ("persist seed-998 A3 calibration inventory..."). Phase 0 signed off at `380e7c9`; `04af913` is the checkpoint on `origin/main`. At handoff `main` was **1 commit ahead of `origin/main`**; check `git status -sb` before assuming it is pushed.
- v1.0 is closed: 228 runs, `OUTCOME D` (falsified), archived. Do not move or rewrite `v1.0-*` tags, `results/`, or the v1.0 reports.
- v2.0 harness is committed. The v2.1 candidate design is frozen, but **no v2.1 guest source exists**; all 9 `.wasm` files still hash-match the v1.0 manifest. `results_v2/` and `preregistered_manifest_v2.json` do not exist.
- Work is stopped before **Phase A**. The independent pre-Phase-A audit at `1b0e4e5` returned **BLOCK**; findings RF-1..RF-5 are unresolved and require PI decisions. The newest `.carbon` turns challenge the RF-2*/RF-3a* proofs; no resolution has been accepted.
- Where to resume: the last recorded task is an independent review of the corrected RF-2* (rank-1 2-opt equivalence, staged PBO peak) and RF-3a* (claimed ≤8 LFSR successors under `PROBE_SALT`) proofs. Do not start Phase A or treat the resolution spec as approved before that review and the PI decisions.
- The authoritative handoff trail is `.carbon/` (gitignored, not committed). Start with `.carbon/AXION-FIR003-MICRO-HANDOFF-PHASE0-TO-REVIEW.md`, then tail `.carbon/AXION FIR003 MICRO-HANDOFF.json` for later turns. Do not cite uncommitted `.carbon` claims as repository evidence.
- The full v2.1 specification exists only as a chat canvas; **no copy is committed in the repository**. Never claim to have read it. The recovered binding contract is §3 of the Phase 0 handoff; code and gates are the executable truth.
- `README.md` is v1.0-era and stale for v2: it says seed `999`, 15 tests, Phase 0 pending, 19 configs. Current code uses seed `998`, has 24 active tests, Phase 0 is signed off, and v2 has 25 configs. Trust code + `.carbon`, not README status claims.

## Commands (run from the active crate)

```bash
cd "/Users/blue/Projects/AXION/AXION - FIR003/FIR003 - microtest"

# Full offline suite: 24 active, 1 ignored (t17), ~0.3 s after build
cargo test --release --locked --offline -- --nocapture

# One test / one module by name filter
cargo test --release --locked --offline t13 -- --nocapture

cargo run --release --locked -- verify-null
cargo run --release --locked -- verify-ledger \
  guests/target/wasm32-unknown-unknown/release/d2_eps_transducer.wasm

# Guests are a separate Cargo workspace; never `cargo build` at the repo root
(cd guests && cargo build --release)
```

- Toolchain is pinned to Rust `1.99.1`; host deps are `=`-pinned (`wasmtime =24.0.0`, etc.). Do not bump them casually — determinism and sealed hashes depend on this.
- `xz` must be on `PATH`; the Prior Ledger shells out to the `xz` CLI.
- For a strictly read-only review, set `CARGO_TARGET_DIR=/tmp/...`; otherwise tests write only to `target/`.
- These tests execute real in-process protocol runs. Never add or run a test that touches holdout seeds `12..23`.

## Hard boundaries (PI governance, non-negotiable)

- Seeds: calibration `998` only; holdout `12..=23`; `0..=11` and `999` are permanently retired and panic. Never run `12..23`, `seal-manifest`, or `run-campaign` without explicit PI authorization and a frozen v2 manifest.
- Do not implement Phase A guests, change the frozen v2.1 spec, gates, thresholds, evaluation semantics, or archived v1.0 artifacts. Do not hand-write calibration records; the seal gate is deliberately fail-closed.
- Default mode is read-only analysis. If asked to review, do not edit, commit, calibrate, or run experiments.
- Keep evidence classes separate: verified (command output), claim (doc/transcript), `UNVERIFIED`. Never invent test results or promote an unverified projection to a measured fact.
- `v1.0-falsified-complete` points at a README-only commit (`6f17b04`); the results are under `v1.0-results` → `f48a6a5`. Do not "fix" the tag.

## Architecture map

- `src/main.rs` — positional CLI: `verify-null`, `verify-ledger`, `calibrate`, `seal-manifest`, `run-campaign`. No argument parser; all paths are relative to the process CWD.
- `src/campaign.rs` — protocol runner, 25-config matrix (300 v2 runs), seed guard, A3 seal gate and exact calibration inventory. This file is the authority on what may be sealed.
- `src/harness.rs` — wasmtime sandbox, guest ABI, 500,000 PBO watchdog with rollback, SAL load tracing.
- `src/pbo_meter.rs` — WASM 1.0 MVP validator, opcode-level PBO injection, xz LZMA1 Prior Ledger.
- `src/blindfold.rs`, `src/env.rs`, `src/metrics.rs`, `src/stats.rs` — 4-rung sensory ladder, Lockbox/Sandpile oracles, Q24 + Kill 3 + SAL metrics, exact nonparametric statistics.
- `guests/*` — nine `#![no_std]`, zero-import WASM 1.0 crates. `guests/.cargo/config.toml` enforces MVP, disables post-MVP features, and sets a 32 KiB stack; do not override those flags.
- `preregistered_manifest.json` + `results/` are the sealed v1.0 archive. `results_v2/` and `preregistered_manifest_v2.json` are v2 outputs and must remain absent until their authorized phase.

## CLI / gate quirks

- `calibrate <wasm> <CAND_ID> [--ladder]` validates `CAND_ID` against exactly the 9 canonical IDs: `B0_KT_ENUM`, `B1_MC_AIXI_CTW`, `B2_KNN_SUFFIX`, `B3_STITCH_MACRO`, `B4_GRU_PPO`, `D2_EPS_TRANSDUCER`, `D2_A5_STRIPPED`, `D5_MONOID_QUOT`, `D5_A5_STRIPPED`.
  - D2/D5 `A3_IDENTITY_IO` records go to `results_v2/calibration/seed_998_<CAND>_A3_IDENTITY_IO.json`.
  - Every other seed-998 rung/diagnostic goes to `results_v2/ladder/`.
- `seal-manifest` requires exactly **two** files in `results_v2/calibration/` (D2 + D5, A3 only), matching all 9 on-disk `.wasm` hashes. Extra, missing, malformed, symlinked, or non-A3 records fail closed.
- `calibrate` is a **mutating, expensive** command: it writes `results_v2/`, and in `--ladder` mode it runs a 1,000,000-step A1 reference plus four 1M-step rungs (five runs total; non-ladder runs two). Do not run it just to "check" code.
- `SPEC_VERSION_V2` is the literal `"FIR-003-MICRO-2.0"` even though the design is called v2.1; the gate requires that exact string.
- `t17` is `#[ignore]` until v2.1 guests exist; it is the post-Phase-A memory/PBO gate. Do not delete, unignore, or weaken it.
- `results/` matches `.gitignore` but the v1.0 result files are tracked (force-added). `results_v2/` is not ignored; commit run output deliberately, never by accident.
- Documentation is intentionally tracked; `.gitignore` is not a blanket Markdown ignore. The ignored trees are `.carbon/`, `target/`, `results/`, `.freebuff/`, and Python caches.

## Other lines in this repo

- `AXION - LGS /` is the stopped LGS line and has its own `AGENTS.md`; read it before touching anything there. Its `*-output/`, `axion-deep*`, `axion-engine-next/`, and `review-*` directories are historical evidence, not active code.
- Do not scaffold new build systems, move/rename research directories, or "clean up" old artifacts unless explicitly asked.
