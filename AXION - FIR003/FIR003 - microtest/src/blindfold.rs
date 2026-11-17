use hkdf::Hkdf;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// Four-rung Sensory Prior-Ladder for v2.0.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum SensoryRung {
    Identity,
    Gf2Linear,
    Sbox4Bit,
    Spn8Bit,
}

impl SensoryRung {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Identity => "IDENTITY",
            Self::Gf2Linear => "GF2_LINEAR",
            Self::Sbox4Bit => "SBOX_4BIT",
            Self::Spn8Bit => "SPN_8BIT",
        }
    }
}

/// Deterministic RFC 8439 ChaCha20 CSPRNG (zero OS entropy calls).
#[derive(Clone)]
pub struct ChaCha20Rng {
    key: [u32; 8],
    nonce: [u32; 3],
    counter: u32,
    buf: [u8; 64],
    pos: usize,
}

impl ChaCha20Rng {
    pub fn from_seed_and_domain(master_seed: u64, domain_tag: &str) -> Self {
        let hk = Hkdf::<Sha256>::new(None, &master_seed.to_le_bytes());
        let mut okm = [0u8; 44];
        hk.expand(domain_tag.as_bytes(), &mut okm)
            .expect("44-byte HKDF-SHA256 expansion is valid");

        let mut key = [0u32; 8];
        for i in 0..8 {
            key[i] = u32::from_le_bytes(okm[i * 4..i * 4 + 4].try_into().unwrap());
        }
        let mut nonce = [0u32; 3];
        for i in 0..3 {
            nonce[i] = u32::from_le_bytes(okm[32 + i * 4..36 + i * 4].try_into().unwrap());
        }
        Self {
            key,
            nonce,
            counter: 0,
            buf: [0u8; 64],
            pos: 64,
        }
    }

    #[inline]
    fn quarter_round(s: &mut [u32; 16], a: usize, b: usize, c: usize, d: usize) {
        s[a] = s[a].wrapping_add(s[b]);
        s[d] = (s[d] ^ s[a]).rotate_left(16);
        s[c] = s[c].wrapping_add(s[d]);
        s[b] = (s[b] ^ s[c]).rotate_left(12);
        s[a] = s[a].wrapping_add(s[b]);
        s[d] = (s[d] ^ s[a]).rotate_left(8);
        s[c] = s[c].wrapping_add(s[d]);
        s[b] = (s[b] ^ s[c]).rotate_left(7);
    }

    fn refill(&mut self) {
        let mut state = [
            0x6170_7865,
            0x3320_646e,
            0x7962_2d32,
            0x6b20_6574,
            self.key[0],
            self.key[1],
            self.key[2],
            self.key[3],
            self.key[4],
            self.key[5],
            self.key[6],
            self.key[7],
            self.counter,
            self.nonce[0],
            self.nonce[1],
            self.nonce[2],
        ];
        let initial = state;
        for _ in 0..10 {
            Self::quarter_round(&mut state, 0, 4, 8, 12);
            Self::quarter_round(&mut state, 1, 5, 9, 13);
            Self::quarter_round(&mut state, 2, 6, 10, 14);
            Self::quarter_round(&mut state, 3, 7, 11, 15);
            Self::quarter_round(&mut state, 0, 5, 10, 15);
            Self::quarter_round(&mut state, 1, 6, 11, 12);
            Self::quarter_round(&mut state, 2, 7, 8, 13);
            Self::quarter_round(&mut state, 3, 4, 9, 14);
        }
        for i in 0..16 {
            let word = state[i].wrapping_add(initial[i]).to_le_bytes();
            self.buf[i * 4..i * 4 + 4].copy_from_slice(&word);
        }
        self.counter = self.counter.wrapping_add(1);
        self.pos = 0;
    }

    pub fn next_u32(&mut self) -> u32 {
        if self.pos + 4 > 64 {
            self.refill();
        }
        let v = u32::from_le_bytes(self.buf[self.pos..self.pos + 4].try_into().unwrap());
        self.pos += 4;
        v
    }

