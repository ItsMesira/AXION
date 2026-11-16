#![no_std]

use core::cell::UnsafeCell;
use core::hint::black_box;
use core::panic::PanicInfo;
use core::ptr::{read_volatile, write_volatile};

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    loop {}
}

struct SyncState<T>(UnsafeCell<T>);
unsafe impl<T> Sync for SyncState<T> {}

const RING_CAP: usize = 8192; // 64 KiB episodic ring (8192 * 8-byte packed records)
const RING_MASK: usize = RING_CAP - 1;
const SCAN_BUDGET: usize = 128;

struct B2State {
    // Each u64 packs: bits 0..47 = 3-step obs suffix, bits 48..50 = action, bits 51..63 = Q-return (u13)
    records: [u64; RING_CAP],
    head: usize,
    filled: usize,
    obs_prev1: u16,
    obs_prev2: u16,
    last_act: u8,
    rng: u64,
}

static STATE: SyncState<B2State> = SyncState(UnsafeCell::new(B2State {
    records: [0; RING_CAP],
    head: 0,
    filled: 0,
    obs_prev1: 0,
    obs_prev2: 0,
    last_act: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift64(s: &mut u64) -> u64 {
    let mut x = *s;
    if x == 0 {
        x = 0x517C_C1B7_2722_0A95;
    }
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *s = x;
    x
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.records.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.filled.min(RING_CAP) as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = black_box((seed as u64) ^ 0x1234_5678_9ABC_DEF1);
    st.head = 0;
    st.filled = 0;
    st.obs_prev1 = 0;
    st.obs_prev2 = 0;
    st.last_act = 0;
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let o_cur = (obs & 0xFFFF) as u16;
    let r_cur = (reward & 1) as u64;

    // Back-propagate discounted reward trace over last 6 transitions when mutable or online binding
    if r_cur == 1 && st.filled > 0 {
        let max_back = st.filled.min(6);
        let mut d = 0usize;
        let mut bonus = 1024u64;
        while d < max_back {
            let idx = st.head.wrapping_sub(1 + d) & RING_MASK;
            let rec = st.records[idx];
            let old_q = (rec >> 51) & 0x1FFF;
            let new_q = (old_q + bonus).min(0x1FFF);
            st.records[idx] = (rec & 0x0007_FFFF_FFFF_FFFF) | (new_q << 51);
            bonus = (bonus * 3) >> 2;
            d += 1;
        }
    }

    let query_sig: u64 =
        (o_cur as u64) | ((st.obs_prev1 as u64) << 16) | ((st.obs_prev2 as u64) << 32);

    // k=5 Hamming nearest-neighbor voting over suffix ring
    let mut action_votes = [1u32; 8];
    if st.filled > 0 {
        let count = st.filled.min(SCAN_BUDGET);
        let stride = (st.filled / count).max(1);
        let start = (xorshift64(&mut st.rng) as usize) & RING_MASK;
        let mut top_dist = [64u32; 5];
        let mut top_act = [0u8; 5];
        let mut top_q = [0u32; 5];

        let mut s = 0usize;
        while s < count {
            let idx = (start + s * stride) & RING_MASK;
            if idx < st.filled {
                let rec = st.records[idx];
                let sig = rec & 0x0000_FFFF_FFFF_FFFF;
                let dist = (sig ^ query_sig).count_ones();
                if dist < top_dist[4] {
                    let act_rec = ((rec >> 48) & 7) as u8;
                    let q_rec = ((rec >> 51) & 0x1FFF) as u32;
                    let mut pos = 4usize;
                    while pos > 0 && dist < top_dist[pos - 1] {
                        top_dist[pos] = top_dist[pos - 1];
                        top_act[pos] = top_act[pos - 1];
                        top_q[pos] = top_q[pos - 1];
                        pos -= 1;
                    }
                    top_dist[pos] = dist;
                    top_act[pos] = act_rec;
                    top_q[pos] = q_rec;
                }
            }
            s += 1;
        }
        let mut k = 0usize;
        while k < 5 {
            let weight = 65u32.saturating_sub(top_dist[k]);
            action_votes[(top_act[k] & 7) as usize] += weight * (top_q[k] + 1);
            k += 1;
        }
    }

    let rnd = xorshift64(&mut st.rng);
    let chosen = if (rnd % 10) == 0 {
        ((rnd >> 8) & 7) as u8
    } else {
        let mut best_a = 0u8;
        let mut best_v = 0u32;
        let mut a = 0usize;
        while a < 8 {
            if action_votes[a] > best_v {
                best_v = action_votes[a];
                best_a = a as u8;
            }
            a += 1;
        }
        best_a
    };

    if freeze_flag == 0 || st.filled < RING_CAP {
        let packed = (query_sig & 0x0000_FFFF_FFFF_FFFF) | ((chosen as u64) << 48);
        st.records[st.head & RING_MASK] = packed;
        st.head = (st.head + 1) & RING_MASK;
        if st.filled < RING_CAP {
            st.filled += 1;
        }
    }

    st.obs_prev2 = st.obs_prev1;
    st.obs_prev1 = o_cur;
    st.last_act = chosen;
    chosen as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let n = st.filled.min(RING_CAP);
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < n {
        unsafe { write_volatile(dst.add(i), st.records[i]) };
        i += 1;
    }
    (n * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(RING_CAP);
    let src = src_ptr as *const u64;
    let mut i = 0usize;
    while i < n {
        st.records[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
    st.filled = n;
    st.head = n & RING_MASK;
}
