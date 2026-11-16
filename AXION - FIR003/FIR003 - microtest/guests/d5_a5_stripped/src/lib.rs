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

const CORE_WORDS: usize = 16;

struct D5A5State {
    // Unfactored flat 16-coset transition table (no null pruning, no commutator factorization)
    flat_cayley: [u64; CORE_WORDS],
    rew_table: [[u16; 8]; 16],
    cur_c: usize,
    last_u: usize,
    rng: u32,
}

static STATE: SyncState<D5A5State> = SyncState(UnsafeCell::new(D5A5State {
    flat_cayley: [0; CORE_WORDS],
    rew_table: [[256; 8]; 16],
    cur_c: 0,
    last_u: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift32(s: &mut u32) -> u32 {
    let mut x = *s;
    if x == 0 {
        x = 0x2468_ACE1;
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
    st.flat_cayley.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    CORE_WORDS as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = (seed as u32) | 1;
    st.cur_c = 0;
    st.last_u = 0;
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let next_c = (((obs as u32) ^ ((obs as u32) >> 6)) & 15) as usize;
    let r = ((reward & 1) * 1024) as i32;

    if freeze_flag == 0 {
        let shift = (st.last_u & 7) * 4;
        st.flat_cayley[st.cur_c] =
            (st.flat_cayley[st.cur_c] & !(0xFu64 << shift)) | ((next_c as u64) << shift);
    }

    let old_r = st.rew_table[st.cur_c][st.last_u] as i32;
    st.rew_table[st.cur_c][st.last_u] = (old_r + ((r - old_r) >> 3)).clamp(0, 1024) as u16;

    let mut chosen = ((xorshift32(&mut st.rng)) & 7) as usize;
    if (xorshift32(&mut st.rng) & 7) != 0 {
        let row = st.flat_cayley[next_c];
        let mut best = -1i32;
        let mut u = 0usize;
        while u < 8 {
            let pred_c = ((row >> (u * 4)) & 15) as usize;
            let sc = (st.rew_table[next_c][u] as i32) + ((st.rew_table[pred_c][0] as i32) >> 1);
            if sc > best {
                best = sc;
                chosen = u;
            }
            u += 1;
        }
    }

    st.cur_c = next_c;
    st.last_u = chosen;
    chosen as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < CORE_WORDS {
        unsafe { write_volatile(dst.add(i), st.flat_cayley[i]) };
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
        st.flat_cayley[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
}
