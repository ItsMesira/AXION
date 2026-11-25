use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct PairedNonParametricSummary {
    pub n_total: usize,
    pub n_nonzero: usize,
    pub p_one_sided_greater: f64,
    pub rank_biserial: f64,
    pub hodges_lehmann_median: f64,
    pub walsh_ci_95: (f64, f64),
    pub walsh_ci_99: (f64, f64),
}

/// Exact Pratt (1959) one-sided Wilcoxon signed-rank test (H1: median > 0) for N <= 24.
pub fn pratt_wilcoxon_greater(diffs: &[f64]) -> (usize, f64, f64) {
    let n = diffs.len();
    assert!((1..=24).contains(&n), "Exact enumeration supports 1 <= N <= 24");

    let mut indexed: Vec<(f64, i8)> = diffs
        .iter()
        .map(|&d| {
            let s = if d > 0.0 {
                1
            } else if d < 0.0 {
                -1
            } else {
                0
            };
            (d.abs(), s)
        })
        .collect();
    indexed.sort_by(|a, b| a.0.total_cmp(&b.0));

    // Rank all N items (including zeros) using exact doubled ranks (2 * avg_rank)
    let mut nonzero_twice_ranks = Vec::with_capacity(n);
    let mut i = 0usize;
    while i < n {
        let mut j = i + 1;
        while j < n && indexed[j].0 == indexed[i].0 {
            j += 1;
        }
        let twice_avg_rank = ((i + 1) + j) as u64; // 2 * ((i+1 + j) / 2)
        for item in &indexed[i..j] {
            if item.1 != 0 {
                nonzero_twice_ranks.push((twice_avg_rank, item.1 > 0));
            }
        }
        i = j;
    }

    let m = nonzero_twice_ranks.len();
    if m == 0 {
        return (0, 1.0, 0.0);
    }

    let mut obs_twice_w_plus = 0u64;
    let mut total_twice_rank = 0u64;
    for &(tr, is_pos) in &nonzero_twice_ranks {
        total_twice_rank += tr;
        if is_pos {
            obs_twice_w_plus += tr;
        }
    }
    let obs_twice_w_minus = total_twice_rank - obs_twice_w_plus;
    let rank_biserial =
        ((obs_twice_w_plus as f64) - (obs_twice_w_minus as f64)) / (total_twice_rank as f64);

    let total_assignments = 1u64 << m;
    let mut ge_count = 0u64;
    for mask in 0..total_assignments {
        let mut sum = 0u64;
        for (bit, &(tr, _)) in nonzero_twice_ranks.iter().enumerate() {
            if ((mask >> bit) & 1) == 1 {
                sum += tr;
            }
        }
        if sum >= obs_twice_w_plus {
            ge_count += 1;
        }
    }
    let p_val = (ge_count as f64) / (total_assignments as f64);
    (m, p_val, rank_biserial)
}

/// Hodges-Lehmann median estimator and exact Walsh-average confidence intervals.
pub fn hodges_lehmann_walsh(samples: &[f64]) -> (f64, (f64, f64), (f64, f64)) {
    let n = samples.len();
    assert!((1..=24).contains(&n));
    let mut walsh = Vec::with_capacity(n * (n + 1) / 2);
    for i in 0..n {
        for j in i..n {
            walsh.push(0.5 * (samples[i] + samples[j]));
        }
    }
    walsh.sort_by(|a, b| a.total_cmp(b));
    let m = walsh.len();
    let hl = if m % 2 == 1 {
        walsh[m / 2]
    } else {
        0.5 * (walsh[m / 2 - 1] + walsh[m / 2])
    };

    // Exact Wilcoxon null DP over 0..=M
    let mut dp = vec![0u64; m + 1];
    dp[0] = 1;
    for r in 1..=n {
        for s in (r..=m).rev() {
            dp[s] += dp[s - r];
        }
    }
    let total = 1u64 << n;

    let exact_ci = |alpha: f64| -> (f64, f64) {
        let half_budget = ((alpha * 0.5) * (total as f64)).floor() as u64;
        if dp[0] > half_budget {
            return (walsh[0], walsh[m - 1]);
        }
        let mut cum = 0u64;
        let mut max_w = 0usize;
        for (w, &cnt) in dp.iter().enumerate() {
            if cum + cnt <= half_budget {
                cum += cnt;
                max_w = w;
            } else {
                break;
            }
        }
        let lo = max_w.min(m - 1);
        let hi = (m - 1).saturating_sub(lo);
        (walsh[lo.min(hi)], walsh[lo.max(hi)])
    };

    (hl, exact_ci(0.05), exact_ci(0.01))
}

pub fn summarize_paired_shift(shifted_diffs: &[f64]) -> PairedNonParametricSummary {
    let (m, p_val, r_rb) = pratt_wilcoxon_greater(shifted_diffs);
    let (hl, ci95, ci99) = hodges_lehmann_walsh(shifted_diffs);
    PairedNonParametricSummary {
        n_total: shifted_diffs.len(),
        n_nonzero: m,
        p_one_sided_greater: p_val,
        rank_biserial: r_rb,
        hodges_lehmann_median: hl,
        walsh_ci_95: ci95,
        walsh_ci_99: ci99,
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CandidateGateVerdict {
    pub alpha_level: f64,
    pub kill_1a_scg_t2_pass: bool,
    pub kill_1b_vs_b1_pass: bool,
    pub kill_2_prior_net_pass: bool,
    pub kill_3_blindfold_pass: bool,
    pub kill_4_shuffled_lib_pass: bool,
    pub kill_5_sal_pass: bool,
    pub overall_survived: bool,
}

/// Intersection-Union Test (IUT) across all 6 Section 8 gates for a single candidate.
pub fn evaluate_candidate_gates(
    alpha: f64,
    log2_scg_t2_minus_log2_3: &[f64],
    log2_b1_over_cand_minus_log2_1_5: &[f64],
    delta_k_net: &[f64],
    log2_blind_over_a3_minus_log2_0_75: &[f64],
    log2_0_60_minus_log2_a2_over_full: &[f64],
    sal_minus_0_50: &[f64],
) -> CandidateGateVerdict {
    let check = |arr: &[f64]| -> bool {
        let s = summarize_paired_shift(arr);
        s.hodges_lehmann_median > 0.0 && s.p_one_sided_greater <= alpha && s.rank_biserial >= 0.70
    };
    let k1a = check(log2_scg_t2_minus_log2_3);
    let k1b = check(log2_b1_over_cand_minus_log2_1_5);
    let k2 = check(delta_k_net);
    let k3 = check(log2_blind_over_a3_minus_log2_0_75);
    let k4 = check(log2_0_60_minus_log2_a2_over_full);
    let k5 = check(sal_minus_0_50);

    CandidateGateVerdict {
        alpha_level: alpha,
        kill_1a_scg_t2_pass: k1a,
        kill_1b_vs_b1_pass: k1b,
        kill_2_prior_net_pass: k2,
        kill_3_blindfold_pass: k3,
        kill_4_shuffled_lib_pass: k4,
        kill_5_sal_pass: k5,
        overall_survived: k1a && k1b && k2 && k3 && k4 && k5,
    }
}
