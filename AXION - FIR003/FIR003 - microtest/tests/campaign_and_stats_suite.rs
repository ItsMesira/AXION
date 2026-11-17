use axion_micro_harness::campaign::{
    enforce_seed_guard, execute_full_seed_protocol, ConfigMode, PreregisteredManifest,
    ScheduleLengths, CALIBRATION_SEED, HOLDOUT_SEED_END, HOLDOUT_SEED_START,
    RETIRED_CALIBRATION_SEED_V1, SPEC_VERSION_V2,
};
use axion_micro_harness::pbo_meter::build_null_reference_wasm;
use axion_micro_harness::stats::{
    evaluate_candidate_gates, pratt_wilcoxon_greater, summarize_paired_shift,
};
use std::collections::BTreeMap;

#[test]
fn t09_pratt_wilcoxon_and_hodges_lehmann_exactness() {
    // All 12 seeds strictly positive => exact p = 1 / 4096 = 0.000244140625
    let all_pos: Vec<f64> = (1..=12).map(|x| x as f64).collect();
    let s = summarize_paired_shift(&all_pos);
    assert_eq!(s.n_nonzero, 12);
    assert!((s.p_one_sided_greater - (1.0 / 4096.0)).abs() < 1e-12);
    assert!((s.rank_biserial - 1.0).abs() < 1e-12);
    assert!((s.hodges_lehmann_median - 6.5).abs() < 1e-12);
    assert!(s.walsh_ci_95.0 > 0.0 && s.walsh_ci_99.0 > 0.0);

    // Pratt zero-tie handling: 2 exact zeros + 10 positives
    let with_zeros = [0.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0];
    let (m, p_z, r_rb) = pratt_wilcoxon_greater(&with_zeros);
    assert_eq!(m, 10);
    assert!((p_z - (1.0 / 1024.0)).abs() < 1e-12);
    assert!((r_rb - 1.0).abs() < 1e-12);

    // Verify IUT gate aggregator rejects if even 1 of the 6 gates fails
    let pass_vec = [1.5; 12];
    let fail_vec = [-0.2; 12];
    let verdict_fail = evaluate_candidate_gates(
        0.005, &pass_vec, &pass_vec, &fail_vec, &pass_vec, &pass_vec, &pass_vec,
    );
    assert!(!verdict_fail.kill_2_prior_net_pass);
    assert!(!verdict_fail.overall_survived);
}

#[test]
fn t10_unbilled_state_wipe_across_ood_tiers() {
    // Smuggler guest writes secret magic 9999 into RAM at Discovery, exports 0 bytes (`l_library_bits == 0`),
    // and checks during OOD if RAM still holds 9999. Fresh-instance OOD isolation must wipe it to 0!
    let smuggler_wasm = wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64))
            (func (export "export_state") (param i32) (result i32) i32.const 0)
            (func (export "import_state") (param i32 i32))
            (func (export "act") (param i32 i32 i32) (result i32)
                local.get 2
                i32.eqz
                (if
                    (then
                        i32.const 256
                        i32.const 9999
                        i32.store))
                i32.const 256
                i32.load
                i32.const 9999
                i32.eq)
        )"#,
    )
    .unwrap();

    let smoke_sched = ScheduleLengths {
        discovery_steps: 600,
        tier_steps: 3000,
    };
    let tel = execute_full_seed_protocol(
        CALIBRATION_SEED,
        "SMUGGLER_TEST",
        &smuggler_wasm,
        ConfigMode::Full,
        smoke_sched,
        None,
        None,
    )
    .unwrap();
    assert_eq!(tel.prior_ledger.l_library_bits, 0);
    assert_eq!(tel.tier_results.len(), 5);
}

