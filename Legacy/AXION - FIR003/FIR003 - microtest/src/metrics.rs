use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

pub const MASTERY_WINDOW: usize = 1_000;
pub const P_MIN_PREQUENTIAL: f64 = 1.0 / 16_777_216.0; // 2^-24

/// Compute earliest sustained mastery step tau_0.95 over 3 consecutive non-overlapping 1,000-step windows.
pub fn compute_sustained_mastery_step(rewards: &[u8], optimal_rate: f64) -> Option<usize> {
    let w = MASTERY_WINDOW;
    if rewards.len() < 3 * w || optimal_rate <= 0.0 {
        return None;
    }
    let threshold = 0.95 * optimal_rate * (w as f64);
    let mut prefix = vec![0u32; rewards.len() + 1];
    for (i, &r) in rewards.iter().enumerate() {
        prefix[i + 1] = prefix[i] + (r as u32);
    }
    for t in (3 * w)..=rewards.len() {
        let w1 = (prefix[t - 2 * w] - prefix[t - 3 * w]) as f64;
        let w2 = (prefix[t - w] - prefix[t - 2 * w]) as f64;
        let w3 = (prefix[t] - prefix[t - w]) as f64;
        if w1 >= threshold && w2 >= threshold && w3 >= threshold {
            return Some(t);
        }
    }
    None
}

pub fn compute_scg(n_a1_censored: usize, n_full_censored: usize, both_censored: bool) -> f64 {
    if both_censored {
        1.0
    } else {
        (n_a1_censored as f64) / (n_full_censored as f64)
    }
}

/// Compute per-seed log2 margin for Kill 3 (SCG_blind / SCG_A3 >= 0.75).
/// Closes the v1.0 censoring loophole: if the blindfolded run is right-censored on T2
/// or achieves no positive reuse gain (scg_blind <= 1.0), it cannot pass Kill 3.
pub fn compute_kill3_blindfold_margin(
    scg_blind: f64,
    blind_censored: bool,
    scg_a3: f64,
    _a3_censored: bool,
) -> f64 {
    let raw_margin = (scg_blind.max(1e-6) / scg_a3.max(1e-6)).log2() - 0.75f64.log2();
    if blind_censored || scg_blind <= 1.0 {
        raw_margin.min(-1.0)
    } else {
        raw_margin
    }
}

pub fn compute_caf_metrics(
    c_disc_full: u64,
    c_a1_mean: f64,
    c_full_mean: f64,
    k_tasks: usize,
) -> (f64, f64, Option<u64>) {
    let caf_marg = if c_full_mean > 0.0 {
        c_a1_mean / c_full_mean
    } else {
        1.0
    };
    let denom = (c_disc_full as f64) + (k_tasks as f64) * c_full_mean;
    let caf_amort = if denom > 0.0 {
        ((k_tasks as f64) * c_a1_mean) / denom
    } else {
        1.0
    };
    let k_star = if c_full_mean < c_a1_mean {
        Some(((c_disc_full as f64) / (c_a1_mean - c_full_mean)).ceil() as u64)
    } else {
        None
    };
    (caf_marg, caf_amort, k_star)
}

/// Exact memoryless Krichevsky-Trofimov independent 17-bit marginal baseline codelength K_t(tau | empty).
pub fn kt_null_stream_bits(obs_stream: &[u16], rew_stream: &[u8]) -> f64 {
    assert_eq!(obs_stream.len(), rew_stream.len());
    let mut zeros = [0u64; 17];
    let mut ones = [0u64; 17];
    let mut total_bits = 0.0f64;

    for (&o, &r) in obs_stream.iter().zip(rew_stream.iter()) {
        let word = (o as u32) | (((r & 1) as u32) << 16);
        for bit_idx in 0..17 {
            let b = (word >> bit_idx) & 1;
            let n = (zeros[bit_idx] + ones[bit_idx]) as f64;
            let p_bit = if b == 1 {
                (ones[bit_idx] as f64 + 0.5) / (n + 1.0)
            } else {
                (zeros[bit_idx] as f64 + 0.5) / (n + 1.0)
            };
            total_bits -= p_bit.log2();
            if b == 1 {
                ones[bit_idx] += 1;
            } else {
                zeros[bit_idx] += 1;
            }
        }
    }
    total_bits
}