    pub fn next_u64(&mut self) -> u64 {
        let lo = self.next_u32() as u64;
        let hi = self.next_u32() as u64;
        (hi << 32) | lo
    }

    /// Unbiased Lemire/rejection bounded integer in `0..bound`.
    pub fn gen_bounded(&mut self, bound: u32) -> u32 {
        assert!(bound > 0);
        let threshold = bound.wrapping_neg() % bound;
        loop {
            let x = self.next_u32();
            let m = (x as u64) * (bound as u64);
            let l = m as u32;
            if l >= threshold {
                return (m >> 32) as u32;
            }
        }
    }

    pub fn shuffle<T>(&mut self, slice: &mut [T]) {
        for i in (1..slice.len()).rev() {
            let j = self.gen_bounded((i + 1) as u32) as usize;
            slice.swap(i, j);
        }
    }
}

/// Compute exact Walsh-Hadamard nonlinearity NL(S) for an 8-bit bijection.
pub fn sbox_nonlinearity(sbox: &[u8; 256]) -> u32 {
    let mut max_abs_walsh: i32 = 0;
    for v in 1u16..=255 {
        let mut f = [0i32; 256];
        for x in 0..256 {
            let parity = ((sbox[x] as u16) & v).count_ones() & 1;
            f[x] = if parity == 0 { 1 } else { -1 };
        }
        let mut len = 1;
        while len < 256 {
            let step = len << 1;
            let mut i = 0;
            while i < 256 {
                for j in 0..len {
                    let a = f[i + j];
                    let b = f[i + j + len];
                    f[i + j] = a + b;
                    f[i + j + len] = a - b;
                }
                i += step;
            }
            len = step;
        }
        for &w in &f {
            let aw = w.abs();
            if aw > max_abs_walsh {
                max_abs_walsh = aw;
            }
        }
    }
    (128 - (max_abs_walsh / 2)) as u32
}

/// Compute exact differential uniformity Delta(S) for an 8-bit bijection.
pub fn sbox_differential_uniformity(sbox: &[u8; 256]) -> u32 {
    let mut max_cnt = 0u32;
    for alpha in 1usize..=255 {
        let mut counts = [0u16; 256];
        for x in 0usize..256 {
            let dy = (sbox[x] ^ sbox[x ^ alpha]) as usize;
            counts[dy] += 1;
            if (counts[dy] as u32) > max_cnt {
                max_cnt = counts[dy] as u32;
            }
        }
    }
    max_cnt
}

pub fn sbox_is_derangement_and_anti_derangement(sbox: &[u8; 256]) -> bool {
    for (x, &y) in sbox.iter().enumerate() {
        let xb = x as u8;
        if y == xb || y == (xb ^ 0xFF) {
            return false;
        }
    }
    true
}

fn sbox4_nonlinearity(q: &[u8; 16]) -> u32 {
    let mut max_abs_walsh: i32 = 0;
    for v in 1u8..=15 {
        let mut f = [0i32; 16];
        for x in 0..16 {
            let parity = (q[x] & v).count_ones() & 1;
            f[x] = if parity == 0 { 1 } else { -1 };
        }
        let mut len = 1;
        while len < 16 {
            let step = len << 1;
            let mut i = 0;
            while i < 16 {
                for j in 0..len {
                    let a = f[i + j];
                    let b = f[i + j + len];
                    f[i + j] = a + b;
                    f[i + j + len] = a - b;
                }
                i += step;
            }
            len = step;
        }
        for &w in &f {
            let aw = w.abs();
            if aw > max_abs_walsh {
                max_abs_walsh = aw;
            }
        }
    }
    (8 - (max_abs_walsh / 2)) as u32
}

