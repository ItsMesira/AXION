# RF-2* / RF-3a* Spec Addendum — DRAFT

**Status:** PROPOSED, not frozen. Awaiting PI decisions and a fresh independent review.
**Target:** AXION FIR-003-Micro v2.1, repository HEAD `1b0e4e5`.
**Scope:** corrective addendum for RF-2* (2-opt covariance/staging) and RF-3a* (PROBE_SALT successor ring). RF-1, RF-4, RF-5 and the full RF-1..RF-5 resolution specification remain open.

**Evidence classes used here:**
- **VERIFIED** — directly inspected in the host code or derived arithmetically in this document.
- **CLAIM** — surviving turn-26 summary; the full resolution spec is missing.
- **UNVERIFIED** — depends on a v2.1 guest implementation that does not exist.

This document does **not** authorize Phase A, guest code, calibration, or holdout runs. It is a proposal for the PI to accept, amend, or reject.

---

## 0. Evidence limits

- The full RF-1..RF-5 resolution specification was canvas-only and is not in the repository. Turn 25 of `.carbon/AXION FIR003 MICRO-HANDOFF.json` has an empty answer; turn 26 contains only the 2,291-character summary.
- No v2.1 guest source exists. All nine `guests/*/src/lib.rs` files are the v1.0 crates (2,255 lines total). There is no `scatter_lo`, `co_stay`, 2-opt, rank-1, or Misra–Gries implementation to measure.
- All guest-level PBO and memory figures below are **design budgets**, not measurements. `t17` remains `#[ignore]` until v2.1 guests exist.
- This addendum fixes the two reviewed claims only. It does not close RF-1 (PMF/A5 normalization), RF-4 (8+8 partition scope), or RF-5 (provenance), and it does not reissue the frozen specification.

---

## 1. RF-2* — normative definitions

These definitions must be frozen before any implementation.

### 1.1 Stay events

For a qualifying step `t` in

```text
Q = { t : 1 <= popcount(o_t XOR o_{t-1}) <= 6 }
```

define the **stay indicator** (not the bit level):

```text
y_i(t) = 1[ o_t[i] == o_{t-1}[i] ]
```

Then:

```text
M            = |Q|
stay[i]      = sum_{t in Q} y_i(t)
co_stay[i][j] = sum_{t in Q} y_i(t) * y_j(t)
```

`stay[i]` is the number of qualifying steps on which wire `i` did **not** change. It is not `sum_t o_t[i]`. The level-count reading is rejected because it is blind to the S-box partition under a balanced bijection.

### 1.2 Partition and objective

Let `s in {+1,-1}^16` with eight `+1` and eight `-1` entries. Let `W0 = {i : s_i = +1}`, `W1 = {i : s_i = -1}`. The 2-opt objective is the within-channel covariance sum, equivalently:

```text
J(s) = s^T cov s
     = M * (s^T co_stay s) - (s^T stay)^2
```

with

```text
cov[i][j] = M * co_stay[i][j] - stay[i] * stay[j]
```

The two channels are unordered: `J(s) = J(-s)`. The implementation must canonicalize the partition (for example, `W0` is the channel containing observed wire 0, with bits ordered by increasing observed index) and must compare the full scatter map, not only the 8-bit membership mask.

### 1.3 Exact swap delta

For a swap of `a in W0` (`s_a = +1`) and `b in W1` (`s_b = -1`), define:

```text
d    = stay[b] - stay[a]
V    = sum_i s_i * stay[i]
R_k  = sum_l s_l * co_stay[k][l]          (row sums of co_stay)
```

Then:

```text
V' = V + 2d
```

and the exact objective delta is:

```text
Delta J = 4M * [ (R_b - R_a) + co_stay[a][a] + co_stay[b][b] - 2*co_stay[a][b] ]
          - 4Vd
          - 4d^2
```

This is the correct `s in {+1,-1}` form. The earlier review’s `-8*co_stay[a][b]` term is convention-dependent and is **not** correct for this ±1, balanced 8+8 convention. If the implementation instead evaluates `s^T cov s` directly, the equivalent delta is:

