use axion_micro_harness::blindfold::SpnBlindfold;
use axion_micro_harness::env::{
    lockbox_bfs_oracle, sandpile_bfs_audit, step_lfsr6, BlindLockboxEnv, LockboxGoal,
    SandpileToppleMode,
};
use axion_micro_harness::harness::{execute_single_tier_smoke, WasmSandbox, STEP_PBO_WATCHDOG_CAP};
use axion_micro_harness::metrics::{compute_sal, compute_sustained_mastery_step};
use axion_micro_harness::pbo_meter::{instrument_wasm_pbo, InstrumentError};
use std::thread;

#[test]
fn t01_bijection_and_cryptographic_sbox_gate() {
    let spn = SpnBlindfold::generate(0, "DISCOVERY");
    assert!(spn.s0_nl >= 96, "S0 nonlinearity < 96: {}", spn.s0_nl);
    assert!(spn.s1_nl >= 96, "S1 nonlinearity < 96: {}", spn.s1_nl);
    assert!(spn.s0_du <= 12, "S0 diff uniformity > 12: {}", spn.s0_du);
    assert!(spn.s1_du <= 12, "S1 diff uniformity > 12: {}", spn.s1_du);

    let mut seen = vec![false; 65536];
    let mut f_walsh = vec![0i32; 65536];

    for b in 0u32..65536 {
        let bw = b as u16;
        let y = spn.apply_obs(bw);
        assert!(!seen[y as usize], "Collision at output {y}");
        seen[y as usize] = true;
        assert_eq!(spn.invert_obs(y), bw, "Inverse mismatch at {bw}");

        let r_par = (((bw >> 6) & 0x07).count_ones() & 1) as i32;
        f_walsh[y as usize] = if r_par == 0 { 1 } else { -1 };
    }

    // 16-bit FWHT checks all 65,535 non-zero output parity masks <v, Pi_O(b)>_2
    let mut len = 1usize;
    while len < 65536 {
        let step = len << 1;
        let mut i = 0;
        while i < 65536 {
            for j in 0..len {
                let a = f_walsh[i + j];
                let b = f_walsh[i + j + len];
                f_walsh[i + j] = a + b;
                f_walsh[i + j + len] = a - b;
            }
            i += step;
        }
        len = step;
    }

    for v in 1..65536 {
        let corr = (f_walsh[v].abs() as f64) / 65536.0;
        assert!(
            corr <= 0.15,
            "Output parity mask {v:#06x} correlates {corr:.4} > 0.15 with latch parity"
        );
    }
}

#[test]
fn t02_exogenous_lfsr_zero_leakage_gate() {
    let mut cur = 1u8;
    let mut visited = [false; 64];
    for _ in 0..63 {
        assert!((1..=63).contains(&cur));
        assert!(!visited[cur as usize], "Premature LFSR cycle");
        visited[cur as usize] = true;
        cur = step_lfsr6(cur);
    }
    assert_eq!(cur, 1, "LFSR did not close full 63-state cycle");

    for eta in 1u8..=63 {
        let mut next_by_action = [0u8; 8];
        for a in 0..8u8 {
            let mut env = BlindLockboxEnv::new(42, "T02", 7, 0, LockboxGoal::LatchSet);
            env.eta = eta;
            let _ = env.step(a);
            next_by_action[a as usize] = env.eta;
        }
        assert!(
            next_by_action.iter().all(|&n| n == next_by_action[0]),
            "Action leaked into exogenous LFSR state"
        );
    }
}

