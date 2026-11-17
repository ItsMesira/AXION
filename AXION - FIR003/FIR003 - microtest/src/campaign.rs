use crate::blindfold::{ChaCha20Rng, SensoryRung, SpnBlindfold};
use crate::env::{
    lockbox_bfs_oracle, sandpile_bfs_audit, step_lfsr6, BlindLockboxEnv, BlindSandpileEnv,
    LockboxGoal, SandpileToppleMode,
};
use crate::harness::{WasmSandbox, DISC_PBO_CAP, STEP_PBO_WATCHDOG_CAP, TIER_PBO_CAP};
use crate::metrics::{
    compute_caf_metrics, compute_sal, compute_scg, compute_sustained_mastery_step,
    kt_null_stream_bits, prequential_levin_bits, BlindfoldAuditRecord, DiagnosticProbeRecord,
    PriorLedgerRecord, SeedTelemetry, SummaryMetricsRecord, TierResultRecord,
};
use crate::pbo_meter::{compute_prior_ledger_bits, measure_lzma1_bits};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

pub const SPEC_VERSION_V2: &str = "FIR-003-MICRO-2.0";
pub const CALIBRATION_SEED: u64 = 998;
pub const HOLDOUT_SEED_START: u64 = 12;
pub const HOLDOUT_SEED_END: u64 = 23;
pub const RETIRED_CALIBRATION_SEED_V1: u64 = 999;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConfigMode {
    Full,
    A1NoReuse,
    A2ShuffledLib,
    A3IdentityIo,
    A4ShuffledDisc,
    L1Gf2Linear,
    L2Sbox4Bit,
}

