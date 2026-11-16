#![no_std]

use core::cell::UnsafeCell;
use core::panic::PanicInfo;
use core::ptr::{read_volatile, write_volatile};

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    loop {}
}

struct SyncState<T>(UnsafeCell<T>);
unsafe impl<T> Sync for SyncState<T> {}

const CTW_CAP: usize = 8192; // 64 KiB hashed Willems sequential CTW node table
const CTW_MASK: usize = CTW_CAP - 1;
const CTX_DEPTH: usize = 6;
const MCTS_SIMS: usize = 8;
const MCTS_HORIZON: usize = 3;

struct B1State {
    // Each u64 packs: bits 0..15 = c0, bits 16..31 = c1, bits 32..47 = log_beta_q8 (i16), bits 48..63 = tag
    ctw_nodes: [u64; CTW_CAP],
    // Action-conditioned reward/transition context table for rho-UCT rollouts
    rew_model: [u32; 2048], // low 16 = hits, high 16 = visits
    next_ctx_model: [u16; 2048],
    root_q_sum: [i32; 8],
    root_visits: [u32; 8],
    history_bits: u64,
    last_act: u8,
    rng: u32,
}

static STATE: SyncState<B1State> = SyncState(UnsafeCell::new(B1State {
    ctw_nodes: [0; CTW_CAP],
    rew_model: [0; 2048],
    next_ctx_model: [0; 2048],
    root_q_sum: [0; 8],
    root_visits: [0; 8],
    history_bits: 0,
    last_act: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift32(s: &mut u32) -> u32 {
    let mut x = *s;
    if x == 0 {
        x = 0x6C8E_9CF5;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    x
}

/// Fast integer log2 approximation in Q8 for q15 probability p in 1..=32767.
#[inline(always)]
fn log2_q15_to_q8(p_q15: u32) -> i32 {
    let p = p_q15.clamp(1, 32767);
    let lz = p.leading_zeros() as i32; // 17..=31
    let int_part = (16 - lz) << 8; // negative Q8
    let shift = 31 - lz;
    let frac = if shift > 0 {
        (((p - (1 << shift)) << 8) >> shift) as i32
    } else {
        0
    };
    int_part + frac
}

/// Evaluate or update Willems sequential CTW probability P_w(bit=1 | ctx) in Q15 (1..32767).
fn ctw_bit_step(nodes: &mut [u64; CTW_CAP], ctx: u64, bit_pos: u32, obs_bit: u8, update: bool) -> u32 {
    let mut path_idx = [0usize; CTX_DEPTH];
    let mut path_pe1 = [16384u32; CTX_DEPTH];
    let mut path_beta = [0i16; CTX_DEPTH];
    let mut path_tag = [0u16; CTX_DEPTH];

    let mut d = 0usize;
    let mut h = (bit_pos.wrapping_mul(0x9E37_79B9)) ^ 0xA5A5_5A5A;
    while d < CTX_DEPTH {
        let ctx_bit = ((ctx >> d) & 1) as u32;
        h = (h ^ (ctx_bit.wrapping_mul(0x85EB_CA6B))).rotate_left(5).wrapping_mul(0xC2B2_AE35);
        let idx = (h as usize) & CTW_MASK;
        let tag = ((h >> 16) as u16) | 1;
        let rec = nodes[idx];
        let rec_tag = (rec >> 48) as u16;
        let (c0, c1, lbeta) = if rec_tag == tag {
            (
                (rec & 0xFFFF) as u32,
                ((rec >> 16) & 0xFFFF) as u32,
                ((rec >> 32) & 0xFFFF) as i16,
            )
        } else {
            (0, 0, 0)
        };
        // Krichevsky-Trofimov estimator: (2*c1 + 1) / (2*(c0+c1) + 2) in Q15
        let num = ((c1 << 1) + 1) << 15;
        let den = ((c0 + c1) << 1) + 2;
        let pe1 = (num / den).clamp(16, 32752);

        path_idx[d] = idx;
        path_pe1[d] = pe1;
        path_beta[d] = lbeta;
        path_tag[d] = tag;
        d += 1;
    }

    // Bottom-up Bayesian CTW mixture from depth CTX_DEPTH-1 up to root 0
    let mut pw1 = path_pe1[CTX_DEPTH - 1];
    let mut k = CTX_DEPTH - 1;
    while k > 0 {
        k -= 1;
        let lb = (path_beta[k] as i32).clamp(-2048, 2048);
        // Sigmoid mixing weight w = 1 / (1 + 2^(-lb/256)) in Q8 (1..255)
        let w_q8 = (128 + (lb >> 3)).clamp(8, 248) as u32;
        let child_pw1 = pw1;
        pw1 = ((w_q8 * path_pe1[k] + (256 - w_q8) * child_pw1) >> 8).clamp(16, 32752);

        if update {
            let pe_obs = if obs_bit == 1 { path_pe1[k] } else { 32768 - path_pe1[k] };
            let ch_obs = if obs_bit == 1 { child_pw1 } else { 32768 - child_pw1 };
            let delta_lb = log2_q15_to_q8(pe_obs) - log2_q15_to_q8(ch_obs);
            path_beta[k] = ((path_beta[k] as i32) + delta_lb).clamp(-4096, 4096) as i16;
        }
    }

    if update {
        let mut u = 0usize;
        while u < CTX_DEPTH {
            let idx = path_idx[u];
            let tag = path_tag[u];
            let rec = nodes[idx];
            let (mut c0, mut c1) = if ((rec >> 48) as u16) == tag {
                ((rec & 0xFFFF) as u32, ((rec >> 16) & 0xFFFF) as u32)
            } else {
                (0, 0)
            };
            if obs_bit == 1 {
                c1 += 1;
            } else {
                c0 += 1;
            }
            if c0 + c1 > 16384 {
                c0 >>= 1;
                c1 >>= 1;
            }
            let lb_u16 = (path_beta[u] as u16) as u64;
            nodes[idx] = (c0 as u64)
                | ((c1 as u64) << 16)
                | (lb_u16 << 32)
                | ((tag as u64) << 48);
            u += 1;
        }
    }
    pw1
}

#[inline(always)]
fn compress_state_ctx(obs: u16, hist: u64) -> u16 {
    let mixed = ((obs as u32).wrapping_mul(0x9E37_79B9) ^ (hist as u32)) >> 24;
    (mixed & 0xFF) as u16
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.ctw_nodes.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    CTW_CAP as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = ((seed as u32) ^ ((seed >> 32) as u32)) | 1;
    st.history_bits = 0;
    st.last_act = 0;
}

#[no_mangle]
pub extern "C" fn query_prequential_q24(obs: i32, reward: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let word = ((obs as u32) & 0xFFFF) | (((reward as u32) & 1) << 16);
    let mut ctx = st.history_bits;
    let mut prob_q24 = 1u64 << 24;
    let mut b = 0u32;
    while b < 17 {
        let bit = ((word >> b) & 1) as u8;
        let pw1 = ctw_bit_step(&mut st.ctw_nodes, ctx, b, bit, false) as u64;
        let p_obs = if bit == 1 { pw1 } else { 32768 - pw1 };
        prob_q24 = ((prob_q24 * p_obs) >> 15).max(1);
        ctx = (ctx << 1) | (bit as u64);
        b += 1;
    }
    prob_q24.clamp(1, 16_777_216) as i32
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, _freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let o_u16 = (obs & 0xFFFF) as u16;
    let r_u8 = (reward & 1) as u8;
    let word = (o_u16 as u32) | ((r_u8 as u32) << 16);

    // 1. Update sequential CTW across all 17 percept bits (MC-AIXI-CTW continues Bayesian KT updates)
    let prev_s = compress_state_ctx((st.history_bits >> 1) as u16, st.history_bits >> 17);
    let mut b = 0u32;
    while b < 17 {
        let bit = ((word >> b) & 1) as u8;
        let _ = ctw_bit_step(&mut st.ctw_nodes, st.history_bits, b, bit, true);
        st.history_bits = (st.history_bits << 1) | (bit as u64);
        b += 1;
    }

    let cur_s = compress_state_ctx(o_u16, st.history_bits);
    let edge = (((prev_s as usize) & 0xFF) << 3) | ((st.last_act as usize) & 7);
    let entry = st.rew_model[edge];
    let mut hits = (entry & 0xFFFF) + (r_u8 as u32);
    let mut vis = (entry >> 16) + 1;
    if vis > 16384 {
        hits >>= 1;
        vis >>= 1;
    }
    st.rew_model[edge] = (hits & 0xFFFF) | (vis << 16);
    st.next_ctx_model[edge] = cur_s;

    // 2. rho-UCT MCTS planning over learned predictive model
    let mut a = 0usize;
    while a < 8 {
        st.root_q_sum[a] = 0;
        st.root_visits[a] = 0;
        a += 1;
    }

    let mut sim = 0usize;
    while sim < MCTS_SIMS {
        // Root UCB1 selection
        let mut best_root_a = (sim & 7) as usize;
        if sim >= 8 {
            let mut best_ucb = i32::MIN;
            let mut ra = 0usize;
            while ra < 8 {
                let n = st.root_visits[ra].max(1) as i32;
                let mean_q = st.root_q_sum[ra] / n;
                let bonus = 1448 / n; // UCT exploration term in Q10
                let ucb = mean_q + bonus;
                if ucb > best_ucb {
                    best_ucb = ucb;
                    best_root_a = ra;
                }
                ra += 1;
            }
        }

        // Rollout horizon MCTS_HORIZON
        let mut sim_s = cur_s;
        let mut sim_a = best_root_a;
        let mut ret_q10 = 0i32;
        let mut discount_q8 = 256i32;
        let mut d = 0usize;
        while d < MCTS_HORIZON {
            let e_idx = (((sim_s as usize) & 0xFF) << 3) | (sim_a & 7);
            let rm = st.rew_model[e_idx];
            let rh = (rm & 0xFFFF) as i32;
            let rv = (rm >> 16) as i32;
            // KT optimistic Laplace reward estimate in Q10
            let r_est_q10 = ((rh * 1024 + 512) / (rv + 1)).clamp(0, 1024);
            ret_q10 += (r_est_q10 * discount_q8) >> 8;
            discount_q8 = (discount_q8 * 236) >> 8; // gamma = 0.92
            sim_s = if rv > 0 {
                st.next_ctx_model[e_idx]
            } else {
                (xorshift32(&mut st.rng) & 0xFF) as u16
            };
            sim_a = (xorshift32(&mut st.rng) & 7) as usize;
            d += 1;
        }

        st.root_q_sum[best_root_a] += ret_q10;
        st.root_visits[best_root_a] += 1;
        sim += 1;
    }

    let mut chosen = 0usize;
    let mut best_mean = i32::MIN;
    a = 0;
    while a < 8 {
        let v = st.root_q_sum[a] / (st.root_visits[a].max(1) as i32);
        if v > best_mean {
            best_mean = v;
            chosen = a;
        }
        a += 1;
    }
    if (xorshift32(&mut st.rng) & 31) == 0 {
        chosen = (xorshift32(&mut st.rng) & 7) as usize;
    }

    st.last_act = chosen as u8;
    st.history_bits = (st.history_bits << 3) | (chosen as u64);
    chosen as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < CTW_CAP {
        unsafe { write_volatile(dst.add(i), st.ctw_nodes[i]) };
        i += 1;
    }
    (CTW_CAP * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(CTW_CAP);
    let src = src_ptr as *const u64;
    let mut i = 0usize;
    while i < n {
        st.ctw_nodes[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
}