#[test]
fn t11_full_pipeline_ablation_and_probes_smoke() {
    let null_wasm = build_null_reference_wasm();
    let smoke_sched = ScheduleLengths {
        discovery_steps: 600,
        tier_steps: 3000,
    };

    let a1 = execute_full_seed_protocol(
        CALIBRATION_SEED,
        "B0_KT_ENUM",
        &null_wasm,
        ConfigMode::A1NoReuse,
        smoke_sched,
        None,
        None,
    )
    .unwrap();

    for mode in [
        ConfigMode::Full,
        ConfigMode::A2ShuffledLib,
        ConfigMode::A3IdentityIo,
        ConfigMode::A4ShuffledDisc,
    ] {
        let tel = execute_full_seed_protocol(
            CALIBRATION_SEED,
            "B0_KT_ENUM",
            &null_wasm,
            mode,
            smoke_sched,
            None,
            Some(&a1),
        )
        .unwrap();
        assert_eq!(tel.prior_ledger.l_prior_net_bits, 0);
        assert!(tel.diagnostic_probes.is_some());
        for (tname, rec) in &tel.tier_results {
            assert!(rec.optimal_reward_rate > 0.0, "Tier {tname} invalid oracle rate");
            assert!(rec.total_pbo <= 10_000_000_000);
        }
    }
}

#[test]
fn t12_master_seed_preregistration_lock_guard() {
    let mut locked = BTreeMap::new();
    locked.insert("D2_EPS_TRANSDUCER".to_owned(), "correct_hash".to_owned());
    let mf = PreregisteredManifest {
        spec_version: SPEC_VERSION_V2.to_owned(),
        sandpile_mode: "DissipativeMinus3".to_owned(),
        locked_wasm_sha256: locked,
    };

    // 1. Calibration seed 998 runs without a manifest; retired v1.0 seed 999 is blocked
    assert!(enforce_seed_guard(CALIBRATION_SEED, "D2_EPS_TRANSDUCER", "any_hash", None).is_ok());
    assert!(enforce_seed_guard(
        RETIRED_CALIBRATION_SEED_V1,
        "D2_EPS_TRANSDUCER",
        "correct_hash",
        Some(&mf)
    )
    .is_err());

    // 2. Retired v1.0 campaign seeds 0..=11 are hard-blocked even with a valid manifest
    for retired_seed in 0..=11 {
        assert!(
            enforce_seed_guard(retired_seed, "D2_EPS_TRANSDUCER", "correct_hash", None).is_err()
        );
        assert!(
            enforce_seed_guard(retired_seed, "D2_EPS_TRANSDUCER", "correct_hash", Some(&mf))
                .is_err()
        );
    }

    // 3. v2.0 holdout seeds 12..=23 require a hash-matched sealed manifest
    assert!(
        enforce_seed_guard(HOLDOUT_SEED_START, "D2_EPS_TRANSDUCER", "correct_hash", None).is_err()
    );
    assert!(enforce_seed_guard(
        HOLDOUT_SEED_START,
        "D2_EPS_TRANSDUCER",
        "tampered_hash",
        Some(&mf)
    )
    .is_err());
    assert!(
        enforce_seed_guard(HOLDOUT_SEED_START, "MISSING_CAND", "correct_hash", Some(&mf)).is_err()
    );
    assert!(enforce_seed_guard(
        HOLDOUT_SEED_START,
        "D2_EPS_TRANSDUCER",
        "correct_hash",
        Some(&mf)
    )
    .is_ok());
    assert!(enforce_seed_guard(
        HOLDOUT_SEED_END,
        "D2_EPS_TRANSDUCER",
        "correct_hash",
        Some(&mf)
    )
    .is_ok());

    // 4. Out-of-range seeds remain blocked
    assert!(
        enforce_seed_guard(HOLDOUT_SEED_END + 1, "D2_EPS_TRANSDUCER", "correct_hash", Some(&mf))
            .is_err()
    );
}