#[test]
fn t03_latent_reachability_and_oracle_gate() {
    for &p in &[5u8, 7, 13, 17] {
        let bound = (p as usize) / 2 + 4;
        let regimes = [
            LockboxGoal::CounterTarget { c_star: p - 2 },
            LockboxGoal::LatchSet,
            LockboxGoal::LatchClear,
            LockboxGoal::ConjunctionSet { c_star: p / 2 },
        ];
        for &g in &regimes {
            let (max_d, opt_rate) = lockbox_bfs_oracle(p, 0, g);
            assert!(
                max_d <= bound,
                "p={p}, goal={g:?}: max_d={max_d} exceeded bound {bound}"
            );
            assert!(opt_rate > 0.0);
        }
    }

    // AUD-02 verification: unidirectional Z_8 target on D6 has exact diameter 8 at p=7
    let (d6_max, d6_rate) = lockbox_bfs_oracle(
        7,
        0,
        LockboxGoal::RegAndLatch {
            r_star: 5,
            q_star: 1,
        },
    );
    assert_eq!(d6_max, 8);
    assert!(d6_rate > 0.0);

    // AUD-01 verification: literal -2 absorbing trap vs dissipative -3 global reachability
    let (reach_lit, _, rate_lit) = sandpile_bfs_audit(SandpileToppleMode::SpecLiteralMinus2);
    assert!(reach_lit < 324 && rate_lit.is_none());

    let (reach_dis, max_dis, rate_dis) = sandpile_bfs_audit(SandpileToppleMode::DissipativeMinus3);
    assert_eq!(reach_dis, 323);
    assert!(max_dis <= 12 && rate_dis.unwrap() > 0.0);

    // Uniform random policy on Tier 2 achieves < 0.10 * r*_T2
    let (_, opt_t2) = lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 4 });
    let mut env = BlindLockboxEnv::new(
        0,
        "T03_RAND",
        7,
        0,
        LockboxGoal::ConjunctionSet { c_star: 4 },
    );
    let mut hits = 0u32;
    let n_steps = 50_000usize;
    for t in 0..n_steps {
        let rand_a = ((t.wrapping_mul(1103515245).wrapping_add(12345) >> 16) & 7) as u8;
        hits += env.step(rand_a) as u32;
    }
    let rand_rate = (hits as f64) / (n_steps as f64);
    assert!(rand_rate < 0.10 * opt_t2);
}

#[test]
fn t04_memory_scan_anti_leakage_and_sandbox_gate() {
    let spn = SpnBlindfold::generate(7, "DISCOVERY");
    let probe_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 2)
            (func (export "init") (param i64)
                i32.const 65536
                local.get 0
                i64.store)
            (func (export "act") (param i32 i32 i32) (result i32)
                (local $i i32) (local $acc i32)
                (loop $scan
                    local.get $acc
                    local.get $i
                    i32.load8_u
                    i32.xor
                    local.set $acc
                    local.get $i
                    i32.const 64
                    i32.add
                    local.tee $i
                    i32.const 131072
                    i32.lt_u
                    br_if $scan)
                local.get $acc)
        )"#,
    )
    .unwrap();

    let mut sb = WasmSandbox::instantiate(&probe_wasm, false).unwrap();
    sb.call_init(12345).unwrap();
    for raw in 0..32u16 {
        let _ = sb.call_act_metered(spn.apply_obs(raw), 0, 0, STEP_PBO_WATCHDOG_CAP);
    }

    let guest_ram = sb.memory_snapshot();
    assert!(!guest_ram.windows(256).any(|w| w == spn.s0));
    assert!(!guest_ram.windows(256).any(|w| w == spn.s1));
    assert!(!guest_ram.windows(16).any(|w| w == spn.pi_in));
    assert!(!guest_ram.windows(16).any(|w| w == spn.pi_out));

    // Verify forbidden host imports and start sections are rejected
    let illegal_import = wat::parse_str(
        r#"(module
            (import "env" "leak" (func))
            (memory (export "memory") 1)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32) i32.const 0)
        )"#,
    )
    .unwrap();
    assert_eq!(
        instrument_wasm_pbo(&illegal_import, false).unwrap_err(),
        InstrumentError::ForbiddenImportSection
    );

    let illegal_start = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func $boot)
            (start $boot)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32) i32.const 0)
        )"#,
    )
    .unwrap();
    assert_eq!(
        instrument_wasm_pbo(&illegal_start, false).unwrap_err(),
        InstrumentError::ForbiddenStartSection
    );
}

