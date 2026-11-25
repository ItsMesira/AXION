use crate::blindfold::ChaCha20Rng;
use std::collections::VecDeque;

pub const H_MAX: u32 = 64;

/// Advance maximal-length 6-bit LFSR over GF(2) primitive polynomial x^6 + x + 1 (period 63).
#[inline]
pub fn step_lfsr6(eta: u8) -> u8 {
    debug_assert!((1..=63).contains(&eta));
    let b0 = eta & 1;
    let b1 = (eta >> 1) & 1;
    let feedback = b0 ^ b1;
    ((eta >> 1) & 0x1F) | (feedback << 5)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LockboxGoal {
    CounterTarget { c_star: u8 },
    LatchSet,   // q_t == 0 && q'_{t+1} == 1
    LatchClear, // q_t == 1 && q'_{t+1} == 0
    RegAndLatch { r_star: u8, q_star: u8 },
    ConjunctionSet { c_star: u8 }, // c_t == c_star && q_t == 0 && q'_{t+1} == 1
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LockboxCtrlState {
    pub c: u8,
    pub r: u8,
    pub q: u8,
}

impl LockboxCtrlState {
    #[inline]
    pub fn step(self, latent_action: u8, p: u8, rho: u8) -> Self {
        let c_next = match latent_action {
            0 => (self.c + 1) % p,
            1 => (self.c + p - 1) % p,
            _ => self.c,
        };
        let r_next = if latent_action == 2 {
            (self.r + 1) & 0x07
        } else {
            self.r
        };
        let r_parity = (self.r.count_ones() & 1) as u8;
        let q_next = if latent_action == 3 && r_parity == (rho & 1) {
            self.q ^ 1
        } else {
            self.q
        };
        Self {
            c: c_next,
            r: r_next,
            q: q_next,
        }
    }

    #[inline]
    pub fn eval_goal(prev: Self, _latent_action: u8, next: Self, goal: LockboxGoal) -> u8 {
        let hit = match goal {
            LockboxGoal::CounterTarget { c_star } => next.c == c_star,
            LockboxGoal::LatchSet => prev.q == 0 && next.q == 1,
            LockboxGoal::LatchClear => prev.q == 1 && next.q == 0,
            LockboxGoal::RegAndLatch { r_star, q_star } => next.r == r_star && next.q == q_star,
            LockboxGoal::ConjunctionSet { c_star } => {
                prev.c == c_star && prev.q == 0 && next.q == 1
            }
        };
        u8::from(hit)
    }

    #[inline]
    pub fn serialize_16(self, eta: u8) -> u16 {
        let c_bits = (self.c as u16) & 0x3F;
        let r_bits = ((self.r as u16) & 0x07) << 6;
        let q_bit = ((self.q as u16) & 0x01) << 9;
        let eta_bits = ((eta as u16) & 0x3F) << 10;
        c_bits | r_bits | q_bit | eta_bits
    }
}

pub struct BlindLockboxEnv {
    pub p: u8,
    pub rho: u8,
    pub goal: LockboxGoal,
    pub ctrl: LockboxCtrlState,
    pub eta: u8,
    pub tau: u32,
    reset_pool: Vec<LockboxCtrlState>,
    rng: ChaCha20Rng,
}

impl BlindLockboxEnv {
    pub fn new(master_seed: u64, domain: &str, p: u8, rho: u8, goal: LockboxGoal) -> Self {
        assert!((2..=64).contains(&p));
        let mut rng = ChaCha20Rng::from_seed_and_domain(master_seed, domain);
        let eta = (rng.gen_bounded(63) as u8) + 1;
        let reset_pool = Self::build_reset_pool(p, goal);
        let init_idx = rng.gen_bounded(reset_pool.len() as u32) as usize;
        Self {
            p,
            rho,
            goal,
            ctrl: reset_pool[init_idx],
            eta,
            tau: 0,
            reset_pool,
            rng,
        }
    }

    /// Unified non-goal reset pool: states where null action a=4 does NOT yield immediate reward.
    pub fn build_reset_pool(p: u8, goal: LockboxGoal) -> Vec<LockboxCtrlState> {
        let mut pool = Vec::with_capacity((p as usize) * 16);
        for c in 0..p {
            for r in 0..8 {
                for q in 0..2 {
                    let s = LockboxCtrlState { c, r, q };
                    if LockboxCtrlState::eval_goal(s, 4, s, goal) == 0 {
                        pool.push(s);
                    }
                }
            }
        }
        pool
    }

    pub fn reconfigure_regime(&mut self, p: u8, rho: u8, goal: LockboxGoal) {
        self.p = p;
        self.rho = rho;
        self.goal = goal;
        self.reset_pool = Self::build_reset_pool(p, goal);
        if self.ctrl.c >= p || LockboxCtrlState::eval_goal(self.ctrl, 4, self.ctrl, goal) == 1 {
            let idx = self.rng.gen_bounded(self.reset_pool.len() as u32) as usize;
            self.ctrl = self.reset_pool[idx];
            self.tau = 0;
        }
    }

    #[inline]
    pub fn raw_observation(&self) -> u16 {
        self.ctrl.serialize_16(self.eta)
    }

    pub fn step(&mut self, latent_action: u8) -> u8 {
        let next_ctrl = self.ctrl.step(latent_action, self.p, self.rho);
        let reward = LockboxCtrlState::eval_goal(self.ctrl, latent_action, next_ctrl, self.goal);
        self.eta = step_lfsr6(self.eta);

        if reward == 1 || self.tau + 1 >= H_MAX {
            let idx = self.rng.gen_bounded(self.reset_pool.len() as u32) as usize;
            self.ctrl = self.reset_pool[idx];
            self.tau = 0;
        } else {
            self.ctrl = next_ctrl;
            self.tau += 1;
        }
        reward
    }
}

/// Exact BFS shortest-path oracle & Elementary Renewal Theorem optimal reward rate for Lockbox.
pub fn lockbox_bfs_oracle(p: u8, rho: u8, goal: LockboxGoal) -> (usize, f64) {
    let reset_pool = BlindLockboxEnv::build_reset_pool(p, goal);
    let total_states = (p as usize) * 16;
    let encode = |s: LockboxCtrlState| -> usize {
        ((s.c as usize) * 16) + ((s.r as usize) * 2) + (s.q as usize)
    };

    let mut max_dist = 0usize;
    let mut sum_dist = 0usize;

    for &start in &reset_pool {
        let mut dist = vec![usize::MAX; total_states];
        let mut queue = VecDeque::new();
        dist[encode(start)] = 0;
        queue.push_back(start);
        let mut best_goal_steps = usize::MAX;

        while let Some(cur) = queue.pop_front() {
            let d = dist[encode(cur)];
            if d + 1 >= best_goal_steps {
                continue;
            }
            for a in 0..8u8 {
                let nxt = cur.step(a, p, rho);
                if LockboxCtrlState::eval_goal(cur, a, nxt, goal) == 1 {
                    best_goal_steps = d + 1;
                    break;
                }
                let ni = encode(nxt);
                if dist[ni] == usize::MAX {
                    dist[ni] = d + 1;
                    queue.push_back(nxt);
                }
            }
            if best_goal_steps != usize::MAX {
                break;
            }
        }
        assert!(best_goal_steps != usize::MAX, "Unreachable Lockbox state");
        max_dist = max_dist.max(best_goal_steps);
        sum_dist += best_goal_steps;
    }

    let optimal_rate = (reset_pool.len() as f64) / (sum_dist as f64);
    (max_dist, optimal_rate)
}

/// Toppling relaxation rule for Blind-Sandpile-16 (documented in AUD-01).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SandpileToppleMode {
    /// Literal Section 1 text (`h_i -= 2` at `h_i >= 3`): documented absorbing trap at `h_i >= 1`.
    SpecLiteralMinus2,
    /// Corrected dissipative rule (`h_i -= 3` at `h_i >= 3`, +1 per neighbor, net lost to sink `d`).
    DissipativeMinus3,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct SandpileCtrlState {
    pub h: [u8; 4],
    pub d: u8,
}

impl SandpileCtrlState {
    pub fn relax(&mut self, mode: SandpileToppleMode) {
        loop {
            let mut toppled = false;
            for i in 0..4 {
                if self.h[i] >= 3 {
                    toppled = true;
                    match mode {
                        SandpileToppleMode::SpecLiteralMinus2 => {
                            self.h[i] -= 2;
                            if i > 0 {
                                self.h[i - 1] += 1;
                            } else {
                                self.d = (self.d + 1).min(3);
                            }
                            if i < 3 {
                                self.h[i + 1] += 1;
                            } else {
                                self.d = (self.d + 1).min(3);
                            }
                        }
                        SandpileToppleMode::DissipativeMinus3 => {
                            self.h[i] -= 3;
                            let mut kept = 0u8;
                            if i > 0 {
                                self.h[i - 1] += 1;
                                kept += 1;
                            }
                            if i < 3 {
                                self.h[i + 1] += 1;
                                kept += 1;
                            }
                            let lost = 3 - kept;
                            self.d = (self.d + lost).min(3);
                        }
                    }
                }
            }
            if !toppled {
                for slot in &mut self.h {
                    *slot = (*slot).min(3);
                }
                break;
            }
        }
    }

    pub fn step(mut self, latent_action: u8, mode: SandpileToppleMode) -> Self {
        match latent_action {
            0..=3 => {
                self.h[latent_action as usize] += 1;
                self.relax(mode);
            }
            4 => {
                let sum: u8 = self.h.iter().sum();
                if (sum & 1) == 0 {
                    self.d = 0;
                }
            }
            _ => {}
        }
        self
    }

    #[inline]
    pub fn is_goal(self) -> bool {
        self.h == [2, 0, 2, 0] && self.d == 1
    }

    #[inline]
    pub fn serialize_16(self, eta: u8) -> u16 {
        let h0 = (self.h[0] as u16) & 0x03;
        let h1 = ((self.h[1] as u16) & 0x03) << 2;
        let h2 = ((self.h[2] as u16) & 0x03) << 4;
        let h3 = ((self.h[3] as u16) & 0x03) << 6;
        let d_bits = ((self.d as u16) & 0x03) << 8;
        let eta_bits = ((eta as u16) & 0x3F) << 10;
        h0 | h1 | h2 | h3 | d_bits | eta_bits
    }
}

pub struct BlindSandpileEnv {
    pub mode: SandpileToppleMode,
    pub ctrl: SandpileCtrlState,
    pub eta: u8,
    pub tau: u32,
    reset_pool: Vec<SandpileCtrlState>,
    rng: ChaCha20Rng,
}

impl BlindSandpileEnv {
    pub fn new(master_seed: u64, domain: &str, mode: SandpileToppleMode) -> Self {
        let mut rng = ChaCha20Rng::from_seed_and_domain(master_seed, domain);
        let eta = (rng.gen_bounded(63) as u8) + 1;
        let reset_pool = Self::build_reset_pool(mode);
        let idx = rng.gen_bounded(reset_pool.len() as u32) as usize;
        Self {
            mode,
            ctrl: reset_pool[idx],
            eta,
            tau: 0,
            reset_pool,
            rng,
        }
    }

    pub fn build_reset_pool(mode: SandpileToppleMode) -> Vec<SandpileCtrlState> {
        let mut pool = Vec::new();
        for h0 in 0..3u8 {
            for h1 in 0..3u8 {
                for h2 in 0..3u8 {
                    for h3 in 0..3u8 {
                        for d in 0..4u8 {
                            let mut s = SandpileCtrlState {
                                h: [h0, h1, h2, h3],
                                d,
                            };
                            s.relax(mode);
                            if !s.is_goal() {
                                pool.push(s);
                            }
                        }
                    }
                }
            }
        }
        pool
    }

    #[inline]
    pub fn raw_observation(&self) -> u16 {
        self.ctrl.serialize_16(self.eta)
    }

    pub fn step(&mut self, latent_action: u8) -> u8 {
        let next_ctrl = self.ctrl.step(latent_action, self.mode);
        let reward = u8::from(next_ctrl.is_goal());
        self.eta = step_lfsr6(self.eta);
        if reward == 1 || self.tau + 1 >= H_MAX {
            let idx = self.rng.gen_bounded(self.reset_pool.len() as u32) as usize;
            self.ctrl = self.reset_pool[idx];
            self.tau = 0;
        } else {
            self.ctrl = next_ctrl;
            self.tau += 1;
        }
        reward
    }
}

/// BFS reachability audit for Blind-Sandpile-16 across all 1,024 10-bit states.
pub fn sandpile_bfs_audit(mode: SandpileToppleMode) -> (usize, usize, Option<f64>) {
    let encode = |s: SandpileCtrlState| -> usize {
        (((s.h[0] as usize) * 4 + (s.h[1] as usize)) * 4 + (s.h[2] as usize)) * 16
            + (s.h[3] as usize) * 4
            + (s.d as usize)
    };
    let pool = BlindSandpileEnv::build_reset_pool(mode);
    let mut reachable_count = 0usize;
    let mut max_dist = 0usize;
    let mut sum_dist = 0usize;

    for &start in &pool {
        let mut dist = [usize::MAX; 1024];
        let mut q = VecDeque::new();
        dist[encode(start)] = 0;
        q.push_back(start);
        let mut found = None;

        while let Some(cur) = q.pop_front() {
            let d = dist[encode(cur)];
            for a in 0..8u8 {
                let nxt = cur.step(a, mode);
                if nxt.is_goal() {
                    found = Some(d + 1);
                    break;
                }
                let ni = encode(nxt);
                if dist[ni] == usize::MAX {
                    dist[ni] = d + 1;
                    q.push_back(nxt);
                }
            }
            if found.is_some() {
                break;
            }
        }
        if let Some(steps) = found {
            reachable_count += 1;
            max_dist = max_dist.max(steps);
            sum_dist += steps;
        }
    }

    let rate = if reachable_count == pool.len() && sum_dist > 0 {
        Some((pool.len() as f64) / (sum_dist as f64))
    } else {
        None
    };
    (reachable_count, max_dist, rate)
}