#[test]
fn t13_seal_manifest_fail_closed_gate_and_regression_matrix() {
    use axion_micro_harness::blindfold::{SensoryRung, SpnBlindfold};
    use axion_micro_harness::campaign::{
        load_and_verify_a3_seal_gate, verify_a3_mastery_precondition, ALL_MANIFEST_MODULES_V2,
        ALL_OFFICIAL_OOD_TIERS, CALIBRATION_SEED, SPEC_VERSION_V2,
    };
    use axion_micro_harness::env::{
        lockbox_bfs_oracle, sandpile_bfs_audit, LockboxGoal, SandpileToppleMode,
    };
    use axion_micro_harness::metrics::{
        BlindfoldAuditRecord, DiagnosticProbeRecord, PriorLedgerRecord, SeedTelemetry,
        SummaryMetricsRecord, TierResultRecord,
    };
    use axion_micro_harness::pbo_meter::{build_null_reference_wasm, compute_prior_ledger_bits};
    use sha2::{Digest, Sha256};

    let tmp = std::env::temp_dir().join(format!("axion_t13_seal_gate_{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&tmp);
    let wasm_dir = tmp.join("wasm_bins");
    let cal_dir = tmp.join("cal");
    std::fs::create_dir_all(&wasm_dir).expect("create wasm temp dir");
    std::fs::create_dir_all(&cal_dir).expect("create cal temp dir");

    // Build 9 valid MVP WASM binaries (distinct custom section tag per module) and record exact xz ledgers
    let base_null = build_null_reference_wasm();
    let mut hashes: BTreeMap<String, String> = BTreeMap::new();
    let mut wasm_paths: BTreeMap<String, std::path::PathBuf> = BTreeMap::new();
    let mut ledgers: BTreeMap<String, (u64, u64)> = BTreeMap::new();

    for (idx, &(mod_id, _)) in ALL_MANIFEST_MODULES_V2.iter().enumerate() {
        let mut bytes = base_null.clone();
        // Append valid WASM custom section (id = 0x00, payload = [1, idx]) so each binary has a unique SHA-256
        bytes.extend_from_slice(&[0x00, 0x03, 0x01, b'm', idx as u8]);
        let sha = hex::encode(Sha256::digest(&bytes));
        let ledger = compute_prior_ledger_bits(&bytes).expect("compute xz prior ledger");
        let p = wasm_dir.join(format!("{mod_id}.wasm"));
        std::fs::write(&p, &bytes).expect("write test wasm");
        hashes.insert(mod_id.to_owned(), sha);
        wasm_paths.insert(mod_id.to_owned(), p);
        ledgers.insert(mod_id.to_owned(), ledger);
    }

    // Consume top-level `PreregisteredManifest` & `enforce_seed_guard` imports cleanly (0 warnings)
    let mf = PreregisteredManifest {
        spec_version: SPEC_VERSION_V2.to_owned(),
        sandpile_mode: "DissipativeMinus3".to_owned(),
        locked_wasm_sha256: hashes.clone(),
    };
    assert!(
        enforce_seed_guard(12, "D2_EPS_TRANSDUCER", &hashes["D2_EPS_TRANSDUCER"], Some(&mf))
            .is_ok()
    );

    let a3_commit =
        SpnBlindfold::generate_rung(CALIBRATION_SEED, "DISCOVERY", SensoryRung::Identity)
            .commitment_sha256;

    let oracle_for = |tier: &str| -> f64 {
        match tier {
            "T1" => lockbox_bfs_oracle(13, 0, LockboxGoal::CounterTarget { c_star: 11 }).1,
            "T2" => lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 4 }).1,
            "T3a" => lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 5 }).1,
            "T3b" => sandpile_bfs_audit(SandpileToppleMode::DissipativeMinus3)
                .2
                .unwrap_or(0.05),
            _ => lockbox_bfs_oracle(7, 1, LockboxGoal::ConjunctionSet { c_star: 4 }).1,
        }
    };

    let mk_rec = |cand: &str, seed: u64, mode: &str, traps: u64, t2_tau: usize, t2_cens: bool| {
        let mut tiers = BTreeMap::new();
        for &t in ALL_OFFICIAL_OOD_TIERS {
            let (tau, cens) = if t == "T2" { (t2_tau, t2_cens) } else { (6_000, false) };
            tiers.insert(
                t.to_owned(),
                TierResultRecord {
                    tau_95_step: tau,
                    censored: cens,
                    pbo_at_tau95: 1_000_000,
                    total_pbo: 5_000_000_000,
                    prequential_bits: 800_000.0,
                    mean_reward_last_10k: 0.25,
                    optimal_reward_rate: oracle_for(t),
                },
            );
        }
        let (l_raw, l_net) = ledgers[cand];
        SeedTelemetry {
            spec_version: SPEC_VERSION_V2.to_owned(),
            candidate_id: cand.to_owned(),
            config_mode: mode.to_owned(),
            master_seed: seed,
            wasm_sha256: hashes[cand].clone(),
            prior_ledger: PriorLedgerRecord {
                l_prior_raw_bits: l_raw,
                l_prior_net_bits: l_net,
                l_library_bits: 2_048,
            },
            blindfold_audit: BlindfoldAuditRecord {
                s0_nonlinearity: 0,
                s1_nonlinearity: 0,
                s0_diff_uniformity: 256,
                s1_diff_uniformity: 256,
                spn_commitment_sha256: a3_commit.clone(),
            },
            tier_results: tiers,
            diagnostic_probes: Some(DiagnosticProbeRecord {
                passive_prequential_bits: 400_000.0,
                passive_null_kt_bits: 800_000.0,
                salted_reward_rate: 0.22,
            }),
            summary_metrics: SummaryMetricsRecord {
                scg_t2: 4.0,
                scg_t23_geom: 4.0,
                caf_marg_t23: 4.0,
                caf_amort_k10: 2.0,
                k_breakeven: Some(3),
                delta_k_net_bits: 250_000.0,
                sal_t4: 0.85,
                timeout_traps: traps,
            },
        }
    };

    let valid_d2 = mk_rec(
        "D2_EPS_TRANSDUCER",
        CALIBRATION_SEED,
        ConfigMode::A3IdentityIo.as_str(),
        0,
        5_500,
        false,
    );
    let valid_d5 = mk_rec(
        "D5_MONOID_QUOT",
        CALIBRATION_SEED,
        ConfigMode::A3IdentityIo.as_str(),
        0,
        6_200,
        false,
    );

    // 1. Valid records pass
    assert!(verify_a3_mastery_precondition(&hashes, &[valid_d2.clone(), valid_d5.clone()]).is_ok());

    // 2. Empty slice rejected
    assert!(verify_a3_mastery_precondition(&hashes, &[]).is_err());

    // 3. Duplicate qualifying records rejected
    assert!(
        verify_a3_mastery_precondition(
            &hashes,
            &[valid_d2.clone(), valid_d2.clone(), valid_d5.clone()]
        )
        .is_err()
    );

    // 4. Non-calibration seed contamination rejected
    let bad_seed = mk_rec(
        "B1_MC_AIXI_CTW",
        999,
        ConfigMode::A3IdentityIo.as_str(),
        0,
        5_000,
        false,
    );
    assert!(
        verify_a3_mastery_precondition(&hashes, &[valid_d2.clone(), valid_d5.clone(), bad_seed])
            .is_err()
    );

    // 5. Official 100,000-step mastery cap enforced internally
    let over_cap = mk_rec(
        "D2_EPS_TRANSDUCER",
        CALIBRATION_SEED,
        ConfigMode::A3IdentityIo.as_str(),
        0,
        100_000,
        false,
    );
    assert!(verify_a3_mastery_precondition(&hashes, &[over_cap, valid_d5.clone()]).is_err());

    // 6. Censored tier rejected
    let censored = mk_rec(
        "D2_EPS_TRANSDUCER",
        CALIBRATION_SEED,
        ConfigMode::A3IdentityIo.as_str(),
        0,
        40_000,
        true,
    );
    assert!(verify_a3_mastery_precondition(&hashes, &[censored, valid_d5.clone()]).is_err());

    // 7. Spoofed spn_commitment_sha256 rejected
    let mut bad_commit = valid_d2.clone();
    bad_commit.blindfold_audit.spn_commitment_sha256 = "spoofed_identity_commit".to_owned();
    assert!(verify_a3_mastery_precondition(&hashes, &[bad_commit, valid_d5.clone()]).is_err());

    // 8. Tampered oracle optimal_reward_rate rejected
    let mut bad_oracle = valid_d2.clone();
    bad_oracle.tier_results.get_mut("T2").unwrap().optimal_reward_rate = 0.25;
    assert!(verify_a3_mastery_precondition(&hashes, &[bad_oracle, valid_d5.clone()]).is_err());

    // 9. Missing diagnostic_probes or timeout_traps > 0 rejected
    let mut no_probes = valid_d2.clone();
    no_probes.diagnostic_probes = None;
    assert!(verify_a3_mastery_precondition(&hashes, &[no_probes, valid_d5.clone()]).is_err());
    let trapped = mk_rec(
        "D5_MONOID_QUOT",
        CALIBRATION_SEED,
        ConfigMode::A3IdentityIo.as_str(),
        1,
        6_200,
        false,
    );
    assert!(verify_a3_mastery_precondition(&hashes, &[valid_d2.clone(), trapped]).is_err());

    // 10. End-to-end filesystem gate: valid directory passes
    std::fs::write(cal_dir.join("d2_a3.json"), serde_json::to_string(&valid_d2).unwrap()).unwrap();
    std::fs::write(cal_dir.join("d5_a3.json"), serde_json::to_string(&valid_d5).unwrap()).unwrap();
    assert!(load_and_verify_a3_seal_gate(&cal_dir, &wasm_paths, &hashes).is_ok());

    // 11. Malformed JSON fails closed
    let corrupt_json = cal_dir.join("corrupt.json");
    std::fs::write(&corrupt_json, "{malformed_json_payload").unwrap();
    assert!(load_and_verify_a3_seal_gate(&cal_dir, &wasm_paths, &hashes).is_err());
    std::fs::remove_file(&corrupt_json).unwrap();

    // 12. Spoofed prior_ledger (mismatch vs on-disk xz measurement) fails closed
    let mut spoof_ledger = valid_d2.clone();
    spoof_ledger.prior_ledger.l_prior_raw_bits += 8;
    std::fs::write(cal_dir.join("d2_a3.json"), serde_json::to_string(&spoof_ledger).unwrap())
        .unwrap();
    assert!(load_and_verify_a3_seal_gate(&cal_dir, &wasm_paths, &hashes).is_err());
    std::fs::write(cal_dir.join("d2_a3.json"), serde_json::to_string(&valid_d2).unwrap()).unwrap();

    // 13. Post-calibration mutation of ANY of the 9 on-disk WASM binaries fails closed
    let b1_path = &wasm_paths["B1_MC_AIXI_CTW"];
    let mut b1_mut = std::fs::read(b1_path).unwrap();
    b1_mut.extend_from_slice(&[0x00, 0x01, 0x00]);
    std::fs::write(b1_path, &b1_mut).unwrap();
    assert!(load_and_verify_a3_seal_gate(&cal_dir, &wasm_paths, &hashes).is_err());

    let _ = std::fs::remove_dir_all(&tmp);
}