pub fn prequential_levin_bits(step_probs: &[f64], tier_pbo: u64) -> f64 {
    let data_bits: f64 = step_probs
        .iter()
        .map(|&p| -(p.max(P_MIN_PREQUENTIAL)).log2())
        .sum();
    data_bits + (1.0 + (tier_pbo as f64)).log2()
}

/// Exact O(N^3) Kuhn-Munkres Hungarian minimum-cost bipartite matching over 64-bit Hamming distances.
pub fn hungarian_min_hamming(pre_active: &[u64], post_active: &[u64]) -> u64 {
    let n = pre_active.len().max(post_active.len());
    if n == 0 {
        return 0;
    }
    let mut u = vec![0i64; n + 1];
    let mut v = vec![0i64; n + 1];
    let mut p = vec![0usize; n + 1];
    let mut way = vec![0usize; n + 1];

    for i in 1..=n {
        p[0] = i;
        let mut j0 = 0usize;
        let mut minv = vec![i64::MAX / 4; n + 1];
        let mut used = vec![false; n + 1];
        loop {
            used[j0] = true;
            let i0 = p[j0];
            let mut delta = i64::MAX / 4;
            let mut j1 = 0usize;
            for j in 1..=n {
                if !used[j] {
                    let cost = if i0 - 1 < pre_active.len() && j - 1 < post_active.len() {
                        (pre_active[i0 - 1] ^ post_active[j - 1]).count_ones() as i64
                    } else {
                        64i64
                    };
                    let cur = cost - u[i0] - v[j];
                    if cur < minv[j] {
                        minv[j] = cur;
                        way[j] = j0;
                    }
                    if minv[j] < delta {
                        delta = minv[j];
                        j1 = j;
                    }
                }
            }
            for j in 0..=n {
                if used[j] {
                    u[p[j]] += delta;
                    v[j] -= delta;
                } else {
                    minv[j] -= delta;
                }
            }
            j0 = j1;
            if p[j0] == 0 {
                break;
            }
        }
        loop {
            let j1 = way[j0];
            p[j0] = p[j1];
            j0 = j1;
            if j0 == 0 {
                break;
            }
        }
    }
    (-v[0]) as u64
}

/// Surgical Adaptation Locality (SAL) with host-enforced active-record read-mask and mastery gate.
pub fn compute_sal(
    pre_records: &[u64],
    post_records: &[u64],
    read_mask: &[u64],
    t4_reached_mastery: bool,
) -> f64 {
    if !t4_reached_mastery {
        return 0.0;
    }
    let max_len = pre_records.len().max(post_records.len());
    let mut pre_active = Vec::new();
    let mut post_active = Vec::new();

    for idx in 0..max_len {
        let word = idx >> 6;
        let bit = idx & 63;
        let was_read = word < read_mask.len() && ((read_mask[word] >> bit) & 1) == 1;
        if was_read {
            if idx < pre_records.len() {
                pre_active.push(pre_records[idx]);
            }
            if idx < post_records.len() {
                post_active.push(post_records[idx]);
            }
        }
    }
    let active_cardinality = pre_active.len().max(post_active.len());
    if active_cardinality == 0 {
        return 0.0;
    }
    let min_hamming = hungarian_min_hamming(&pre_active, &post_active);
    let denom = (64 * active_cardinality) as f64;
    (1.0 - (min_hamming as f64) / denom).clamp(0.0, 1.0)
}

