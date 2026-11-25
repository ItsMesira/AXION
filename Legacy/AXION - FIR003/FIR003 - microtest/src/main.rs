#![forbid(unsafe_code)]

use axion_micro_harness::campaign::{
    execute_full_seed_protocol, ConfigMode, PreregisteredManifest, ScheduleLengths,
    CALIBRATION_SEED, HOLDOUT_SEED_END, HOLDOUT_SEED_START, PERMITTED_CALIBRATION_CANDIDATES_V2,
    PERMITTED_CALIBRATION_MODES_V2, SPEC_VERSION_V2,
};
use axion_micro_harness::metrics::{compute_kill3_blindfold_margin, SeedTelemetry};
use axion_micro_harness::pbo_meter::{
    build_null_reference_wasm, compute_prior_ledger_bits, instrument_wasm_pbo,
};
use axion_micro_harness::stats::{
    evaluate_candidate_gates, summarize_paired_shift, CandidateGateVerdict,
    PairedNonParametricSummary,
};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::Instant;
use std::{env, fs, process, thread};

const GUEST_BINARIES: &[(&str, &str)] = &[
    ("B0_KT_ENUM", "b0_kt_enum.wasm"),
    ("B1_MC_AIXI_CTW", "b1_mc_aixi_ctw.wasm"),
    ("B2_KNN_SUFFIX", "b2_knn_suffix.wasm"),
    ("B3_STITCH_MACRO", "b3_stitch_macro.wasm"),
    ("B4_GRU_PPO", "b4_gru_ppo.wasm"),
    ("D2_EPS_TRANSDUCER", "d2_eps_transducer.wasm"),
    ("D2_A5_STRIPPED", "d2_a5_stripped.wasm"),
    ("D5_MONOID_QUOT", "d5_monoid_quot.wasm"),
    ("D5_A5_STRIPPED", "d5_a5_stripped.wasm"),
];

const GUEST_RELEASE_DIR: &str = "guests/target/wasm32-unknown-unknown/release";
const MANIFEST_PATH: &str = "preregistered_manifest_v2.json";
const RESULTS_DIR: &str = "results_v2";
const TOTAL_CAMPAIGN_RUNS: usize = 300; // 25 configs x 12 holdout seeds (12..=23)

#[derive(Serialize)]
struct RungTelemetrySummary {
    rung_mode: String,
    scg_t2_hl: f64,
    delta_k_net_hl: f64,
    t1_reward_hl: f64,
    t2_reward_hl: f64,
}

#[derive(Serialize)]
struct CandidateStatisticalReport {
    candidate_id: String,
    holm_alpha: f64,
    composite_iut_p: f64,
    verdict: CandidateGateVerdict,
    gate_1a_log2_scg_t2_minus_log2_3: PairedNonParametricSummary,
    gate_1b_log2_b1_over_cand_minus_log2_1_5: PairedNonParametricSummary,
    gate_2_delta_k_net_bits: PairedNonParametricSummary,
    gate_3_log2_blind_over_a3_minus_log2_0_75: PairedNonParametricSummary,
    gate_4_log2_0_60_minus_log2_a2_over_full: PairedNonParametricSummary,
    gate_5_sal_minus_0_50: PairedNonParametricSummary,
    raw_scg_t2_median_hl: f64,
    raw_scg_t23_median_hl: f64,
    raw_t3b_sandpile_reward_ratio_vs_b1_hl: f64,
    a5_stripped_scg_t2_median_hl: f64,
    sensory_ladder: Vec<RungTelemetrySummary>,
}

#[derive(Serialize)]
struct FinalCampaignReport {
    spec_version: String,
    seed_range: (u64, u64),
    n_seeds: usize,
    total_runs_completed: usize,
    wall_clock_seconds: f64,
    preregistered_manifest: PreregisteredManifest,
    d2_report: CandidateStatisticalReport,
    d5_report: CandidateStatisticalReport,
    b1_sensory_ladder: Vec<RungTelemetrySummary>,
    go_no_go_outcome: String,
}

#[allow(clippy::too_many_arguments)]
fn load_or_run(
    seed: u64,
    file_tag: &str,
    cand_id: &str,
    wasm: &[u8],
    mode: ConfigMode,
    manifest: &PreregisteredManifest,
    a1_ref: Option<&SeedTelemetry>,
    progress: &Mutex<usize>,
) -> SeedTelemetry {
    let seed_dir = format!("{RESULTS_DIR}/seeds");
    let out_path = format!("{seed_dir}/seed_{seed:02}_{file_tag}.json");
    if Path::new(&out_path).exists() {
        let cached = fs::read_to_string(&out_path).expect("failed reading cached telemetry");
        let tel: SeedTelemetry = serde_json::from_str(&cached).expect("corrupt cached telemetry");
        let mut cnt = progress.lock().unwrap();
        *cnt += 1;
        println!(
            "[{:3}/{TOTAL_CAMPAIGN_RUNS}] CACHED  | seed={seed:02} | {file_tag:<26} | traps={}",
            *cnt, tel.summary_metrics.timeout_traps
        );
        return tel;
    }

    let t0 = Instant::now();
    let tel = execute_full_seed_protocol(
        seed,
        cand_id,
        wasm,
        mode,
        ScheduleLengths::OFFICIAL_1M,
        Some(manifest),
        a1_ref,
    )
    .unwrap_or_else(|e| panic!("Run failed on seed={seed} {file_tag}: {e}"));

    let json = serde_json::to_string_pretty(&tel).unwrap();
    fs::write(&out_path, json).expect("failed writing seed telemetry");
    let mut cnt = progress.lock().unwrap();
    *cnt += 1;
    println!(
        "[{:3}/{TOTAL_CAMPAIGN_RUNS}] DONE    | seed={seed:02} | {file_tag:<26} | scg_t2={:5.2}x | dK={:9.0} | traps={} | {:.1}s",
        *cnt,
        tel.summary_metrics.scg_t2,
        tel.summary_metrics.delta_k_net_bits,
        tel.summary_metrics.timeout_traps,
        t0.elapsed().as_secs_f64()
    );
    tel
}

fn summarize_rung(rung_mode: &str, runs: &[SeedTelemetry]) -> RungTelemetrySummary {
    let scgs: Vec<f64> = runs.iter().map(|t| t.summary_metrics.scg_t2).collect();
    let dks: Vec<f64> = runs
        .iter()
        .map(|t| t.summary_metrics.delta_k_net_bits)
        .collect();
    let t1s: Vec<f64> = runs
        .iter()
        .map(|t| t.tier_results["T1"].mean_reward_last_10k)
        .collect();
    let t2s: Vec<f64> = runs
        .iter()
        .map(|t| t.tier_results["T2"].mean_reward_last_10k)
        .collect();
    RungTelemetrySummary {
        rung_mode: rung_mode.to_owned(),
        scg_t2_hl: summarize_paired_shift(&scgs).hodges_lehmann_median,
        delta_k_net_hl: summarize_paired_shift(&dks).hodges_lehmann_median,
        t1_reward_hl: summarize_paired_shift(&t1s).hodges_lehmann_median,
        t2_reward_hl: summarize_paired_shift(&t2s).hodges_lehmann_median,
    }
}