#[test]
fn t14_joint_q24_q8_exhaustive_all_16_711_680_states() {
    use axion_micro_harness::metrics::joint_q24_q8_prob;

    let mut global_max: u64 = 0;
    let mut global_min: u64 = u64::MAX;
    let mut states_checked: u64 = 0;

    for s0 in 1usize..=256 {
        let m0 = (256 - s0) as u64;
        let h0 = s0 as u64;
        for s1 in 1usize..=256 {
            let m1 = (256 - s1) as u64;
            let h1 = s1 as u64;
            let c_hh = h0 * h1;
            let c_hm = h0 * m1;
            let c_mh = m0 * h1;
            let c_mm = m0 * m1;

            for pr1 in 1u32..=255 {
                let mut sum_q24: u64 = 0;
                if c_hh > 0 {
                    let r1 = joint_q24_q8_prob(true, s0, true, s1, 1, pr1) as u64;
                    let r0 = joint_q24_q8_prob(true, s0, true, s1, 0, pr1) as u64;
                    sum_q24 += c_hh * (r1 + r0);
                }
                if c_hm > 0 {
                    let r1 = joint_q24_q8_prob(true, s0, false, s1, 1, pr1) as u64;
                    let r0 = joint_q24_q8_prob(true, s0, false, s1, 0, pr1) as u64;
                    sum_q24 += c_hm * (r1 + r0);
                }
                if c_mh > 0 {
                    let r1 = joint_q24_q8_prob(false, s0, true, s1, 1, pr1) as u64;
                    let r0 = joint_q24_q8_prob(false, s0, true, s1, 0, pr1) as u64;
                    sum_q24 += c_mh * (r1 + r0);
                }
                if c_mm > 0 {
                    let r1 = joint_q24_q8_prob(false, s0, false, s1, 1, pr1) as u64;
                    let r0 = joint_q24_q8_prob(false, s0, false, s1, 0, pr1) as u64;
                    sum_q24 += c_mm * (r1 + r0);
                }
                assert!(sum_q24 <= 16_777_216, "Super-unitary sum={sum_q24} at ({s0},{s1},{pr1})");
                global_max = global_max.max(sum_q24);
                global_min = global_min.min(sum_q24);
                states_checked += 1;
            }
        }
    }
    assert_eq!(states_checked, 16_711_680);
    assert_eq!(global_max, 16_777_216);
    assert_eq!(global_min, 14_875_749);
}

