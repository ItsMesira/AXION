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

const FACTORS: usize = 2;
const COSETS: usize = 8;
const CORE_WORDS: usize = 24;

struct D5State {
    core_monoid: [u64; CORE_WORDS],
    // SWAR packed 16x4-bit coset profiles (zero inner bit-loops!)
    coset_nib: [[u64; COSETS]; FACTORS],
    gen_activity: [i32; 8],
    bigram_sig: [i32; 64],
    joint_rew_q10: [[i32; 8]; 64],
    joint_best_rew: [i32; 64], // Pre-maintained max_u2 R(nj, u2) for O(8) 2-step lookahead
    joint_vis: [[u32; 8]; 64],
    act_bind: [u8; 8],
    raw_activity: [i32; 8],
    cur_coset: [usize; FACTORS],
    prev_coset: [usize; FACTORS],
    probe_phase: u8,
    probe_u: u8,
    probe_v: u8,
    probe_base_obs: u32,
    prev_obs: u32,
    last_raw_u: u8,
    steps: u32,
    rng: u32,
}

static STATE: SyncState<D5State> = SyncState(UnsafeCell::new(D5State {
    core_monoid: [0; CORE_WORDS],
    coset_nib: [[0x8888_8888_8888_8888; COSETS]; FACTORS],
    gen_activity: [32; 8],
    bigram_sig: [0; 64],
    joint_rew_q10: [[0; 8]; 64],
    joint_best_rew: [550; 64],
    joint_vis: [[0; 8]; 64],
    act_bind: [0, 1, 2, 3, 4, 5, 6, 7],
    raw_activity: [32; 8],
    cur_coset: [0; FACTORS],
    prev_coset: [0; FACTORS],
    probe_phase: 0,
    probe_u: 0,
    probe_v: 1,
    probe_base_obs: 0,
    prev_obs: 0,
    last_raw_u: 0,
    steps: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift32(s: &mut u32) -> u32 {
    let mut x = *s;
    if x == 0 {
        x = 0xCAFE_D00D;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    x
}

#[inline(always)]
fn expand_obs_mask64(obs16: u32) -> u64 {
    let mut x = (obs16 & 0xFFFF) as u64;
    x = (x | (x << 16)) & 0x0000_FFFF_0000_FFFF;
    x = (x | (x << 8)) & 0x00FF_00FF_00FF_00FF;
    x = (x | (x << 4)) & 0x0F0F_0F0F_0F0F_0F0F;
    x = (x | (x << 2)) & 0x3333_3333_3333_3333;
    x = (x | (x << 1)) & 0x5555_5555_5555_5555;
    let low = x & 0x1111_1111_1111_1111;
    let pairs = low | (low << 1);
    pairs | (pairs << 2)
}

#[inline(always)]
fn sum_u64_nibbles(x: u64) -> u32 {
    let p = (x & 0x0F0F_0F0F_0F0F_0F0F) + ((x >> 4) & 0x0F0F_0F0F_0F0F_0F0F);
    let q = (p & 0x00FF_00FF_00FF_00FF) + ((p >> 8) & 0x00FF_00FF_00FF_00FF);
    let o = (q & 0x0000_FFFF_0000_FFFF) + ((q >> 16) & 0x0000_FFFF_0000_FFFF);
    ((o + (o >> 32)) & 0xFFFF) as u32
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

/// Amortized monoid quotient rebuild (~9k PBOs when triggered).
fn rebuild_monoid_quotient(st: &mut D5State) {
    let mut min_act = i32::MAX;
    let mut max_act = 0i32;
    let mut g = 0usize;
    while g < 8 {
        if st.gen_activity[g] < min_act {
            min_act = st.gen_activity[g];
        }
        if st.gen_activity[g] > max_act {
            max_act = st.gen_activity[g];
        }
        g += 1;
    }
    let null_thresh = min_act + ((max_act - min_act) >> 2);

    let mut active_gens = 0u32;
    g = 0;
    while g < 8 {
        let is_null = (max_act - min_act > 12) && (st.gen_activity[g] <= null_thresh);
        if !is_null {
            active_gens |= 1 << g;
        }
        let mut noncomm = 0u32;
        let mut h = 0usize;
        while h < 8 {
            if h != g {
                let d = (st.bigram_sig[(g << 3) | h] - st.bigram_sig[(h << 3) | g]).abs();
                if d > 18 {
                    noncomm |= 1 << h;
                }
            }
            h += 1;
        }
        st.core_monoid[g] = u64::from(is_null) | ((noncomm as u64) << 8);
        g += 1;
    }

    let seed_g = if active_gens != 0 {
        active_gens.trailing_zeros() as usize
    } else {
        0
    };
    let f0_mask = (((st.core_monoid[seed_g] >> 8) as u32) & 0xFF) | (1 << seed_g);
    g = 0;
    while g < 8 {
        let rec = st.core_monoid[g];
        let is_null = (rec & 1) == 1;
        let fid: u64 = if is_null || ((f0_mask >> g) & 1) == 1 {
            0
        } else {
            1
        };
        st.core_monoid[g] = (rec & !(3u64 << 1)) | (fid << 1);
        g += 1;
    }

    let mut f = 0usize;
    while f < FACTORS {
        let mut c = 0usize;
        while c < COSETS {
            let idx = 8 + (f << 3) + c;
            let mut row = st.core_monoid[idx];
            let mut u = 0usize;
            while u < 8 {
                let gr = st.core_monoid[u];
                if (gr & 1) == 1 || (((gr >> 1) & 3) as usize) != f {
                    let sh = u << 2;
                    row = (row & !(0xFu64 << sh)) | ((c as u64) << sh);
                }
                u += 1;
            }
            st.core_monoid[idx] = row;
            c += 1;
        }
        f += 1;
    }
}

#[inline(always)]
fn cayley_step(core: &[u64; CORE_WORDS], f: usize, coset: usize, gen_g: usize) -> usize {
    let row = core[8 + (f << 3) + (coset & 7)];
    ((row >> ((gen_g & 7) << 2)) & 7) as usize
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.core_monoid.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    CORE_WORDS as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = ((seed as u32) ^ ((seed >> 32) as u32)) | 1;
    st.steps = 0;
    st.probe_phase = 0;

    let mut f = 0usize;
    while f < FACTORS {
        let mut c = 0usize;
        while c < COSETS {
            let mut row = 0u64;
            let mut g = 0usize;
            while g < 8 {
                row |= (((c + g + 1) & 7) as u64) << (g << 2);
                g += 1;
            }
            st.core_monoid[8 + (f << 3) + c] = row;
            let m = expand_obs_mask64(xorshift32(&mut st.rng));
            st.coset_nib[f][c] = (m & 0x2222_2222_2222_2222) ^ 0x7777_7777_7777_7777;
            c += 1;
        }
        f += 1;
    }
}

#[no_mangle]
pub extern "C" fn query_prequential_q24(obs: i32, reward: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let g = (st.act_bind[(st.last_raw_u & 7) as usize] & 7) as usize;
    let c0 = cayley_step(&st.core_monoid, 0, st.cur_coset[0], g);
    let c1 = cayley_step(&st.core_monoid, 1, st.cur_coset[1], g);
    let p0 = st.coset_nib[0][c0];
    let p1 = st.coset_nib[1][c1];
    let o_u32 = (obs as u32) & 0xFFFF;

    let mut prob_q24 = 1u32 << 24;
    let mut b = 0u32;
    while b < 16 {
        let sh = b << 2;
        let n_mix = ((((p0 >> sh) & 0xF) + ((p1 >> sh) & 0xF)) as u32).clamp(2, 30);
        let bit = (o_u32 >> b) & 1;
        let p_q5 = if bit == 1 { n_mix } else { 32 - n_mix };
        prob_q24 = ((prob_q24 * p_q5) >> 5).max(1);
        b += 1;
    }
    let joint = (st.cur_coset[0] << 3) | st.cur_coset[1];
    let pr1 = ((st.joint_rew_q10[joint][g] >> 5) as u32).clamp(1, 31);
    let pr = if (reward & 1) == 1 { pr1 } else { 32 - pr1 };
    (((prob_q24 * pr) >> 5).max(1)) as i32
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    st.steps = st.steps.wrapping_add(1);
    let o_u32 = (obs as u32) & 0xFFFF;
    let r_i32 = reward & 1;
    let raw_u = (st.last_raw_u & 7) as usize;
    let abs_g = (st.act_bind[raw_u] & 7) as usize;

    let ham = ((o_u32 ^ st.prev_obs).count_ones() << 4) as i32;
    st.gen_activity[abs_g] += (ham - st.gen_activity[abs_g]) >> 5;
    st.raw_activity[raw_u] += (ham - st.raw_activity[raw_u]) >> 5;

    let obs_mask = expand_obs_mask64(o_u32);
    let mut f = 0usize;
    while f < FACTORS {
        let pred_c = cayley_step(&st.core_monoid, f, st.cur_coset[f], abs_g);
        let mut best_c = pred_c;
        let mut best_err = u32::MAX;
        let mut c = 0usize;
        while c < COSETS {
            let pen = if c == pred_c { 0u32 } else { 5u32 };
            let err = sum_u64_nibbles(st.coset_nib[f][c] ^ obs_mask) + pen;
            if err < best_err {
                best_err = err;
                best_c = c;
            }
            c += 1;
        }
        st.prev_coset[f] = st.cur_coset[f];
        st.cur_coset[f] = best_c;
        if (st.steps & 3) == 0 {
            st.coset_nib[f][best_c] = update_nibble_ema(st.coset_nib[f][best_c], o_u32);
        }
        f += 1;
    }

    let prev_j = ((st.prev_coset[0] & 7) << 3) | (st.prev_coset[1] & 7);
    let cur_j = ((st.cur_coset[0] & 7) << 3) | (st.cur_coset[1] & 7);
    let old_jr = st.joint_rew_q10[prev_j][abs_g];
    let new_jr = (old_jr + (((r_i32 * 1024) - old_jr) >> 3)).clamp(0, 1024);
    st.joint_rew_q10[prev_j][abs_g] = new_jr;
    st.joint_vis[prev_j][abs_g] = st.joint_vis[prev_j][abs_g].saturating_add(1);
    if new_jr > st.joint_best_rew[prev_j] || (st.steps & 63) == 0 {
        let mut mx = 0i32;
        let mut k = 0usize;
        while k < 8 {
            let v = if st.joint_vis[prev_j][k] < 4 {
                550
            } else {
                st.joint_rew_q10[prev_j][k]
            };
            if v > mx {
                mx = v;
            }
            k += 1;
        }
        st.joint_best_rew[prev_j] = mx;
    }

    if freeze_flag == 0 {
        f = 0;
        while f < FACTORS {
            let gr = st.core_monoid[abs_g];
            if (gr & 1) == 0 && (((gr >> 1) & 3) as usize) == f {
                let ridx = 8 + (f << 3) + st.prev_coset[f];
                let sh = abs_g << 2;
                st.core_monoid[ridx] =
                    (st.core_monoid[ridx] & !(0xFu64 << sh)) | ((st.cur_coset[f] as u64) << sh);
            }
            f += 1;
        }

        if st.probe_phase == 2 {
            let pidx = (((st.probe_u as usize) & 7) << 3) | ((st.probe_v as usize) & 7);
            let sig = (((o_u32 ^ st.probe_base_obs) & 0x5555).count_ones() << 4) as i32;
            st.bigram_sig[pidx] += (sig - st.bigram_sig[pidx]) >> 4;
            st.probe_phase = 0;
        }

        if (st.steps & 255) == 0 {
            rebuild_monoid_quotient(st);
        }

        if st.probe_phase == 1 {
            st.probe_phase = 2;
            st.prev_obs = o_u32;
            st.last_raw_u = st.probe_v;
            return st.probe_v as i32;
        } else if (st.steps & 15) == 0 {
            let r = xorshift32(&mut st.rng);
            st.probe_u = (r & 7) as u8;
            st.probe_v = ((r >> 3) & 7) as u8;
            st.probe_base_obs = o_u32;
            st.probe_phase = 1;
            st.prev_obs = o_u32;
            st.last_raw_u = st.probe_u;
            return st.probe_u as i32;
        }
    } else if (st.steps & 255) == 0 {
        let u1 = (xorshift32(&mut st.rng) & 7) as usize;
        let u2 = (u1 + 1) & 7;
        let g1_null = (st.core_monoid[st.act_bind[u1] as usize] & 1) == 1;
        let g2_null = (st.core_monoid[st.act_bind[u2] as usize] & 1) == 1;
        if g1_null && !g2_null && st.raw_activity[u1] > st.raw_activity[u2] + 8 {
            st.act_bind.swap(u1, u2);
        }
    }

    // Fast O(8) 2-step Cartesian Cayley planner
    let mut best_raw = 0usize;
    let mut best_score = i32::MIN;
    let mut u1 = 0usize;
    while u1 < 8 {
        let g1 = (st.act_bind[u1] & 7) as usize;
        if (st.core_monoid[g1] & 1) == 1 && st.steps > 1024 {
            u1 += 1;
            continue;
        }
        let n0 = cayley_step(&st.core_monoid, 0, st.cur_coset[0], g1);
        let n1 = cayley_step(&st.core_monoid, 1, st.cur_coset[1], g1);
        let nj = (n0 << 3) | n1;
        let r1 = if st.joint_vis[cur_j][g1] < 8 {
            700
        } else {
            st.joint_rew_q10[cur_j][g1]
        };
        let score = r1 + ((st.joint_best_rew[nj] * 230) >> 8);
        if score > best_score {
            best_score = score;
            best_raw = u1;
        }
        u1 += 1;
    }

    if (xorshift32(&mut st.rng) & 15) == 0 {
        best_raw = (xorshift32(&mut st.rng) & 7) as usize;
    }

    st.prev_obs = o_u32;
    st.last_raw_u = best_raw as u8;
    best_raw as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < CORE_WORDS {
        unsafe { write_volatile(dst.add(i), st.core_monoid[i]) };
        i += 1;
    }
    (CORE_WORDS * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(CORE_WORDS);
    let src = src_ptr as *const u64;
    let mut i = 0usize;
    while i < n {
        st.core_monoid[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
}