#[test]
fn t05_sram_lut_smuggling_tax_test() {
    // 1. Pure arithmetic 16-bit popcount: i32.and (32) + i32.popcnt (32) = 64 PBOs
    let arith_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32)
                local.get 0
                i32.const 65535
                i32.and
                i32.popcnt)
        )"#,
    )
    .unwrap();
    let mut sb_arith = WasmSandbox::instantiate(&arith_wasm, false).unwrap();
    sb_arith.call_init(0).unwrap();
    let (_, pbo_arith, trapped) = sb_arith.call_act_metered(0xBEEF, 0, 1, STEP_PBO_WATCHDOG_CAP);
    assert!(!trapped);
    assert_eq!(pbo_arith, 64);

    // 2. 64-KiB LUT in 16-page (1 MiB) module: i32.load8_u pays 8 + 80 (decoder) = 88 PBOs
    let lut_1mb_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 16)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32)
                local.get 0
                i32.load8_u)
        )"#,
    )
    .unwrap();
    let mut sb_lut16 = WasmSandbox::instantiate(&lut_1mb_wasm, false).unwrap();
    sb_lut16.call_init(0).unwrap();
    let (_, pbo_lut16, _) = sb_lut16.call_act_metered(0xBEEF, 0, 1, STEP_PBO_WATCHDOG_CAP);
    let decoder_pbo_1mb = pbo_lut16 - 8;
    assert!(
        decoder_pbo_1mb >= 80,
        "Expected >= 80 decoder PBOs, got {decoder_pbo_1mb}"
    );
    assert!(pbo_lut16 > pbo_arith);

    // 3. Minimal 1-page (64 KiB) LUT: i32.load8_u pays 8 + 64 = 72 PBOs (> 64 arithmetic)
    let lut_64k_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32)
                local.get 0
                i32.load8_u)
        )"#,
    )
    .unwrap();
    let mut sb_lut1 = WasmSandbox::instantiate(&lut_64k_wasm, false).unwrap();
    sb_lut1.call_init(0).unwrap();
    let (_, pbo_lut1, _) = sb_lut1.call_act_metered(0xBEEF, 0, 1, STEP_PBO_WATCHDOG_CAP);
    assert_eq!(pbo_lut1, 72);
    assert!(pbo_lut1 > pbo_arith);
}

#[test]
fn t06_dead_padding_sal_adversarial_test() {
    // 10 active 64-bit records (bytes 0..80) + 65,536 unread zeroed records (512 KiB) = 65,546 records
    let padded_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 10)
            (func (export "core_records_ptr") (result i32) i32.const 0)
            (func (export "core_records_len") (result i32) i32.const 65546)
            (func (export "init") (param i64)
                (local $i i32)
                (loop $init_active
                    local.get $i
                    i64.const -6148914691236517206 ;; 0xAAAAAAAAAAAAAAAA
                    i64.store
                    local.get $i
                    i32.const 8
                    i32.add
                    local.tee $i
                    i32.const 80
                    i32.lt_u
                    br_if $init_active))
            (func (export "act") (param i32 i32 i32) (result i32)
                (local $i i32) (local $acc i64)
                ;; Read ONLY the 10 active records [0..10)
                (loop $read_active
                    local.get $acc
                    local.get $i
                    i64.load
                    i64.xor
                    local.set $acc
                    local.get $i
                    i32.const 8
                    i32.add
                    local.tee $i
                    i32.const 80
                    i32.lt_u
                    br_if $read_active)
                ;; When unlocked in Tier 4 (param 2 == 0), flip 8 of 10 active records (80%)
                local.get 2
                i32.eqz
                (if
                    (then
                        i32.const 0
                        local.set $i
                        (loop $flip8
                            local.get $i
                            i64.const 6148914691236517205 ;; 0x5555555555555555
                            i64.store
                            local.get $i
                            i32.const 8
                            i32.add
                            local.tee $i
                            i32.const 64
                            i32.lt_u
                            br_if $flip8)))
                local.get $acc
                i32.wrap_i64)
        )"#,
    )
    .unwrap();

    let mut sb = WasmSandbox::instantiate(&padded_wasm, true).unwrap();
    sb.call_init(0).unwrap();
    sb.set_sal_tracing(true);

    // Tier 2 locked pass
    let _ = sb.call_act_metered(1, 0, 1, STEP_PBO_WATCHDOG_CAP);
    let pre_t4 = sb.read_core_records();
    assert_eq!(pre_t4.len(), 65_546);

    // Tier 4 unlocked pass: rewrites 80% of active records, leaves 512 KiB padding untouched
    let _ = sb.call_act_metered(1, 0, 0, STEP_PBO_WATCHDOG_CAP);
    let post_t4 = sb.read_core_records();
    let mask = sb.read_mask().to_vec();

    let sal = compute_sal(&pre_t4, &post_t4, &mask, true);
    assert!(
        (sal - 0.20).abs() < 1e-9,
        "Expected read-masked SAL == 0.20 (rejecting 512 KiB padding), got {sal}"
    );
}