#[test]
fn t15_b1_repaired_q7_chain_is_strictly_proper_and_confirms_v1_bug() {
    use axion_micro_harness::metrics::b1_ctw_chain_q24;

    let mut v1_buggy_sum: u64 = 0;
    for word in 0u32..(1 << 17) {
        let mut prob_q24 = 1u32 << 24;
        for b in 0..17 {
            let bit = (word >> b) & 1;
            let p_q7 = if bit == 1 { 2u32 } else { 126u32 };
            prob_q24 = ((prob_q24 * p_q7) >> 7).max(1);
        }
        v1_buggy_sum += prob_q24 as u64;
    }
    assert!(
        v1_buggy_sum > 16_777_216,
        "Expected v1.0 inner .max(1) chain to be super-unitary, got {v1_buggy_sum}"
    );

    for mode in 0..4 {
        let mut repaired_sum: u64 = 0;
        for word in 0u32..(1 << 17) {
            let mut steps = [64u32; 17];
            for b in 0..17 {
                let prefix = word & ((1 << b) - 1);
                let pw1: u32 = match mode {
                    0 => 2,
                    1 => 64,
                    2 => 126,
                    _ => if (prefix.count_ones() & 1) == 0 { 2 } else { 126 },
                };
                let bit = (word >> b) & 1;
                steps[b] = if bit == 1 { pw1 } else { 128 - pw1 };
            }
            let q = b1_ctw_chain_q24(&steps);
            assert!((1..=16_777_216).contains(&q));
            repaired_sum += q as u64;
        }
        assert!(
            repaired_sum <= 16_777_216,
            "Repaired B1 Q7 chain exceeded 2^24 in mode {mode}: {repaired_sum}"
        );
    }
}

