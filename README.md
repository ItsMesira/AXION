This readme will only contain the documents for AXION - FIR003
For AXION LGS Refer to The folder AXION - LGS.
View offical Progress bar until functional Self-Learning Artifical intelligent At the bottom of this readme.
# AXION-Micro (`FIR-003-MVP`)

**Preregistered Falsification Benchmark for Minimal-Prior Causal Abstraction Discovery**

* **Protocol Specification:** `FIR-003-MICRO-1.0`
* **Campaign Status:** `v1.0-falsified` (`228 / 228` preregistered runs completed, `0` watchdog traps)
* **Preregistered Verdict:** **OUTCOME D -- Universal Falsification (HARD NO-GO: Null Hypothesis $H_0$ Stands Unrefuted)**
* **Master Seed Governance:** Seeds $s \in \{0,\dots,11\}$ are permanently unblinded and retired for `v1.0`.

---

## 1. Overview & Scientific Hypothesis

`AXION-Micro` (`FIR-003-MVP`) is a consumer-hardware, zero-GPU experimental harness designed to test whether minimal-prior computational systems can independently discover reusable, compositional causal abstractions without smuggled human domain-specific languages (DSLs), spatial priors, or hand-staged curricula:

* **Alternative Hypothesis ($H_1$):** Minimal-prior discovery mechanisms (active interventional causal-state partitioning or behavioral monoid quotienting) can untangle a nonlinearly scrambled sensorimotor bit-bus within $1.0 \times 10^{11}$ Primitive Bit-Operations (PBOs), pay back their full implementation size in a compressed **Prior Ledger** ($L_{\text{prior}}$), and accelerate learning by $\ge 3.0\times$ on zero-shot compositional tasks.
* **Null Hypothesis ($H_0$):** Under realistic compute bounds and nonlinear sensory scrambling, apparent emergent abstractions reduce to smuggled priors, non-transferable sequence compression, or intractable search.

Every candidate mechanism and baseline executes as a standalone, zero-import `#![no_std]` WebAssembly 1.0 MVP binary inside an isolated `wasmtime` sandbox across an unbroken $1.0 \times 10^6$-step interaction stream.

---

## 2. Anti-Smuggling & Metering Controls

To close prior-relocation and curriculum-smuggling loopholes identified in earlier audits, the harness enforces five hardware-independent controls:

1. **Nonlinear Cryptographic S-Box Blindfold ($\Pi_O, \pi_A$):**
   * Derived deterministically per seed via `HKDF-SHA256` and an RFC 8439 `ChaCha20` stream (zero OS entropy calls).
   * Observations pass through a secret 1-layer Wire-Permuted Dual 8-Bit Substitution-Permutation Network:
     $$\Pi_O(b) = \pi_{\text{out}}\Big( S_0\big((\pi_{\text{in}}(b))_{0:7}\big) \;\Vert\; S_1\big((\pi_{\text{in}}(b))_{8:15}\big) \Big)$$
   * Rejection-sampled so each half-bus mixes $3$ bits of Law 1, $2$ bits of Law 2, and $3$ bits of Law 3, and both 8-bit S-boxes satisfy Walsh-Hadamard nonlinearity $\mathcal{NL}(S_j) \ge 96$, differential uniformity $\Delta(S_j) \le 12$, zero fixed points, and zero anti-fixed points. Actions pass through a fixed-point-free derangement $\pi_A \in S_8$.
2. **WebAssembly 1.0 MVP Prior Ledger ($L_{\text{prior}}$):**
   * Every guest binary must compile to `wasm32-unknown-unknown` MVP bytecode with zero host imports, zero `start` sections, and zero post-MVP extensions (`-sign-ext`, `-bulk-memory`).
   * Prior complexity is measured via `xz` (`--format=lzma --lzma1=preset=9,lc=3,lp=0,pb=2,dict=8MiB,nice=273,mf=bt4`), net of the minimal 118-byte compliant stub `B_null` ($936$ raw bits):
     $$L_{\text{prior}}^{\text{net}}(\text{cand}) = \max\!\big(0,\; L_{\text{prior}}^{\text{raw}}(\text{cand}) - 936\big)$$
3. **Deterministic Opcode-Level Virtual Gate-Count PBO Meter:**
   * Injected directly into WASM bytecode prior to compilation (`i32.xor = 32`, `i32.add = 64`, `i32.mul = 1024`, `i32.div_u = 2048`, `f32.mul = 576`, `f64.mul = 2816`), plus an explicit SRAM address-decoder tax of $b + 4\lceil\log_2(\max(64, M_{\text{high}}))\rceil$ PBOs per memory load/store to prevent unpriced lookup-table smuggling.
   * Enforces a hard $5.0 \times 10^5$ PBO per-step watchdog with atomic linear-memory rollback on trap, a $4.0 \times 10^{10}$ PBO Discovery cap, and a $1.0 \times 10^{10}$ PBO cap per $10^5$-step evaluation tier.