```text
Delta J = 4 * [ (Rcov_b - Rcov_a) + cov[a][a] + cov[b][b] - 2*cov[a][b] ]
```

where `Rcov_k = sum_l s_l * cov[k][l]`.

### 1.4 What the rank-1 identity covers

The identity

```text
(s^T stay)^2 = (sum_i s_i * stay[i])^2
```

is exact and is the only rank-1 part. It covers the **background correction** `-stay * stay^T`. It does **not** cover `M * co_stay`, which is the full/high-rank Gram matrix carrying the pairwise clustering signal.

In the balanced ideal (`stay[i] = M/2` for all `i`), `V = 0` for every balanced partition, so the rank-1 term is constant. A rank-1-only objective is degenerate; the implementation must maintain `co_stay` and its row sums separately.

### 1.5 Multiply count

The exact delta uses:

- one multiply `V*d` (i64 in the full-run reading);
- one `d^2` term, either a second multiply or a precomputed table;
- the `co_stay` part is additions (maintained `R` and 16-element updates per accepted swap).

“1 multiply per swap” is therefore shorthand for **one multiply per candidate on the rank-1 term**, plus `d^2`. The exact argmax over a fixed 8+8 partition evaluates **64 candidate swaps** (`8 x 8`), not 1. `120 = C(16,2)` is the covariance pair count, not the candidate count.

---

## 2. RF-2* — type contract

The full-run interpretation uses `M <= 400,000` (`campaign.rs:67`). The maximum cross-terms are:

| Quantity | Maximum | Required type |
|---|---:|---|
| `M`, `stay`, `co_stay` | 400,000 | `u32` |
| `M * co_stay` | 1.6e11 | `u64` |
| `stay * stay` | 1.6e11 | `u64` |
| `V` | 3.2e6 | `i32` |
| `V * d` | 1.28e12 | `i64` |
| `4M * (...)`, `J` | ~1e13 | `i64` |

`i32.mul` (opcode `0x6C`, 1,024 PBO) wraps silently modulo `2^32`; it cannot be used for `M * co_stay`, `stay * stay`, `V * d`, or `d^2` in the full-run reading. `i64.mul` (opcode `0x7E`, 4,096 PBO) is required.

**Alternative bounded-window reading:** if the proof intends a fixed power-of-two window `M = 2^k` (for example 256), then all quantities fit in `u32`/`i32` and `i32.mul` is safe. The proof must state the window length, the refresh rule, and the fact that the search is then a filtered/heuristic search, not an exact full-run argmax over 400k counts. The two readings cannot be mixed.

The “power-of-two M” phrase must be defined: is `M` the total qualifying-step count (data-dependent, not generally a power of two), or a fixed window length? If it is a window, state the window; if it is the total, `M` cannot be forced to a power of two without changing the covariance semantics.

---

## 3. RF-2* — staging and atomicity

`call_act_metered` backs up the entire guest memory and restores it only for the single failing call (`harness.rs:308-341`). A 3-step staged update is therefore **three independent transactions**.

Required protocol:

1. Freeze or shadow-snapshot `(M, stay, co_stay, V, R)` for the duration of the pass. Do not accumulate into the live matrices while candidate deltas are being compared; otherwise later candidates are evaluated against a different covariance.
2. Build the new partition, `scatter_lo`, and `scatter_hi` in shadow storage.
3. Commit the partition and both LUTs **atomically** at the end of the staging window.
4. On trap or overrun, discard the shadow and keep the live old partition and LUTs. Never leave a new mask with an old LUT (or vice versa).
5. State exactly what work is performed in each of the 3 calls. The summary’s “stages 2-opt and scatter_lo/scatter_hi across 3 steps” is not sufficient: it must say whether the 64-candidate loop is chunked, and how the LUT rebuild is split.

The 500,000 PBO watchdog is per call (`harness.rs:16`). The discovery average cap is 40e9 over 400,000 steps = **100,000 PBO/step** (`harness.rs:17`, `campaign.rs:67,182-206`). A 310k burst is legal only if its cadence and total are bounded. The proof must state both:

