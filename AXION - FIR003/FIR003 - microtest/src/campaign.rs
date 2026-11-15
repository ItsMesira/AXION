use crate::blindfold::{ChaCha20Rng, SpnBlindfold};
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

pub const CALIBRATION_SEED: u64 = 999;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ConfigMode {
    Full,
    A1NoReuse,
    A2ShuffledLib,
    A3IdentityIo,
    A4ShuffledDisc,
}

impl ConfigMode {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Full => "FULL",
            Self::A1NoReuse => "A1_NO_REUSE",
            Self::A2ShuffledLib => "A2_SHUFFLED_LIB",
            Self::A3IdentityIo => "A3_IDENTITY_IO",
            Self::A4ShuffledDisc => "A4_SHUFFLED_DISC",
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

/// Hard guard preventing master seeds 0..=11 from running without a hash-matched sealed manifest.
pub fn enforce_seed_guard(
    master_seed: u64,
    cand_id: &str,
    wasm_sha256: &str,
    manifest: Option<&PreregisteredManifest>,
) -> Result<(), String> {
    if master_seed == CALIBRATION_SEED {
        return Ok(());
    }
    if master_seed <= 11 {
        let mf = manifest.ok_or_else(|| {
            format!(
                "PREREGISTRATION BLOCK: master seed {master_seed} forbidden without sealed manifest (use calibration seed {CALIBRATION_SEED})"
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
    Err(format!("Invalid seed {master_seed}: allowed are 0..=11 (locked) or {CALIBRATION_SEED}"))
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

    let spn_disc = if mode == ConfigMode::A3IdentityIo {
        SpnBlindfold::identity()
    } else {
        SpnBlindfold::generate(master_seed, "DISCOVERY")
    };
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

        let spn_tier = match (mode, tier_name) {
            (ConfigMode::A3IdentityIo, _) => SpnBlindfold::identity(),
            (_, "T3a") => SpnBlindfold::generate(master_seed, "TIER_3A"),
            (_, "T3b") => SpnBlindfold::generate(master_seed, "TIER_3B"),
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
            // AUD-01 locked: DissipativeMinus3 ensures global Sandpile reachability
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
                _ => (7, 1, LockboxGoal::ConjunctionSet { c_star: 4 }), // T4 odd parity flip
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

        // Salted noise probe: inject exogenous LFSR salt into unused high counter bits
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

    // Merge T2 + T4 active read masks for SAL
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
        spec_version: "FIR-003-MICRO-1.0".to_owned(),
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