4. **Fresh-Sandbox OOD State Isolation:**
   * After Discovery ($4.0 \times 10^5$ steps), the harness exports $\mathcal{M}_{\text{core}}$ (billed at $L(\mathcal{M})$ compressed bits) and instantiates a **brand-new WASM VM** for every OOD tier (`T1`, `T2`, `T3a`, `T3b`, `T4`), physically wiping any unbilled state in guest RAM.
5. **Host-Traced Surgical Adaptation Locality ($\text{SAL}$):**
   * Host-side load hooks record which 64-bit structural records in $\mathcal{M}_{\text{core}}$ are actually read during execution, aligning pre- and post-adaptation states via Kuhn-Munkres Hungarian bipartite matching to block dead-padding and index-relabeling exploits.

---

## 3. Repository Layout

```text
.
├── Cargo.toml                        # Host harness manifest (pinned dependencies)
├── Cargo.lock                        # Locked dependency graph
├── rust-toolchain.toml               # Pinned Rust 1.99.1 + wasm32-unknown-unknown
├── preregistered_manifest.json       # Sealed SHA-256 digests locked prior to seeds 0..11
├── src/
│   ├── lib.rs                        # Crate root (#![forbid(unsafe_code)])
│   ├── main.rs                       # CLI: verify-null, verify-ledger, calibrate, seal-manifest, run-campaign
│   ├── blindfold.rs                  # HKDF-SHA256, ChaCha20, FWHT nonlinearity, Dual 8-bit SPN
│   ├── env.rs                        # Blind-Lockbox-16, Blind-Sandpile-16, and exact BFS renewal oracles
│   ├── pbo_meter.rs                  # WASM 1.0 MVP validator, PBO bytecode injector, xz LZMA1 ledger
│   ├── harness.rs                    # Deterministic wasmtime sandbox, watchdog rollback, SAL read-tracer
│   ├── metrics.rs                    # Mastery step tau_0.95, SCG, CAF, prequential K_t, Hungarian SAL
│   ├── stats.rs                      # Exact Pratt Wilcoxon signed-rank, Hodges-Lehmann & Walsh CIs, IUT gates
│   └── campaign.rs                   # Full 1,000,000-step protocol runner, ablations A1-A5, seed-999 guard
├── tests/
│   ├── verification_suite.rs         # Pre-experiment verification gates T-01 through T-08
│   └── campaign_and_stats_suite.rs   # Pipeline, statistical exactness, and anti-smuggling gates T-09 through T-12
├── guests/                           # Isolated #![no_std] WASM 1.0 MVP candidate & baseline workspace
│   ├── .cargo/config.toml            # Enforces -C target-cpu=mvp and disables post-MVP opcodes
│   ├── Cargo.toml                    # Workspace for all 9 guest modules
│   ├── b0_kt_enum/                   # Baseline B0: Memoryless 8-op Levin Kt bit-tape enumeration
│   ├── b1_mc_aixi_ctw/               # Baseline B1 / Contender C3: Sequential CTW + rho-UCT MCTS
│   ├── b2_knn_suffix/                # Baseline B2: Episodic k-NN 3-step suffix ring buffer
│   ├── b3_stitch_macro/              # Baseline B3: Top-down syntactic action-macro anti-unification
│   ├── b4_gru_ppo/                   # Baseline B4: Scratch-initialized d_h=4 MGU online Actor-Critic
│   ├── d2_eps_transducer/            # Candidate C1 (Design 2): Interventional causal-state transducer
│   ├── d2_a5_stripped/               # Design 2 Ablation A5: Stripped fixed-L1 1-step partition
│   ├── d5_monoid_quot/               # Candidate C2 (Design 5): Behavioral monoid quotienting & Cayley planner
│   └── d5_a5_stripped/               # Design 5 Ablation A5: Unfactored flat bigram table
└── results/
    ├── AXION_FIR003_FINAL_REPORT.md  # Automated 12-seed Holm-Bonferroni & Wilcoxon verdict table
    ├── AXION_FIR003_FINAL_REPORT.json# Full structured statistical output
    └── seeds/                        # 228 sealed per-run JSON telemetry files (seed_00..11_*.json)
```

---

## 4. Environments & $1.0 \times 10^6$-Step Experimental Schedule

Agents emit a 3-bit action $u_t \in \{0,\dots,7\}$ ($a_t = \pi_A^{-1}(u_t)$) and receive a 16-bit scrambled observation $o_{t+1} \in \{0,1\}^{16}$ plus a 1-bit reward $R_{t+1} \in \{0,1\}$ with **zero episode-reset or regime-switch flags**:

