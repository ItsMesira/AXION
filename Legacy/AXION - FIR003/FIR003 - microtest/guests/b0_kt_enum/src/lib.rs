#![no_std]

use core::cell::UnsafeCell;
use core::hint::black_box;
use core::panic::PanicInfo;

#[panic_handler]
fn panic(_: &PanicInfo) -> ! {
    loop {}
}

struct SyncState<T>(UnsafeCell<T>);
unsafe impl<T> Sync for SyncState<T> {}

const NUM_PROGS: usize = 32;

struct B0State {
    rng: u64,
    prog_code: [u64; NUM_PROGS],
    prog_len: [u8; NUM_PROGS],
    prog_pred_act: [u8; NUM_PROGS],
    prog_score_q8: [i32; NUM_PROGS],
    active_idx: usize,
    hist_reg: u32,
    step_count: u32,
}

static STATE: SyncState<B0State> = SyncState(UnsafeCell::new(B0State {
    rng: 1,
    prog_code: [0; NUM_PROGS],
    prog_len: [8; NUM_PROGS],
    prog_pred_act: [0; NUM_PROGS],
    prog_score_q8: [0; NUM_PROGS],
    active_idx: 0,
    hist_reg: 0,
    step_count: 0,
}));

#[inline(always)]
fn xorshift64(s: &mut u64) -> u64 {
    let mut x = *s;
    if x == 0 {
        x = 0x9E37_79B9_7F4A_7C15;
    }
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    *s = x;
    x
}

/// Execute minimal 8-instruction bit-tape program (`READ_OBS, FLIP, SHL, SHR, JZ, EMIT, NOP, HALT`).
#[inline(always)]
fn eval_bit_tape(code: u64, len: u8, input_tape: u32) -> (u8, u32) {
    let mut tape = input_tape;
    let mut ptr = 0u32;
    let mut emitted = 0u8;
    let mut pc = 0u8;
    let mut steps = 1u32;
    let max_pc = len & 21;

    while pc <= max_pc && steps < 20 {
        let op = ((code >> ((pc as u32) * 3)) & 7) as u8;
        steps += 1;
        match op {
            0 => {
                let bit = (input_tape >> (ptr & 15)) & 1;
                tape = (tape & !(1 << (ptr & 31))) | (bit << (ptr & 31));
            }
            1 => tape ^= 1 << (ptr & 31),
            2 => ptr = ptr.wrapping_sub(1) & 31,
            3 => ptr = ptr.wrapping_add(1) & 31,
            4 => {
                if ((tape >> (ptr & 31)) & 1) == 0 {
                    pc = pc.wrapping_add(1);
                }
            }
            5 => emitted = ((tape >> (ptr & 29)) & 7) as u8,
            6 => {}
            _ => break,
        }
        pc = pc.wrapping_add(1);
    }
    (emitted & 7, steps)
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = (seed as u64) ^ 0xA5A5_5A5A_F0F0_0F0F;
    st.active_idx = 0;
    st.hist_reg = 0;
    st.step_count = 0;
    let mut i = 0;
    while i < NUM_PROGS {
        st.prog_code[i] = black_box(xorshift64(&mut st.rng));
        st.prog_len[i] = black_box(4 + ((i as u8) & 15));
        st.prog_pred_act[i] = 0;
        st.prog_score_q8[i] = 0;
        i += 1;
    }
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, _freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    let r = (reward & 1) as i32;
    st.step_count = st.step_count.wrapping_add(1);

    // Credit active program penalized by Levin Kt cost (3*len + log2(steps))
    let a_idx = st.active_idx & (NUM_PROGS - 1);
    let kt_cost = (st.prog_len[a_idx] as i32) * 3 + 4;
    st.prog_score_q8[a_idx] =
        ((st.prog_score_q8[a_idx] * 251) >> 8) + (r * 1024) - kt_cost;

    // Periodically replace worst-scoring program by fresh Levin-enumerated candidate
    if (st.step_count & 63) == 0 {
        let mut worst_i = 0usize;
        let mut worst_v = st.prog_score_q8[0];
        let mut i = 1usize;
        while i < NUM_PROGS {
            if st.prog_score_q8[i] < worst_v {
                worst_v = st.prog_score_q8[i];
                worst_i = i;
            }
            i += 1;
        }
        st.prog_code[worst_i] = xorshift64(&mut st.rng);
        st.prog_len[worst_i] = 4 + ((xorshift64(&mut st.rng) & 15) as u8);
        st.prog_score_q8[worst_i] = 0;
    }

    let input_word = ((obs as u32) & 0xFFFF) | ((st.hist_reg & 0xFFFF) << 16);
    let mut best_i = 0usize;
    let mut best_v = i32::MIN;
    let mut i = 0usize;
    while i < NUM_PROGS {
        if st.prog_score_q8[i] > best_v {
            best_v = st.prog_score_q8[i];
            best_i = i;
        }
        i += 1;
    }

    let rnd = xorshift64(&mut st.rng);
    let chosen_i = if (rnd & 15) == 0 {
        (rnd >> 8) as usize & (NUM_PROGS - 1)
    } else {
        best_i
    };
    st.active_idx = chosen_i;
    let (u, _) = eval_bit_tape(st.prog_code[chosen_i], st.prog_len[chosen_i], input_word);
    st.hist_reg = (st.hist_reg << 3) | (u as u32);
    u as i32
}

#[no_mangle]
pub extern "C" fn export_state(_dst_ptr: i32) -> i32 {
    0 // Memoryless floor baseline: exports 0 bits
}

#[no_mangle]
pub extern "C" fn import_state(_src_ptr: i32, _len: i32) {}