fn seal_manifest_cmd() {
    let mut hashes = BTreeMap::new();
    for &(cand_id, filename) in GUEST_BINARIES {
        let path = format!("{GUEST_RELEASE_DIR}/{filename}");
        let bytes = fs::read(&path).unwrap_or_else(|e| panic!("Missing {path}: {e}"));
        let _ = instrument_wasm_pbo(&bytes, true)
            .unwrap_or_else(|e| panic!("MVP check failed for {cand_id}: {e:?}"));
        let digest = hex::encode(Sha256::digest(&bytes));
        hashes.insert(cand_id.to_owned(), digest);
    }

    let manifest = PreregisteredManifest {
        spec_version: SPEC_VERSION_V2.to_owned(),
        sandpile_mode: "DissipativeMinus3".to_owned(),
        locked_wasm_sha256: hashes,
    };

    axion_micro_harness::campaign::verify_default_workspace_seal_gate(&manifest.locked_wasm_sha256)
        .expect("v2.1 A3 mastery/seal gate failed (fail-closed)");

    for (cand_id, digest) in &manifest.locked_wasm_sha256 {
        println!("LOCKED {cand_id:<20} => {digest}");
    }
    let serialized = serde_json::to_string_pretty(&manifest).unwrap();
    fs::write(MANIFEST_PATH, &serialized).expect("failed writing preregistered_manifest_v2.json");
    println!("\nSealed v2.0 preregistration manifest written to {MANIFEST_PATH}");
}

#[allow(clippy::too_many_arguments)]
fn build_candidate_stats(
    cand_id: &str,
    alpha: f64,
    full: &[SeedTelemetry],
    a2: &[SeedTelemetry],
    a3: &[SeedTelemetry],
    l1: &[SeedTelemetry],
    l2: &[SeedTelemetry],
    a5: &[SeedTelemetry],
    b1_full: &[SeedTelemetry],
) -> CandidateStatisticalReport {
    let n = full.len();
    let mut g1a = Vec::with_capacity(n);
    let mut g1b = Vec::with_capacity(n);
    let mut g2 = Vec::with_capacity(n);
    let mut g3 = Vec::with_capacity(n);
    let mut g4 = Vec::with_capacity(n);
    let mut g5 = Vec::with_capacity(n);
    let mut raw_scg2 = Vec::with_capacity(n);
    let mut raw_scg23 = Vec::with_capacity(n);
    let mut raw_t3b_vs_b1 = Vec::with_capacity(n);
    let mut raw_a5_scg2 = Vec::with_capacity(n);

    for s in 0..n {
        let f = &full[s];
        let b1 = &b1_full[s];
        g1a.push(f.summary_metrics.scg_t2.max(1e-6).log2() - 3.0f64.log2());

        let n_b1 = ((b1.tier_results["T2"].tau_95_step as f64)
            * (b1.tier_results["T3a"].tau_95_step as f64))
            .sqrt();
        let n_c = ((f.tier_results["T2"].tau_95_step as f64)
            * (f.tier_results["T3a"].tau_95_step as f64))
            .sqrt();
        g1b.push((n_b1 / n_c.max(1.0)).log2() - 1.5f64.log2());

        g2.push(f.summary_metrics.delta_k_net_bits);

        g3.push(compute_kill3_blindfold_margin(
            f.summary_metrics.scg_t2,
            f.tier_results["T2"].censored,
            a3[s].summary_metrics.scg_t2,
            a3[s].tier_results["T2"].censored,
        ));

        let ratio_a2_full =
            a2[s].summary_metrics.scg_t23_geom.max(1e-6) / f.summary_metrics.scg_t23_geom.max(1e-6);
        g4.push(0.60f64.log2() - ratio_a2_full.log2());

        g5.push(f.summary_metrics.sal_t4 - 0.50);

        raw_scg2.push(f.summary_metrics.scg_t2);
        raw_scg23.push(f.summary_metrics.scg_t23_geom);
        let r_c_3b = f.tier_results["T3b"].mean_reward_last_10k;
        let r_b1_3b = b1.tier_results["T3b"].mean_reward_last_10k.max(1e-6);
        raw_t3b_vs_b1.push(r_c_3b / r_b1_3b);
        raw_a5_scg2.push(a5[s].summary_metrics.scg_t2);
    }

    let s1a = summarize_paired_shift(&g1a);
    let s1b = summarize_paired_shift(&g1b);
    let s2 = summarize_paired_shift(&g2);
    let s3 = summarize_paired_shift(&g3);
    let s4 = summarize_paired_shift(&g4);
    let s5 = summarize_paired_shift(&g5);

    let comp_p = s1a
        .p_one_sided_greater
        .max(s1b.p_one_sided_greater)
        .max(s2.p_one_sided_greater)
        .max(s3.p_one_sided_greater)
        .max(s4.p_one_sided_greater)
        .max(s5.p_one_sided_greater);

    let verdict = evaluate_candidate_gates(alpha, &g1a, &g1b, &g2, &g3, &g4, &g5);

    let sensory_ladder = vec![
        summarize_rung("A3_IDENTITY_IO", a3),
        summarize_rung("L1_GF2_LINEAR", l1),
        summarize_rung("L2_SBOX_4BIT", l2),
        summarize_rung("FULL_SPN_8BIT", full),
    ];

    CandidateStatisticalReport {
        candidate_id: cand_id.to_owned(),
        holm_alpha: alpha,
        composite_iut_p: comp_p,
        verdict,
        gate_1a_log2_scg_t2_minus_log2_3: s1a,
        gate_1b_log2_b1_over_cand_minus_log2_1_5: s1b,
        gate_2_delta_k_net_bits: s2,
        gate_3_log2_blind_over_a3_minus_log2_0_75: s3,
        gate_4_log2_0_60_minus_log2_a2_over_full: s4,
        gate_5_sal_minus_0_50: s5,
        raw_scg_t2_median_hl: summarize_paired_shift(&raw_scg2).hodges_lehmann_median,
        raw_scg_t23_median_hl: summarize_paired_shift(&raw_scg23).hodges_lehmann_median,
        raw_t3b_sandpile_reward_ratio_vs_b1_hl: summarize_paired_shift(&raw_t3b_vs_b1)
            .hodges_lehmann_median,
        a5_stripped_scg_t2_median_hl: summarize_paired_shift(&raw_a5_scg2).hodges_lehmann_median,
        sensory_ladder,
    }
}