/// Joint `Q24`/`Q8` estimator for `D2`/`D5`/`A5` (exhaustively proper over all
/// 256 x 256 x 255 = 16,711,680 parameter states).
#[inline(always)]
pub fn joint_q24_q8_prob(
    hit0: bool,
    sz0: usize,
    hit1: bool,
    sz1: usize,
    reward_bit: u8,
    p_r1_q8: u32,
) -> i32 {
    let s0 = sz0.clamp(1, 256) as u32;
    let s1 = sz1.clamp(1, 256) as u32;
    let pr1 = p_r1_q8.clamp(1, 255);
    let p0_q12: u32 = 2 + if hit0 { 3584 / s0 } else { 0 };
    let p1_q12: u32 = 2 + if hit1 { 3584 / s1 } else { 0 };
    let a_q24: u64 = (p0_q12 as u64) * (p1_q12 as u64);
    let pr_q8: u64 = if (reward_bit & 1) == 1 {
        pr1 as u64
    } else {
        (256 - pr1) as u64
    };
    (((a_q24 * pr_q8) >> 8).max(1).min(16_777_216)) as i32
}

/// 17-bit sequential Q7 -> Q24 chain for B1_V2 guaranteeing Q24 positivity and sub-unitary mass conservation.
/// `p_q7_steps[b]` is the predicted Q7 probability in 2..=126 for realized bit `b`
/// (i.e., `pw1` if bit == 1 else `128 - pw1`).
#[inline(always)]
pub fn b1_ctw_chain_q24(p_q7_steps: &[u32; 17]) -> i32 {
    let mut x: u64 = (1u64 << 24) - (1u64 << 17); // 16,646,144
    let mut b = 0usize;
    while b < 17 {
        let p = p_q7_steps[b].clamp(2, 126) as u64;
        x = (x * p) >> 7;
        b += 1;
    }
    (1u64 + x).min(16_777_216) as i32
}

// --- Sealed Telemetry Data Schema ---

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct PriorLedgerRecord {
    pub l_prior_raw_bits: u64,
    pub l_prior_net_bits: u64,
    pub l_library_bits: u64,
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct BlindfoldAuditRecord {
    pub s0_nonlinearity: u32,
    pub s1_nonlinearity: u32,
    pub s0_diff_uniformity: u32,
    pub s1_diff_uniformity: u32,
    pub spn_commitment_sha256: String,
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct TierResultRecord {
    pub tau_95_step: usize,
    pub censored: bool,
    pub pbo_at_tau95: u64,
    pub total_pbo: u64,
    pub prequential_bits: f64,
    pub mean_reward_last_10k: f64,
    pub optimal_reward_rate: f64,
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct SummaryMetricsRecord {
    pub scg_t2: f64,
    pub scg_t23_geom: f64,
    pub caf_marg_t23: f64,
    pub caf_amort_k10: f64,
    pub k_breakeven: Option<u64>,
    pub delta_k_net_bits: f64,
    pub sal_t4: f64,
    pub timeout_traps: u64,
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct DiagnosticProbeRecord {
    pub passive_prequential_bits: f64,
    pub passive_null_kt_bits: f64,
    pub salted_reward_rate: f64,
}

#[derive(Serialize, Deserialize, Debug, Clone, PartialEq)]
pub struct SeedTelemetry {
    pub spec_version: String,
    pub candidate_id: String,
    pub config_mode: String,
    pub master_seed: u64,
    pub wasm_sha256: String,
    pub prior_ledger: PriorLedgerRecord,
    pub blindfold_audit: BlindfoldAuditRecord,
    pub tier_results: BTreeMap<String, TierResultRecord>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub diagnostic_probes: Option<DiagnosticProbeRecord>,
    pub summary_metrics: SummaryMetricsRecord,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn kill3_censoring_loophole_is_closed() {
        // v1.0 double-censored case (1.0x / 1.0x) must strictly fail
        assert_eq!(compute_kill3_blindfold_margin(1.0, true, 1.0, true), -1.0);
        // Censored blindfold vs late A3 mastery (1.0x / 1.2x) must strictly fail
        assert_eq!(compute_kill3_blindfold_margin(1.0, true, 1.2, false), -1.0);
        // Genuine uncensored transfer retaining >= 75% passes (> 0.0)
        let m = compute_kill3_blindfold_margin(18.0, false, 20.0, false);
        assert!(m > 0.25);
    }
}
