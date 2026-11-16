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

const CORPUS_CAP: usize = 128;
const NUM_MACROS: usize = 8;
const BUCKETS: usize = 256;
const ARMS: usize = 16;

struct B3State {
    macros: [u64; NUM_MACROS],
    corpus: [u32; CORPUS_CAP],
    work: [u32; CORPUS_CAP],
    valid_mask: [u8; CORPUS_CAP],
    corpus_len: usize,
    corpus_head: usize,
    recent_acts: u32,
    macro_queue: u32,
    macro_rem: u8,
    q_table: [[i32; ARMS]; BUCKETS],
    prev_bucket: usize,
    prev_arm: usize,
    steps: u32,
    rng: u64,
}

static STATE: SyncState<B3State> = SyncState(UnsafeCell::new(B3State {
    macros: [0; NUM_MACROS],
    corpus: [0; CORPUS_CAP],
    work: [0; CORPUS_CAP],
    valid_mask: [0; CORPUS_CAP],
    corpus_len: 0,
    corpus_head: 0,
    recent_acts: 0,
    macro_queue: 0,
    macro_rem: 0,
    q_table: [[0; ARMS]; BUCKETS],
    prev_bucket: 0,
    prev_arm: 0,
    steps: 0,
    rng: 1,
}));

#[inline(always)]
fn xorshift64(s: &mut u64) -> u64 {
    let mut x = *s;
    if x == 0 {
        x = 0xCAFE_BABE_DEAD_BEEF;
    }
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *s = x;
    x
}