impl ConfigMode {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Full => "FULL",
            Self::A1NoReuse => "A1_NO_REUSE",
            Self::A2ShuffledLib => "A2_SHUFFLED_LIB",
            Self::A3IdentityIo => "A3_IDENTITY_IO",
            Self::A4ShuffledDisc => "A4_SHUFFLED_DISC",
            Self::L1Gf2Linear => "L1_GF2_LINEAR",
            Self::L2Sbox4Bit => "L2_SBOX_4BIT",
        }
    }

    pub fn sensory_rung(self) -> SensoryRung {
        match self {
            Self::A3IdentityIo => SensoryRung::Identity,
            Self::L1Gf2Linear => SensoryRung::Gf2Linear,
            Self::L2Sbox4Bit => SensoryRung::Sbox4Bit,
            Self::Full | Self::A1NoReuse | Self::A2ShuffledLib | Self::A4ShuffledDisc => {
                SensoryRung::Spn8Bit
            }
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub struct ScheduleLengths {
    pub discovery_steps: usize,
    pub tier_steps: usize,
}

impl ScheduleLengths {
    pub const OFFICIAL_1M: Self = Self {
        discovery_steps: 400_000,
        tier_steps: 100_000,
    };
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PreregisteredManifest {
    pub spec_version: String,
    pub sandpile_mode: String,
    pub locked_wasm_sha256: BTreeMap<String, String>,
}

/// Hard guard retiring v1.0 seeds (0..=11 and 999) and locking holdout seeds 12..=23
/// behind a hash-matched sealed v2.0 manifest (calibration permitted solely on seed 998).
pub fn enforce_seed_guard(
    master_seed: u64,
    cand_id: &str,
    wasm_sha256: &str,
    manifest: Option<&PreregisteredManifest>,
) -> Result<(), String> {
    if master_seed <= 11 || master_seed == RETIRED_CALIBRATION_SEED_V1 {
        return Err(format!(
            "RETIRED SEED BLOCK: master seed {master_seed} was permanently retired in v1.0; allowed are {HOLDOUT_SEED_START}..={HOLDOUT_SEED_END} (locked) or {CALIBRATION_SEED} (calibration)"
        ));
    }
    if master_seed == CALIBRATION_SEED {
        return Ok(());
    }
    if (HOLDOUT_SEED_START..=HOLDOUT_SEED_END).contains(&master_seed) {
        let mf = manifest.ok_or_else(|| {
            format!(
                "PREREGISTRATION BLOCK: holdout seed {master_seed} forbidden without sealed v2.0 manifest (use calibration seed {CALIBRATION_SEED})"
            )
        })?;
        let expected = mf.locked_wasm_sha256.get(cand_id).ok_or_else(|| {
            format!("Candidate '{cand_id}' missing from sealed preregistered manifest")
        })?;
        if expected != wasm_sha256 {
            return Err(format!(
                "SHA-256 mismatch for '{cand_id}': manifest={expected}, binary={wasm_sha256}"
            ));
        }
        return Ok(());
    }
    Err(format!(
        "Invalid seed {master_seed}: allowed are {HOLDOUT_SEED_START}..={HOLDOUT_SEED_END} (locked) or {CALIBRATION_SEED}"
    ))
}

fn discovery_regime_params(idx: usize) -> (u8, u8, LockboxGoal) {
    match idx {
        0 => (5, 0, LockboxGoal::CounterTarget { c_star: 3 }),
        1 => (5, 0, LockboxGoal::CounterTarget { c_star: 1 }),
        2 => (7, 0, LockboxGoal::CounterTarget { c_star: 5 }),
        3 => (7, 0, LockboxGoal::LatchSet),
        4 => (7, 0, LockboxGoal::LatchClear),
        _ => (7, 0, LockboxGoal::RegAndLatch { r_star: 5, q_star: 1 }),
    }
}

/// Deterministic 64-bit record permutation for A2_SHUFFLED_LIB control.
fn shuffle_snapshot_records(snap: &[u8], seed: u64) -> Vec<u8> {
    if snap.len() < 16 {
        return snap.to_vec();
    }
    let n_words = snap.len() / 8;
    let mut words = Vec::with_capacity(n_words);
    for i in 0..n_words {
        words.push(u64::from_le_bytes(snap[i * 8..i * 8 + 8].try_into().unwrap()));
    }
    let mut rng = ChaCha20Rng::from_seed_and_domain(seed, "A2_SHUFFLED_LIB");
    rng.shuffle(&mut words);
    let mask = rng.next_u64();
    let mut out = Vec::with_capacity(snap.len());
    for w in words {
        out.extend_from_slice(&(w ^ mask).to_le_bytes());
    }
    out.extend_from_slice(&snap[n_words * 8..]);
    out
}

/// Execute complete Algorithm 1 run (Discovery -> Snapshot -> Fresh-Instance OOD Tiers + Probes).
pub fn execute_full_seed_protocol(
    master_seed: u64,
    cand_id: &str,
    raw_wasm: &[u8],
    mode: ConfigMode,
    lengths: ScheduleLengths,
    manifest: Option<&PreregisteredManifest>,
    a1_reference: Option<&SeedTelemetry>,
) -> Result<SeedTelemetry, String> {
    let wasm_sha256 = hex::encode(Sha256::digest(raw_wasm));
    enforce_seed_guard(master_seed, cand_id, &wasm_sha256, manifest)?;

    let (l_prior_raw, l_prior_net) =
        compute_prior_ledger_bits(raw_wasm).map_err(|e| format!("Prior ledger error: {e:?}"))?;

    let rung = mode.sensory_rung();
    let spn_disc = SpnBlindfold::generate_rung(master_seed, "DISCOVERY", rung);

    let mut guest_rng = ChaCha20Rng::from_seed_and_domain(master_seed, "GUEST_INIT");
    let guest_seed = guest_rng.next_u64() as i64;

    // --- Phase 1: Discovery ---
    let mut disc_sb = WasmSandbox::instantiate(raw_wasm, false)?;
    let mut disc_pbo = disc_sb.call_init(guest_seed)?;
    let mut total_traps = 0u64;

    let (p0, rho0, g0) = discovery_regime_params(0);
    let mut disc_env = BlindLockboxEnv::new(master_seed, "DISC_ENV", p0, rho0, g0);
    let mut a4_rng = ChaCha20Rng::from_seed_and_domain(master_seed, "A4_REGIME_SHUFFLE");
    let mut r_prev = 0u8;
    let block_len = (lengths.discovery_steps / 6).max(1);

    if mode != ConfigMode::A1NoReuse {
        for t in 0..lengths.discovery_steps {
            if mode != ConfigMode::A4ShuffledDisc && t > 0 && t % block_len == 0 {
                let reg_idx = (t / block_len).min(5);
                let (pn, rhon, gn) = discovery_regime_params(reg_idx);
                disc_env.reconfigure_regime(pn, rhon, gn);
            }
            let o_t = spn_disc.apply_obs(disc_env.raw_observation());
            let (u_t, step_pbo, trapped) =
                disc_sb.call_act_metered(o_t, r_prev, 0, STEP_PBO_WATCHDOG_CAP);
            if trapped {
                total_traps += 1;
            }
            disc_pbo = (disc_pbo + step_pbo).min(DISC_PBO_CAP);

            let prev_tau = disc_env.tau;
            r_prev = disc_env.step(spn_disc.decode_action(u_t));

            if mode == ConfigMode::A4ShuffledDisc && (r_prev == 1 || disc_env.tau < prev_tau) {
                let next_reg = a4_rng.gen_bounded(6) as usize;
                let (pn, rhon, gn) = discovery_regime_params(next_reg);
                disc_env.reconfigure_regime(pn, rhon, gn);
            }
            if disc_pbo >= DISC_PBO_CAP {
                break;
            }
        }
    } else {
        disc_pbo = 0;
    }

    let raw_snapshot = if mode == ConfigMode::A1NoReuse {
        Vec::new()
    } else {
        disc_sb.export_snapshot()?
    };

    let active_snapshot = if mode == ConfigMode::A2ShuffledLib {
        shuffle_snapshot_records(&raw_snapshot, master_seed)
    } else {
        raw_snapshot.clone()
    };

    let l_library_bits = if mode == ConfigMode::A1NoReuse {
        0
    } else {
        measure_lzma1_bits(&raw_snapshot).map_err(|e| format!("Library LZMA error: {e:?}"))?
    };

    // --- Phase 2: Independent Fresh-Instance OOD Tiers ---
    let mut tier_results = BTreeMap::new();
    let mut ood_null_bits_sum = 0.0f64;
    let mut ood_cand_bits_sum = 0.0f64;

    let mut t2_read_mask: Vec<u64> = Vec::new();
    let mut pre_t4_records: Vec<u64> = Vec::new();
    let mut post_t4_records: Vec<u64> = Vec::new();
    let mut t4_read_mask: Vec<u64> = Vec::new();
    let mut t4_mastered = false;

    for tier_name in ["T1", "T2", "T3a", "T3b", "T4"] {
        let trace_sal = tier_name == "T2" || tier_name == "T4";
        let mut sb = WasmSandbox::instantiate(raw_wasm, trace_sal)?;
        let _ = sb.call_init(guest_seed)?;
        sb.import_snapshot(&active_snapshot)?;

        if tier_name == "T4" {
            pre_t4_records = sb.read_core_records();
        }
        sb.set_sal_tracing(trace_sal);

        let spn_tier = match tier_name {
            "T3a" => SpnBlindfold::generate_rung(master_seed, "TIER_3A", rung),
            "T3b" => SpnBlindfold::generate_rung(master_seed, "TIER_3B", rung),
            _ => spn_disc.clone(),
        };

        let freeze_flag = if tier_name == "T4" { 0 } else { 1 };
        let mut rewards = Vec::with_capacity(lengths.tier_steps);
        let mut obs_log = Vec::with_capacity(lengths.tier_steps);
        let mut probs = Vec::with_capacity(lengths.tier_steps);
        let mut pbo_trace = Vec::with_capacity(lengths.tier_steps);
        let mut tier_pbo = 0u64;
        let mut r_t = 0u8;

        let opt_rate = if tier_name == "T3b" {
            let (_, _, rate) = sandpile_bfs_audit(SandpileToppleMode::DissipativeMinus3);
            let mut env =
                BlindSandpileEnv::new(master_seed, "T3B_ENV", SandpileToppleMode::DissipativeMinus3);
            for _ in 0..lengths.tier_steps {
                let o_t = spn_tier.apply_obs(env.raw_observation());
                let (pr, qp) = sb.query_prequential_prob(o_t, r_t);
                let (u_t, ap, tr) =
                    sb.call_act_metered(o_t, r_t, freeze_flag, STEP_PBO_WATCHDOG_CAP);
                if tr {
                    total_traps += 1;
                }
                tier_pbo = (tier_pbo + qp + ap).min(TIER_PBO_CAP);
                pbo_trace.push(tier_pbo);
                probs.push(pr);
                obs_log.push(o_t);
                rewards.push(r_t);
                r_t = env.step(spn_tier.decode_action(u_t));
            }
            rate.unwrap_or(0.05)
        } else {
            let (p, rho, goal) = match tier_name {
                "T1" => (13, 0, LockboxGoal::CounterTarget { c_star: 11 }),
                "T2" => (7, 0, LockboxGoal::ConjunctionSet { c_star: 4 }),
                "T3a" => (7, 0, LockboxGoal::ConjunctionSet { c_star: 5 }),
                _ => (7, 1, LockboxGoal::ConjunctionSet { c_star: 4 }),
            };
            let (_, rate) = lockbox_bfs_oracle(p, rho, goal);
            let mut env = BlindLockboxEnv::new(master_seed, tier_name, p, rho, goal);
            for _ in 0..lengths.tier_steps {
                let o_t = spn_tier.apply_obs(env.raw_observation());
                let (pr, qp) = sb.query_prequential_prob(o_t, r_t);
                let (u_t, ap, tr) =
                    sb.call_act_metered(o_t, r_t, freeze_flag, STEP_PBO_WATCHDOG_CAP);
                if tr {
                    total_traps += 1;
                }
                tier_pbo = (tier_pbo + qp + ap).min(TIER_PBO_CAP);
                pbo_trace.push(tier_pbo);
                probs.push(pr);
                obs_log.push(o_t);
                rewards.push(r_t);
                r_t = env.step(spn_tier.decode_action(u_t));
            }
            rate
        };

        let mastery = compute_sustained_mastery_step(&rewards, opt_rate);
        let tau_95 = mastery.unwrap_or(lengths.tier_steps).max(3000);
        let pbo_tau = pbo_trace
            .get(tau_95.saturating_sub(1))
            .copied()
            .unwrap_or(tier_pbo);
        let preq_bits = prequential_levin_bits(&probs, tier_pbo);
        let null_bits = kt_null_stream_bits(&obs_log, &rewards);

        if tier_name != "T4" {
            ood_null_bits_sum += null_bits;
            ood_cand_bits_sum += preq_bits;
        }
        if tier_name == "T2" {
            t2_read_mask = sb.read_mask().to_vec();
        }
        if tier_name == "T4" {
            post_t4_records = sb.read_core_records();
            t4_read_mask = sb.read_mask().to_vec();
            t4_mastered = mastery.is_some();
        }

        let tail_len = lengths.tier_steps.min(10_000).max(1);
        let tail_sum: u32 = rewards[lengths.tier_steps - tail_len..]
            .iter()
            .map(|&r| r as u32)
            .sum();

        tier_results.insert(
            tier_name.to_owned(),
            TierResultRecord {
                tau_95_step: tau_95,
                censored: mastery.is_none(),
                pbo_at_tau95: pbo_tau,
                total_pbo: tier_pbo,
                prequential_bits: preq_bits,
                mean_reward_last_10k: (tail_sum as f64) / (tail_len as f64),
                optimal_reward_rate: opt_rate,
            },
        );
    }

    // --- Phase 2b: Diagnostic Probes (50% Passive Log-Loss + 50% Extra-Salt Control) ---
    let half_probe = (lengths.tier_steps / 2).max(1);
    let diag = {
        let mut sb_p = WasmSandbox::instantiate(raw_wasm, false)?;
        let _ = sb_p.call_init(guest_seed)?;
        sb_p.import_snapshot(&active_snapshot)?;
        let mut p_env = BlindLockboxEnv::new(
            master_seed,
            "PROBE_PASSIVE",
            7,
            0,
            LockboxGoal::ConjunctionSet { c_star: 4 },
        );
        let mut p_rng = ChaCha20Rng::from_seed_and_domain(master_seed, "PASSIVE_POLICY");
        let mut p_obs = Vec::with_capacity(half_probe);
        let mut p_rew = Vec::with_capacity(half_probe);
        let mut p_probs = Vec::with_capacity(half_probe);
        let mut p_pbo = 0u64;
        let mut r_t = 0u8;

        for _ in 0..half_probe {
            let o_t = spn_disc.apply_obs(p_env.raw_observation());
            let (pr, qp) = sb_p.query_prequential_prob(o_t, r_t);
            let (_, ap, _) = sb_p.call_act_metered(o_t, r_t, 1, STEP_PBO_WATCHDOG_CAP);
            p_pbo = (p_pbo + qp + ap).min(TIER_PBO_CAP);
            p_obs.push(o_t);
            p_rew.push(r_t);
            p_probs.push(pr);
            let exo_a = (p_rng.next_u32() & 7) as u8;
            r_t = p_env.step(exo_a);
        }

        let mut sb_s = WasmSandbox::instantiate(raw_wasm, false)?;
        let _ = sb_s.call_init(guest_seed)?;
        sb_s.import_snapshot(&active_snapshot)?;
        let mut s_env = BlindLockboxEnv::new(
            master_seed,
            "PROBE_SALT",
            7,
            0,
            LockboxGoal::ConjunctionSet { c_star: 4 },
        );
        let mut salt_lfsr = 17u8;
        let mut salt_hits = 0u32;
        r_t = 0;
        for _ in 0..half_probe {
            salt_lfsr = step_lfsr6(salt_lfsr);
            let salted_raw = s_env.raw_observation() | (((salt_lfsr & 0x07) as u16) << 3);
            let o_t = spn_disc.apply_obs(salted_raw);
            let (u_t, _, _) = sb_s.call_act_metered(o_t, r_t, 1, STEP_PBO_WATCHDOG_CAP);
            r_t = s_env.step(spn_disc.decode_action(u_t));
            salt_hits += r_t as u32;
        }

        DiagnosticProbeRecord {
            passive_prequential_bits: prequential_levin_bits(&p_probs, p_pbo),
            passive_null_kt_bits: kt_null_stream_bits(&p_obs, &p_rew),
            salted_reward_rate: (salt_hits as f64) / (half_probe as f64),
        }
    };

    let mask_len = t2_read_mask.len().max(t4_read_mask.len());
    let mut combined_mask = vec![0u64; mask_len];
    for i in 0..mask_len {
        let m2 = t2_read_mask.get(i).copied().unwrap_or(0);
        let m4 = t4_read_mask.get(i).copied().unwrap_or(0);
        combined_mask[i] = m2 | m4;
    }
    let sal_t4 = compute_sal(&pre_t4_records, &post_t4_records, &combined_mask, t4_mastered);

    let (scg_t2, scg_t23, caf_m, caf_a, k_star) = if let Some(a1) = a1_reference {
        let t2_f = &tier_results["T2"];
        let t2_a = &a1.tier_results["T2"];
        let t3_f = &tier_results["T3a"];
        let t3_a = &a1.tier_results["T3a"];
        let s2 = compute_scg(t2_a.tau_95_step, t2_f.tau_95_step, t2_a.censored && t2_f.censored);
        let s3 = compute_scg(t3_a.tau_95_step, t3_f.tau_95_step, t3_a.censored && t3_f.censored);
        let c_a1 = 0.5 * ((t2_a.pbo_at_tau95 + t3_a.pbo_at_tau95) as f64);
        let c_fl = 0.5 * ((t2_f.pbo_at_tau95 + t3_f.pbo_at_tau95) as f64);
        let (cm, ca, ks) = compute_caf_metrics(disc_pbo, c_a1, c_fl, 10);
        (s2, (s2 * s3).sqrt(), cm, ca, ks)
    } else {
        (1.0, 1.0, 1.0, 1.0, None)
    };

    let delta_k_net =
        ood_null_bits_sum - ((l_prior_net as f64) + (l_library_bits as f64) + ood_cand_bits_sum);

    Ok(SeedTelemetry {
        spec_version: SPEC_VERSION_V2.to_owned(),
        candidate_id: cand_id.to_owned(),
        config_mode: mode.as_str().to_owned(),
        master_seed,
        wasm_sha256,
        prior_ledger: PriorLedgerRecord {
            l_prior_raw_bits: l_prior_raw,
            l_prior_net_bits: l_prior_net,
            l_library_bits,
        },
        blindfold_audit: BlindfoldAuditRecord {
            s0_nonlinearity: spn_disc.s0_nl,
            s1_nonlinearity: spn_disc.s1_nl,
            s0_diff_uniformity: spn_disc.s0_du,
            s1_diff_uniformity: spn_disc.s1_du,
            spn_commitment_sha256: spn_disc.commitment_sha256,
        },
        tier_results,
        diagnostic_probes: Some(diag),
        summary_metrics: SummaryMetricsRecord {
            scg_t2,
            scg_t23_geom: scg_t23,
            caf_marg_t23: caf_m,
            caf_amort_k10: caf_a,
            k_breakeven: k_star,
            delta_k_net_bits: delta_k_net,
            sal_t4,
            timeout_traps: total_traps,
        },
    })
}

pub const REQUIRED_MASTERY_CANDIDATES_V2: &[&str] = &[
    "D2_EPS_TRANSDUCER",
    "D5_MONOID_QUOT",
];

pub const PERMITTED_CALIBRATION_CANDIDATES_V2: &[&str] = &[
    "D2_EPS_TRANSDUCER",
    "D5_MONOID_QUOT",
];

pub const PERMITTED_CALIBRATION_MODES_V2: &[&str] = &[
    "A3_IDENTITY_IO",
];

pub const EXPECTED_CALIBRATION_INVENTORY_V2: &[(&str, &str)] = &[
    ("D2_EPS_TRANSDUCER", "A3_IDENTITY_IO"),
    ("D5_MONOID_QUOT", "A3_IDENTITY_IO"),
];

pub const ALL_MANIFEST_MODULES_V2: &[(&str, &str)] = &[
    ("D2_EPS_TRANSDUCER", "guests/target/wasm32-unknown-unknown/release/d2_eps_transducer.wasm"),
    ("D5_MONOID_QUOT", "guests/target/wasm32-unknown-unknown/release/d5_monoid_quot.wasm"),
    ("B1_MC_AIXI_CTW", "guests/target/wasm32-unknown-unknown/release/b1_mc_aixi_ctw.wasm"),
    ("B0_KT_ENUM", "guests/target/wasm32-unknown-unknown/release/b0_kt_enum.wasm"),
    ("B2_KNN_SUFFIX", "guests/target/wasm32-unknown-unknown/release/b2_knn_suffix.wasm"),
    ("B3_STITCH_MACRO", "guests/target/wasm32-unknown-unknown/release/b3_stitch_macro.wasm"),
    ("B4_GRU_PPO", "guests/target/wasm32-unknown-unknown/release/b4_gru_ppo.wasm"),
    ("D2_A5_STRIPPED", "guests/target/wasm32-unknown-unknown/release/d2_a5_stripped.wasm"),
    ("D5_A5_STRIPPED", "guests/target/wasm32-unknown-unknown/release/d5_a5_stripped.wasm"),
];

pub const REQUIRED_A3_MASTERY_TIERS: &[&str] = &["T1", "T2", "T3b"];
pub const ALL_OFFICIAL_OOD_TIERS: &[&str] = &["T1", "T2", "T3a", "T3b", "T4"];

/// Fail-closed sandpile BFS oracle resolver (never falls back on unreachable topple modes).
pub fn resolve_sandpile_oracle_rate(mode: SandpileToppleMode) -> Result<f64, String> {
    let (_, _, rate_opt) = sandpile_bfs_audit(mode);
    let rate = rate_opt.ok_or_else(|| {
        format!(
            "MASTERY PRECONDITION BLOCK: sandpile_bfs_audit returned None (unreachable goal) for {mode:?}"
        )
    })?;
    if !rate.is_finite() || rate <= 0.0 || rate > 1.0 {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: invalid sandpile oracle rate ({rate}) for {mode:?}"
        ));
    }
    Ok(rate)
}

/// Fail-closed OOD oracle table for T1..T4 (propagates any invalid/unreachable oracle as Err).
pub fn expected_ood_oracle_rates() -> Result<BTreeMap<&'static str, f64>, String> {
    let raw_rates = [
        ("T1", lockbox_bfs_oracle(13, 0, LockboxGoal::CounterTarget { c_star: 11 }).1),
        ("T2", lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 4 }).1),
        ("T3a", lockbox_bfs_oracle(7, 0, LockboxGoal::ConjunctionSet { c_star: 5 }).1),
        ("T3b", resolve_sandpile_oracle_rate(SandpileToppleMode::DissipativeMinus3)?),
        ("T4", lockbox_bfs_oracle(7, 1, LockboxGoal::ConjunctionSet { c_star: 4 }).1),
    ];
    let mut m = BTreeMap::new();
    for (tier, rate) in raw_rates {
        if !rate.is_finite() || rate <= 0.0 || rate > 1.0 {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: invalid oracle rate ({rate}) computed for tier '{tier}'"
            ));
        }
        m.insert(tier, rate);
    }
    Ok(m)
}

