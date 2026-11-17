# AXION-FIR-003-MICRO-V1-REPORT: Formal Empirical Falsification Report

* **Protocol Identifier:** `FIR-003-MICRO-1.0`
* **Repository Lifecycle:** `v1.0-preregistered` $\to$ `v1.0-falsified`
* **Execution Hardware:** Consumer 8-core CPU (`Siras-MacBook-Air`), zero GPUs, $< 1.5\text{ GB}$ peak aggregate RAM
* **Toolchain Lock:** `rustup` / `rustc 1.99.1` (`wasm32-unknown-unknown` MVP bytecode), `wasmtime 24.0.0` (NaN-canonicalized, single-threaded deterministic metering), `xz 5.8.4` (`LZMA1 preset=9`)
* **Campaign Scope:** $228 / 228$ preregistered runs ($19$ configurations $\times 12$ paired master seeds $s \in \{0,\dots,11\}$, $1.0 \times 10^6$ steps/run $= 2.28 \times 10^8$ total environment steps)
* **Total Wall-Clock Execution Time:** $219.0\text{ s}$ ($3\text{ min } 39\text{ s}$ across $8$ parallel worker threads)
* **Per-Step PBO Watchdog Violations:** $0$ traps across all $228$ runs
* **Preregistered Campaign Verdict:** **OUTCOME D -- Universal Falsification (Hard No-Go: Null Hypothesis $H_0$ Stands Unrefuted)**

---

## 1. Executive Summary & Scientific Hypothesis

`AXION-Micro` (`FIR-003-MVP`) tested the falsifiable empirical hypothesis ($H_1$) that minimal-prior discrete discovery mechanisms can independently untangle a nonlinearly scrambled sensorimotor bit-bus within consumer compute bounds ($1.0 \times 10^{11}$ Primitive Bit-Operations per run), amortize their full implementation bit-length in a self-contained **Prior Ledger** ($L_{\text{prior}}$), and achieve $\ge 3.0\times$ sample-complexity acceleration on unseen zero-shot compositional tasks. This was pitted against the strict null hypothesis ($H_0$) that under realistic compute bounds and nonlinear sensory bijections, apparent emergent abstractions reduce to smuggled priors, non-transferable sequence compression, or intractable search.

Across $N = 12$ preregistered master seeds ($228$ total runs), **neither primary structural candidate**—Design 2 (`D2_EPS_TRANSDUCER`, active interventional causal-state partitioning) nor Design 5 (`D5_MONOID_QUOT`, behavioral monoid quotienting)—survived the Intersection-Union falsification gates ($\text{overall\_survived} = \text{false}$, Holm-Bonferroni $\alpha = 0.005$). Pursuant to the Section 11 decision matrix:

1. Promotion to `Tier-Medium` ($5.0 \times 10^7$ steps, $10^{14}$ PBOs) is **formally rejected (Hard No-Go)**.
2. Master seeds $s \in \{0,\dots,11\}$ are **permanently unblinded and retired** for `FIR-003-MICRO-1.0`.
3. Despite universal failure on zero-shot compositional control (`T2`), the campaign produced three clean, statistically decisive ($p = 2.44 \times 10^{-4}$) empirical findings:
   * A precisely quantified **$493,163\text{-bit}$ nonlinear S-box compression wall** on universal Bayesian sequence prediction (`B1_MC_AIXI_CTW`), which achieved $+335,013\text{ bits}$ of net prior-adjusted compression on unblindfolded `A3_IDENTITY_IO` ($30\times$ its $11,216\text{-bit}$ WASM prior) before dropping to $-157,285\text{ bits}$ under the 8-bit Substitution-Permutation Network (SPN).
   * Direct empirical validation of the **Shuffled-Library Falsification Control (`A2`)**, which caught an architecture-induced null-action pruning confound in `D5_MONOID_QUOT` on `T1` (`D5_A2_SHUFFLED_LIB` achieved $0.0573$ reward vs. $0.0537$ for `D5_FULL`).
   * Exact isolation of three candidate implementation bottlenecks (first-order 1-bit marginal blindness under $\mathcal{NL} \ge 96$ S-boxes, $8 < 42$ pigeonhole state-capacity aliasing in `D2`, and $2\text{--}3\text{-step}$ planning horizon myopia vs. $7\text{--}12\text{-step}$ task diameters) that caused compositional collapse even on unblindfolded `A3_IDENTITY_IO`.