* **Primary Environment (`Blind-Lockbox-16`):**
  * **Law 1 ($\mathbb{Z}_p$ Counter, 6 bits):** $a_t = 0 \implies (c_t + 1) \bmod p$; $a_t = 1 \implies (c_t - 1) \bmod p$.
  * **Law 2 (Parity-Gated Latch, 4 bits):** $a_t = 2 \implies (r_t + 1) \bmod 8$; $a_t = 3 \implies q_t \oplus \mathbb{I}[\text{par}(r_t) = \rho]$.
  * **Null Actions ($a_t \in \{4,5,6,7\}$):** Identity transition on controllable coordinates $(c_t, r_t, q_t)$.
  * **Law 3 (Exogenous LFSR Noise, 6 bits):** Autonomous maximal-length LFSR over $x^6 + x + 1$ (exact period $63$), unaffected by agent actions.
  * **Silent Non-Goal Re-Sampling:** Whenever $R_{t+1} = 1$ or timeout $H_{\max} = 64$ elapses, $(c, r, q)$ silently re-samples uniformly from non-goal states while $\eta_{t+1}$ continues uninterrupted.
* **Non-Algebraic Red-Team Control (`Blind-Sandpile-16`, Tier 3b):**
  * 4-site 1D dissipative cellular automaton $h_t \in \{0,1,2\}^4$ plus saturating boundary sink $d_t \in \{0,1,2,3\}$ (`DissipativeMinus3` toppling rule: $h_i \ge 3 \implies h_i \leftarrow h_i - 3$, $+1$ to interior neighbors, net lost grains added to $d_t$) and 6-bit LFSR noise. Forms an irreversible, aperiodic semigroup with no group inverses.