fn validate_manifest_hash_map(candidate_hashes: &BTreeMap<String, String>) -> Result<(), String> {
    if candidate_hashes.len() != ALL_MANIFEST_MODULES_V2.len() {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: candidate_hashes requires exactly {} modules, found {}",
            ALL_MANIFEST_MODULES_V2.len(),
            candidate_hashes.len()
        ));
    }
    for k in candidate_hashes.keys() {
        if !ALL_MANIFEST_MODULES_V2.iter().any(|&(id, _)| id == k.as_str()) {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: unexpected module key '{k}' in candidate_hashes"
            ));
        }
    }
    for &(mod_id, _) in ALL_MANIFEST_MODULES_V2 {
        let sha = candidate_hashes.get(mod_id).ok_or_else(|| {
            format!(
                "MASTERY PRECONDITION BLOCK: missing WASM SHA-256 digest for module '{mod_id}'"
            )
        })?;
        if sha.len() != 64
            || !sha
                .chars()
                .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
        {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: malformed lowercase hex SHA-256 '{sha}' for '{mod_id}'"
            ));
        }
    }
    Ok(())
}

/// Enforce Governance Rule 7.2(2) prior to writing `preregistered_manifest_v2.json`.
/// Enforces exact 9-module hash key set, explicit candidate & mode whitelists, exact expected
/// calibration record inventory (`EXPECTED_CALIBRATION_INVENTORY_V2`), fail-closed oracle rates,
/// cryptographic Identity-rung commitment, and official 100,000-step mastery bounds on T1, T2, T3b.
pub fn verify_a3_mastery_precondition(
    candidate_hashes: &BTreeMap<String, String>,
    calibration_records: &[SeedTelemetry],
) -> Result<(), String> {
    validate_manifest_hash_map(candidate_hashes)?;
    let official_tier_cap = ScheduleLengths::OFFICIAL_1M.tier_steps;

    if calibration_records.is_empty() {
        return Err(
            "MASTERY PRECONDITION BLOCK: zero calibration telemetry records provided".to_owned(),
        );
    }

    for rec in calibration_records {
        if rec.master_seed != CALIBRATION_SEED {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: non-calibration seed {} found in calibration set for '{}' (only seed {CALIBRATION_SEED} permitted)",
                rec.master_seed, rec.candidate_id
            ));
        }
        if rec.spec_version != SPEC_VERSION_V2 {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: invalid spec_version '{}' in calibration record for '{}' (expected '{SPEC_VERSION_V2}')",
                rec.spec_version, rec.candidate_id
            ));
        }
        if !PERMITTED_CALIBRATION_CANDIDATES_V2.contains(&rec.candidate_id.as_str()) {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: unexpected candidate_id '{}' not in permitted calibration whitelist",
                rec.candidate_id
            ));
        }
        if !PERMITTED_CALIBRATION_MODES_V2.contains(&rec.config_mode.as_str()) {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: unexpected config_mode '{}' for '{}' not in permitted calibration whitelist",
                rec.config_mode, rec.candidate_id
            ));
        }
    }

    if calibration_records.len() != EXPECTED_CALIBRATION_INVENTORY_V2.len() {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: exact calibration inventory requires {} records, found {}",
            EXPECTED_CALIBRATION_INVENTORY_V2.len(),
            calibration_records.len()
        ));
    }

    let expected_a3_spn =
        SpnBlindfold::generate_rung(CALIBRATION_SEED, "DISCOVERY", SensoryRung::Identity);
    let expected_oracles = expected_ood_oracle_rates()?;

    for &(cand_id, exp_mode) in EXPECTED_CALIBRATION_INVENTORY_V2 {
        let expected_sha = &candidate_hashes[cand_id];

        let matches: Vec<&SeedTelemetry> = calibration_records
            .iter()
            .filter(|r| {
                r.candidate_id == cand_id
                    && r.config_mode == exp_mode
                    && r.master_seed == CALIBRATION_SEED
            })
            .collect();

        if matches.is_empty() {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: missing expected calibration record ({cand_id}, {exp_mode}) on seed {CALIBRATION_SEED}"
            ));
        }
        if matches.len() > 1 {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: duplicate ({}) calibration records for ({cand_id}, {exp_mode}) on seed {CALIBRATION_SEED}",
                matches.len()
            ));
        }
        let rec = matches[0];

        if &rec.wasm_sha256 != expected_sha {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' calibration SHA-256 ({}) != binary SHA-256 ({expected_sha})",
                rec.wasm_sha256
            ));
        }

        if rec.blindfold_audit.s0_nonlinearity != 0
            || rec.blindfold_audit.s1_nonlinearity != 0
            || rec.blindfold_audit.s0_diff_uniformity != 256
            || rec.blindfold_audit.s1_diff_uniformity != 256
            || rec.blindfold_audit.spn_commitment_sha256 != expected_a3_spn.commitment_sha256
        {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' failed cryptographic A3 Identity-rung blindfold commitment audit"
            ));
        }

        if rec.prior_ledger.l_prior_raw_bits == 0
            || rec.prior_ledger.l_prior_net_bits > rec.prior_ledger.l_prior_raw_bits
        {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' invalid prior ledger bits in calibration record"
            ));
        }

        let Some(ref probes) = rec.diagnostic_probes else {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' record missing diagnostic_probes"
            ));
        };
        if !probes.passive_prequential_bits.is_finite()
            || probes.passive_prequential_bits <= 0.0
            || !probes.passive_null_kt_bits.is_finite()
            || probes.passive_null_kt_bits <= 0.0
            || !probes.salted_reward_rate.is_finite()
            || !(0.0..=1.0).contains(&probes.salted_reward_rate)
        {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' invalid diagnostic_probes values"
            ));
        }

        for tier_key in rec.tier_results.keys() {
            if !ALL_OFFICIAL_OOD_TIERS.contains(&tier_key.as_str()) {
                return Err(format!(
                    "MASTERY PRECONDITION BLOCK: '{cand_id}' contains unexpected OOD tier '{tier_key}'"
                ));
            }
        }
        if rec.tier_results.len() != ALL_OFFICIAL_OOD_TIERS.len() {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' expected {} official OOD tiers, found {}",
                ALL_OFFICIAL_OOD_TIERS.len(),
                rec.tier_results.len()
            ));
        }

        for &tier in ALL_OFFICIAL_OOD_TIERS {
            let Some(tr) = rec.tier_results.get(tier) else {
                return Err(format!(
                    "MASTERY PRECONDITION BLOCK: '{cand_id}' calibration record missing official tier '{tier}'"
                ));
            };
            let exp_rate = expected_oracles[tier];
            if !tr.optimal_reward_rate.is_finite()
                || (tr.optimal_reward_rate - exp_rate).abs() > 1e-12
            {
                return Err(format!(
                    "MASTERY PRECONDITION BLOCK: '{cand_id}' tier '{tier}' optimal_reward_rate ({}) != oracle ({exp_rate})",
                    tr.optimal_reward_rate
                ));
            }
            if tr.pbo_at_tau95 == 0
                || tr.total_pbo == 0
                || tr.pbo_at_tau95 > tr.total_pbo
                || tr.total_pbo > TIER_PBO_CAP
                || !tr.prequential_bits.is_finite()
                || tr.prequential_bits <= 0.0
                || !tr.mean_reward_last_10k.is_finite()
                || !(0.0..=1.0).contains(&tr.mean_reward_last_10k)
            {
                return Err(format!(
                    "MASTERY PRECONDITION BLOCK: '{cand_id}' tier '{tier}' failed PBO or metric sanity bounds"
                ));
            }
        }

        if rec.summary_metrics.timeout_traps != 0 {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' incurred {} timeout traps on seed {CALIBRATION_SEED} A3_IDENTITY_IO",
                rec.summary_metrics.timeout_traps
            ));
        }

        for &tier in REQUIRED_A3_MASTERY_TIERS {
            let tr = &rec.tier_results[tier];
            if tr.censored || tr.tau_95_step < 3_000 || tr.tau_95_step >= official_tier_cap {
                return Err(format!(
                    "MASTERY PRECONDITION BLOCK: '{cand_id}' failed uncensored A3_IDENTITY_IO mastery on '{tier}' (censored={}, tau_95_step={}, official_cap={official_tier_cap})",
                    tr.censored, tr.tau_95_step
                ));
            }
        }
    }
    Ok(())
}