- **Per-step reading:** 310k is 3.1x the 100k/step average.
- **3-step-pass reading:** 310k/3 = 103.3k/step, about 1.033x the average.

The two readings have different consequences and cannot be compared interchangeably to the 500k watchdog.

---

## 4. RF-2* — reset, import, and A2

Resetting only `uf` on a partition-mask change is insufficient. A partition change invalidates:

```text
uf_parent, uf_rank, class_size[256]
prev_z, prev_u
null-action self-match tallies and per-wire interventional flip tallies
cur_state, prev_state
M_core Factor-1/Factor-2 records, Dirichlet prior, reward-goal pointer
scatter_lo, scatter_hi (live and shadow)
```

The practical options are:

- **Freeze after a bounded learning prefix:** learn the partition, commit it once, then never change it while `M_core`, the UF, and the planners are learned. This is the recommended option.
- **Continuous adaptation:** atomically re-ground every dependent structure at each commit. This is significantly more complex and must be specified in full.

`S <-> S^c` must be canonicalized. Comparing only an 8-bit membership mask is not sufficient; compare the full scatter map, and swap or reset both UF halves when the complement is canonicalized.

### A2 import

`shuffle_snapshot_records` word-shuffles and XOR-masks every 64-bit word (`campaign.rs:128-146`). Imported partition masks, LUTs, UF arrays, and `M_core` records are not trustworthy. Required policy, to be selected by the PI:

- validate the full scatter map (256 entries, bijection, per-entry popcount) and the UF acyclicity before use; or
- discard `M_bind`/UF/LUT on import and relearn from the tier stream.

A popcount-only mask check has a `C(16,8)/2^16 = 12,870/65,536 = 19.6%` false-accept rate and is not sufficient. A random UF parent array can contain cycles; `find` can loop until the watchdog unless the array is validated or reset.

---

## 5. RF-2* — telemetry and tests

### 5.1 Telemetry additions

`SeedTelemetry` currently records per-tier PBO but not discovery PBO or actual step count (`metrics.rs:303-316`). Add:

```text
disc_pbo
discovery_steps_executed
max_step_pbo
qualifying_steps_M
partition_commit_step
partition_changes
uf_resets
```

Add `max_step_pbo` to `TierResultRecord` as well. `total_pbo` alone hides a 490k single-step peak.

### 5.2 Gate defect to fix

`tier_pbo` is clamped with `.min(TIER_PBO_CAP)` at `campaign.rs:278` and `:303`, but the seal gate checks `tr.total_pbo > TIER_PBO_CAP` at `:738`. The check can never fire. Use a separate unclamped total, or change the condition to `>=`, before trusting the A3 seal gate.

### 5.3 Tests

- **Partition recovery test:** run the real `SpnBlindfold`/`BlindLockboxEnv` on seed 998 only, all four rungs, the real `1 <= popcount <= 6` filter, the real widths, and the exact delta. Report `M`, qualifying rate, pass count, swaps, exact-recovery rate up to `S <-> S^c`, and PBO.
- **Discovery peak test:** run the discovery schedule, record `max_step_pbo`, `disc_pbo`, `discovery_steps_executed`, `qualifying_steps_M`, `partition_commit_step`, `partition_changes`, `uf_resets`. Assert the chosen peak bound and `disc_pbo <= 40e9`.
- **Staging atomicity test:** force a trap in stage 2/3 and assert the live partition and LUTs remain mutually consistent.
- **A2 import test:** random word shuffle + XOR mask; assert no UF trap, acyclicity or reset, and full scatter-map validation.
- **`t17` update:** assert the 1-page cap and the chosen peak-PBO bound on the compiled guest.

---

## 6. RF-3a* — definitions and salt semantics

### 6.1 Define `z_b`

`z_b` is the **M_bind half-channel**: one S-box half after `pi_in` and the scatter unpermute, not a raw byte. Under the raw layout (`env.rs:73-79`):