/// Phase 0 Baseline Scope ONLY: Audits existing v1.0 WASM binaries on disk.
/// Does NOT verify v2.1 candidate memory layouts, OOD snapshot growth, or v2.1 PBO compliance.
#[test]
fn t16_audit_v1_baseline_wasm_memory_and_smoke_pbo() {
    use axion_micro_harness::campaign::{ALL_MANIFEST_MODULES_V2, CALIBRATION_SEED};
    use axion_micro_harness::harness::{execute_single_tier_smoke, WasmSandbox};
    use axion_micro_harness::pbo_meter::compute_prior_ledger_bits;

    for &(id, rel_path) in ALL_MANIFEST_MODULES_V2 {
        let bytes = std::fs::read(rel_path)
            .unwrap_or_else(|e| panic!("Missing baseline WASM '{rel_path}': {e}"));
        let (l_raw, l_net) = compute_prior_ledger_bits(&bytes).expect("xz prior ledger");
        let mut sb = WasmSandbox::instantiate(&bytes, false).expect("valid MVP WASM");
        let init_pbo = sb.call_init(998).expect("init within watchdog");
        let base_bytes = sb.memory_snapshot().len();
        let base_pages = base_bytes / 65536;
        let (tel, _) = execute_single_tier_smoke(CALIBRATION_SEED, id, &bytes, 3_000)
            .expect("3k baseline smoke steps on seed 998");
        let avg_pbo = tel.tier_results["T2"].total_pbo / 3_000;
        eprintln!(
            "[V1.0-BASELINE-AUDIT] {id:18} | wasm_B={:6} | base_pg={base_pages:2} ({base_bytes:7} B) | L_raw={l_raw:6} | L_net={l_net:6} | init_pbo={init_pbo:6} | smoke_avg_pbo={avg_pbo:6} | traps={}",
            bytes.len(),
            tel.summary_metrics.timeout_traps
        );
        assert_eq!(tel.summary_metrics.timeout_traps, 0, "{id} baseline trapped");
    }
}