#[test]
fn t07_frozen_agent_sal_adversarial_test() {
    let pre = vec![0x1234_5678_9ABC_DEF0u64; 16];
    let post = pre.clone(); // 0 bits modified
    let mask = vec![0xFFFFu64];

    // Mock rewards failing to reach 0.95 * optimal_rate across 3 consecutive windows
    let failed_rewards = vec![0u8; 10_000];
    let mastery = compute_sustained_mastery_step(&failed_rewards, 0.22);
    assert!(mastery.is_none());

    let sal = compute_sal(&pre, &post, &mask, mastery.is_some());
    assert_eq!(sal, 0.0, "Frozen failing agent must score SAL == 0.0");

    // Also verify zero-read-mask forces SAL == 0.0 even if mastery were reached
    let empty_mask = vec![0u64];
    assert_eq!(compute_sal(&pre, &post, &empty_mask, true), 0.0);
}

#[test]
fn t08_bit_exact_cross_thread_determinism_and_watchdog_rollback() {
    // 1. Test NaN canonicalization + multi-thread bit-exact determinism
    let nan_cand_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64)
                i32.const 0
                local.get 0
                i64.store)
            (func (export "act") (param i32 i32 i32) (result i32)
                ;; Generate 0.0 / 0.0 NaN and fold bit-pattern into state
                (local $nan_bits i64)
                f64.const 0.0
                f64.const 0.0
                f64.div
                i64.reinterpret_f64
                local.set $nan_bits
                i32.const 0
                i32.const 0
                i64.load
                local.get $nan_bits
                i64.xor
                local.get 0
                i64.extend_i32_u
                i64.add
                i64.store
                i32.const 0
                i32.load)
        )"#,
    )
    .unwrap();

    let handles: Vec<_> = (0..4)
        .map(|_| {
            let bytes = nan_cand_wasm.clone();
            thread::spawn(move || {
                let (tel, digest) =
                    execute_single_tier_smoke(0, "D2_EPS_TRANSDUCER", &bytes, 3500).unwrap();
                (serde_json::to_string(&tel).unwrap(), digest)
            })
        })
        .collect();

    let results: Vec<(String, String)> = handles.into_iter().map(|h| h.join().unwrap()).collect();
    for pair in results.windows(2) {
        assert_eq!(
            pair[0].0, pair[1].0,
            "Telemetry JSON diverged across threads"
        );
        assert_eq!(
            pair[0].1, pair[1].1,
            "Trajectory SHA-256 diverged across threads"
        );
    }

    // 2. Test watchdog trap & atomic memory rollback
    let runaway_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64)
                i32.const 0
                i32.const 77
                i32.store)
            (func (export "act") (param i32 i32 i32) (result i32)
                ;; Corrupt memory at offset 0 then spin past PBO cap
                i32.const 0
                i32.const 999999
                i32.store
                (loop $inf
                    br $inf)
                i32.const 5)
        )"#,
    )
    .unwrap();
    let mut sb = WasmSandbox::instantiate(&runaway_wasm, false).unwrap();
    sb.call_init(0).unwrap();
    let (u_fallback, pbo_spent, trapped) = sb.call_act_metered(42, 0, 1, STEP_PBO_WATCHDOG_CAP);
    assert!(trapped, "Expected watchdog trap on infinite loop");
    assert_eq!(u_fallback, 0);
    assert_eq!(pbo_spent, STEP_PBO_WATCHDOG_CAP);
    let restored_word = u32::from_le_bytes(sb.memory_snapshot()[0..4].try_into().unwrap());
    assert_eq!(
        restored_word, 77,
        "Scratch write was not rolled back on watchdog trap"
    );
}
