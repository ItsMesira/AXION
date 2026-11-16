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

const MAX_SIGMA: usize = 16;
const CORE_LEN: usize = MAX_SIGMA * 8;

struct D2A5State {
    core_edges: [u64; CORE_LEN],
    proto_obs: [u16; MAX_SIGMA],
    q_table: [[i32; 8]; MAX_SIGMA],
    num_cls: usize,
    cur_s: usize,
    last_u: usize,
    rng: u32,
}

static STATE: SyncState<D2A5State> = SyncState(UnsafeCell::new(D2A5State {
    core_edges: [0; CORE_LEN],
    proto_obs: [0; MAX_SIGMA],
    q_table: [[256; 8]; MAX_SIGMA],
    num_cls: 1,
    cur_s: 0,
    last_u: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift32(s: &mut u32) -> u32 {
    let mut x = *s;
    if x == 0 {
        x = 0x1357_2468;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    x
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
    st.rng = (seed as u32) | 1;
    st.num_cls = 1;
    st.cur_s = 0;
    st.last_u = 0;
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let o = (obs & 0xFFFF) as u16;
    let r = (reward & 1) * 1024;

    // Stripped fixed Hamming threshold split (no JS scaling, no unifilar merge, no R-MAX sweeps)
    let mut best_s = 0usize;
    let mut best_d = 32u32;
    let mut s = 0usize;
    while s < st.num_cls {
        let d = (o ^ st.proto_obs[s]).count_ones();
        if d < best_d {
            best_d = d;
            best_s = s;
        }
        s += 1;
    }
    if best_d > 5 && st.num_cls < MAX_SIGMA && freeze_flag == 0 {
        best_s = st.num_cls;
        st.proto_obs[best_s] = o;
        st.num_cls += 1;
    }

    if freeze_flag == 0 {
        st.core_edges[st.cur_s * 8 + st.last_u] = best_s as u64;
    }
    let next_est_s = (st.core_edges[best_s * 8] & 15) as usize;
    let max_next = st.q_table[next_est_s][0];
    let old_q = st.q_table[st.cur_s][st.last_u];
    st.q_table[st.cur_s][st.last_u] = old_q + (((r + ((max_next * 220) >> 8)) - old_q) >> 3);

    let mut chosen = ((xorshift32(&mut st.rng)) & 7) as usize;
    if (xorshift32(&mut st.rng) & 7) != 0 {
        let mut bv = i32::MIN;
        let mut a = 0usize;
        while a < 8 {
            if st.q_table[best_s][a] > bv {
                bv = st.q_table[best_s][a];
                chosen = a;
            }
            a += 1;
        }
    }
    st.cur_s = best_s;
    st.last_u = chosen;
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
    let mut i = 0usize;
    while i < n {
        st.core_edges[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
}