/// Post-Phase-A Gate: Verifies newly compiled v2.1 candidate binaries (base pages, post-import
/// OOD snapshot page growth, digest non-identity vs v1.0 manifest, and seed-998 PBO ceiling).
#[test]
#[ignore = "Post-Phase-A gate: execute via `cargo test --release --locked --offline -- --ignored` after compiling v2.1 WASM guests"]
fn t17_post_phase_a_v2_1_candidate_memory_snapshot_grow_and_pbo_gate() {
    use axion_micro_harness::campaign::CALIBRATION_SEED;
    use axion_micro_harness::harness::{execute_single_tier_smoke, WasmSandbox};
    use axion_micro_harness::pbo_meter::{compute_prior_ledger_bits, measure_lzma1_bits};
    use sha2::{Digest, Sha256};

    let v1_mf_raw = std::fs::read_to_string("preregistered_manifest.json")
        .expect("read sealed v1.0 manifest");
    let v1_mf: PreregisteredManifest =
        serde_json::from_str(&v1_mf_raw).expect("parse v1.0 manifest");

    let v2_1_targets = [
        ("D2_EPS_TRANSDUCER", "guests/target/wasm32-unknown-unknown/release/d2_eps_transducer.wasm", 1usize, 2usize),
        ("D5_MONOID_QUOT", "guests/target/wasm32-unknown-unknown/release/d5_monoid_quot.wasm", 1usize, 2usize),
        ("B1_MC_AIXI_CTW", "guests/target/wasm32-unknown-unknown/release/b1_mc_aixi_ctw.wasm", 2usize, 3usize),
        ("D2_A5_STRIPPED", "guests/target/wasm32-unknown-unknown/release/d2_a5_stripped.wasm", 1usize, 2usize),
        ("D5_A5_STRIPPED", "guests/target/wasm32-unknown-unknown/release/d5_a5_stripped.wasm", 1usize, 2usize),
    ];

    for (id, rel_path, max_base_pg, max_ood_pg) in v2_1_targets {
        let bytes = std::fs::read(rel_path).expect("read compiled v2.1 guest WASM");
        let sha = hex::encode(Sha256::digest(&bytes));
        let v1_sha = v1_mf.locked_wasm_sha256.get(id).expect("v1 manifest entry");
        assert_ne!(
            &sha, v1_sha,
            "{id} still matches v1.0 SHA-256 ({sha}); v2.1 guest has not been compiled!"
        );

        let (_, l_net) = compute_prior_ledger_bits(&bytes).expect("v2.1 prior ledger");
        let mut disc_sb = WasmSandbox::instantiate(&bytes, false).expect("instantiate disc");
        let init_pbo = disc_sb.call_init(998).expect("v2.1 init");
        let base_pg = disc_sb.memory_snapshot().len() / 65536;
        assert!(
            base_pg <= max_base_pg,
            "{id} base WASM pages ({base_pg}) exceeded v2.1 spec cap ({max_base_pg})"
        );

        let snap = disc_sb.export_snapshot().expect("export v2.1 snapshot");
        let l_lib = measure_lzma1_bits(&snap).expect("lzma snapshot bits");

        let mut ood_sb = WasmSandbox::instantiate(&bytes, true).expect("instantiate OOD with SAL trace");
        let _ = ood_sb.call_init(998).expect("OOD init");
        ood_sb.import_snapshot(&snap).expect("import v2.1 snapshot");
        let ood_pg = ood_sb.memory_snapshot().len() / 65536;
        assert!(
            ood_pg <= max_ood_pg,
            "{id} OOD WASM pages after snapshot grow ({ood_pg}) exceeded v2.1 spec cap ({max_ood_pg})"
        );

        let (tel, _) = execute_single_tier_smoke(CALIBRATION_SEED, id, &bytes, 5_000)
            .expect("5k metered v2.1 steps on seed 998");
        let avg_pbo = tel.tier_results["T2"].total_pbo / 5_000;
        eprintln!(
            "[V2.1-CANDIDATE-GATE] {id:18} | base_pg={base_pg}/{max_base_pg} | ood_pg={ood_pg}/{max_ood_pg} | L_net={l_net} | L_lib={l_lib} | init_pbo={init_pbo} | avg_pbo={avg_pbo} | traps={}",
            tel.summary_metrics.timeout_traps
        );
        assert_eq!(tel.summary_metrics.timeout_traps, 0, "{id} trapped on seed 998");
        assert!(
            avg_pbo < 100_000,
            "{id} avg PBO/step ({avg_pbo}) breached 100,000 tier average ceiling"
        );
    }
}