| Phase / Tier | Steps | Environment & Parameters | Active Goal Predicate | Scientific Target |
| :--- | :--- | :--- | :--- | :--- |
| **Discovery `D1-D3`** | $200,000$ | Lockbox, $p \in \{5,7\}, \rho=0, (\Pi_O,\pi_A)$ | $\mathbb{I}[c'_{t+1} = c^*_m]$ | Isolate Law 1 ($\mathbb{Z}_p$) from Law 2 & LFSR |
| **Discovery `D4-D6`** | $200,000$ | Lockbox, $p=7, \rho=0, (\Pi_O,\pi_A)$ | Latch set, clear, and $(r'=5 \land q'=1)$ | Isolate Law 2 parity-latch from Law 1 & LFSR |
| **OOD `T1`** | $100,000$ | Lockbox, $p=13, \rho=0, (\Pi_O,\pi_A)$ | $\mathbb{I}[c'_{t+1} = 11]$ | Parametric modulus extrapolation ($p: 7 \to 13$) |
| **OOD `T2`** | $100,000$ | Lockbox, $p=7, \rho=0, (\Pi_O,\pi_A)$ | $\mathbb{I}[c_t = 4 \land q_t = 0 \land q'_{t+1} = 1]$ | Zero-shot compositional conjunction |
| **OOD `T3a`** | $100,000$ | Lockbox, $p=7, \rho=0$, fresh $(\Pi'_O,\pi'_A)$ | $\mathbb{I}[c_t = 5 \land q_t = 0 \land q'_{t+1} = 1]$ | Isomorphic re-blindfolded sensory re-binding |
| **OOD `T3b`** | $100,000$ | Sandpile-16, fresh $(\Pi''_O,\pi''_A)$ | $\mathbb{I}[h'_{t+1} = (2,0,2,0) \land d'_{t+1} = 1]$ | Red-team non-group dissipative semigroup control |
| **OOD `T4`** | $100,000$ | Lockbox, $p=7, \rho=1$ (odd parity flip) | $\mathbb{I}[c_t = 4 \land q_t = 0 \land q'_{t+1} = 1]$ | Surgical single-factor rule flip ($\text{SAL}$ probe) |
| **Diagnostic Probes** | $100,000$ | $50\text{k}$ passive + $50\text{k}$ extra-salt Lockbox | Exogenous policy log-loss & 3-bit LFSR salt | Separates passive compression & lookup from control |

---

## 5. Build, Verification & Reproduction Instructions

### Prerequisites

* **Rust Toolchain:** `rustup` with `rustc 1.99.1` and target `wasm32-unknown-unknown` (automatically selected by `rust-toolchain.toml`).
* **XZ Utils:** `xz 5.8.4` (`liblzma 5.8.4`) available on `PATH` for deterministic LZMA1 Prior Ledger measurement.
* **Hardware:** Consumer CPU (verified on 8-core Apple Silicon MacBook Air, $< 1.5\text{ GB}$ aggregate RAM, zero GPUs).

### Step-by-Step Commands

```bash
# 1. Run all 12 pre-experiment harness, S-box, anti-leakage, SAL, and stats verification tests (T-01..T-12)
cargo test --release --locked -- --nocapture

# 2. Verify the B_null reference stub Prior Ledger baseline (936 raw bits, 0 net bits)
cargo run --release --locked -- verify-null

# 3. Build all 9 zero-import #![no_std] WebAssembly 1.0 MVP guest binaries
(cd guests && cargo build --release)

# 4. Audit WASM MVP compliance, SHA-256 digests, and Prior Ledger bit costs
for g in b0_kt_enum b1_mc_aixi_ctw b2_knn_suffix b3_stitch_macro b4_gru_ppo \
         d2_eps_transducer d2_a5_stripped d5_monoid_quot d5_a5_stripped; do
  cargo run --quiet --release --locked -- verify-ledger \
    "guests/target/wasm32-unknown-unknown/release/${g}.wasm"
done

# 5. Calibrate mechanical PBO compliance strictly on throwaway seed 999
cargo run --release --locked -- calibrate \
  "guests/target/wasm32-unknown-unknown/release/d2_eps_transducer.wasm" D2_EPS_TRANSDUCER

# 6. Verify or reproduce the locked 228-run campaign across 8 worker threads
cargo run --release --locked -- run-campaign 8
```

---

## 6. Sealed `v1.0` Prior Ledger & Binary Manifest

Locked in `preregistered_manifest.json` (`v1.0-preregistered`) prior to generating master seeds $0\dots 11$:

| Module ID | Preregistered `.wasm` SHA-256 Digest | Raw Bits | Net Prior $L_{\text{prior}}^{\text{net}}$ | Seed `999` $L(\mathcal{M})$ | Traps |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `D2_EPS_TRANSDUCER` | `b0c6d6f1d2d89db6699da14ebd5e4455b8168472e55f0990854c43d50ee79188` | $14,728$ | $13,792$ | $2,488$ | $0$ |
| `D5_MONOID_QUOT` | `845a05a29212222be70c3c3b7a5745704366b6cdc1f7e55e070b8c10551795dd` | $17,696$ | $16,760$ | $664$ | $0$ |
| `B1_MC_AIXI_CTW` | `6631beec7f5ab979e2589900878263f51a2bc4f8af0f9ea18e3e4d90cda624e2` | $12,152$ | $11,216$ | $5,680$ | $0$ |
| `B4_GRU_PPO` | `a044b584ae099ed5d175c12fd2a573ce3f21e550320ae8d2e28698fc677ae65e` | $10,736$ | $9,800$ | trunk | $0$ |
| `B2_KNN_SUFFIX` | `44c342a4314c5225b446666fcf7a4525810298e9b050c322006c9abb9267f4da` | $8,072$ | $7,136$ | $97,048$ | $0$ |
| `B3_STITCH_MACRO` | `a4dbb73fcb1011ce00f773f91f9d475e8a1db44128ab0d765982789343d91d1a` | $7,896$ | $6,960$ | $352$ | $0$ |
| `B0_KT_ENUM` | `4f26f3f23ac9cc81355f87660924ed6046bdb31a0bbbd0d145f51f6a425188b3` | $6,488$ | $5,552$ | $0$ | $0$ |
| `D2_A5_STRIPPED` | `84933e6bf660d1a05959e70a03da3dda12cafe57423dd163ca8f081d6f7202f7` | $6,224$ | $5,288$ | $1,368$ | $0$ |
| `D5_A5_STRIPPED` | `9b6d7f02b0768e82b456c22440547ce688edd86e7ae1b95be0b80994f82fdf36` | $5,256$ | $4,320$ | $864$ | $0$ |

---

## 7. Empirical `v1.0` Results ($N = 12$ Master Seeds, $228$ Runs)

All $228$ runs ($2.28 \times 10^8$ metered environment steps) completed in **$219.0\text{ seconds}$** across 8 worker threads with **$0$ watchdog traps**.

### 7.1 Preregistered Intersection-Union Falsification Verdict

Evaluated via exact one-sided Pratt Wilcoxon signed-rank tests and Hodges-Lehmann median estimators ($\hat{\theta}_{\text{HL}}$) under Holm-Bonferroni family-wise control ($\alpha = 0.005$):

| Candidate | Holm $\alpha$ | HL $\text{SCG}_{\text{T2}}$ | HL $\Delta K_{\text{net}}$ (bits) | HL $\text{SAL}_{\text{T4}}$ | Gate 1a ($\text{SCG} \ge 3\times$) | Gate 1b (vs B1 $\ge 1.5\times$) | Gate 2 ($\Delta K_{\text{net}} > 0$) | Gate 3 (Blindfold) | Gate 4 (Shuffled A2) | Gate 5 ($\text{SAL} > 0.50$) | Survived? |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `D2_EPS_TRANSDUCER` | $0.005$ | $1.00\times$ | $-1,709,325$ | $0.000$ | FAIL ($p=1.00$) | FAIL ($p=1.00$) | FAIL ($p=1.00$) | PASS* ($p=0.0002$) | FAIL ($p=1.00$) | FAIL ($p=1.00$) | **`false`** |
| `D5_MONOID_QUOT` | $0.005$ | $1.00\times$ | $-1,172,516$ | $0.000$ | FAIL ($p=1.00$) | FAIL ($p=1.00$) | FAIL ($p=1.00$) | PASS* ($p=0.0002$) | FAIL ($p=1.00$) | FAIL ($p=1.00$) | **`false`** |

*\*Methodological Note:* Gate 3 registered `PASS` only as a right-censoring artifact because both `FULL` and `A3_IDENTITY_IO` censored at $\tau_{0.95} = 100,000$ steps on `T2` ($1.00 / 1.00 \ge 0.75$).

### 7.2 Complete 19-Configuration Telemetry Summary

Oracle optimal step-reward rates are $\bar{r}^*_{\text{T1}} = 0.286$ and $\bar{r}^*_{\text{T2}} = 0.260$ (uniform random policy on `T2` $\approx 0.0045$):

| Configuration | HL Median $\Delta K_{\text{net}}$ (bits) | Min / Max $\Delta K_{\text{net}}$ (bits) | Median `T1` Reward | Median `T2` Reward | Median `T3b` Sandpile | Median Salt Probe | Mean Run Time |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B1_A3_IDENTITY_IO` | **$+335,013$** | $+324,383$ / $+351,817$ | $0.0532$ | **$0.0094$** | $0.0001$ | $0.0060$ | $10.70\text{ s}$ |
| `B1_A1_NO_REUSE` | $-151,244$ | $-168,922$ / $-111,970$ | $0.0508$ | $0.0046$ | $0.0002$ | $0.0059$ | $6.61\text{ s}$ |
| `B1_FULL` | $-157,285$ | $-174,867$ / $-117,791$ | $0.0508$ | $0.0046$ | $0.0002$ | $0.0059$ | $10.27\text{ s}$ |
| `D2_A5_STRIPPED_OPS` | $-382,143$ | $-393,690$ / $-372,313$ | $0.1289$ | $0.0007$ | $0.0000$ | $0.0006$ | $4.78\text{ s}$ |
| `B4_FULL` | $-389,143$ | $-401,412$ / $-374,452$ | **$0.1490$** | $0.0026$ | **$0.0004$** | $0.0045$ | $4.30\text{ s}$ |
| `D5_A5_STRIPPED_OPS` | $-400,088$ | $-417,019$ / $-382,566$ | $0.0671$ | $0.0010$ | $0.0001$ | $0.0016$ | $3.12\text{ s}$ |
| `B3_FULL` | $-424,398$ | $-435,528$ / $-389,090$ | $0.0080$ | $0.0060$ | $0.0001$ | $0.0040$ | $5.03\text{ s}$ |
| `B0_FULL` | $-426,894$ | $-449,404$ / $-382,807$ | $0.0065$ | $0.0019$ | $0.0001$ | $0.0013$ | $4.19\text{ s}$ |
| `B2_FULL` | $-528,536$ | $-551,263$ / $-513,030$ | $0.0017$ | $0.0037$ | $0.0002$ | $0.0036$ | $10.67\text{ s}$ |
| `D5_A3_IDENTITY_IO` | $-644,383$ | $-715,338$ / $-589,084$ | $0.1102$ | $0.0002$ | $0.0001$ | $0.0008$ | $6.23\text{ s}$ |
| `D2_A3_IDENTITY_IO` | $-1,075,805$ | $-1,244,057$ / $-999,922$ | $0.1416$ | $0.0004$ | $0.0001$ | $0.0005$ | $6.55\text{ s}$ |
| `D5_A4_SHUFFLED_DISC` | $-1,148,691$ | $-1,233,693$ / $-1,036,827$ | $0.0563$ | $0.0003$ | $0.0001$ | $0.0009$ | $6.32\text{ s}$ |
| `D5_FULL` | $-1,172,516$ | $-1,253,388$ / $-1,044,419$ | $0.0537$ | $0.0006$ | $0.0001$ | $0.0006$ | $6.26\text{ s}$ |
| `D5_A2_SHUFFLED_LIB` | $-1,268,759$ | $-1,415,587$ / $-1,196,243$ | $0.0573$ | $0.0003$ | $0.0000$ | $0.0005$ | $6.24\text{ s}$ |
| `D5_A1_NO_REUSE` | $-1,348,365$ | $-1,432,458$ / $-1,272,672$ | $0.0153$ | $0.0012$ | $0.0002$ | $0.0016$ | $2.65\text{ s}$ |
| `D2_A2_SHUFFLED_LIB` | $-1,455,273$ | $-1,989,849$ / $-963,172$ | $0.0723$ | $0.0004$ | $0.0000$ | $0.0007$ | $6.55\text{ s}$ |
| `D2_FULL` | $-1,709,325$ | $-1,762,092$ / $-1,619,091$ | $0.0867$ | $0.0003$ | $0.0000$ | $0.0004$ | $7.22\text{ s}$ |
| `D2_A4_SHUFFLED_DISC` | $-1,723,379$ | $-1,794,526$ / $-1,614,728$ | $0.0902$ | $0.0003$ | $0.0000$ | $0.0005$ | $6.77\text{ s}$ |
| `D2_A1_NO_REUSE` | $-1,848,419$ | $-1,875,130$ / $-1,782,527$ | $0.0824$ | $0.0003$ | $0.0000$ | $0.0004$ | $2.71\text{ s}$ |

### 7.3 Key Scientific Findings & Root-Cause Post-Mortem

1. **Quantified Cryptographic S-Box Compression Wall ($493,163\text{ bits}$):** `B1_MC_AIXI_CTW` on unscrambled `A3_IDENTITY_IO` was the **only** configuration in the campaign to achieve positive Prior-Adjusted Algorithmic Compression ($\hat{\theta}_{\text{HL}}(\Delta K_{\text{net}}) = +335,013\text{ bits}$, repaying its $11,216$-bit WASM prior $30\times$ over across $12/12$ seeds). Introducing the 8-bit $\mathcal{NL} \ge 96$ SPN erased **$493,163\text{ bits}$** of compression ($95\%$ Walsh CI: $[480,573,\; 501,872]\text{ bits}$, $p = 2.44 \times 10^{-4}$), driving `B1_FULL` down to $-157,285\text{ bits}$.
2. **Shuffled-Library Control (`A2`) Caught an Action-Pruning Confound in `D5`:** On `T1`, `D5_FULL` ($0.0537$) outperformed cold-start `D5_A1_NO_REUSE` ($0.0153$) by $3.5\times$, yet `D5_A2_SHUFFLED_LIB` ($0.0573$) matched `D5_FULL`, proving the gain came from randomly pruning $50\%$ of action slots (null-action elimination) rather than genuine Cayley-graph isomorphism.
3. **Three Diagnosed Bottlenecks Behind Compositional Collapse (`T2` & `T3b`):**
   * *First-Order Marginal Blindness:* Mixing $3$ exogenous LFSR bits into each 8-bit $\mathcal{NL} \ge 96$ S-box averages single-bit expectations $P(o_b = 1 \mid \sigma)$ toward $0.50$, hiding state information exclusively inside higher-order byte-level XOR correlations.
   * *Pigeonhole State-Capacity Aliasing:* `T2` requires at least $\mathbb{Z}_7 \times 6 = 42$ joint unifilar states, whereas `D2` was compressed to `MAX_SIGMA = 8` flat states during PBO fitting, aliasing $c = 4$ with $c \neq 4$.
   * *Planning Horizon Myopia:* `T2` has shortest-path diameter $7$ and `T3b` has diameter $\le 12$, exceeding `D5`'s 2-step lookahead and `B1`'s 3-step MCTS horizon and trapping policies in deterministic zero-reward limit cycles ($0.0002\text{--}0.0006$ vs. $0.0045$ random walk).

---

## 8. Documented Audit Resolutions & Toolchain Deviations

* **`AUD-01` (Sandpile Absorbing Trap Fix):** Literal $h_i \leftarrow h_i - 2$ toppling makes $h_i = 0$ unreachable once $h_i \ge 1$; `Blind-Sandpile-16` locks `DissipativeMinus3` ($h_i \leftarrow h_i - 3$), verified in `T-03` to reach $(2,0,2,0), d'=1$ from all $323$ non-goal stable states.
* **`AUD-02` (Regime `D6` Diameter):** Unidirectional $\mathbb{Z}_8$ increment in `D6` has exact BFS diameter $8$ (rather than $\lfloor 7/2 \rfloor + 4 = 7$), asserted explicitly in `T-03`.
* **`AUD-03` & `AUD-04` (SRAM Decoder Tax & Tamper-Proof SAL):** Linear memory size $M_{\text{high}}$ is defined as `memory.size * 65536`; prequential probability queries roll back RAM mutations, and `SAL` read-masks are recorded in host memory.
* **`ENV-01` / `ENV-02` (Toolchain Pinning):** Executed under `rustup 1.99.1` (with explicit `-C target-feature=-sign-ext,-bulk-memory,-nontrapping-fptoint,-multivalue,-reference-types` to guarantee pure WASM 1.0 MVP codegen) and `xz 5.8.4` consistently across `B_null` and all $9$ guest modules.
* **`CAND-01` (PBO-Matched Candidate Sizing):** `B4_GRU_PPO` uses a $d_h = 4$ Minimal Gated Unit Actor-Critic and `B1`/`D2`/`D5` use SWAR/shift-add operators so every module stays strictly below the $5.0 \times 10^5$ PBO per-step watchdog (`timeout_traps = 0`).

---

## 9. Governance Rules for Any Future `v2.0` Follow-Up

If you extend this repository (for example, `v2.0-prior-ladder` testing factored $8 \times 8 = 64$ state spaces, 12-step planning horizons, byte-level tables, and a sensory prior ladder from Identity $\to$ $\text{GF}(2)$ Linear $\to$ 4-bit S-box $\to$ 8-bit S-box):

1. Keep tag `v1.0-falsified` immutable as the permanent record of `FIR-003-MICRO-1.0`.
2. **Never evaluate new binaries on retired master seeds $0\dots 11$.**
3. Calibrate mechanical execution and unblindfolded `A3` sanity checks exclusively on throwaway seed **`998`**, seal a new `preregistered_manifest_v2.json`, and execute blind evaluation once on fresh holdout seeds **`12..23`**.

# AXION — Autonomous Abstraction Discovery Tracker (`progress.md`)

> **Mission:** Build and empirically validate a minimal-prior, self-learning discrete discovery engine capable of untangling cryptographically scrambled sensorimotor streams, amortizing its own implementation bit-length in a Prior Ledger, and achieving compositional out-of-distribution control under strict virtual gate-count metering.

---

Progress Bar -> until self learning AI

```text
AXION CORE READINESS  [███████████░░░░░░░░░]  56%  —  Architecture Audited (v2.1), Guests Pending
```

| Milestone Tier | Weight | Earned | Status |
|:---|---:|---:|:---|
| **1. Anti-Smuggling Protocol & Metered Sandbox** | `20%` | `20%` | `SEALED` |
| **2. Falsification Loop & Root-Cause Diagnostics (`v1.0`)** | `15%` | `15%` | `COMPLETE` |
| **3. Sensory Prior-Ladder & Censoring-Safe Harness (`v2.0`)** | `15%` | `14%` | `15/15 GREEN (Uncommitted)` |
| **4. Audited Self-Learning Guest Architecture (`v2.1` Spec)** | `15%` | `7%` | `DESIGN LOCKED (Code 0%)` |
| **5. Calibration & Uncensored `A3` Mastery (`Seed 998`)** | `15%` | `0%` | `LOCKED` |
| **6. Blind Holdout Survival (`Seeds 12..23`, All 6 Gates)** | `20%` | `0%` | `UNPROVEN` |
| **Total Functional Readiness** | **`100%`** | **`56%`** | **`ACTIVE: PHASE 0 -> PHASE A`** |

*Epistemic Note: In accordance with AXION experimental governance, percentages above `56%` cannot be claimed by code completion alone—the final `35%` unlocks strictly upon executable mastery on seed `998` and statistical survival across all six intersection-union kill gates on blind holdout seeds `12..23`.*

---

## Subsystem Progress Bars

```text
[1] Cryptographic Environments & Oracles   [████████████████████] 100%  Lockbox-16 + Sandpile-16 (DissipativeMinus3)
[2] Deterministic WASM PBO & SAL Meter     [████████████████████] 100%  Bytecode gate-counter, rollback, load-masks
[3] Statistical & Ablation Engine          [███████████████████░]  95%  Pratt Wilcoxon, Walsh CI, A1-A5 + Ladder
[4] v1.0 Baseline & Post-Mortem Audit      [████████████████████] 100%  228/228 runs archived; 6 code bugs isolated
[5] v2.1 Blueprint & Bytecode PBO Audit    [████████████████████] 100%  Wire-cov 2-opt, UF quotient, Dirichlet prior
[6] v2.1 #![no_std] WASM Candidate Code    [░░░░░░░░░░░░░░░░░░░░]   0%  D2_V2, D5_V2, B1_V2, A5_V2 not yet written
[7] Seed 998 Ladder Calibration            [░░░░░░░░░░░░░░░░░░░░]   0%  Awaiting T1, T2, T3b uncensored A3 mastery
[8] Holdout Campaign (300 Runs, 12..23)    [░░░░░░░░░░░░░░░░░░░░]   0%  Blocked until preregistered_manifest_v2.json
```

---

## Capability Breakdown: What Works Today vs. What Remains

### Unlocked & Verified (`56%`)
* **Zero-Smuggling Physics & Cryptographic Bus (`20% / 20%`):**
  * `Blind-Lockbox-16` ($\mathbb{Z}_p \times \text{Latch}_{16} \times \text{LFSR}_{63}$) and `Blind-Sandpile-16` (`DissipativeMinus3`, $324$ stable states, exact oracle $\bar{r}^* = 0.194696$, $d^* = 7$).
  * 4-rung Sensory Prior-Ladder (`Identity`, `GF(2)` affine, `4-bit` S-box, `8-bit` SPN with $\text{NL} \ge 96, \Delta \le 12$ and wire permutation $\pi_{\text{out}}$).
  * Opcode-instrumented WASM 1.0 virtual gate-count meter (`500,000` PBO/step watchdog, $10^{10}$ tier cap, LZMA1 Prior Ledger against `B_null = 936` bits, host-side `__trace_load` SAL bitmasks).
* **Empirical Falsification & Exact Bug Isolation (`15% / 15%`):**
  * `v1.0` 228-run blind campaign executed (`0` traps) and formally archived (`OUTCOME D`).
  * Isolated all mechanism failures directly to source lines: reflecting $\pm 1$ nibble random walk (`+1.69M` bits penalty), $\pi_{\text{out}}$ cross-byte mixing, $8$-state pigeonhole collapse vs. $16$-state Thue–Morse parity latch, $H \in \{2,3\} < d^*=7$ horizon trap, fixed $\varepsilon = 1/16$ mastery ceiling, and `reward == 1` reset-teleport corruption.
* **v2.0 Protocol & Audited `v2.1` Mathematical Blueprint (`21% / 30%`):**
  * Censoring-safe Kill 3 margin, holdout seed guard (`998` calibration / `12..23` locked), and `15/15` harness test suite passing.
  * Audited `v2.1` design: `232`-PBO/step `scatter_lo`/`scatter_hi` wire-coherence unpermuter, null-action Union-Find sensory quotient (`count >= 2`), strictly normalized sub-unitary `Q24` prequential PMF, counter-free `[u64; CORE_LEN]` SAL records, and $N_{\text{prior}} = 12$ Dirichlet transition priors satisfying `Kill 1a`, `Kill 4`, `T1` ($p: 7 \to 13$), and `T3b` without artificial step timers.

---

### Locked Gates Ahead (`44%` Remaining to Functional Self-Learning AI)

```text
PHASE 0: Repo Hygiene       [░░░░░░░░░░]  +1%  Commit v2.0 harness delta, tag v1.0-results on f48a6a5
PHASE A: Guest Rewrites     [░░░░░░░░░░]  +8%  Implement D2_V2, D5_V2, B1_V2, D2_A5_V2, D5_A5_V2 (<100k avg PBO)
PHASE B: Seed 998 Mastery   [░░░░░░░░░░] +15%  0 traps + uncensored tau_0.95 < 100k on A3 (T1, T2, T3b)
PHASE C: Manifest Freeze    [░░░░░░░░░░]  +2%  Seal preregistered_manifest_v2.json & tag v2.0-preregistered
PHASE D: Blind 300-Run Test [░░░░░░░░░░] +18%  Survive Kill Gates 1a, 1b, 2, 3, 4, 5 on seeds 12..23
```

#### The Six Scientific Survival Gates (Final `18%` Unlock Criteria)
1. **Kill 1a (Compositional Acceleration):** $\hat{\theta}_{\text{HL}}(\text{SCG}_{T2}) \ge 3.0\times$ and $\hat{\theta}_{\text{HL}}(\text{SCG}_{T2/3}) \ge 2.0\times$.
2. **Kill 1b (Universal Predictor Margin):** Beat `B1_V2` (`MC-AIXI-CTW`) sample complexity by $\ge 1.5\times$ on `T2`/`T3a`.
3. **Kill 2 (Net Algorithmic Compression):** Amortize full WASM implementation + snapshot bits ($\hat{\theta}_{\text{HL}}(\Delta K_{\text{net}}) > 0$ bits).
4. **Kill 3 (Cryptographic Blindfold Resilience):** Retain $\ge 75\%$ of unblindfolded `A3` acceleration under `Spn8Bit` with zero censoring loopholes.
5. **Kill 4 (Causal Library Necessity):** `A2_SHUFFLED_LIB` (`w ^ mask`) retains $< 60\%$ of `FULL` sample-complexity gain.
6. **Kill 5 (Surgical Structural Locality):** Achieve T4 rule-flip mastery ($\rho: 0 \to 1$) with Hungarian-aligned $\text{SAL} > 0.50$ (target $\ge 0.75$).

---

## Beyond `FIR-003-Micro` (Long-Horizon AXION Program Scale)

```text
Tier-Small  (AXION-Micro, 10^6 steps, 10^11 PBOs)   [███████████░░░░░░░░░]  56%  <-- YOU ARE HERE
Tier-Medium (Dual-Substrate, 5x10^7 steps, 10^14)   [░░░░░░░░░░░░░░░░░░░░]   0%  Register vs. Combinator Gate
Tier-Large  (Open-Ended Autonomous Abstraction)     [░░░░░░░░░░░░░░░░░░░░]   0%  Unbounded Compositional Synthesis
```