```text
bits 0..5   c counter (Law 1)
bits 6..8   r register (Law 2)
bit  9      q latch (Law 2)
bits 10..15 eta LFSR (Law 3)
```

Raw byte 0 has **zero** eta bits; raw byte 1 has **all six**. Neither has three. Only the `pi_in` half has the 3/3 eta split required by the `<=8` argument.

### 6.2 Salt injection

`PROBE_SALT` computes:

```text
salted_raw = raw | ((salt_lfsr & 0x07) << 3)
```

(`campaign.rs:402`). The salt is OR-ed into bits 3..5, i.e. the high half of the Law 1 counter, not the eta bits 10..15. `sample_pi_in` counts bits 0..5 as Law 1 (`blindfold.rs:460-469`), so the salt split across the two halves is uncontrolled.

For `p = 7`, `c <= 6` occupies bits 0..2, so bits 3..5 are zero and OR is assignment. For `p > 8`, OR would overwrite live counter bits. Assert `p <= 8` (or `(raw & 0x38) == 0`) before injection; this is a probe invariant, not an implementation detail.

### 6.3 Phase lock

`salt_lfsr` starts at 17 and is stepped once per iteration (`campaign.rs:397,401`). `eta` is stepped once per `env.step` (`env.rs:148`). Both use `step_lfsr6` with `x^6 + x + 1` (`env.rs:6-14`), and `eta` is never reset on silent resets. The two registers are therefore **phase-locked**: `salt_t` is a GF(2)-linear function of `eta_t`, and the joint orbit visits 63 states, not 63x63.

Consequences:

- The key-conditional successor set is at most **8** (the 3-bit eta projection bound); the joint successor is deterministic once eta is known.
- The salt adds **zero independent entropy**; it is a predictable re-encoding of eta into the dead counter bits.
- If the salt is made independent (different polynomial, asynchronous stepping, reseeding), the true bound is **32** at `k = 2` salt bits and **64** at `k = 3`. At least one half always receives at least 2 salt bits by pigeonhole.
- The “8 equiprobable successors” premise is not generic: only the two alternating 3-bit eta tap sets `{0,2,4}` and `{1,3,5}` give 8; most splits give 4 or 2.
- `PROBE_SALT` uses the guest’s chosen action, not a forced null action (`campaign.rs:404-405`). The `<=8` bound is for the eta+salt sub-byte, not the full 8-bit half-input; action changes and `tau + 1 >= 64` silent resets can produce more next values.

---

## 7. RF-3a* — capacity and data structure

### 7.1 A FIFO is not a successor set

A FIFO of the last eight observations is not a deduplicating set. Repeated successors fill the FIFO with duplicates and evict distinct values. The replacement must be a set/cache with insert-if-absent semantics:

- packed 8-byte successor set with SWAR membership, or
- 256-bit bitset per state, or
- sorted 8-entry set with binary search.

The exact structure and eviction/replacement rule must be specified. The `<=8` capacity claim only holds for a deduplicating set; a FIFO fails it.

### 7.2 Layout consistent with 4,608 B

The only layout that matches the claimed 4,608 B is:

```text
2 half-channels x 256 states x 9 bytes = 4,608 B
```

where each state entry is:

```text
8 successor bytes (packed as one u64) + 1 count/age byte
```

The 8 successor bytes can be tested with one `i64.load` plus SWAR operations; the count/age byte is separate. The entry is 9 bytes and not 8-byte aligned, so use split arrays:

```text
successors: [u64; 512]   // 4,096 B
counts:     [u8; 512]    //   512 B
```

“8 u64 slots” is a misnomer: eight u64 values are 64 bytes, not 4,608. “One i64.load” applies to the 8-byte successor set, not to eight separate u64 slots.

If the design instead uses a 256-bit bitset per state, the layout is smaller and fits one page, but the membership test is not one load.

---

## 8. RF-3a* — memory accounting

The baseline from the Phase 0 handoff is:

```text
D2_V2 state 17,026 B + base 33,792 B = 50,818 B
D5_V2 state 19,266 B + base 33,792 B = 53,058 B
base = 1,024 B reserved + 32,768 B stack
```