fn sbox4_differential_uniformity(q: &[u8; 16]) -> u32 {
    let mut max_cnt = 0u32;
    for alpha in 1usize..=15 {
        let mut counts = [0u8; 16];
        for x in 0usize..16 {
            let dy = (q[x] ^ q[x ^ alpha]) as usize;
            counts[dy] += 1;
            if (counts[dy] as u32) > max_cnt {
                max_cnt = counts[dy] as u32;
            }
        }
    }
    max_cnt
}

fn gf2_cols_invertible(cols: &[u8; 8]) -> bool {
    let mut mat = *cols;
    for pivot in 0..8 {
        let Some(sel) = (pivot..8).find(|&r| ((mat[r] >> pivot) & 1) == 1) else {
            return false;
        };
        mat.swap(pivot, sel);
        let prow = mat[pivot];
        for r in 0..8 {
            if r != pivot && ((mat[r] >> pivot) & 1) == 1 {
                mat[r] ^= prow;
            }
        }
    }
    true
}

/// Secret 1-layer Wire-Permuted Dual-Byte Blindfold + Action Derangement across all 4 Sensory Rungs.
#[derive(Clone)]
pub struct SpnBlindfold {
    pub rung: SensoryRung,
    pub pi_in: [u8; 16],
    pub pi_out: [u8; 16],
    pub s0: [u8; 256],
    pub s1: [u8; 256],
    pub pi_a: [u8; 8],
    pub pi_a_inv: [u8; 8],
    pub s0_nl: u32,
    pub s1_nl: u32,
    pub s0_du: u32,
    pub s1_du: u32,
    pub commitment_sha256: String,
    pi_in_inv: [u8; 16],
    pi_out_inv: [u8; 16],
    s0_inv: [u8; 256],
    s1_inv: [u8; 256],
}

impl SpnBlindfold {
    /// Generate a blindfold at a specified rung of the v2.0 Sensory Prior-Ladder.
    pub fn generate_rung(master_seed: u64, domain_tag: &str, rung: SensoryRung) -> Self {
        match rung {
            SensoryRung::Identity => Self::identity(),
            SensoryRung::Spn8Bit => Self::generate(master_seed, domain_tag),
            SensoryRung::Gf2Linear => {
                let tag = format!("{domain_tag}::GF2_LINEAR");
                let mut rng = ChaCha20Rng::from_seed_and_domain(master_seed, &tag);
                let pi_in = Self::sample_pi_in(&mut rng, false);
                let pi_out = Self::sample_pi_out(&mut rng);
                let (s0, s0_nl, s0_du) = Self::sample_gf2_affine_sbox(&mut rng);
                let (s1, s1_nl, s1_du) = Self::sample_gf2_affine_sbox(&mut rng);
                let pi_a = Self::sample_action_derangement(&mut rng);
                Self::from_components(
                    SensoryRung::Gf2Linear,
                    pi_in,
                    pi_out,
                    s0,
                    s1,
                    pi_a,
                    s0_nl,
                    s1_nl,
                    s0_du,
                    s1_du,
                )
            }
            SensoryRung::Sbox4Bit => {
                let tag = format!("{domain_tag}::SBOX_4BIT");
                let mut rng = ChaCha20Rng::from_seed_and_domain(master_seed, &tag);
                let pi_in = Self::sample_pi_in(&mut rng, true);
                let pi_out = Self::sample_pi_out(&mut rng);
                let (s0, s0_nl, s0_du) = Self::sample_dual_4bit_sbox(&mut rng);
                let (s1, s1_nl, s1_du) = Self::sample_dual_4bit_sbox(&mut rng);
                let pi_a = Self::sample_action_derangement(&mut rng);
                Self::from_components(
                    SensoryRung::Sbox4Bit,
                    pi_in,
                    pi_out,
                    s0,
                    s1,
                    pi_a,
                    s0_nl,
                    s1_nl,
                    s0_du,
                    s1_du,
                )
            }
        }
    }

