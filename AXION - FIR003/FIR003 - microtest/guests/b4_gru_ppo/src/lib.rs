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

const D_IN: usize = 25;
const D_H: usize = 4;
const CORE_WORDS: usize = 120;

#[repr(C, align(8))]
struct B4Weights {
    w_f: [[f32; D_H]; D_IN],
    w_h: [[f32; D_H]; D_IN],
    u_f: [[f32; D_H]; D_H],
    u_h: [[f32; D_H]; D_H],
    b_f: [f32; D_H],
    b_h: [f32; D_H],
}

struct B4State {
    trunk: B4Weights,
    w_pol: [[f32; D_H]; 8],
    w_val: [f32; D_H],
    h: [f32; D_H],
    prev_h: [f32; D_H],
    prev_val: f32,
    prev_act: usize,
    prev_x_mask: u32,
    step_cnt: u32,
    rng: u32,
}

static STATE: SyncState<B4State> = SyncState(UnsafeCell::new(B4State {
    trunk: B4Weights {
        w_f: [[0.0; D_H]; D_IN],
        w_h: [[0.0; D_H]; D_IN],
        u_f: [[0.0; D_H]; D_H],
        u_h: [[0.0; D_H]; D_H],
        b_f: [0.0; D_H],
        b_h: [0.0; D_H],
    },
    w_pol: [[0.0; D_H]; 8],
    w_val: [0.0; D_H],
    h: [0.0; D_H],
    prev_h: [0.0; D_H],
    prev_val: 0.0,
    prev_act: 0,
    prev_x_mask: 0,
    step_cnt: 0,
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

#[inline(always)]
fn fast_init_w(rng: &mut u32) -> f32 {
    let r = ((xorshift32(rng) & 255) as i32) - 128;
    (r as f32) * 0.001953125
}

#[no_mangle]
pub extern "C" fn core_records_ptr() -> i32 {
    let st = unsafe { &*STATE.0.get() };
    (&st.trunk as *const B4Weights) as i32
}

#[no_mangle]
pub extern "C" fn core_records_len() -> i32 {
    CORE_WORDS as i32
}

#[no_mangle]
pub extern "C" fn init(seed: i64) {
    let st = unsafe { &mut *STATE.0.get() };
    st.rng = ((seed as u32) ^ ((seed >> 32) as u32)) | 1;
    let mut i = 0;
    while i < D_IN {
        let mut j = 0;
        while j < D_H {
            st.trunk.w_f[i][j] = fast_init_w(&mut st.rng);
            st.trunk.w_h[i][j] = fast_init_w(&mut st.rng);
            j += 1;
        }
        i += 1;
    }
    let mut j = 0;
    while j < D_H {
        st.trunk.b_f[j] = 0.25;
        st.w_val[j] = fast_init_w(&mut st.rng);
        let mut k = 0;
        while k < D_H {
            st.trunk.u_f[j][k] = fast_init_w(&mut st.rng);
            st.trunk.u_h[j][k] = fast_init_w(&mut st.rng);
            k += 1;
        }
        let mut a = 0;
        while a < 8 {
            st.w_pol[a][j] = fast_init_w(&mut st.rng);
            a += 1;
        }
        j += 1;
    }
}

#[no_mangle]
pub extern "C" fn act(obs: i32, reward: i32, freeze_flag: i32) -> i32 {
    let st = unsafe { &mut *STATE.0.get() };
    st.step_cnt = st.step_cnt.wrapping_add(1);
    let r_f = (reward & 1) as f32;
    let x_mask: u32 =
        ((obs as u32) & 0xFFFF) | (((reward as u32) & 1) << 16) | (1u32 << (17 + (st.prev_act & 7)));

    let mut zf = [st.trunk.b_f[0], st.trunk.b_f[1], st.trunk.b_f[2], st.trunk.b_f[3]];
    let mut zh = [st.trunk.b_h[0], st.trunk.b_h[1], st.trunk.b_h[2], st.trunk.b_h[3]];
    let mut m = x_mask;
    while m != 0 {
        let bit = m.trailing_zeros() as usize;
        m &= m - 1;
        zf[0] += st.trunk.w_f[bit][0];
        zf[1] += st.trunk.w_f[bit][1];
        zf[2] += st.trunk.w_f[bit][2];
        zf[3] += st.trunk.w_f[bit][3];
        zh[0] += st.trunk.w_h[bit][0];
        zh[1] += st.trunk.w_h[bit][1];
        zh[2] += st.trunk.w_h[bit][2];
        zh[3] += st.trunk.w_h[bit][3];
    }

    let h_old = [st.h[0], st.h[1], st.h[2], st.h[3]];
    let mut f_gate = [0.0f32; D_H];
    let mut h_new = [0.0f32; D_H];
    let mut j = 0usize;
    while j < D_H {
        let af = zf[j]
            + st.trunk.u_f[0][j] * h_old[0]
            + st.trunk.u_f[1][j] * h_old[1]
            + st.trunk.u_f[2][j] * h_old[2]
            + st.trunk.u_f[3][j] * h_old[3];
        // Piecewise-linear clamped gate avoids expensive f32.div (1152 PBOs)
        let fg = (0.5 + 0.25 * af).clamp(0.05, 0.95);
        f_gate[j] = fg;
        j += 1;
    }

    j = 0;
    while j < D_H {
        let ah = zh[j]
            + st.trunk.u_h[0][j] * (f_gate[0] * h_old[0])
            + st.trunk.u_h[1][j] * (f_gate[1] * h_old[1])
            + st.trunk.u_h[2][j] * (f_gate[2] * h_old[2])
            + st.trunk.u_h[3][j] * (f_gate[3] * h_old[3]);
        let cand = (0.5 * ah).clamp(-1.0, 1.0);
        h_new[j] = (1.0 - f_gate[j]) * h_old[j] + f_gate[j] * cand;
        j += 1;
    }

    let v_cur = st.w_val[0] * h_new[0]
        + st.w_val[1] * h_new[1]
        + st.w_val[2] * h_new[2]
        + st.w_val[3] * h_new[3];
    let td_err = (r_f + 0.92 * v_cur - st.prev_val).clamp(-1.0, 1.0);
    let lr = 0.04f32 * td_err;

    j = 0;
    while j < D_H {
        let ph = st.prev_h[j];
        st.w_val[j] = (st.w_val[j] + lr * ph).clamp(-4.0, 4.0);
        st.w_pol[st.prev_act & 7][j] = (st.w_pol[st.prev_act & 7][j] + lr * ph).clamp(-4.0, 4.0);
        j += 1;
    }

    // 8-step online trunk update when M_core is mutable
    if freeze_flag == 0 && (st.step_cnt & 7) == 0 && td_err.abs() > 0.02 {
        let tlr = 0.02f32 * td_err;
        let mut pm = st.prev_x_mask;
        let pa = st.prev_act & 7;
        while pm != 0 {
            let b = pm.trailing_zeros() as usize;
            pm &= pm - 1;
            st.trunk.w_h[b][0] = (st.trunk.w_h[b][0] + tlr * st.w_pol[pa][0]).clamp(-3.0, 3.0);
            st.trunk.w_h[b][1] = (st.trunk.w_h[b][1] + tlr * st.w_pol[pa][1]).clamp(-3.0, 3.0);
            st.trunk.w_h[b][2] = (st.trunk.w_h[b][2] + tlr * st.w_pol[pa][2]).clamp(-3.0, 3.0);
            st.trunk.w_h[b][3] = (st.trunk.w_h[b][3] + tlr * st.w_pol[pa][3]).clamp(-3.0, 3.0);
        }
    }

    let mut logits = [0.0f32; 8];
    let mut max_z = -1.0e9f32;
    let mut a = 0usize;
    while a < 8 {
        let z = st.w_pol[a][0] * h_new[0]
            + st.w_pol[a][1] * h_new[1]
            + st.w_pol[a][2] * h_new[2]
            + st.w_pol[a][3] * h_new[3];
        logits[a] = z;
        if z > max_z {
            max_z = z;
        }
        a += 1;
    }

    let mut weights = [0.0f32; 8];
    let mut w_sum = 0.0f32;
    a = 0;
    while a < 8 {
        let d = (1.0 - 0.35 * (max_z - logits[a])).max(0.05);
        let w = d * d;
        weights[a] = w;
        w_sum += w;
        a += 1;
    }

    let u_rand = ((xorshift32(&mut st.rng) & 0xFFFF) as f32) * (1.0 / 65536.0) * w_sum;
    let mut chosen = 7usize;
    let mut cum = 0.0f32;
    a = 0;
    while a < 8 {
        cum += weights[a];
        if u_rand <= cum {
            chosen = a;
            break;
        }
        a += 1;
    }

    st.prev_h = [h_new[0], h_new[1], h_new[2], h_new[3]];
    st.h = [h_new[0], h_new[1], h_new[2], h_new[3]];
    st.prev_val = v_cur;
    st.prev_act = chosen;
    st.prev_x_mask = x_mask;
    chosen as i32
}

#[no_mangle]
pub extern "C" fn export_state(dst_ptr: i32) -> i32 {
    let st = unsafe { &*STATE.0.get() };
    let src = (&st.trunk as *const B4Weights) as *const u64;
    let dst = dst_ptr as *mut u64;
    let mut i = 0usize;
    while i < CORE_WORDS {
        unsafe { write_volatile(dst.add(i), read_volatile(src.add(i))) };
        i += 1;
    }
    (CORE_WORDS * 8) as i32
}

#[no_mangle]
pub extern "C" fn import_state(src_ptr: i32, len: i32) {
    let st = unsafe { &mut *STATE.0.get() };
    let n = ((len.max(0) as usize) / 8).min(CORE_WORDS);
    let src = src_ptr as *const u64;
    let dst = (&mut st.trunk as *mut B4Weights) as *mut u64;
    let mut i = 0usize;
    while i < n {
        unsafe { write_volatile(dst.add(i), read_volatile(src.add(i))) };
        i += 1;
    }
}