The proposed totals are exactly `+5,632`:

```text
56,450 = 50,818 + 4,608 + 1,024
58,690 = 53,058 + 4,608 + 1,024
```

If the 4,608 B ring replaces the 1,024 B 2-slot table, the correct delta is `+3,584`, not `+5,632`:

```text
D2_V2: 50,818 + 3,584 = 54,402 B
D5_V2: 53,058 + 3,584 = 56,642 B
```

If the 1,024 B table is retained in addition, the correct delta is `+4,608`:

```text
D2_V2: 55,426 B
D5_V2: 57,666 B
```

Pick one reading and state which structures are present. Both fit one 64 KiB page (`65,536 B`), but the reported totals are not consistent with either.

The one-page constraint is coupled to the layout:

- the 8-byte-per-state / 9-byte-entry layout fits D2/D5 under either accounting;
- a naive 32- or 64-slot per-entry layout can exceed the 31,744 B state budget (`65,536 - 33,792`) and fail `t17`’s 1-page cap;
- a factored bitmap layout can fit 32/64 successors in one page but changes the membership algorithm.

The exact layout, page count, and `t17` update are PI decisions.

---

## 9. RF-3a* — tests

- **Phase-lock invariant:** enumerate all 63 offsets, assert the joint orbit has 63 states and the key-conditional max is 8; fail if the salt clocking or polynomial changes.
- **Set/FIFO test:** feed the projected LFSR sequence; assert the deduplicating set contains every next successor and that a FIFO does not.
- **Layout/memory test:** assert the exact byte offsets, alignment split, and one-page totals.
- **A2 import test:** random shuffle + XOR mask; assert no trap, acyclic UF or reset, full scatter-map validation.
- **`p <= 8` assertion:** fail closed if the probe is ever run with `p > 8`.
- **Probe-scope test:** assert the ring is used only for the eta+salt sub-byte, or document how action changes and silent resets are handled.

---

## 10. PI decision matrix

| ID | Decision | Options | Notes |
|---|---|---|---|
| D1 | `stay` definition | stay-event count / level count | Stay-event count is the only reading with partition signal. |
| D2 | RF-2* arithmetic | full-run `i64` exact / bounded-window `u32` filtered | Full-run i64 is safe but costs 4,096 PBO/mul; windowed u32 is cheaper but heuristic. |
| D3 | 310k meaning | per-step peak / 3-step pass total | Per-step = 3.1x the 100k average; 3-step total = 1.033x. Both must be stated. |
| D4 | Partition policy | freeze after prefix / continuous adaptation | Freeze is the only practical way to keep `M_core`/UF consistent. |
| D5 | RF-3a* salt | phase-locked 8 / independent 32–64 | Phase lock is current-code behavior; independent salt requires a larger set. |
| D6 | RF-3a* layout | 2x256x9 set / 256-bit bitset / 2 pages | 2x256x9 matches 4,608 B; bitset fits one page; 2 pages needs a `t17` amendment. |
| D7 | Pair-table placement | `M_bind` / `M_core` | A transition-lookup table may conflict with the frozen `M_bind` discipline and Kill 1a/Kill 4. |
| D8 | A2 import policy | validate and reuse / discard and relearn | A2’s word-shuffle + XOR mask makes imported `M_bind`/UF/LUT semantically random. |
| D9 | Discovery cadence | bounded prefix / continuous | Must keep the 100k/step average and make truncation visible. |

---

## 11. What this addendum does not close

- RF-1: the PMF/A5 normalization contradiction and the 131,072-input PMF sum check.
- RF-4: the 8+8 partition prior and A5 `M_bind` alignment.
- RF-5: source-provenance checks for the committed CLI patch.
- The full frozen v2.1 specification.
- Any v2.1 guest implementation, calibration, sealing, or holdout run.

Phase A remains blocked until the PI reissues the full resolution specification, decides D1–D9, and a fresh independent review accepts the corrected artifacts.