    /// Generate the full Rung-3 8-bit SPN blindfold (bit-exact with v1.0).
    pub fn generate(master_seed: u64, domain_tag: &str) -> Self {
        let mut rng = ChaCha20Rng::from_seed_and_domain(master_seed, domain_tag);
        let pi_in = Self::sample_pi_in(&mut rng, false);
        let pi_out = Self::sample_pi_out(&mut rng);
        let (s0, s0_nl, s0_du) = Self::sample_sbox(&mut rng);
        let (s1, s1_nl, s1_du) = Self::sample_sbox(&mut rng);
        let pi_a = Self::sample_action_derangement(&mut rng);
        Self::from_components(
            SensoryRung::Spn8Bit,
            pi_in,
            pi_out,
            s0,
            s1,
            pi_a,
            s0_nl,
            s1_nl,
            s0_du,
            s1_du,
        )
    }

    pub fn identity() -> Self {
        let mut pi16 = [0u8; 16];
        for i in 0..16 {
            pi16[i] = i as u8;
        }
        let mut s256 = [0u8; 256];
        for i in 0..256 {
            s256[i] = i as u8;
        }
        let mut pi8 = [0u8; 8];
        for i in 0..8 {
            pi8[i] = i as u8;
        }
        Self::from_components(
            SensoryRung::Identity,
            pi16,
            pi16,
            s256,
            s256,
            pi8,
            0,
            0,
            256,
            256,
        )
    }

    #[allow(clippy::too_many_arguments)]
    fn from_components(
        rung: SensoryRung,
        pi_in: [u8; 16],
        pi_out: [u8; 16],
        s0: [u8; 256],
        s1: [u8; 256],
        pi_a: [u8; 8],
        s0_nl: u32,
        s1_nl: u32,
        s0_du: u32,
        s1_du: u32,
    ) -> Self {
        let mut pi_a_inv = [0u8; 8];
        for (a, &u) in pi_a.iter().enumerate() {
            pi_a_inv[u as usize] = a as u8;
        }
        let mut pi_in_inv = [0u8; 16];
        let mut pi_out_inv = [0u8; 16];
        for i in 0..16 {
            pi_in_inv[pi_in[i] as usize] = i as u8;
            pi_out_inv[pi_out[i] as usize] = i as u8;
        }
        let mut s0_inv = [0u8; 256];
        let mut s1_inv = [0u8; 256];
        for x in 0..256 {
            s0_inv[s0[x] as usize] = x as u8;
            s1_inv[s1[x] as usize] = x as u8;
        }

        let mut hasher = Sha256::new();
        hasher.update(pi_in);
        hasher.update(s0);
        hasher.update(s1);
        hasher.update(pi_out);
        hasher.update(pi_a);
        let commitment_sha256 = hex::encode(hasher.finalize());

        Self {
            rung,
            pi_in,
            pi_out,
            s0,
            s1,
            pi_a,
            pi_a_inv,
            s0_nl,
            s1_nl,
            s0_du,
            s1_du,
            commitment_sha256,
            pi_in_inv,
            pi_out_inv,
            s0_inv,
            s1_inv,
        }
    }

    fn sample_pi_in(rng: &mut ChaCha20Rng, cap_nibble_lfsr: bool) -> [u8; 16] {
        loop {
            let mut perm = [0u8; 16];
            for (i, slot) in perm.iter_mut().enumerate() {
                *slot = i as u8;
            }
            rng.shuffle(&mut perm);
            let mut l1 = 0;
            let mut l2 = 0;
            let mut l3 = 0;
            for &src in &perm[0..8] {
                if src < 6 {
                    l1 += 1;
                } else if src < 10 {
                    l2 += 1;
                } else {
                    l3 += 1;
                }
            }
            if l1 != 3 || l2 != 2 || l3 != 3 {
                continue;
            }
            if cap_nibble_lfsr
                && !perm
                    .chunks_exact(4)
                    .all(|nib| nib.iter().filter(|&&src| src >= 10).count() <= 2)
            {
                continue;
            }
            return perm;
        }
    }