---

## 2. Pre-Campaign Specification Audit & Documented Deviations

Before implementing candidate intelligence or unlocking master seeds, `AXION-FIR-003-MICRO-SPEC` underwent an independent mathematical and bytecode-level audit. Zero changes were made to $H_1$, $H_0$, or the preregistered statistical thresholds; all specification defects and environment constraints were resolved and verified via automated tests `T-01` through `T-12`.

| Audit / Dev ID | Category | Defect or Constraint Identified | Verified Resolution in `v1.0` |
| :--- | :--- | :--- | :--- |
| **`AUD-01`** | Environment Math | Literal Sandpile toppling ($h_i \ge 3 \implies h_i \leftarrow h_i - 2$) creates an absorbing trap at $h_i \ge 1$, making goal $(2,0,2,0), d'=1$ unreachable from $240/256$ lattice configurations. | Locked `DissipativeMinus3` ($h_i \leftarrow h_i - 3$, $+1$ to interior neighbors, lost grains to sink $d_t$), proven in `T-03` to reach goal from all $323$ non-goal stable states in $\le 12$ steps. |
| **`AUD-02`** | Oracle Bound | Unidirectional $\mathbb{Z}_8$ register increment in Discovery Regime `D6` requires $7$ increments $+ 1$ toggle $= 8$ steps from $(r=6, q=0)$, exceeding $\lfloor 7/2 \rfloor + 4 = 7$. | `T-03` verifies $\max d^* \le \lfloor p/2 \rfloor + 4$ on all counter/latch conjunctions and asserts the exact diameter $\max d^* = 8$ on `D6`. |
| **`AUD-03`** | PBO Metering | Address-decoder cost $4\lceil\log_2(\max(64, M_{\text{high}}))\rceil$ equals $64$ PBOs on a 1-page ($64\text{ KiB}$) module and $80$ PBOs on a 16-page ($1\text{ MiB}$) module. | Defined $M_{\text{high}} = \text{memory.size} \times 65,536$; `T-05` verifies both 1-page ($72$ PBOs) and 16-page ($88$ PBOs) LUT loads exceed arithmetic `popcnt` ($64$ PBOs). |
| **`AUD-04`** | Sandbox Security | Guest-side prequential queries could mutate RAM for free lookahead, and guest-side `SAL` read-masks could be forged. | `query_prequential_q24` executes with atomic RAM rollback and bills PBOs to $\widehat{K}_t$; `SAL` read-masks are recorded in host memory via a post-Prior-Ledger load hook. |
| **`AUD-05`** | WASM MVP Gate | WASM `start` sections execute unmetered prior to `init`, and modern LLVM emits `0xFC` (`bulk-memory`) and `0xC1` (`sign-ext`) opcodes by default. | Instrumenter rejects `start` sections, imports, and `0xFC`/`0xFD`/`0xFE`/`0xC0+` opcodes; guests compile with explicit `-sign-ext,-bulk-memory,-nontrapping-fptoint`. |
| **`AUD-06`--`10`** | Schema & ABI | `PROBES` zero-reward schema conflict, renewal-rate definition, Tier 4 `freeze_flag` semantics, and minor unary WASM opcode costs. | Separated `diagnostic_probes` in telemetry JSON, formalized Elementary Renewal Theorem $\bar{r}^*_m$, set `freeze_flag = 0` on Discovery & `T4`, and priced all WASM 1.0 unary casts. |
| **`ENV-01`--`02`** | Host Toolchain | Host machine provided `rustup 1.99.1` and `xz 5.8.4` rather than `1.81.0` and `5.4.6`. | Pinned `1.99.1` and `xz 5.8.4` uniformly across `B_null` and all $9$ guests so net prior accounting $L_{\text{prior}}^{\text{net}}$ is exact and invariant. |
| **`CAND-01`** | PBO Budgeting | Dense $d_h = 48$ `f32` GRU recurrent step costs $\approx 5.6 \times 10^6$ PBOs ($11\times$ above the $5.0 \times 10^5$ watchdog trap). | Sized `B4_GRU_PPO` as a $d_h = 4$ Minimal Gated Unit Actor-Critic and refactored `B1`, `D2`, and `D5` with shift-add / 64-bit SWAR nibble ops ($0$ traps across $2.28 \times 10^8$ steps). |