fn extract_stitch_macros(st: &mut B3State) {
    if st.corpus_len < 4 {
        return;
    }
    let n = st.corpus_len.min(CORPUS_CAP);
    let mut i = 0usize;
    while i < n {
        let v = unsafe { read_volatile(st.corpus.as_ptr().add(i)) };
        unsafe {
            write_volatile(st.work.as_mut_ptr().add(i), v);
            write_volatile(st.valid_mask.as_mut_ptr().add(i), 0xFFu8);
        }
        i += 1;
    }

    let mut m_idx = 0usize;
    while m_idx < NUM_MACROS {
        let mut best_word = 0u32;
        let mut best_len = 2u8;
        let mut best_util = 0u32;

        let mut src = 0usize;
        while src < n {
            let trace = st.work[src];
            let vmask = st.valid_mask[src];
            let mut l = 2u8;
            while l <= 4 {
                let mask_bits = (1u32 << (l * 3)) - 1;
                let req_v = (1u8 << l) - 1;
                let mut pos = 0u8;
                while pos + l <= 8 {
                    if ((vmask >> pos) & req_v) == req_v {
                        let cand = (trace >> (pos * 3)) & mask_bits;
                        let mut freq = 0u32;
                        let mut k = 0usize;
                        while k < n {
                            let tr2 = st.work[k];
                            let vm2 = st.valid_mask[k];
                            let mut p2 = 0u8;
                            while p2 + l <= 8 {
                                if ((vm2 >> p2) & req_v) == req_v
                                    && ((tr2 >> (p2 * 3)) & mask_bits) == cand
                                {
                                    freq += 1;
                                    break;
                                }
                                p2 += 2;
                            }
                            k += 2;
                        }
                        if freq > 1 {
                            let util = (freq - 1) * ((l - 1) as u32);
                            if util > best_util {
                                best_util = util;
                                best_word = cand;
                                best_len = l;
                            }
                        }
                    }
                    pos += 2;
                }
                l += 1;
            }
            src += 8;
        }

        if best_util == 0 {
            break;
        }
        st.macros[m_idx] = (best_len as u64) | ((best_word as u64) << 4);

        let mask_bits = (1u32 << (best_len * 3)) - 1;
        let req_v = (1u8 << best_len) - 1;
        let mut k = 0usize;
        while k < n {
            let tr2 = st.work[k];
            let mut p2 = 0u8;
            while p2 + best_len <= 8 {
                if ((st.valid_mask[k] >> p2) & req_v) == req_v
                    && ((tr2 >> (p2 * 3)) & mask_bits) == best_word
                {
                    st.valid_mask[k] &= !(req_v << p2);
                    break;
                }
                p2 += 1;
            }
            k += 1;
        }
        m_idx += 1;
    }
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    st.macros.as_ptr() as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    NUM_MACROS as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = (seed as u64) ^ 0x7777_8888_9999_AAAA;
    st.corpus_len = 0;
    st.corpus_head = 0;
    st.recent_acts = 0;
    st.macro_queue = 0;
    st.macro_rem = 0;
    st.prev_bucket = 0;
    st.prev_arm = 0;
    st.steps = 0;
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    st.steps = st.steps.wrapping_add(1);
    let r = reward & 1;
    let bucket = ((((obs as u32) & 0xFFFF).wrapping_mul(0x9E37_79B9)) >> 24) as usize & 255;

    if freeze_flag == 0 && r == 1 {
        st.corpus[st.corpus_head & (CORPUS_CAP - 1)] = st.recent_acts & 0x00FF_FFFF;
        st.corpus_head = (st.corpus_head + 1) & (CORPUS_CAP - 1);
        if st.corpus_len < CORPUS_CAP {
            st.corpus_len += 1;
        }
    }
    if freeze_flag == 0 && (st.steps & 4095) == 0 {
        extract_stitch_macros(st);
    }

    if st.macro_rem > 0 && r == 0 {
        let u = (st.macro_queue & 7) as u8;
        st.macro_queue >>= 3;
        st.macro_rem -= 1;
        st.recent_acts = (st.recent_acts << 3) | (u as u32);
        return u as i32;
    }
    st.macro_rem = 0;

    let mut max_next = st.q_table[bucket][0];
    let mut a = 1usize;
    while a < ARMS {
        if st.q_table[bucket][a] > max_next {
            max_next = st.q_table[bucket][a];
        }
        a += 1;
    }
    let target = (r * 1024) + ((max_next * 230) >> 8);
    let old_q = st.q_table[st.prev_bucket & 255][st.prev_arm & 15];
    st.q_table[st.prev_bucket & 255][st.prev_arm & 15] = old_q + ((target - old_q) >> 3);

    let rnd = xorshift64(&mut st.rng);
    let mut chosen_arm = if (rnd & 7) == 0 {
        ((rnd >> 8) & 15) as usize
    } else {
        let mut best_a = 0usize;
        let mut best_v = i32::MIN;
        let mut k = 0usize;
        while k < ARMS {
            let is_valid = k < 8 || (st.macros[k - 8] & 7) >= 2;
            if is_valid && st.q_table[bucket][k] > best_v {
                best_v = st.q_table[bucket][k];
                best_a = k;
            }
            k += 1;
        }
        best_a
    };

    if chosen_arm >= 8 && (st.macros[chosen_arm - 8] & 7) < 2 {
        chosen_arm &= 7;
    }
    st.prev_bucket = bucket;
    st.prev_arm = chosen_arm;

    let u = if chosen_arm < 8 {
        chosen_arm as u8
    } else {
        let m = st.macros[chosen_arm - 8];
        let mlen = (m & 7) as u8;
        let mseq = ((m >> 4) & 0x00FF_FFFF) as u32;
        st.macro_queue = mseq >> 3;
        st.macro_rem = mlen.saturating_sub(1);
        (mseq & 7) as u8
    };

    st.recent_acts = (st.recent_acts << 3) | (u as u32);
    u as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < NUM_MACROS {
        unsafe { write_volatile(dst.add(i), st.macros[i]) };
        i += 1;
    }
    (NUM_MACROS * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(NUM_MACROS);
    let src = src_ptr as *const u64;
    let mut i = 0usize;
    while i < n {
        st.macros[i] = unsafe { read_volatile(src.add(i)) };
        i += 1;
    }
}