    fn sample_pi_out(rng: &mut ChaCha20Rng) -> [u8; 16] {
        let mut pi_out = [0u8; 16];
        for (i, slot) in pi_out.iter_mut().enumerate() {
            *slot = i as u8;
        }
        rng.shuffle(&mut pi_out);
        pi_out
    }

    fn sample_action_derangement(rng: &mut ChaCha20Rng) -> [u8; 8] {
        loop {
            let mut p = [0u8; 8];
            for (i, slot) in p.iter_mut().enumerate() {
                *slot = i as u8;
            }
            rng.shuffle(&mut p);
            if p.iter().enumerate().all(|(i, &v)| v as usize != i) {
                return p;
            }
        }
    }

    fn sample_sbox(rng: &mut ChaCha20Rng) -> ([u8; 256], u32, u32) {
        loop {
            let mut s = [0u8; 256];
            for (i, slot) in s.iter_mut().enumerate() {
                *slot = i as u8;
            }
            rng.shuffle(&mut s);
            if !sbox_is_derangement_and_anti_derangement(&s) {
                continue;
            }
            let du = sbox_differential_uniformity(&s);
            if du > 12 {
                continue;
            }
            let nl = sbox_nonlinearity(&s);
            if nl >= 96 {
                return (s, nl, du);
            }
        }
    }

    fn sample_4bit_sbox(rng: &mut ChaCha20Rng) -> [u8; 16] {
        loop {
            let mut q = [0u8; 16];
            for (i, slot) in q.iter_mut().enumerate() {
                *slot = i as u8;
            }
            rng.shuffle(&mut q);
            if !q
                .iter()
                .enumerate()
                .all(|(x, &y)| y != x as u8 && y != ((x as u8) ^ 0x0F))
            {
                continue;
            }
            if sbox4_differential_uniformity(&q) <= 4 && sbox4_nonlinearity(&q) >= 4 {
                return q;
            }
        }
    }

    fn sample_dual_4bit_sbox(rng: &mut ChaCha20Rng) -> ([u8; 256], u32, u32) {
        let q_lo = Self::sample_4bit_sbox(rng);
        let q_hi = Self::sample_4bit_sbox(rng);
        let mut s = [0u8; 256];
        for x in 0..256 {
            s[x] = q_lo[x & 0x0F] | (q_hi[(x >> 4) & 0x0F] << 4);
        }
        let nl = sbox_nonlinearity(&s);
        let du = sbox_differential_uniformity(&s);
        (s, nl, du)
    }

    fn sample_gf2_affine_sbox(rng: &mut ChaCha20Rng) -> ([u8; 256], u32, u32) {
        loop {
            let w0 = rng.next_u32().to_le_bytes();
            let w1 = rng.next_u32().to_le_bytes();
            let cols = [w0[0], w0[1], w0[2], w0[3], w1[0], w1[1], w1[2], w1[3]];
            if !cols.iter().all(|&c| c.count_ones() >= 2) {
                continue;
            }
            let all_rows_mixed = (0..8).all(|r| {
                cols.iter()
                    .map(|&c| ((c >> r) & 1) as u32)
                    .sum::<u32>()
                    >= 2
            });
            if !all_rows_mixed || !gf2_cols_invertible(&cols) {
                continue;
            }
            let mut lin = [0u8; 256];
            for x in 0..256usize {
                let mut acc = 0u8;
                for (b, &col) in cols.iter().enumerate() {
                    if ((x >> b) & 1) == 1 {
                        acc ^= col;
                    }
                }
                lin[x] = acc;
            }
            let c_start = (rng.next_u32() & 0xFF) as u8;
            for delta in 0u8..=255 {
                let c = c_start.wrapping_add(delta);
                let mut s = [0u8; 256];
                for x in 0..256 {
                    s[x] = lin[x] ^ c;
                }
                if sbox_is_derangement_and_anti_derangement(&s) {
                    let nl = sbox_nonlinearity(&s);
                    let du = sbox_differential_uniformity(&s);
                    return (s, nl, du);
                }
            }
        }
    }

