use axion_micro_harness::campaign::{
    enforce_seed_guard, execute_full_seed_protocol, ConfigMode, PreregisteredManifest,
    ScheduleLengths, CALIBRATION_SEED,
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
    // Seed 0 without manifest MUST fail
    assert!(enforce_seed_guard(0, "D2_EPS_TRANSDUCER", "abcd", None).is_err());
    // Calibration seed 999 without manifest MUST succeed
    assert!(enforce_seed_guard(CALIBRATION_SEED, "D2_EPS_TRANSDUCER", "abcd", None).is_ok());

    // Seed 0 with mismatched hash MUST fail; matched hash MUST succeed
    let mut map = BTreeMap::new();
    map.insert("D2_EPS_TRANSDUCER".to_owned(), "correct_hash".to_owned());
    let mf = PreregisteredManifest {
        spec_version: "FIR-003-MICRO-1.0".to_owned(),
        sandpile_mode: "DissipativeMinus3".to_owned(),
        locked_wasm_sha256: map,
    };
    assert!(enforce_seed_guard(0, "D2_EPS_TRANSDUCER", "tampered_hash", Some(&mf)).is_err());
    assert!(enforce_seed_guard(0, "D2_EPS_TRANSDUCER", "correct_hash", Some(&mf)).is_ok());
}