/// Fail-closed filesystem gate for `seal-manifest`:
/// 1. Validates exact 9-module key sets on both `candidate_hashes` and `candidate_wasm_paths`.
/// 2. Re-hashes all 9 on-disk `.wasm` files and computes `compute_prior_ledger_bits` for `D2` and `D5`.
/// 3. Rejects symlinks, subdirectories, unexpected files, malformed JSON, and extra/unexpected records.
/// 4. Verifies `verify_a3_mastery_precondition` and exact `PriorLedgerRecord` bit parity vs on-disk WASM.
pub fn load_and_verify_a3_seal_gate(
    cal_dir: &std::path::Path,
    candidate_wasm_paths: &BTreeMap<String, std::path::PathBuf>,
    candidate_hashes: &BTreeMap<String, String>,
) -> Result<(), String> {
    validate_manifest_hash_map(candidate_hashes)?;

    if candidate_wasm_paths.len() != ALL_MANIFEST_MODULES_V2.len() {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: candidate_wasm_paths requires exactly {} modules, found {}",
            ALL_MANIFEST_MODULES_V2.len(),
            candidate_wasm_paths.len()
        ));
    }
    for k in candidate_wasm_paths.keys() {
        if !ALL_MANIFEST_MODULES_V2.iter().any(|&(id, _)| id == k.as_str()) {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: unexpected module key '{k}' in candidate_wasm_paths"
            ));
        }
    }

    let mut disk_ledgers: BTreeMap<String, (u64, u64)> = BTreeMap::new();
    for &(mod_id, _) in ALL_MANIFEST_MODULES_V2 {
        let wasm_path = candidate_wasm_paths.get(mod_id).ok_or_else(|| {
            format!("MASTERY PRECONDITION BLOCK: missing WASM path mapping for module '{mod_id}'")
        })?;
        let manifest_sha = &candidate_hashes[mod_id];
        let wasm_bytes = std::fs::read(wasm_path).map_err(|e| {
            format!(
                "MASTERY PRECONDITION BLOCK: failed reading WASM '{}' for '{mod_id}': {e}",
                wasm_path.display()
            )
        })?;
        let disk_sha = hex::encode(Sha256::digest(&wasm_bytes));
        if &disk_sha != manifest_sha {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{mod_id}' on-disk WASM SHA-256 ({disk_sha}) != manifest SHA-256 ({manifest_sha})"
            ));
        }
        if REQUIRED_MASTERY_CANDIDATES_V2.contains(&mod_id) {
            let ledger = compute_prior_ledger_bits(&wasm_bytes).map_err(|e| {
                format!("MASTERY PRECONDITION BLOCK: prior ledger xz failure for '{mod_id}': {e:?}")
            })?;
            disk_ledgers.insert(mod_id.to_owned(), ledger);
        }
    }

    let dir_meta = std::fs::symlink_metadata(cal_dir).map_err(|e| {
        format!(
            "MASTERY PRECONDITION BLOCK: cannot stat calibration directory '{}': {e}",
            cal_dir.display()
        )
    })?;
    if dir_meta.file_type().is_symlink() || !dir_meta.is_dir() {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: calibration path '{}' must be a real directory (not a symlink or file)",
            cal_dir.display()
        ));
    }

    let entries = std::fs::read_dir(cal_dir).map_err(|e| {
        format!(
            "MASTERY PRECONDITION BLOCK: cannot read calibration directory '{}': {e}",
            cal_dir.display()
        )
    })?;

    let mut records = Vec::new();
    let mut json_files_seen = 0usize;
    for entry in entries {
        let entry = entry.map_err(|e| {
            format!(
                "MASTERY PRECONDITION BLOCK: directory iteration error in '{}': {e}",
                cal_dir.display()
            )
        })?;
        let path = entry.path();
        if path.file_name().and_then(|s| s.to_str()) == Some(".DS_Store") {
            continue;
        }
        let ft = entry.file_type().map_err(|e| {
            format!(
                "MASTERY PRECONDITION BLOCK: cannot inspect file type of '{}': {e}",
                path.display()
            )
        })?;
        if ft.is_symlink() || !ft.is_file() {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: symlink or non-regular file '{}' forbidden in calibration directory",
                path.display()
            ));
        }
        if path.extension().and_then(|s| s.to_str()) != Some("json") {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: unexpected non-JSON file '{}' in calibration directory",
                path.display()
            ));
        }
        json_files_seen += 1;
        let raw = std::fs::read_to_string(&path).map_err(|e| {
            format!(
                "MASTERY PRECONDITION BLOCK: failed reading calibration file '{}': {e}",
                path.display()
            )
        })?;
        let tel = serde_json::from_str::<SeedTelemetry>(&raw).map_err(|e| {
            format!(
                "MASTERY PRECONDITION BLOCK: malformed JSON in calibration artifact '{}': {e}",
                path.display()
            )
        })?;
        records.push(tel);
    }

    if json_files_seen == 0 {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: zero '.json' telemetry files found in '{}'",
            cal_dir.display()
        ));
    }
    if json_files_seen != EXPECTED_CALIBRATION_INVENTORY_V2.len() {
        return Err(format!(
            "MASTERY PRECONDITION BLOCK: expected exactly {} JSON files in '{}', found {json_files_seen}",
            EXPECTED_CALIBRATION_INVENTORY_V2.len(),
            cal_dir.display()
        ));
    }

    verify_a3_mastery_precondition(candidate_hashes, &records)?;

    for &(cand_id, exp_mode) in EXPECTED_CALIBRATION_INVENTORY_V2 {
        let (exp_raw, exp_net) = disk_ledgers[cand_id];
        let rec = records
            .iter()
            .find(|r| {
                r.candidate_id == cand_id
                    && r.config_mode == exp_mode
                    && r.master_seed == CALIBRATION_SEED
            })
            .ok_or_else(|| {
                format!("MASTERY PRECONDITION BLOCK: missing record ({cand_id}, {exp_mode}) during ledger check")
            })?;
        if rec.prior_ledger.l_prior_raw_bits != exp_raw
            || rec.prior_ledger.l_prior_net_bits != exp_net
        {
            return Err(format!(
                "MASTERY PRECONDITION BLOCK: '{cand_id}' prior_ledger ({}/{}) != on-disk xz measurement ({exp_raw}/{exp_net})",
                rec.prior_ledger.l_prior_raw_bits, rec.prior_ledger.l_prior_net_bits
            ));
        }
    }

    Ok(())
}