    /// Constant-time bit-permuted S-box forward application.
    #[inline]
    pub fn apply_obs(&self, raw_bits: u16) -> u16 {
        let mut mixed_in = 0u16;
        for dst in 0..16 {
            let src = self.pi_in[dst] as u16;
            mixed_in |= ((raw_bits >> src) & 1) << dst;
        }
        let lo = self.s0[(mixed_in & 0xFF) as usize] as u16;
        let hi = self.s1[((mixed_in >> 8) & 0xFF) as usize] as u16;
        let sub = lo | (hi << 8);

        let mut out = 0u16;
        for dst in 0..16 {
            let src = self.pi_out[dst] as u16;
            out |= ((sub >> src) & 1) << dst;
        }
        out
    }

    #[inline]
    pub fn invert_obs(&self, scrambled: u16) -> u16 {
        let mut sub = 0u16;
        for dst in 0..16 {
            let src = self.pi_out_inv[dst] as u16;
            sub |= ((scrambled >> src) & 1) << dst;
        }
        let lo = self.s0_inv[(sub & 0xFF) as usize] as u16;
        let hi = self.s1_inv[((sub >> 8) & 0xFF) as usize] as u16;
        let mixed_in = lo | (hi << 8);

        let mut raw = 0u16;
        for dst in 0..16 {
            let src = self.pi_in_inv[dst] as u16;
            raw |= ((mixed_in >> src) & 1) << dst;
        }
        raw
    }

    #[inline]
    pub fn decode_action(&self, agent_u: u8) -> u8 {
        self.pi_a_inv[(agent_u & 0x07) as usize]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sensory_ladder_invariants_hold_on_seed_998() {
        for rung in [
            SensoryRung::Identity,
            SensoryRung::Gf2Linear,
            SensoryRung::Sbox4Bit,
            SensoryRung::Spn8Bit,
        ] {
            let bf = SpnBlindfold::generate_rung(998, "DISCOVERY", rung);
            assert_eq!(bf.rung, rung);
            for raw in [0u16, 1, 0x55AA, 0xA55A, 0xFFFF, 12345, 54321] {
                assert_eq!(bf.invert_obs(bf.apply_obs(raw)), raw);
            }
            for a in 0..8u8 {
                let u = bf.pi_a[a as usize];
                assert_eq!(bf.decode_action(u), a);
                if rung != SensoryRung::Identity {
                    assert_ne!(u, a);
                }
            }
            match rung {
                SensoryRung::Identity => {
                    assert_eq!(bf.s0_nl, 0);
                    assert_eq!(bf.s0_du, 256);
                }
                SensoryRung::Gf2Linear => {
                    assert_eq!(bf.s0_nl, 0);
                    assert_eq!(bf.s1_nl, 0);
                    assert_eq!(bf.s0_du, 256);
                    assert!(sbox_is_derangement_and_anti_derangement(&bf.s0));
                    assert!(sbox_is_derangement_and_anti_derangement(&bf.s1));
                }
                SensoryRung::Sbox4Bit => {
                    assert_eq!(bf.s0_nl, 64);
                    assert_eq!(bf.s1_nl, 64);
                    assert_eq!(bf.s0_du, 64);
                    assert!(sbox_is_derangement_and_anti_derangement(&bf.s0));
                    assert!(sbox_is_derangement_and_anti_derangement(&bf.s1));
                }
                SensoryRung::Spn8Bit => {
                    assert!(bf.s0_nl >= 96 && bf.s1_nl >= 96);
                    assert!(bf.s0_du <= 12 && bf.s1_du <= 12);
                }
            }
        }
    }
}
