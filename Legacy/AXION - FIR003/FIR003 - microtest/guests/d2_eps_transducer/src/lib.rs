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

const MAX_SIGMA: usize = 8; // Power-of-two mask (& 7): zero division/remainder ops
const CORE_LEN: usize = MAX_SIGMA * 8; // 64 64-bit causal transition records

struct D2State {
    core_edges: [u64; CORE_LEN],
    // Packed 16x4-bit marginal nibble profiles (each nibble in 1..=14 represents P(bit=1) = nib/15)
    mu_nib: [u64; MAX_SIGMA],
    alt_nib: [u64; MAX_SIGMA],
    rew_nib: [u8; MAX_SIGMA],
    class_vis: [u32; MAX_SIGMA],
    edge_rew_q10: [[i32; 8]; MAX_SIGMA],
    edge_vis: [[u32; 8]; MAX_SIGMA],
    q_table: [[i32; 8]; MAX_SIGMA],
    act_map: [u8; 8],
    act_delta: [i32; 8],
    num_classes: usize,
    cur_sigma: usize,
    prev_sigma: usize,
    last_raw_act: u8,
    prev_obs: u32,
    steps: u32,
    rng: u32,
}

static STATE: SyncState<D2State> = SyncState(UnsafeCell::new(D2State {
    core_edges: [0; CORE_LEN],
    mu_nib: [0x8888_8888_8888_8888; MAX_SIGMA],
    alt_nib: [0x8888_8888_8888_8888; MAX_SIGMA],
    rew_nib: [2; MAX_SIGMA],
    class_vis: [0; MAX_SIGMA],
    edge_rew_q10: [[0; 8]; MAX_SIGMA],
    edge_vis: [[0; 8]; MAX_SIGMA],
    q_table: [[1024; 8]; MAX_SIGMA],
    act_map: [0, 1, 2, 3, 4, 5, 6, 7],
    act_delta: [0; 8],
    num_classes: 4,
    cur_sigma: 0,
    prev_sigma: 0,
    last_raw_act: 0,
    prev_obs: 0,
    steps: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift32(s: &mut u32) -> u32 {
    let mut x = *s;
    if x == 0 {
        x = 0x9E37_79B9;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    x
}

/// Expand 16-bit observation into 64-bit nibble mask (0xF where bit=1, 0x0 where bit=0) in 5 steps.
#[inline(always)]
fn expand_obs_mask64(obs16: u32) -> u64 {
    let mut x = (obs16 & 0xFFFF) as u64;
    x = (x | (x << 16)) & 0x0000_FFFF_0000_FFFF;
    x = (x | (x << 8)) & 0x00FF_00FF_00FF_00FF;
    x = (x | (x << 4)) & 0x0F0F_0F0F_0F0F_0F0F;
    x = (x | (x << 2)) & 0x3333_3333_3333_3333;
    x = (x | (x << 1)) & 0x5555_5555_5555_5555;
    // Multiply-free bit-duplication from 0x1 to 0xF: (b) | (b<<1) | (b<<2) | (b<<3) via shift-or!
    let low_bits = x & 0x1111_1111_1111_1111;
    let pairs = low_bits | (low_bits << 1);
    pairs | (pairs << 2)
}

/// Exact SWAR sum of all 16 4-bit nibbles in a u64 (~1,056 PBOs total, zero loops).
#[inline(always)]
fn sum_u64_nibbles(x: u64) -> u32 {
    let p = (x & 0x0F0F_0F0F_0F0F_0F0F) + ((x >> 4) & 0x0F0F_0F0F_0F0F_0F0F);
    let q = (p & 0x00FF_00FF_00FF_00FF) + ((p >> 8) & 0x00FF_00FF_00FF_00FF);
    let o = (q & 0x0000_FFFF_0000_FFFF) + ((q >> 16) & 0x0000_FFFF_0000_FFFF);
    ((o + (o >> 32)) & 0xFFFF) as u32
}

#[inline(always)]
fn nibble_l1_div(a: u64, b: u64) -> u32 {
    let mut acc = 0u32;
    let mut k = 0u32;
    while k < 64 {
        let na = ((a >> k) & 0xF) as i32;
        let nb = ((b >> k) & 0xF) as i32;
        acc += (na - nb).unsigned_abs();
        k += 4;
    }
    acc
}

#[inline(always)]
fn update_nibble_ema(prof: u64, obs16: u32) -> u64 {
    let mut out = 0u64;
    let mut b = 0u32;
    while b < 16 {
        let sh = b << 2;
        let cur = ((prof >> sh) & 0xF) as i32;
        let bit = ((obs16 >> b) & 1) as i32;
        let step = if bit == 1 && cur < 14 {
            1
        } else if bit == 0 && cur > 1 {
            -1
        } else {
            0
        };
        out |= ((cur + step) as u64) << sh;
        b += 1;
    }
    out
}

fn refine_partition_step(st: &mut D2State) {
    let s = ((st.steps >> 7) as usize) & 7;
    if s < st.num_classes && st.class_vis[s] >= 40 && st.num_classes < MAX_SIGMA {
        let div = nibble_l1_div(st.mu_nib[s], st.alt_nib[s]);
        if div > 28 {
            let ns = st.num_classes;
            st.num_classes += 1;
            st.mu_nib[ns] = st.alt_nib[s];
            st.alt_nib[ns] = st.alt_nib[s];
            st.class_vis[ns] = 8;
            let mut u = 0usize;
            while u < 8 {
                st.core_edges[(ns << 3) | u] = st.core_edges[(s << 3) | u];
                u += 1;
            }
        }
    } else if s + 1 < st.num_classes && st.class_vis[s] >= 24 && st.class_vis[s + 1] >= 24 {
        if nibble_l1_div(st.mu_nib[s], st.mu_nib[s + 1]) < 10 {
            let s2 = s + 1;
            let mut idx = 0usize;
            while idx < CORE_LEN {
                let rec = st.core_edges[idx];
                if ((rec & 7) as usize) == s2 {
                    st.core_edges[idx] = (rec & !7u64) | (s as u64);
                }
                idx += 1;
            }
        }
    }
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.core_edges.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    CORE_LEN as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = ((seed as u32) ^ ((seed >> 32) as u32)) | 1;
    st.num_classes = 4;
    st.cur_sigma = 0;
    st.prev_sigma = 0;
    st.last_raw_act = 0;
    st.prev_obs = 0;
    st.steps = 0;

    let mut s = 0usize;
    while s < MAX_SIGMA {
        let m = expand_obs_mask64(xorshift32(&mut st.rng));
        st.mu_nib[s] = (m & 0x2222_2222_2222_2222) ^ 0x7777_7777_7777_7777;
        st.alt_nib[s] = 0x8888_8888_8888_8888;
        let mut u = 0usize;
        while u < 8 {
            let nxt = ((s + u) & 3) as u64;
            st.core_edges[(s << 3) | u] = nxt | (1u64 << 48);
            st.q_table[s][u] = 1024;
            u += 1;
        }
        s += 1;
    }
}

#[no_mangle]
pub extern "C" fn query_prequential_q24(obs: i32, reward: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let abs_u = (st.act_map[(st.last_raw_act & 7) as usize] & 7) as usize;
    let rec = st.core_edges[((st.cur_sigma & 7) << 3) | abs_u];
    let pred_s = (rec & 7) as usize;
    let prof = st.mu_nib[pred_s];
    let o_u32 = (obs as u32) & 0xFFFF;

    let mut prob_q24 = 1u32 << 24;
    let mut b = 0u32;
    while b < 16 {
        let nib = (((prof >> (b << 2)) & 0xF) as u32).clamp(1, 15);
        let bit = (o_u32 >> b) & 1;
        let p_q4 = if bit == 1 { nib } else { 16 - nib };
        prob_q24 = ((prob_q24 * p_q4) >> 4).max(1);
        b += 1;
    }
    let rn = (st.rew_nib[pred_s] as u32).clamp(1, 15);
    let pr = if (reward & 1) == 1 { rn } else { 16 - rn };
    (((prob_q24 * pr) >> 4).max(1)) as i32
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    st.steps = st.steps.wrapping_add(1);
    let o_u32 = (obs as u32) & 0xFFFF;
    let r_i32 = reward & 1;
    let raw_u = (st.last_raw_act & 7) as usize;
    let abs_u = (st.act_map[raw_u] & 7) as usize;

    let ham = ((o_u32 ^ st.prev_obs).count_ones() << 4) as i32;
    st.act_delta[raw_u] += (ham - st.act_delta[raw_u]) >> 4;

    let obs_mask = expand_obs_mask64(o_u32);
    let pred_rec = st.core_edges[((st.cur_sigma & 7) << 3) | abs_u];
    let pred_s = ((pred_rec & 7) as usize).min(st.num_classes.saturating_sub(1));

    let mut best_s = pred_s;
    let mut best_err = u32::MAX;
    let mut s = 0usize;
    while s < st.num_classes {
        let prior_pen = if s == pred_s { 0u32 } else { 6u32 };
        let err = sum_u64_nibbles(st.mu_nib[s] ^ obs_mask) + prior_pen;
        if err < best_err {
            best_err = err;
            best_s = s;
        }
        s += 1;
    }

    st.prev_sigma = st.cur_sigma;
    st.cur_sigma = best_s;
    st.class_vis[best_s] = st.class_vis[best_s].saturating_add(1);

    if (st.steps & 3) == 0 {
        st.mu_nib[best_s] = update_nibble_ema(st.mu_nib[best_s], o_u32);
        if (st.prev_sigma & 1) == 1 {
            st.alt_nib[best_s] = update_nibble_ema(st.alt_nib[best_s], o_u32);
        }
    }
    let old_rn = st.rew_nib[best_s] as i32;
    let r_step = if r_i32 == 1 && old_rn < 14 {
        1
    } else if r_i32 == 0 && old_rn > 1 {
        -1
    } else {
        0
    };
    if (st.steps & 7) == 0 {
        st.rew_nib[best_s] = (old_rn + r_step) as u8;
    }

    st.edge_vis[st.prev_sigma][raw_u] = st.edge_vis[st.prev_sigma][raw_u].saturating_add(1);
    let old_r = st.edge_rew_q10[st.prev_sigma][raw_u];
    st.edge_rew_q10[st.prev_sigma][raw_u] =
        (old_r + (((r_i32 * 1024) - old_r) >> 3)).clamp(0, 1024);

    if freeze_flag == 0 {
        let edge_idx = (st.prev_sigma << 3) | abs_u;
        let old_rec = st.core_edges[edge_idx];
        let old_next = (old_rec & 7) as usize;
        let mut conf = ((old_rec >> 32) & 0xFFFF) as u32;
        if old_next == best_s {
            conf = (conf + 1).min(65535);
            st.core_edges[edge_idx] = (old_rec & !(0xFFFFu64 << 32)) | ((conf as u64) << 32);
        } else if conf <= 2 || r_i32 == 1 {
            let inv_mask = ((o_u32 ^ st.prev_obs) as u64) << 16;
            st.core_edges[edge_idx] = (best_s as u64) | inv_mask | (1u64 << 32) | (1u64 << 48);
        } else {
            conf -= 1;
            st.core_edges[edge_idx] = (old_rec & !(0xFFFFu64 << 32)) | ((conf as u64) << 32);
        }
        if (st.steps & 127) == 0 {
            refine_partition_step(st);
        }
    } else if (st.steps & 255) == 0 {
        let u1 = (xorshift32(&mut st.rng) & 7) as usize;
        let u2 = (u1 + 1) & 7;
        if st.act_delta[u1] < st.act_delta[u2] && st.act_map[u1] < st.act_map[u2] {
            st.act_map.swap(u1, u2);
        }
    }

    // Single-state asynchronous R-MAX backup per step (zero modulo, ~4k PBOs)
    let bs = (st.steps as usize) & 7;
    if bs < st.num_classes {
        let mut u = 0usize;
        while u < 8 {
            let au = (st.act_map[u] & 7) as usize;
            let nxt_s = ((st.core_edges[(bs << 3) | au] & 7) as usize)
                .min(st.num_classes.saturating_sub(1));
            let vis = st.edge_vis[bs][u];
            if vis < 12 {
                st.q_table[bs][u] = 1200 - ((vis as i32) * 20);
            } else {
                let mut mx = st.q_table[nxt_s][0];
                let mut nu = 1usize;
                while nu < 8 {
                    if st.q_table[nxt_s][nu] > mx {
                        mx = st.q_table[nxt_s][nu];
                    }
                    nu += 1;
                }
                st.q_table[bs][u] = st.edge_rew_q10[bs][u] + ((mx * 236) >> 8);
            }
            u += 1;
        }
    }

    let mut chosen = 0usize;
    let mut best_q = i32::MIN;
    let mut u = 0usize;
    while u < 8 {
        if st.q_table[best_s][u] > best_q {
            best_q = st.q_table[best_s][u];
            chosen = u;
        }
        u += 1;
    }
    if (xorshift32(&mut st.rng) & 15) == 0 {
        chosen = (xorshift32(&mut st.rng) & 7) as usize;
    }

    st.prev_obs = o_u32;
    st.last_raw_act = chosen as u8;
    chosen as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < CORE_LEN {
        unsafe { write_volatile(dst.add(i), st.core_edges[i]) };
        i += 1;
    }
    (CORE_LEN * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(CORE_LEN);
    let src = src_ptr as *const u64;
    let mut max_cls = 4usize;
    let mut i = 0usize;
    while i < n {
        let rec = unsafe { read_volatile(src.add(i)) };
        st.core_edges[i] = rec;
        let tgt = ((rec & 7) as usize) + 1;
        if ((rec >> 48) & 1) == 1 && tgt > max_cls && tgt <= MAX_SIGMA {
            max_cls = tgt;
        }
        i += 1;
    }
    st.num_classes = max_cls;
}