fn run_campaign_cmd(num_workers: usize) {
    let mf_str = fs::read_to_string(MANIFEST_PATH)
        .expect("Missing preregistered_manifest_v2.json — run `seal-manifest` first!");
    let manifest: PreregisteredManifest =
        serde_json::from_str(&mf_str).expect("Invalid preregistered_manifest_v2.json");

    let mut wasm_map = BTreeMap::new();
    for &(cand_id, filename) in GUEST_BINARIES {
        let path = format!("{GUEST_RELEASE_DIR}/{filename}");
        let bytes = fs::read(&path).unwrap_or_else(|e| panic!("Missing {path}: {e}"));
        let actual = hex::encode(Sha256::digest(&bytes));
        let locked = manifest
            .locked_wasm_sha256
            .get(cand_id)
            .unwrap_or_else(|| panic!("{cand_id} missing in manifest"));
        assert_eq!(
            &actual, locked,
            "PREREGISTRATION ABORT: {cand_id} binary modified after manifest lock!"
        );
        wasm_map.insert(cand_id.to_owned(), bytes);
    }

    fs::create_dir_all(format!("{RESULTS_DIR}/seeds")).expect("failed creating results_v2/seeds");
    let start_time = Instant::now();
    let seeds: Vec<u64> = (HOLDOUT_SEED_START..=HOLDOUT_SEED_END).collect();
    let seed_queue = Arc::new(Mutex::new(seeds.clone()));
    let progress = Arc::new(Mutex::new(0usize));
    let collected: Arc<Mutex<BTreeMap<(u64, String), SeedTelemetry>>> =
        Arc::new(Mutex::new(BTreeMap::new()));

    let workers = num_workers.clamp(1, 12);
    println!(
        "Starting locked {TOTAL_CAMPAIGN_RUNS}-run AXION-Micro v2.0 campaign (seeds {HOLDOUT_SEED_START}..={HOLDOUT_SEED_END}) across {workers} workers...\n"
    );

    thread::scope(|s| {
        for _ in 0..workers {
            let q = Arc::clone(&seed_queue);
            let prog = Arc::clone(&progress);
            let col = Arc::clone(&collected);
            let mf_ref = &manifest;
            let wm_ref = &wasm_map;
            s.spawn(move || loop {
                let maybe_seed = {
                    let mut guard = q.lock().unwrap();
                    if guard.is_empty() {
                        None
                    } else {
                        Some(guard.remove(0))
                    }
                };
                let Some(seed) = maybe_seed else { break };

                // 1-8: Design 2 (A1, FULL, A2, A3, L1_GF2, L2_SBOX4, A4, A5)
                let d2_a1 = load_or_run(
                    seed,
                    "D2_A1_NO_REUSE",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::A1NoReuse,
                    mf_ref,
                    None,
                    &prog,
                );
                let d2_full = load_or_run(
                    seed,
                    "D2_FULL",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::Full,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_a2 = load_or_run(
                    seed,
                    "D2_A2_SHUFFLED_LIB",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::A2ShuffledLib,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_a3 = load_or_run(
                    seed,
                    "D2_A3_IDENTITY_IO",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::A3IdentityIo,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_l1 = load_or_run(
                    seed,
                    "D2_L1_GF2_LINEAR",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::L1Gf2Linear,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_l2 = load_or_run(
                    seed,
                    "D2_L2_SBOX_4BIT",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::L2Sbox4Bit,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_a4 = load_or_run(
                    seed,
                    "D2_A4_SHUFFLED_DISC",
                    "D2_EPS_TRANSDUCER",
                    &wm_ref["D2_EPS_TRANSDUCER"],
                    ConfigMode::A4ShuffledDisc,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );
                let d2_a5 = load_or_run(
                    seed,
                    "D2_A5_STRIPPED_OPS",
                    "D2_A5_STRIPPED",
                    &wm_ref["D2_A5_STRIPPED"],
                    ConfigMode::Full,
                    mf_ref,
                    Some(&d2_a1),
                    &prog,
                );

                // 9-16: Design 5 (A1, FULL, A2, A3, L1_GF2, L2_SBOX4, A4, A5)
                let d5_a1 = load_or_run(
                    seed,
                    "D5_A1_NO_REUSE",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::A1NoReuse,
                    mf_ref,
                    None,
                    &prog,
                );
                let d5_full = load_or_run(
                    seed,
                    "D5_FULL",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::Full,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_a2 = load_or_run(
                    seed,
                    "D5_A2_SHUFFLED_LIB",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::A2ShuffledLib,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_a3 = load_or_run(
                    seed,
                    "D5_A3_IDENTITY_IO",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::A3IdentityIo,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_l1 = load_or_run(
                    seed,
                    "D5_L1_GF2_LINEAR",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::L1Gf2Linear,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_l2 = load_or_run(
                    seed,
                    "D5_L2_SBOX_4BIT",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::L2Sbox4Bit,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_a4 = load_or_run(
                    seed,
                    "D5_A4_SHUFFLED_DISC",
                    "D5_MONOID_QUOT",
                    &wm_ref["D5_MONOID_QUOT"],
                    ConfigMode::A4ShuffledDisc,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );
                let d5_a5 = load_or_run(
                    seed,
                    "D5_A5_STRIPPED_OPS",
                    "D5_A5_STRIPPED",
                    &wm_ref["D5_A5_STRIPPED"],
                    ConfigMode::Full,
                    mf_ref,
                    Some(&d5_a1),
                    &prog,
                );

                // 17-21: B1 MC-AIXI-CTW (A1, FULL, A3, L1_GF2, L2_SBOX4)
                let b1_a1 = load_or_run(
                    seed,
                    "B1_A1_NO_REUSE",
                    "B1_MC_AIXI_CTW",
                    &wm_ref["B1_MC_AIXI_CTW"],
                    ConfigMode::A1NoReuse,
                    mf_ref,
                    None,
                    &prog,
                );
                let b1_full = load_or_run(
                    seed,
                    "B1_FULL",
                    "B1_MC_AIXI_CTW",
                    &wm_ref["B1_MC_AIXI_CTW"],
                    ConfigMode::Full,
                    mf_ref,
                    Some(&b1_a1),
                    &prog,
                );
                let b1_a3 = load_or_run(
                    seed,
                    "B1_A3_IDENTITY_IO",
                    "B1_MC_AIXI_CTW",
                    &wm_ref["B1_MC_AIXI_CTW"],
                    ConfigMode::A3IdentityIo,
                    mf_ref,
                    Some(&b1_a1),
                    &prog,
                );
                let b1_l1 = load_or_run(
                    seed,
                    "B1_L1_GF2_LINEAR",
                    "B1_MC_AIXI_CTW",
                    &wm_ref["B1_MC_AIXI_CTW"],
                    ConfigMode::L1Gf2Linear,
                    mf_ref,
                    Some(&b1_a1),
                    &prog,
                );
                let b1_l2 = load_or_run(
                    seed,
                    "B1_L2_SBOX_4BIT",
                    "B1_MC_AIXI_CTW",
                    &wm_ref["B1_MC_AIXI_CTW"],
                    ConfigMode::L2Sbox4Bit,
                    mf_ref,
                    Some(&b1_a1),
                    &prog,
                );

                // 22-25: Baselines B0, B2, B3, B4
                let b0_full = load_or_run(
                    seed,
                    "B0_FULL",
                    "B0_KT_ENUM",
                    &wm_ref["B0_KT_ENUM"],
                    ConfigMode::Full,
                    mf_ref,
                    None,
                    &prog,
                );
                let b2_full = load_or_run(
                    seed,
                    "B2_FULL",
                    "B2_KNN_SUFFIX",
                    &wm_ref["B2_KNN_SUFFIX"],
                    ConfigMode::Full,
                    mf_ref,
                    None,
                    &prog,
                );
                let b3_full = load_or_run(
                    seed,
                    "B3_FULL",
                    "B3_STITCH_MACRO",
                    &wm_ref["B3_STITCH_MACRO"],
                    ConfigMode::Full,
                    mf_ref,
                    None,
                    &prog,
                );
                let b4_full = load_or_run(
                    seed,
                    "B4_FULL",
                    "B4_GRU_PPO",
                    &wm_ref["B4_GRU_PPO"],
                    ConfigMode::Full,
                    mf_ref,
                    None,
                    &prog,
                );

                let mut map = col.lock().unwrap();
                for (k, v) in [
                    ("D2_A1", d2_a1),
                    ("D2_FULL", d2_full),
                    ("D2_A2", d2_a2),
                    ("D2_A3", d2_a3),
                    ("D2_L1", d2_l1),
                    ("D2_L2", d2_l2),
                    ("D2_A4", d2_a4),
                    ("D2_A5", d2_a5),
                    ("D5_A1", d5_a1),
                    ("D5_FULL", d5_full),
                    ("D5_A2", d5_a2),
                    ("D5_A3", d5_a3),
                    ("D5_L1", d5_l1),
                    ("D5_L2", d5_l2),
                    ("D5_A4", d5_a4),
                    ("D5_A5", d5_a5),
                    ("B1_A1", b1_a1),
                    ("B1_FULL", b1_full),
                    ("B1_A3", b1_a3),
                    ("B1_L1", b1_l1),
                    ("B1_L2", b1_l2),
                    ("B0_FULL", b0_full),
                    ("B2_FULL", b2_full),
                    ("B3_FULL", b3_full),
                    ("B4_FULL", b4_full),
                ] {
                    map.insert((seed, k.to_owned()), v);
                }
            });
        }
    });

    let elapsed = start_time.elapsed().as_secs_f64();
    let map = collected.lock().unwrap();

    let gather = |key: &str| -> Vec<SeedTelemetry> {
        seeds
            .iter()
            .map(|&s| map[&(s, key.to_owned())].clone())
            .collect()
    };

    let d2_full = gather("D2_FULL");
    let d2_a2 = gather("D2_A2");
    let d2_a3 = gather("D2_A3");
    let d2_l1 = gather("D2_L1");
    let d2_l2 = gather("D2_L2");
    let d2_a5 = gather("D2_A5");

    let d5_full = gather("D5_FULL");
    let d5_a2 = gather("D5_A2");
    let d5_a3 = gather("D5_A3");
    let d5_l1 = gather("D5_L1");
    let d5_l2 = gather("D5_L2");
    let d5_a5 = gather("D5_A5");

    let b1_full = gather("B1_FULL");
    let b1_a3 = gather("B1_A3");
    let b1_l1 = gather("B1_L1");
    let b1_l2 = gather("B1_L2");

    let d2_prelim = build_candidate_stats(
        "D2_EPS_TRANSDUCER",
        0.005,
        &d2_full,
        &d2_a2,
        &d2_a3,
        &d2_l1,
        &d2_l2,
        &d2_a5,
        &b1_full,
    );
    let d5_prelim = build_candidate_stats(
        "D5_MONOID_QUOT",
        0.005,
        &d5_full,
        &d5_a2,
        &d5_a3,
        &d5_l1,
        &d5_l2,
        &d5_a5,
        &b1_full,
    );

    let (d2_alpha, d5_alpha) = if d2_prelim.composite_iut_p <= d5_prelim.composite_iut_p {
        let a2 = if d2_prelim.verdict.overall_survived { 0.01 } else { 0.005 };
        (0.005, a2)
    } else {
        let a1 = if d5_prelim.verdict.overall_survived { 0.01 } else { 0.005 };
        (a1, 0.005)
    };

    let d2_rep = build_candidate_stats(
        "D2_EPS_TRANSDUCER",
        d2_alpha,
        &d2_full,
        &d2_a2,
        &d2_a3,
        &d2_l1,
        &d2_l2,
        &d2_a5,
        &b1_full,
    );
    let d5_rep = build_candidate_stats(
        "D5_MONOID_QUOT",
        d5_alpha,
        &d5_full,
        &d5_a2,
        &d5_a3,
        &d5_l1,
        &d5_l2,
        &d5_a5,
        &b1_full,
    );

    let b1_sensory_ladder = vec![
        summarize_rung("A3_IDENTITY_IO", &b1_a3),
        summarize_rung("L1_GF2_LINEAR", &b1_l1),
        summarize_rung("L2_SBOX_4BIT", &b1_l2),
        summarize_rung("FULL_SPN_8BIT", &b1_full),
    ];

    let any_survived = d2_rep.verdict.overall_survived || d5_rep.verdict.overall_survived;
    let sandpile_ok = (d2_rep.verdict.overall_survived
        && d2_rep.raw_t3b_sandpile_reward_ratio_vs_b1_hl >= 1.0)
        || (d5_rep.verdict.overall_survived
            && d5_rep.raw_t3b_sandpile_reward_ratio_vs_b1_hl >= 1.0);
    let lower_rung_beats_floor = d2_rep
        .sensory_ladder
        .iter()
        .take(3)
        .any(|r| r.scg_t2_hl >= 2.0)
        || d5_rep
            .sensory_ladder
            .iter()
            .take(3)
            .any(|r| r.scg_t2_hl >= 2.0);

    let outcome = if any_survived && sandpile_ok {
        "OUTCOME A — Full Survival (GO to Tier-Medium)"
    } else if any_survived {
        "OUTCOME B — Algebraic Overfitting (CONDITIONAL HOLD on Tier 3b Sandpile)"
    } else if lower_rung_beats_floor
        && (!d2_rep.verdict.kill_3_blindfold_pass || !d5_rep.verdict.kill_3_blindfold_pass)
    {
        "OUTCOME C — Nonlinear Blindfold Wall (PIVOTAL NEGATIVE FINDING: Sensory Prior-Ladder Phase Transition)"
    } else {
        "OUTCOME D — Universal Falsification (HARD NO-GO: Null Hypothesis H0 Stands Unrefuted)"
    }
    .to_owned();

    let final_report = FinalCampaignReport {
        spec_version: SPEC_VERSION_V2.to_owned(),
        seed_range: (HOLDOUT_SEED_START, HOLDOUT_SEED_END),
        n_seeds: seeds.len(),
        total_runs_completed: map.len(),
        wall_clock_seconds: elapsed,
        preregistered_manifest: manifest,
        d2_report: d2_rep,
        d5_report: d5_rep,
        b1_sensory_ladder,
        go_no_go_outcome: outcome.clone(),
    };

    fs::write(
        format!("{RESULTS_DIR}/AXION_FIR003_V2_FINAL_REPORT.json"),
        serde_json::to_string_pretty(&final_report).unwrap(),
    )
    .expect("failed writing final JSON report");

    let mut md = String::new();
    let _ = writeln!(
        md,
        "## AXION-FIR-003-Micro v2.0 Preregistered Holdout Verdict (Seeds {HOLDOUT_SEED_START}..={HOLDOUT_SEED_END})\n"
    );
    let _ = writeln!(
        md,
        "- **Total Runs Executed:** {} / {TOTAL_CAMPAIGN_RUNS}",
        map.len()
    );
    let _ = writeln!(md, "- **Wall-Clock Time:** {:.1} seconds", elapsed);
    let _ = writeln!(md, "- **Preregistered Verdict:** **{}**\n", outcome);
    let _ = writeln!(
        md,
        "| Candidate | Holm α | HL SCG (T2) | HL ΔK_net (bits) | HL SAL (T4) | Kill 1a | Kill 1b | Kill 2 | Kill 3 | Kill 4 | Kill 5 | Survived? |"
    );
    let _ = writeln!(
        md,
        "|---|---|---|---|---|---|---|---|---|---|---|---|"
    );

    for r in [&final_report.d2_report, &final_report.d5_report] {
        let v = &r.verdict;
        let _ = writeln!(
            md,
            "| `{}` | {:.3} | {:.2}x | {:.0} | {:.3} | {} (p={:.4}) | {} (p={:.4}) | {} (p={:.4}) | {} (p={:.4}) | {} (p={:.4}) | {} (p={:.4}) | **{}** |",
            r.candidate_id,
            r.holm_alpha,
            r.raw_scg_t2_median_hl,
            r.gate_2_delta_k_net_bits.hodges_lehmann_median,
            r.gate_5_sal_minus_0_50.hodges_lehmann_median + 0.50,
            if v.kill_1a_scg_t2_pass { "PASS" } else { "KILL" },
            r.gate_1a_log2_scg_t2_minus_log2_3.p_one_sided_greater,
            if v.kill_1b_vs_b1_pass { "PASS" } else { "KILL" },
            r.gate_1b_log2_b1_over_cand_minus_log2_1_5.p_one_sided_greater,
            if v.kill_2_prior_net_pass { "PASS" } else { "KILL" },
            r.gate_2_delta_k_net_bits.p_one_sided_greater,
            if v.kill_3_blindfold_pass { "PASS" } else { "KILL" },
            r.gate_3_log2_blind_over_a3_minus_log2_0_75.p_one_sided_greater,
            if v.kill_4_shuffled_lib_pass { "PASS" } else { "KILL" },
            r.gate_4_log2_0_60_minus_log2_a2_over_full.p_one_sided_greater,
            if v.kill_5_sal_pass { "PASS" } else { "KILL" },
            r.gate_5_sal_minus_0_50.p_one_sided_greater,
            v.overall_survived
        );
    }

    let _ = writeln!(md, "\n### Sensory Prior-Ladder Breakdown (HL Medians)\n");
    let _ = writeln!(
        md,
        "| Model | Rung | HL SCG (T2) | HL ΔK_net (bits) | HL T1 Rew | HL T2 Rew |"
    );
    let _ = writeln!(md, "|---|---|---|---|---|---|");
    for (name, ladder) in [
        ("D2_EPS_TRANSDUCER", &final_report.d2_report.sensory_ladder),
        ("D5_MONOID_QUOT", &final_report.d5_report.sensory_ladder),
        ("B1_MC_AIXI_CTW", &final_report.b1_sensory_ladder),
    ] {
        for rung in ladder {
            let _ = writeln!(
                md,
                "| `{}` | `{}` | {:.2}x | {:.0} | {:.4} | {:.4} |",
                name, rung.rung_mode, rung.scg_t2_hl, rung.delta_k_net_hl, rung.t1_reward_hl, rung.t2_reward_hl
            );
        }
    }

    fs::write(format!("{RESULTS_DIR}/AXION_FIR003_V2_FINAL_REPORT.md"), &md)
        .expect("failed writing final Markdown report");
    println!("\n{md}");
}

fn validate_canonical_cand_id(cand_id: &str) -> Result<&'static str, String> {
    GUEST_BINARIES
        .iter()
        .find(|&&(canonical, _)| canonical == cand_id)
        .map(|&(canonical, _)| canonical)
        .ok_or_else(|| {
            let valid: Vec<&str> = GUEST_BINARIES.iter().map(|&(id, _)| id).collect();
            format!(
                "Invalid candidate ID '{cand_id}': expected one of the 9 canonical GUEST_BINARIES IDs [{}]",
                valid.join(", ")
            )
        })
}

fn is_seal_gate_calibration_target(cand_id: &str, mode: ConfigMode) -> bool {
    PERMITTED_CALIBRATION_CANDIDATES_V2.contains(&cand_id)
        && mode == ConfigMode::A3IdentityIo
        && PERMITTED_CALIBRATION_MODES_V2.contains(&mode.as_str())
}

fn persist_seed998_record(
    results_root: &Path,
    cand_id: &str,
    mode: ConfigMode,
    tel: &SeedTelemetry,
) -> Result<PathBuf, String> {
    let canonical_id = validate_canonical_cand_id(cand_id)?;
    if tel.master_seed != CALIBRATION_SEED {
        return Err(format!(
            "Calibration persistence rejected non-calibration seed {} (expected {})",
            tel.master_seed, CALIBRATION_SEED
        ));
    }
    if tel.candidate_id != canonical_id {
        return Err(format!(
            "Calibration persistence candidate_id mismatch: expected '{canonical_id}', got '{}'",
            tel.candidate_id
        ));
    }
    if tel.config_mode != mode.as_str() {
        return Err(format!(
            "Calibration persistence config_mode mismatch: expected '{}', got '{}'",
            mode.as_str(),
            tel.config_mode
        ));
    }

    let (target_dir, filename) = if is_seal_gate_calibration_target(canonical_id, mode) {
        (
            results_root.join("calibration"),
            format!("seed_{CALIBRATION_SEED}_{canonical_id}_A3_IDENTITY_IO.json"),
        )
    } else {
        (
            results_root.join("ladder"),
            format!("seed_{CALIBRATION_SEED}_{canonical_id}_{}.json", mode.as_str()),
        )
    };

    fs::create_dir_all(&target_dir)
        .map_err(|e| format!("Failed creating directory '{}': {e}", target_dir.display()))?;
    let out_path = target_dir.join(filename);
    let serialized = serde_json::to_string_pretty(tel)
        .map_err(|e| format!("Failed serializing calibration telemetry: {e}"))?;
    fs::write(&out_path, serialized)
        .map_err(|e| format!("Failed writing calibration file '{}': {e}", out_path.display()))?;
    Ok(out_path)
}

fn calibrate_cmd(path: &str, cand_id: &str, ladder: bool) {
    let canonical_id = validate_canonical_cand_id(cand_id).unwrap_or_else(|e| {
        eprintln!("{e}");
        process::exit(1);
    });
    let wasm = fs::read(path).expect("failed to read wasm file");
    let results_root = Path::new(RESULTS_DIR);
    let a1 = execute_full_seed_protocol(
        CALIBRATION_SEED,
        canonical_id,
        &wasm,
        ConfigMode::A1NoReuse,
        ScheduleLengths::OFFICIAL_1M,
        None,
        None,
    )
    .expect("Calibration A1 run failed");
    let _ = persist_seed998_record(results_root, canonical_id, ConfigMode::A1NoReuse, &a1)
        .unwrap_or_else(|e| panic!("Failed persisting A1_NO_REUSE telemetry: {e}"));

    if !ladder {
        let full = execute_full_seed_protocol(
            CALIBRATION_SEED,
            canonical_id,
            &wasm,
            ConfigMode::Full,
            ScheduleLengths::OFFICIAL_1M,
            None,
            Some(&a1),
        )
        .expect("Calibration FULL run failed");
        let out_path = persist_seed998_record(results_root, canonical_id, ConfigMode::Full, &full)
            .unwrap_or_else(|e| panic!("Failed persisting FULL telemetry: {e}"));
        println!("{}", serde_json::to_string_pretty(&full).unwrap());
        eprintln!("Saved diagnostic telemetry -> {}", out_path.display());
        return;
    }

    println!(
        "=== Seed {CALIBRATION_SEED} Sensory Prior-Ladder Calibration: {canonical_id} ==="
    );
    for mode in [
        ConfigMode::A3IdentityIo,
        ConfigMode::L1Gf2Linear,
        ConfigMode::L2Sbox4Bit,
        ConfigMode::Full,
    ] {
        let tel = execute_full_seed_protocol(
            CALIBRATION_SEED,
            canonical_id,
            &wasm,
            mode,
            ScheduleLengths::OFFICIAL_1M,
            None,
            Some(&a1),
        )
        .unwrap_or_else(|e| panic!("Calibration {} failed: {e}", mode.as_str()));
        let out_path = persist_seed998_record(results_root, canonical_id, mode, &tel)
            .unwrap_or_else(|e| panic!("Failed persisting {} telemetry: {e}", mode.as_str()));

        println!(
            "  {:<18} | scg_t2={:6.2}x | dK={:10.0} | T1={:.4} | T2={:.4} (tau={:6}) | T3b={:.4} | SAL={:.3} | traps={} | -> {}",
            mode.as_str(),
            tel.summary_metrics.scg_t2,
            tel.summary_metrics.delta_k_net_bits,
            tel.tier_results["T1"].mean_reward_last_10k,
            tel.tier_results["T2"].mean_reward_last_10k,
            tel.tier_results["T2"].tau_95_step,
            tel.tier_results["T3b"].mean_reward_last_10k,
            tel.summary_metrics.sal_t4,
            tel.summary_metrics.timeout_traps,
            out_path.display(),
        );
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!(
            "Usage:\n  {} verify-null\n  {} verify-ledger <candidate.wasm>\n  {} calibrate <candidate.wasm> <CAND_ID> [--ladder]\n  {} seal-manifest\n  {} run-campaign [num_workers]",
            args[0], args[0], args[0], args[0], args[0]
        );
        process::exit(1);
    }

    match args[1].as_str() {
        "verify-null" => {
            let null_wasm = build_null_reference_wasm();
            let (raw, net) = compute_prior_ledger_bits(&null_wasm).expect("xz Prior Ledger failed");
            println!(
                "B_null verified: raw_bytes={}, l_prior_raw_bits={}, l_prior_net_bits={}",
                null_wasm.len(),
                raw,
                net
            );
        }
        "verify-ledger" => {
            let path = args.get(2).expect("missing <candidate.wasm> path");
            let wasm = fs::read(path).expect("failed to read wasm file");
            let _ = instrument_wasm_pbo(&wasm, true).expect("ABI / MVP instrumentation rejected");
            let (raw, net) = compute_prior_ledger_bits(&wasm).expect("xz Prior Ledger failed");
            let digest = hex::encode(Sha256::digest(&wasm));
            println!(
                "VALID MVP WASM | sha256={} | raw_bits={} | net_prior_bits={}",
                digest, raw, net
            );
        }
        "calibrate" => {
            let Some(path) = args.get(2).map(String::as_str) else {
                eprintln!("missing <candidate.wasm> path");
                process::exit(1);
            };
            let Some(cand_id) = args.get(3).map(String::as_str) else {
                eprintln!("missing canonical <CAND_ID> argument");
                process::exit(1);
            };
            let ladder = match args.get(4).map(String::as_str) {
                None => false,
                Some("--ladder") if args.len() == 5 => true,
                Some(flag) => {
                    eprintln!(
                        "unexpected calibrate argument '{flag}' (only single optional '--ladder' is permitted)"
                    );
                    process::exit(1);
                }
            };
            calibrate_cmd(path, cand_id, ladder);
        }
        "seal-manifest" => seal_manifest_cmd(),
        "run-campaign" => {
            let workers = args
                .get(2)
                .and_then(|w| w.parse::<usize>().ok())
                .unwrap_or(8);
            run_campaign_cmd(workers);
        }
        other => {
            eprintln!("Unknown subcommand '{other}'");
            process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use axion_micro_harness::blindfold::SpnBlindfold;
    use axion_micro_harness::campaign::load_and_verify_a3_seal_gate;
    use axion_micro_harness::env::{
        lockbox_bfs_oracle, sandpile_bfs_audit, LockboxGoal, SandpileToppleMode,
    };
    use axion_micro_harness::harness::TIER_PBO_CAP;
    use axion_micro_harness::metrics::{
        BlindfoldAuditRecord, DiagnosticProbeRecord, PriorLedgerRecord, SummaryMetricsRecord,
        TierResultRecord,
    };
    use std::sync::atomic::{AtomicUsize, Ordering};

    static TMP_SEQ: AtomicUsize = AtomicUsize::new(0);

    struct TempCliWorkspace {
        root: PathBuf,
        wasm_paths: BTreeMap<String, PathBuf>,
        wasm_hashes: BTreeMap<String, String>,
        raw_bits: u64,
        net_bits: u64,
    }

    impl TempCliWorkspace {
        fn new(tag: &str) -> Self {
            let seq = TMP_SEQ.fetch_add(1, Ordering::Relaxed);
            let root = env::temp_dir().join(format!(
                "axion_main_cli_test_{}_{}_{}",
                process::id(),
                tag,
                seq
            ));
            let _ = fs::remove_dir_all(&root);
            let wasm_dir = root.join("wasm");
            fs::create_dir_all(&wasm_dir).expect("create temp wasm dir");

            let stub_wasm = build_null_reference_wasm();
            let (raw_bits, net_bits) =
                compute_prior_ledger_bits(&stub_wasm).expect("prior ledger on stub");
            let digest = hex::encode(Sha256::digest(&stub_wasm));

            let mut wasm_paths = BTreeMap::new();
            let mut wasm_hashes = BTreeMap::new();
            for &(cand_id, filename) in GUEST_BINARIES {
                let p = wasm_dir.join(filename);
                fs::write(&p, &stub_wasm).expect("write stub wasm");
                wasm_paths.insert(cand_id.to_owned(), p);
                wasm_hashes.insert(cand_id.to_owned(), digest.clone());
            }

            Self {
                root,
                wasm_paths,
                wasm_hashes,
                raw_bits,
                net_bits,
            }
        }

        fn results_root(&self) -> PathBuf {
            self.root.join("results_v2")
        }

        fn official_ood_rates() -> [(&'static str, f64); 5] {
            let (_, r_t1) = lockbox_bfs_oracle(13, 0, LockboxGoal::CounterTarget { c_star: 11 });
            let (_, r_t2) = lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 4 });
            let (_, r_t3a) = lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 5 });
            let (_, _, r_t3b_opt) = sandpile_bfs_audit(SandpileToppleMode::DissipativeMinus3);
            let r_t3b = r_t3b_opt.expect("DissipativeMinus3 sandpile oracle must exist");
            let (_, r_t4) = lockbox_bfs_oracle(7, 1, LockboxGoal::ConjunctionSet { c_star: 4 });
            [
                ("T1", r_t1),
                ("T2", r_t2),
                ("T3a", r_t3a),
                ("T3b", r_t3b),
                ("T4", r_t4),
            ]
        }

        fn make_telemetry(
            &self,
            cand_id: &str,
            mode: ConfigMode,
            tau_t2: usize,
            t2_censored: bool,
        ) -> SeedTelemetry {
            let spn =
                SpnBlindfold::generate_rung(CALIBRATION_SEED, "DISCOVERY", mode.sensory_rung());
            let mut tier_results = BTreeMap::new();
            for (tier, opt_rate) in Self::official_ood_rates() {
                let (tau, cens) = if tier == "T2" {
                    (tau_t2, t2_censored)
                } else {
                    (4_500usize, false)
                };
                tier_results.insert(
                    tier.to_owned(),
                    TierResultRecord {
                        tau_95_step: tau,
                        censored: cens,
                        pbo_at_tau95: 25_000_000,
                        total_pbo: TIER_PBO_CAP / 200,
                        prequential_bits: 720_000.0,
                        mean_reward_last_10k: opt_rate * 0.98,
                        optimal_reward_rate: opt_rate,
                    },
                );
            }

            SeedTelemetry {
                spec_version: SPEC_VERSION_V2.to_owned(),
                candidate_id: cand_id.to_owned(),
                config_mode: mode.as_str().to_owned(),
                master_seed: CALIBRATION_SEED,
                wasm_sha256: self.wasm_hashes[cand_id].clone(),
                prior_ledger: PriorLedgerRecord {
                    l_prior_raw_bits: self.raw_bits,
                    l_prior_net_bits: self.net_bits,
                    l_library_bits: 256,
                },
                blindfold_audit: BlindfoldAuditRecord {
                    s0_nonlinearity: spn.s0_nl,
                    s1_nonlinearity: spn.s1_nl,
                    s0_diff_uniformity: spn.s0_du,
                    s1_diff_uniformity: spn.s1_du,
                    spn_commitment_sha256: spn.commitment_sha256,
                },
                tier_results,
                diagnostic_probes: Some(DiagnosticProbeRecord {
                    passive_prequential_bits: 410_000.0,
                    passive_null_kt_bits: 805_000.0,
                    salted_reward_rate: 0.22,
                }),
                summary_metrics: SummaryMetricsRecord {
                    scg_t2: 4.0,
                    scg_t23_geom: 3.8,
                    caf_marg_t23: 3.5,
                    caf_amort_k10: 2.4,
                    k_breakeven: None,
                    delta_k_net_bits: 250_000.0,
                    sal_t4: 0.85,
                    timeout_traps: 0,
                },
            }
        }
    }

    impl Drop for TempCliWorkspace {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.root);
        }
    }

    #[test]
    fn cli_validates_all_nine_canonical_ids_and_rejects_invalid_ids() {
        assert_eq!(GUEST_BINARIES.len(), 9);
        for &(cand_id, _) in GUEST_BINARIES {
            assert_eq!(validate_canonical_cand_id(cand_id).unwrap(), cand_id);
        }
        for bad in [
            "",
            "CALIB_CAND",
            "D2",
            "D5",
            "B1",
            "d2_eps_transducer",
            "D2_EPS_TRANSDUCER ",
            "UNKNOWN_CAND",
        ] {
            assert!(
                validate_canonical_cand_id(bad).is_err(),
                "Expected non-canonical ID '{bad}' to be rejected"
            );
        }
    }

    #[test]
    fn cli_routes_only_d2_and_d5_a3_to_calibration_and_all_others_to_sibling_ladder() {
        let ws = TempCliWorkspace::new("routing");
        let res_root = ws.results_root();
        let ladder_modes = [
            ConfigMode::A1NoReuse,
            ConfigMode::A3IdentityIo,
            ConfigMode::L1Gf2Linear,
            ConfigMode::L2Sbox4Bit,
            ConfigMode::Full,
        ];

        for &(cand_id, _) in GUEST_BINARIES {
            for mode in ladder_modes {
                let tel = ws.make_telemetry(cand_id, mode, 5_000, false);
                let out = persist_seed998_record(&res_root, cand_id, mode, &tel)
                    .expect("valid seed-998 persistence");
                if (cand_id == "D2_EPS_TRANSDUCER" || cand_id == "D5_MONOID_QUOT")
                    && mode == ConfigMode::A3IdentityIo
                {
                    assert_eq!(
                        out,
                        res_root
                            .join("calibration")
                            .join(format!("seed_998_{cand_id}_A3_IDENTITY_IO.json"))
                    );
                } else {
                    assert_eq!(
                        out,
                        res_root
                            .join("ladder")
                            .join(format!("seed_998_{cand_id}_{}.json", mode.as_str()))
                    );
                }
            }
        }

        let cal_dir = res_root.join("calibration");
        let lad_dir = res_root.join("ladder");
        let cal_files: Vec<String> = fs::read_dir(&cal_dir)
            .unwrap()
            .map(|e| e.unwrap().file_name().into_string().unwrap())
            .collect();
        assert_eq!(cal_files.len(), 2);
        assert!(cal_files.contains(&"seed_998_D2_EPS_TRANSDUCER_A3_IDENTITY_IO.json".to_owned()));
        assert!(cal_files.contains(&"seed_998_D5_MONOID_QUOT_A3_IDENTITY_IO.json".to_owned()));

        let lad_count = fs::read_dir(&lad_dir).unwrap().count();
        assert_eq!(lad_count, 9 * 5 - 2); // 43 non-seal-gate diagnostic records in sibling ladder/

        load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes)
            .expect("exact 2-record calibration inventory must pass seal gate cleanly");
    }

    #[test]
    fn cli_deterministic_overwrite_replaces_in_place_without_duplicate_records() {
        let ws = TempCliWorkspace::new("overwrite");
        let res_root = ws.results_root();
        let cal_dir = res_root.join("calibration");

        let d2_cens =
            ws.make_telemetry("D2_EPS_TRANSDUCER", ConfigMode::A3IdentityIo, 100_000, true);
        let d5_ok = ws.make_telemetry("D5_MONOID_QUOT", ConfigMode::A3IdentityIo, 6_000, false);
        let p1 = persist_seed998_record(
            &res_root,
            "D2_EPS_TRANSDUCER",
            ConfigMode::A3IdentityIo,
            &d2_cens,
        )
        .unwrap();
        let _ = persist_seed998_record(
            &res_root,
            "D5_MONOID_QUOT",
            ConfigMode::A3IdentityIo,
            &d5_ok,
        )
        .unwrap();

        assert!(load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes).is_err());

        let d2_ok =
            ws.make_telemetry("D2_EPS_TRANSDUCER", ConfigMode::A3IdentityIo, 4_200, false);
        let p2 = persist_seed998_record(
            &res_root,
            "D2_EPS_TRANSDUCER",
            ConfigMode::A3IdentityIo,
            &d2_ok,
        )
        .unwrap();
        assert_eq!(p1, p2);
        assert_eq!(fs::read_dir(&cal_dir).unwrap().count(), 2);

        let reloaded: SeedTelemetry =
            serde_json::from_str(&fs::read_to_string(&p2).unwrap()).unwrap();
        assert_eq!(reloaded.tier_results["T2"].tau_95_step, 4_200);
        assert!(!reloaded.tier_results["T2"].censored);

        load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes)
            .expect("overwritten uncensored D2 record must pass seal gate");
    }

    #[test]
    fn cli_persistence_rejects_invalid_id_seed_or_metadata_mismatch() {
        let ws = TempCliWorkspace::new("mismatch");
        let res_root = ws.results_root();
        let mut tel =
            ws.make_telemetry("D2_EPS_TRANSDUCER", ConfigMode::A3IdentityIo, 5_000, false);

        assert!(
            persist_seed998_record(&res_root, "INVALID_ID", ConfigMode::A3IdentityIo, &tel)
                .is_err()
        );
        assert!(
            persist_seed998_record(&res_root, "D5_MONOID_QUOT", ConfigMode::A3IdentityIo, &tel)
                .is_err()
        );
        assert!(
            persist_seed998_record(&res_root, "D2_EPS_TRANSDUCER", ConfigMode::Full, &tel).is_err()
        );

        tel.master_seed = 12;
        assert!(
            persist_seed998_record(&res_root, "D2_EPS_TRANSDUCER", ConfigMode::A3IdentityIo, &tel)
                .is_err()
        );
        assert!(
            !res_root.exists(),
            "Rejected calls must not create directories or files"
        );
    }

    #[test]
    fn cli_seal_gate_fails_closed_on_missing_or_extra_calibration_records() {
        let ws = TempCliWorkspace::new("inventory_bounds");
        let res_root = ws.results_root();
        let cal_dir = res_root.join("calibration");

        let d2_ok = ws.make_telemetry("D2_EPS_TRANSDUCER", ConfigMode::A3IdentityIo, 5_000, false);
        persist_seed998_record(
            &res_root,
            "D2_EPS_TRANSDUCER",
            ConfigMode::A3IdentityIo,
            &d2_ok,
        )
        .unwrap();
        assert!(
            load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes).is_err(),
            "Single-record calibration directory must fail closed"
        );

        let d5_ok = ws.make_telemetry("D5_MONOID_QUOT", ConfigMode::A3IdentityIo, 5_500, false);
        persist_seed998_record(&res_root, "D5_MONOID_QUOT", ConfigMode::A3IdentityIo, &d5_ok)
            .unwrap();
        assert!(load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes).is_ok());

        let b1_extra = ws.make_telemetry("B1_MC_AIXI_CTW", ConfigMode::A3IdentityIo, 5_000, false);
        fs::write(
            cal_dir.join("seed_998_B1_MC_AIXI_CTW_A3_IDENTITY_IO.json"),
            serde_json::to_string_pretty(&b1_extra).unwrap(),
        )
        .unwrap();
        assert!(
            load_and_verify_a3_seal_gate(&cal_dir, &ws.wasm_paths, &ws.wasm_hashes).is_err(),
            "Extra calibration record must fail closed"
        );
    }
}
