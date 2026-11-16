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

const CTW_CAP: usize = 4096;
const CTW_MASK: usize = CTW_CAP - 1;
const CTX_DEPTH: usize = 2;
const MCTS_SIMS: usize = 5;
const MCTS_HORIZON: usize = 3;

struct B1State {
    ctw_nodes: [u64; CTW_CAP],
    rew_q10: [u32; 2048],
    edge_vis: [u32; 2048],
    next_ctx: [u8; 2048],
    root_q: [i32; 8],
    root_n: [u32; 8],
    history_bits: u64,
    last_act: u8,
    rng: u32,
}

static STATE: SyncState<B1State> = SyncState(UnsafeCell::new(B1State {
    ctw_nodes: [0; CTW_CAP],
    rew_q10: [512; 2048],
    edge_vis: [0; 2048],
    next_ctx: [0; 2048],
    root_q: [0; 8],
    root_n: [0; 8],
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

fn ctw_bit_step(
    nodes: &mut [u64; CTW_CAP],
    ctx: u64,
    bit_pos: u32,
    obs_bit: u8,
    update: bool,
) -> u32 {
    let mut path_idx = [0usize; CTX_DEPTH];
    let mut path_pe1 = [64u32; CTX_DEPTH];
    let mut path_vis = [0u32; CTX_DEPTH];
    let mut path_beta = [0i32; CTX_DEPTH]; // Biased by +1024 so unsigned u16 unpack needs zero sign-ext
    let mut path_tag = [0u32; CTX_DEPTH];

    let mut h = (bit_pos << 9) ^ (bit_pos << 3) ^ 0x5A5A_A5A5;
    let mut d = 0usize;
    while d < CTX_DEPTH {
        let cb = ((ctx >> d) & 1) as u32;
        h ^= (h << 7) ^ (h >> 5) ^ (cb << 13) ^ (cb << 2);
        let idx = (h as usize) & CTW_MASK;
        let tag = ((h >> 12) & 0xFFFF) | 1;
        let rec = nodes[idx];
        if (((rec >> 32) as u32) & 0xFFFF) == tag {
            path_pe1[d] = ((rec as u32) & 0x7F).clamp(2, 126);
            path_vis[d] = ((rec >> 8) as u32) & 0xFF;
            path_beta[d] = (((rec >> 16) as u32) & 0xFFFF) as i32 - 1024;
        } else {
            path_pe1[d] = 64;
            path_vis[d] = 0;
            path_beta[d] = 0;
        }
        path_idx[d] = idx;
        path_tag[d] = tag;
        d += 1;
    }

    let mut pw1 = path_pe1[CTX_DEPTH - 1];
    let mut k = CTX_DEPTH - 1;
    while k > 0 {
        k -= 1;
        let child_pw1 = pw1;
        let pe = path_pe1[k];
        let b = path_beta[k];
        pw1 = if b > 64 {
            pe - (pe >> 3) + (child_pw1 >> 3)
        } else if b < -64 {
            (pe >> 3) + child_pw1 - (child_pw1 >> 3)
        } else {
            (pe + child_pw1) >> 1
        }
        .clamp(2, 126);

        if update {
            let pe_hit = if obs_bit == 1 { pe as i32 } else { 128 - (pe as i32) };
            let ch_hit = if obs_bit == 1 {
                child_pw1 as i32
            } else {
                128 - (child_pw1 as i32)
            };
            path_beta[k] = (b + ((pe_hit - ch_hit) >> 1)).clamp(-512, 512);
        }
    }

    if update {
        let target = if obs_bit == 1 { 126i32 } else { 2i32 };
        let mut u = 0usize;
        while u < CTX_DEPTH {
            let v = path_vis[u];
            let shift = if v < 4 { 2 } else if v < 16 { 3 } else { 4 };
            let old_p = path_pe1[u] as i32;
            let new_p = (old_p + ((target - old_p) >> shift)).clamp(2, 126) as u64;
            let new_v = v.saturating_add(1).min(255) as u64;
            let biased_b = ((path_beta[u] + 1024).clamp(0, 2048) as u32) as u64;
            nodes[path_idx[u]] =
                new_p | (new_v << 8) | (biased_b << 16) | ((path_tag[u] as u64) << 32);
            u += 1;
        }
    }
    pw1
}

#[inline(always)]
fn state_hash8(obs: u32, hist: u64) -> u8 {
    let x = obs ^ (obs >> 7) ^ ((hist as u32) << 2);
    ((x ^ (x >> 4)) & 0xFF) as u8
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
    let mut prob_q24 = 1u32 << 24;
    let mut b = 0u32;
    while b < 17 {
        let bit = ((word >> b) & 1) as u8;
        let pw1 = ctw_bit_step(&mut st.ctw_nodes, ctx, b, bit, false);
        let p_q7 = if bit == 1 { pw1 } else { 128 - pw1 };
        prob_q24 = ((prob_q24 * p_q7) >> 7).max(1);
        ctx = (ctx << 1) | (bit as u64);
        b += 1;
    }
    prob_q24 as i32
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, _freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let o_u32 = (obs as u32) & 0xFFFF;
    let r_u8 = (reward & 1) as u8;
    let word = o_u32 | ((r_u8 as u32) << 16);

    let prev_s = state_hash8(((st.history_bits >> 1) as u32) & 0xFFFF, st.history_bits >> 17);
    let mut b = 0u32;
    while b < 17 {
        let bit = ((word >> b) & 1) as u8;
        let _ = ctw_bit_step(&mut st.ctw_nodes, st.history_bits, b, bit, true);
        st.history_bits = (st.history_bits << 1) | (bit as u64);
        b += 1;
    }

    let cur_s = state_hash8(o_u32, st.history_bits);
    let edge = ((prev_s as usize) << 3) | ((st.last_act as usize) & 7);
    let target_r = if r_u8 == 1 { 1024i32 } else { 0i32 };
    let old_r = st.rew_q10[edge] as i32;
    let ev = st.edge_vis[edge];
    let shift = if ev < 4 { 1 } else if ev < 16 { 2 } else { 3 };
    st.rew_q10[edge] = (old_r + ((target_r - old_r) >> shift)).clamp(0, 1024) as u32;
    st.edge_vis[edge] = ev.saturating_add(1);
    st.next_ctx[edge] = cur_s;

    let mut a = 0usize;
    while a < 8 {
        st.root_q[a] = 0;
        st.root_n[a] = 0;
        a += 1;
    }

    let mut sim = 0usize;
    while sim < MCTS_SIMS {
        let mut best_a = (sim + (xorshift32(&mut st.rng) as usize)) & 7;
        if sim >= 3 {
            let mut best_ucb = i32::MIN;
            let mut ra = 0usize;
            while ra < 8 {
                let n = st.root_n[ra];
                let ucb = if n == 0 {
                    2048 + ((xorshift32(&mut st.rng) & 31) as i32)
                } else {
                    st.root_q[ra] + (512 >> n.min(6))
                };
                if ucb > best_ucb {
                    best_ucb = ucb;
                    best_a = ra;
                }
                ra += 1;
            }
        }

        let mut sim_s = cur_s;
        let mut sim_a = best_a;
        let mut ret_q10 = 0i32;
        let mut d = 0usize;
        while d < MCTS_HORIZON {
            let e_idx = ((sim_s as usize) << 3) | (sim_a & 7);
            let r_est = if st.edge_vis[e_idx] == 0 {
                640i32
            } else {
                st.rew_q10[e_idx] as i32
            };
            ret_q10 += r_est >> d;
            sim_s = if st.edge_vis[e_idx] > 0 {
                st.next_ctx[e_idx]
            } else {
                (xorshift32(&mut st.rng) & 0xFF) as u8
            };
            sim_a = (xorshift32(&mut st.rng) & 7) as usize;
            d += 1;
        }

        let old_rq = st.root_q[best_a];
        st.root_q[best_a] = if st.root_n[best_a] == 0 {
            ret_q10
        } else {
            (old_rq + ret_q10) >> 1
        };
        st.root_n[best_a] += 1;
        sim += 1;
    }

    let mut chosen = 0usize;
    let mut best_v = i32::MIN;
    a = 0;
    while a < 8 {
        if st.root_q[a] > best_v {
            best_v = st.root_q[a];
            chosen = a;
        }
        a += 1;
    }
    if (xorshift32(&mut st.rng) & 15) == 0 {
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