/// Zero-boilerplate workspace wrapper for `src/main.rs` (`seal-manifest` subcommand).
pub fn verify_default_workspace_seal_gate(
    candidate_hashes: &BTreeMap<String, String>,
) -> Result<(), String> {
    let mut paths = BTreeMap::new();
    for &(id, rel) in ALL_MANIFEST_MODULES_V2 {
        paths.insert(id.to_owned(), std::path::PathBuf::from(rel));
    }
    load_and_verify_a3_seal_gate(
        std::path::Path::new("results_v2/calibration"),
        &paths,
        candidate_hashes,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn seed_guard_retires_v1_and_locks_v2_holdout() {
        for s in 0..=11 {
            assert!(enforce_seed_guard(s, "D2", "abc", None).is_err());
        }
        assert!(enforce_seed_guard(999, "D2", "abc", None).is_err());
        assert!(enforce_seed_guard(998, "D2", "abc", None).is_ok());
        assert!(enforce_seed_guard(12, "D2", "abc", None).is_err());

        let mut locked = BTreeMap::new();
        locked.insert("D2".to_owned(), "abc".to_owned());
        let mf = PreregisteredManifest {
            spec_version: SPEC_VERSION_V2.to_owned(),
            sandpile_mode: "DissipativeMinus3".to_owned(),
            locked_wasm_sha256: locked,
        };
        assert!(enforce_seed_guard(12, "D2", "abc", Some(&mf)).is_ok());
        assert!(enforce_seed_guard(23, "D2", "abc", Some(&mf)).is_ok());
        assert!(enforce_seed_guard(24, "D2", "abc", Some(&mf)).is_err());
    }
}