---

## 3. Preregistered Binary Manifest & Prior Ledger Accounting

All nine `#![no_std]` WebAssembly 1.0 MVP guest modules were calibrated strictly on throwaway seed $s = 999$ and hash-sealed in `preregistered_manifest.json` (`v1.0-preregistered`) before any run on master seeds $s \in \{0,\dots,11\}$. The minimal compliant stub `B_null` ($118\text{ bytes}$) compressed to $L_{\text{prior}}^{\text{raw}}(\mathcal{B}_{\text{null}}) = 936\text{ bits}$ ($L_{\text{prior}}^{\text{net}} = 0\text{ bits}$).

| Module Identifier | Preregistered `.wasm` SHA-256 Digest | $L_{\text{prior}}^{\text{raw}}$ (bits) | $L_{\text{prior}}^{\text{net}}$ (bits) | Seed `999` $L(\mathcal{M})$ (bits) | Seed `999` Traps |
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

## 4. Primary Statistical Verdict Across Falsification Gates ($N = 12$ Seeds)

Each candidate was evaluated across all six preregistered Intersection-Union Test (IUT) gates using exact one-sided Pratt Wilcoxon signed-rank tests and Hodges-Lehmann median estimators ($\hat{\theta}_{\text{HL}}$) with Holm-Bonferroni step-down control ($\alpha_{(1)} = 0.005$) and minimum rank-biserial effect size $r_{\text{rb}} \ge 0.70$.

| Candidate | Holm $\alpha$ | $\hat{\theta}_{\text{HL}}(\text{SCG}_{\text{T2}})$ | $\hat{\theta}_{\text{HL}}(\Delta K_{\text{net}})$ (bits) | $\hat{\theta}_{\text{HL}}(\text{SAL}_{\text{T4}})$ | Gate 1a ($\text{SCG}_{\text{T2}} \ge 3\times$) | Gate 1b (vs B1 $\ge 1.5\times$) | Gate 2 ($\Delta K_{\text{net}} > 0$) | Gate 3 (Blindfold Ratio $\ge 0.75$) | Gate 4 (A2 Ratio $< 0.60$) | Gate 5 ($\text{SAL} > 0.50$) | Survived? |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `D2_EPS_TRANSDUCER` | $0.005$ | $1.00\times$ | $-1,709,325$ | $0.000$ | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | PASS\* ($p=0.0002$) | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | **`false`** |
| `D5_MONOID_QUOT` | $0.005$ | $1.00\times$ | $-1,172,516$ | $0.000$ | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | PASS\* ($p=0.0002$) | FAIL ($p=1.0000$) | FAIL ($p=1.0000$) | **`false`** |

*\*Methodological Audit of Gate 3:* Both `D2` and `D5` registered nominal `PASS` ($p = 2.44 \times 10^{-4}$) on Gate 3 solely because both `FULL` and unblindfolded `A3_IDENTITY_IO` right-censored at $\tau_{0.95}(\text{T2}) = 100,000$ steps, yielding $\text{SCG}_{\text{T2}}^{\text{blind}} / \text{SCG}_{\text{T2}}^{\text{A3}} = 1.00 / 1.00 = 1.00 \ge 0.75$. In any future protocol revision (`v2.0`), Gate 3 must include an uncensored mastery precondition ($\tau_{0.95}^{\text{A3}}(\text{T2}) < N_{\max}$), matching the conditional mastery guard already enforced on Gate 5 ($\text{SAL}$).

---

## 5. Complete 19-Configuration Telemetry Summary ($228$ Runs)

Table 5 reports the full distribution across all $19$ configurations ($12$ seeds each), ordered by Hodges-Lehmann Prior-Adjusted Algorithmic Compression $\hat{\theta}_{\text{HL}}(\Delta K_{\text{net}})$. Exact BFS renewal-oracle step-reward ceilings are $\bar{r}^*_{\text{T1}} = 0.286$ and $\bar{r}^*_{\text{T2}} = 0.260$ (uniform random policy on `T2` $\approx 0.0045$).

| Configuration | Sample Median $\Delta K_{\text{net}}$ | HL Median $\hat{\theta}_{\text{HL}}(\Delta K_{\text{net}})$ | Min / Max $\Delta K_{\text{net}}$ (bits) | Median `T1` Reward ($0.286$) | Median `T2` Reward ($0.260$) | Median `T3b` Sandpile | Median Salt Probe | Mean Wall-Clock |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B1_A3_IDENTITY_IO` | $+338,006$ | **$+335,013$** | $+324,383$ / $+351,817$ | $0.0532$ | **$0.0094$** | $0.0001$ | $0.0060$ | $10.70\text{ s}$ |
| `B1_A1_NO_REUSE` | $-149,957$ | $-151,244$ | $-168,922$ / $-111,970$ | $0.0508$ | $0.0046$ | $0.0002$ | $0.0059$ | $6.61\text{ s}$ |
| `B1_FULL` | $-155,962$ | $-157,285$ | $-174,867$ / $-117,791$ | $0.0508$ | $0.0046$ | $0.0002$ | $0.0059$ | $10.27\text{ s}$ |
| `D2_A5_STRIPPED_OPS` | $-380,612$ | $-382,143$ | $-393,690$ / $-372,313$ | $0.1289$ | $0.0007$ | $0.0000$ | $0.0006$ | $4.78\text{ s}$ |
| `B4_FULL` | $-386,995$ | $-389,143$ | $-401,412$ / $-374,452$ | **$0.1490$** | $0.0026$ | **$0.0004$** | $0.0045$ | $4.30\text{ s}$ |
| `D5_A5_STRIPPED_OPS` | $-398,990$ | $-400,088$ | $-417,019$ / $-382,566$ | $0.0671$ | $0.0010$ | $0.0001$ | $0.0016$ | $3.12\text{ s}$ |
| `B3_FULL` | $-424,447$ | $-424,398$ | $-435,528$ / $-389,090$ | $0.0080$ | $0.0060$ | $0.0001$ | $0.0040$ | $5.03\text{ s}$ |
| `B0_FULL` | $-426,874$ | $-426,894$ | $-449,404$ / $-382,807$ | $0.0065$ | $0.0019$ | $0.0001$ | $0.0013$ | $4.19\text{ s}$ |
| `B2_FULL` | $-527,123$ | $-528,536$ | $-551,263$ / $-513,030$ | $0.0017$ | $0.0037$ | $0.0002$ | $0.0036$ | $10.67\text{ s}$ |
| `D5_A3_IDENTITY_IO` | $-635,422$ | $-644,383$ | $-715,338$ / $-589,084$ | $0.1102$ | $0.0002$ | $0.0001$ | $0.0008$ | $6.23\text{ s}$ |
| `D2_A3_IDENTITY_IO` | $-1,054,699$ | $-1,075,805$ | $-1,244,057$ / $-999,922$ | $0.1416$ | $0.0004$ | $0.0001$ | $0.0005$ | $6.55\text{ s}$ |
| `D5_A4_SHUFFLED_DISC` | $-1,139,598$ | $-1,148,691$ | $-1,233,693$ / $-1,036,827$ | $0.0563$ | $0.0003$ | $0.0001$ | $0.0009$ | $6.32\text{ s}$ |
| `D5_FULL` | $-1,177,320$ | $-1,172,516$ | $-1,253,388$ / $-1,044,419$ | $0.0537$ | $0.0006$ | $0.0001$ | $0.0006$ | $6.26\text{ s}$ |
| `D5_A2_SHUFFLED_LIB` | $-1,268,539$ | $-1,268,759$ | $-1,415,587$ / $-1,196,243$ | $0.0573$ | $0.0003$ | $0.0000$ | $0.0005$ | $6.24\text{ s}$ |
| `D5_A1_NO_REUSE` | $-1,347,814$ | $-1,348,365$ | $-1,432,458$ / $-1,272,672$ | $0.0153$ | $0.0012$ | $0.0002$ | $0.0016$ | $2.65\text{ s}$ |
| `D2_A2_SHUFFLED_LIB` | $-1,241,935$ | $-1,455,273$ | $-1,989,849$ / $-963,172$ | $0.0723$ | $0.0004$ | $0.0000$ | $0.0007$ | $6.55\text{ s}$ |
| `D2_FULL` | $-1,727,405$ | $-1,709,325$ | $-1,762,092$ / $-1,619,091$ | $0.0867$ | $0.0003$ | $0.0000$ | $0.0004$ | $7.22\text{ s}$ |
| `D2_A4_SHUFFLED_DISC` | $-1,731,959$ | $-1,723,379$ | $-1,794,526$ / $-1,614,728$ | $0.0902$ | $0.0003$ | $0.0000$ | $0.0005$ | $6.77\text{ s}$ |
| `D2_A1_NO_REUSE` | $-1,861,718$ | $-1,848,419$ | $-1,875,130$ / $-1,782,527$ | $0.0824$ | $0.0003$ | $0.0000$ | $0.0004$ | $2.71\text{ s}$ |

---

## 6. Paired Non-Parametric Contrast Analysis & Key Empirical Findings

Evaluating exact paired differences across the $12$ blocked seeds yields four high-confidence empirical conclusions:

| Paired Contrast ($X_s = A_s - B_s$) | Positive Seeds | HL Median Shift $\hat{\theta}_{\text{HL}}$ | Exact $95\%$ Walsh CI | Pratt 1-Sided $p$ | Scientific Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `B1_A3_IDENTITY_IO` $-$ `B1_FULL` ($\Delta K_{\text{net}}$) | $12 / 12$ | $+493,162.8\text{ bits}$ | $[+480,572.5,\; +501,871.5]$ | $2.44 \times 10^{-4}$ | Exact predictive compression penalty imposed by the 1-layer Dual 8-Bit SPN ($\mathcal{NL} \ge 96$) on Context Tree Weighting. |
| `D2_FULL` $-$ `D2_A1_NO_REUSE` ($\Delta K_{\text{net}}$) | $12 / 12$ | $+132,172.0\text{ bits}$ | $[+112,302.0,\; +165,330.0]$ | $2.44 \times 10^{-4}$ | Frozen Discovery topology reduces OOD prequential loss relative to cold-start `D2`, but remains negative overall due to 4-bit nibble quantization. |
| `D5_FULL` $-$ `D5_A1_NO_REUSE` ($\Delta K_{\text{net}}$) | $12 / 12$ | $+176,199.5\text{ bits}$ | $[+112,786.0,\; +250,516.0]$ | $2.44 \times 10^{-4}$ | Discovery monoid quotienting improves predictive log-loss over cold-start `D5`, yet fails to cross the $\Delta K_{\text{net}} > 0$ net discovery bar. |
| `D5_FULL` $-$ `D5_A2_SHUFFLED_LIB` ($\Delta K_{\text{net}}$) | $12 / 12$ | $+105,905.0\text{ bits}$ | $[+60,090.0,\; +152,765.0]$ | $2.44 \times 10^{-4}$ | Unshuffled Cayley tables aid sequence prediction slightly, **but fail to improve control reward** (`T1`: $0.0537$ vs. $0.0573$). |

### Detailed Synthesis of the Four Findings

1. **Universal Sequence Compression Beats the Prior Ledger Only Without Cryptographic Scrambling:**
   On `A3_IDENTITY_IO`, `B1_MC_AIXI_CTW` compressed the raw bit-stream by $+335,013\text{ bits}$ net of both its $11,216\text{-bit}$ WASM binary and its $5,680\text{-bit}$ context-tree snapshot, achieving $2.1\times$ random-walk reward on `T2` ($0.0094$). Under the 8-bit SPN (`B1_FULL`), bit-sequential context trees fractured across nonlinearly mixed byte boundaries, losing $493,163\text{ bits}$ of compression and collapsing to random-walk reward ($0.0046$) on `T2`.
2. **Gradient Hidden Units Partially Untangle Single-Factor S-Boxes (`T1`) But Fail Composition (`T2`):**
   `B4_FULL` ($d_h = 4$ MGU Actor-Critic) achieved the highest blindfolded control reward on `T1` ($0.1490$, $52.1\%$ of the $0.286$ oracle ceiling and $22.9\times$ above memoryless `B0_FULL`), demonstrating that online continuous weight updates can extract a single controllable factor through an 8-bit S-box when resets provide dense reward gradients, yet collapsed to $0.0026$ on the zero-shot conjunction `T2`.
3. **Diagnostic Confirmation of Anti-Smuggling Controls (`B2` & `D5_A2`):**
   * Episodic lookup (`B2_KNN_SUFFIX`) paid a $97,048\text{-bit}$ library cost while dropping to $0.0017$ reward on `T1` ($p: 7 \to 13$ scale extrapolation), confirming Tier 1 defeats non-parametric trajectory memorization.
   * On `T1`, `D5_FULL` beat `D5_A1_NO_REUSE` by $3.5\times$ ($0.0537$ vs. $0.0153$), which in an uncontrolled study could be misread as monoid transfer. However, `D5_A2_SHUFFLED_LIB` ($0.0573$) matched `D5_FULL` after randomly permuting and XOR-masking $\mathcal{M}_{\text{core}}$, proving the $3.5\times$ boost came from randomly disabling $\sim 50\%$ of action slots (`is_null` bit = $1$), shrinking random-walk branching rather than transferring true algebraic structure.
4. **Anti-Curriculum Invariance (`A4`):**
   Comparing `D2_FULL` ($0.0867$ on `T1`, $-1,709,325\text{ bits}$) against `D2_A4_SHUFFLED_DISC` ($0.0902$, $-1,723,379\text{ bits}$) and `D5_FULL` ($0.0537$, $-1,172,516\text{ bits}$) against `D5_A4_SHUFFLED_DISC` ($0.0563$, $-1,148,691\text{ bits}$) showed no reliance on contiguous Discovery block ordering.

---

## 7. Mechanistic Root-Cause Diagnosis

Inspecting `A3_IDENTITY_IO` alongside `FULL` separates fundamental cryptographic hardness from four concrete engineering bottlenecks introduced while fitting `v1.0` candidates beneath the $1.0 \times 10^5$ average PBO/step ceiling:

1. **First-Order 1-Bit Marginal Blindness Under $\mathcal{NL} \ge 96$ S-Boxes:**
   `D2` (`mu_nib`) and `D5` (`coset_nib`) summarized each abstract state by $16$ independent 1-bit Bernoulli marginals $P(o_b = 1 \mid \sigma)$ quantized to 4-bit nibbles. Because $\pi_{\text{in}}$ routes $3$ autonomous LFSR bits into each 8-bit S-box with Walsh-Hadamard nonlinearity $\mathcal{NL} \ge 96$, marginalizing over the $2^3 = 8$ exogenous noise phases drives single-bit expectations toward $0.50$, hiding controllable state identities exclusively in multi-bit joint boolean parities within each 8-bit block. Furthermore, clamping 4-bit nibbles in $\{1,\dots,14\}$ (`[1/16, 14/16]`) over-penalized deterministic and near-deterministic reward bits during prequential $\widehat{K}_t$ scoring, explaining why stripped `D2_A5` ($-382,143\text{ bits}$, uniform $2^{-17}$ fallback) scored higher $\Delta K_{\text{net}}$ than `D2_FULL` ($-1,709,325\text{ bits}$).
2. **Pigeonhole State-Capacity Aliasing on `T2` (`D2`):**
   Solving the `T2` conjunction ($c_t = 4 \land q_t = 0 \land q'_{t+1} = 1$ at $p = 7$) requires distinguishing $7$ counter residues $\times 6$ minimal unifilar parity-latch states $= 42$ joint causal states. Compressing `D2` to an unfactored `MAX_SIGMA = 8` table allowed partial single-factor tracking on `T1` ($0.1416$ on `A3`) but guaranteed catastrophic state aliasing on `T2` ($0.0004$).
3. **Planning Horizon Myopia (`D5` & `B1`):**
   Exact BFS diameter is $7$ steps on `T2` and $\le 12$ steps on `T3b` (`Blind-Sandpile-16`), whereas `D5` planned with 2-step lookahead and `B1` used `MCTS_HORIZON = 3`. Outside a $2\text{--}3\text{-step}$ radius of the goal, all rollouts evaluated to identical zero reward, causing deterministic tie-breaking to trap `D2` and `D5` in short zero-reward limit cycles ($0.0002\text{--}0.0006$, $7\times\text{--}22\times$ below uniform random exploration).
4. **Non-Decaying Exploration Ceiling vs. $\tau_{0.95}$ Mastery Threshold:**
   A fixed $\epsilon = 1/16$ ($6.25\%$) random action floor prevented any multi-step policy from sustaining $\ge 0.95\,\bar{r}^*_m$ across $3,000$ consecutive steps, guaranteeing right-censoring at $\tau_{0.95} = 100,000$.

---

## 8. Archival Closure & Optional `v2.0-prior-ladder` Governance

With `v1.0-falsified` committed and tagged, the `FIR-003-MICRO-1.0` benchmark cycle is formally complete and closed. Should an optional `v2.0-prior-ladder` branch be opened to isolate algorithmic capability from sensory scrambling across a controlled blindfold ladder (`Identity` $\to$ `Wire Permutation` $\to$ `Invertible GF(2) Linear` $\to$ `4-Bit S-Box` $\to$ `8-Bit S-Box`), four preregistration rules apply:

1. **Immutable `v1.0` Archive & Seed Retirement:** Never modify `v1.0-falsified` artifacts or evaluate new binaries on retired seeds $s \in \{0,\dots,11\}$.
2. **Mandatory `A3` Calibration Sanity Gate on Seed `998`:** Calibrate exclusively on throwaway seed $s = 998$; no candidate may be hash-sealed until it achieves uncensored mastery ($\tau_{0.95} < 100,000$) on unblindfolded `A3_IDENTITY_IO` across `T1`, `T2`, and `T3b`.
3. **Gate 3 Censoring Guard:** Require $\tau_{0.95}^{\text{A3}}(\text{T2}) < N_{\max}$ as a necessary condition to pass Gate 3.
4. **Targeted Candidate Upgrades Within $10^5$ PBOs/Step:** Replace 1-bit nibble marginals with $2 \times 256$-entry byte-level joint contingency sketches, restore factored $8 \times 8 = 64$ product state capacity in `D2`, replace 2-step lookahead with 12-sweep asynchronous value iteration / BFS over quotient graphs in `D5`, and decay $\epsilon$-exploration as state-action visit counts mature, followed by a single blind run on fresh holdout seeds $s \in \{12,\dots,23\}$.
