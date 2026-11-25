use crate::blindfold::{ChaCha20Rng, SpnBlindfold};
use crate::env::{lockbox_bfs_oracle, BlindLockboxEnv, LockboxGoal};
use crate::metrics::{
    compute_sustained_mastery_step, kt_null_stream_bits, prequential_levin_bits,
    BlindfoldAuditRecord, PriorLedgerRecord, SeedTelemetry, SummaryMetricsRecord, TierResultRecord,
};
use crate::pbo_meter::{instrument_wasm_pbo, InstrumentError};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use wasmtime::{
    Caller, Config, Engine, Global, Instance, Linker, Memory, Module, Store, StoreLimits,
    StoreLimitsBuilder, TypedFunc, Val,
};

pub const MAX_WASM_PAGES: usize = 2048;
pub const STEP_PBO_WATCHDOG_CAP: u64 = 500_000;
pub const DISC_PBO_CAP: u64 = 40_000_000_000;
pub const TIER_PBO_CAP: u64 = 10_000_000_000;

struct HostState {
    limits: StoreLimits,
    trace_enabled: bool,
    core_ptr: u32,
    core_end: u32,
    read_mask: Vec<u64>,
}

pub struct WasmSandbox {
    store: Store<HostState>,
    memory: Memory,
    fn_init: TypedFunc<i64, ()>,
    fn_act: TypedFunc<(i32, i32, i32), i32>,
    fn_export_state: Option<TypedFunc<i32, i32>>,
    fn_import_state: Option<TypedFunc<(i32, i32), ()>>,
    fn_query_prob: Option<TypedFunc<(i32, i32), i32>>,
    fn_core_ptr: Option<TypedFunc<(), i32>>,
    fn_core_len: Option<TypedFunc<(), i32>>,
    g_pbo_step: Global,
    g_pbo_cap: Global,
    mem_backup: Vec<u8>,
}

impl WasmSandbox {
    pub fn instantiate(raw_cand_wasm: &[u8], enable_sal_trace: bool) -> Result<Self, String> {
        let instrumented = instrument_wasm_pbo(raw_cand_wasm, enable_sal_trace)
            .map_err(|e: InstrumentError| format!("Instrumentation error: {e:?}"))?;

        let mut config = Config::new();
        config.cranelift_nan_canonicalization(true);
        config.wasm_simd(false);
        config.wasm_relaxed_simd(false);
        config.wasm_threads(false);
        config.wasm_multi_memory(false);
        config.wasm_memory64(false);

        let engine = Engine::new(&config).map_err(|e| e.to_string())?;
        let module = Module::new(&engine, &instrumented.bytes).map_err(|e| e.to_string())?;

        let limits = StoreLimitsBuilder::new()
            .memory_size(MAX_WASM_PAGES * 65536)
            .instances(1)
            .tables(1)
            .memories(1)
            .build();

        let mut store = Store::new(
            &engine,
            HostState {
                limits,
                trace_enabled: false,
                core_ptr: 0,
                core_end: 0,
                read_mask: Vec::new(),
            },
        );
        store.limiter(|st| &mut st.limits);

        let mut linker = Linker::<HostState>::new(&engine);
        if instrumented.has_trace_import {
            linker
                .func_wrap(
                    "axion",
                    "__trace_load",
                    |mut caller: Caller<'_, HostState>, eff_addr: i32| {
                        let st = caller.data_mut();
                        if st.trace_enabled && eff_addr >= 0 {
                            let addr = eff_addr as u32;
                            if addr >= st.core_ptr && addr < st.core_end {
                                let rec_idx = ((addr - st.core_ptr) >> 3) as usize;
                                let word = rec_idx >> 6;
                                let bit = rec_idx & 63;
                                if word < st.read_mask.len() {
                                    st.read_mask[word] |= 1u64 << bit;
                                }
                            }
                        }
                    },
                )
                .map_err(|e| e.to_string())?;
        }

        let instance: Instance = linker
            .instantiate(&mut store, &module)
            .map_err(|e| e.to_string())?;

        let memory = instance
            .get_memory(&mut store, "memory")
            .ok_or("missing memory export")?;
        let fn_init = instance
            .get_typed_func::<i64, ()>(&mut store, "init")
            .map_err(|e| e.to_string())?;
        let fn_act = instance
            .get_typed_func::<(i32, i32, i32), i32>(&mut store, "act")
            .map_err(|e| e.to_string())?;
        let fn_export_state = instance
            .get_typed_func::<i32, i32>(&mut store, "export_state")
            .ok();
        let fn_import_state = instance
            .get_typed_func::<(i32, i32), ()>(&mut store, "import_state")
            .ok();
        let fn_query_prob = instance
            .get_typed_func::<(i32, i32), i32>(&mut store, "query_prequential_q24")
            .ok();
        let fn_core_ptr = instance
            .get_typed_func::<(), i32>(&mut store, "core_records_ptr")
            .ok();
        let fn_core_len = instance
            .get_typed_func::<(), i32>(&mut store, "core_records_len")
            .ok();

        let g_pbo_step = instance
            .get_global(&mut store, "__axion_pbo_step")
            .ok_or("missing __axion_pbo_step")?;
        let g_pbo_cap = instance
            .get_global(&mut store, "__axion_pbo_cap")
            .ok_or("missing __axion_pbo_cap")?;

        Ok(Self {
            store,
            memory,
            fn_init,
            fn_act,
            fn_export_state,
            fn_import_state,
            fn_query_prob,
            fn_core_ptr,
            fn_core_len,
            g_pbo_step,
            g_pbo_cap,
            mem_backup: Vec::new(),
        })
    }

    pub fn call_init(&mut self, guest_seed: i64) -> Result<u64, String> {
        self.g_pbo_step
            .set(&mut self.store, Val::I64(0))
            .map_err(|e| e.to_string())?;
        self.g_pbo_cap
            .set(&mut self.store, Val::I64(STEP_PBO_WATCHDOG_CAP as i64))
            .map_err(|e| e.to_string())?;
        self.fn_init
            .call(&mut self.store, guest_seed)
            .map_err(|e| e.to_string())?;
        self.refresh_core_region()?;
        Ok(self.read_step_pbo())
    }

    /// Export serialized M_snapshot via collision-free scratch pages above guest memory.
    pub fn export_snapshot(&mut self) -> Result<Vec<u8>, String> {
        let Some(f_exp) = self.fn_export_state.clone() else {
            return Ok(Vec::new());
        };
        let base_bytes = self.memory.data_size(&self.store);
        self.memory
            .grow(&mut self.store, 16) // 1 MiB temporary export buffer
            .map_err(|e| e.to_string())?;
        let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
        let _ = self
            .g_pbo_cap
            .set(&mut self.store, Val::I64((STEP_PBO_WATCHDOG_CAP * 10) as i64));
        let len = f_exp
            .call(&mut self.store, base_bytes as i32)
            .map_err(|e| e.to_string())?;
        if len <= 0 {
            return Ok(Vec::new());
        }
        let ulen = (len as usize).min(16 * 65536);
        let data = self.memory.data(&self.store);
        Ok(data[base_bytes..base_bytes + ulen].to_vec())
    }

    /// Import M_snapshot into a freshly initialized sandbox instance.
    pub fn import_snapshot(&mut self, snap: &[u8]) -> Result<(), String> {
        if snap.is_empty() {
            return Ok(());
        }
        let Some(f_imp) = self.fn_import_state.clone() else {
            return Ok(());
        };
        let pages_needed = ((snap.len() + 65535) / 65536) as u64;
        let base_bytes = self.memory.data_size(&self.store);
        self.memory
            .grow(&mut self.store, pages_needed)
            .map_err(|e| e.to_string())?;
        self.memory.data_mut(&mut self.store)[base_bytes..base_bytes + snap.len()]
            .copy_from_slice(snap);
        let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
        let _ = self
            .g_pbo_cap
            .set(&mut self.store, Val::I64((STEP_PBO_WATCHDOG_CAP * 10) as i64));
        f_imp
            .call(&mut self.store, (base_bytes as i32, snap.len() as i32))
            .map_err(|e| e.to_string())?;
        self.refresh_core_region()?;
        Ok(())
    }

    pub fn refresh_core_region(&mut self) -> Result<(), String> {
        if let (Some(fptr), Some(flen)) = (&self.fn_core_ptr, &self.fn_core_len) {
            let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
            let ptr = fptr.call(&mut self.store, ()).map_err(|e| e.to_string())?;
            let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
            let len = flen.call(&mut self.store, ()).map_err(|e| e.to_string())?;
            if ptr >= 0 && len > 0 {
                let cptr = ptr as u32;
                let cend = cptr.saturating_add((len as u32).saturating_mul(8));
                let words = ((len as usize) + 63) / 64;
                let st = self.store.data_mut();
                st.core_ptr = cptr;
                st.core_end = cend;
                if st.read_mask.len() < words {
                    st.read_mask.resize(words, 0);
                }
            }
        }
        Ok(())
    }

    pub fn read_core_records(&mut self) -> Vec<u64> {
        let (cptr, cend) = {
            let st = self.store.data();
            (st.core_ptr as usize, st.core_end as usize)
        };
        let data = self.memory.data(&self.store);
        if cend <= cptr || cend > data.len() {
            return Vec::new();
        }
        let mut out = Vec::with_capacity((cend - cptr) / 8);
        let mut off = cptr;
        while off + 8 <= cend {
            out.push(u64::from_le_bytes(data[off..off + 8].try_into().unwrap()));
            off += 8;
        }
        out
    }

    pub fn set_sal_tracing(&mut self, enabled: bool) {
        self.store.data_mut().trace_enabled = enabled;
    }

    pub fn read_mask(&self) -> &[u64] {
        &self.store.data().read_mask
    }

    pub fn memory_snapshot(&self) -> &[u8] {
        self.memory.data(&self.store)
    }

    #[inline]
    pub fn read_step_pbo(&mut self) -> u64 {
        self.g_pbo_step
            .get(&mut self.store)
            .i64()
            .unwrap_or(0)
            .max(0) as u64
    }

    pub fn query_prequential_prob(&mut self, obs: u16, reward: u8) -> (f64, u64) {
        let Some(func) = self.fn_query_prob.clone() else {
            return (1.0 / 131_072.0, 0);
        };
        self.mem_backup.clear();
        self.mem_backup
            .extend_from_slice(self.memory.data(&self.store));
        let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
        let _ = self
            .g_pbo_cap
            .set(&mut self.store, Val::I64(STEP_PBO_WATCHDOG_CAP as i64));

        let prev_trace = self.store.data().trace_enabled;
        self.store.data_mut().trace_enabled = false;
        let res = func.call(&mut self.store, (obs as i32, reward as i32));
        self.store.data_mut().trace_enabled = prev_trace;
        let pbo = self.read_step_pbo().min(STEP_PBO_WATCHDOG_CAP);

        let cur_len = self.memory.data(&self.store).len();
        if cur_len >= self.mem_backup.len() {
            self.memory.data_mut(&mut self.store)[..self.mem_backup.len()]
                .copy_from_slice(&self.mem_backup);
        }

        match res {
            Ok(q24) if q24 > 0 => (((q24 as f64) / 16_777_216.0).clamp(0.0, 1.0), pbo),
            _ => (1.0 / 16_777_216.0, pbo),
        }
    }

    pub fn call_act_metered(
        &mut self,
        obs: u16,
        reward: u8,
        freeze_core_flag: i32,
        step_cap: u64,
    ) -> (u8, u64, bool) {
        self.mem_backup.clear();
        self.mem_backup
            .extend_from_slice(self.memory.data(&self.store));
        let _ = self.g_pbo_step.set(&mut self.store, Val::I64(0));
        let _ = self.g_pbo_cap.set(&mut self.store, Val::I64(step_cap as i64));

        match self
            .fn_act
            .call(&mut self.store, (obs as i32, reward as i32, freeze_core_flag))
        {
            Ok(act_raw) => {
                let pbo = self.read_step_pbo();
                if pbo > step_cap {
                    self.memory.data_mut(&mut self.store)[..self.mem_backup.len()]
                        .copy_from_slice(&self.mem_backup);
                    (0u8, step_cap, true)
                } else {
                    ((act_raw as u8) & 0x07, pbo, false)
                }
            }
            Err(_) => {
                self.memory.data_mut(&mut self.store)[..self.mem_backup.len()]
                    .copy_from_slice(&self.mem_backup);
                (0u8, step_cap, true)
            }
        }
    }
}

pub fn execute_single_tier_smoke(
    master_seed: u64,
    cand_id: &str,
    raw_wasm: &[u8],
    steps: usize,
) -> Result<(SeedTelemetry, String), String> {
    let wasm_sha256 = hex::encode(Sha256::digest(raw_wasm));
    let spn = SpnBlindfold::generate(master_seed, "DISCOVERY");
    let mut guest_rng = ChaCha20Rng::from_seed_and_domain(master_seed, "GUEST_INIT");
    let guest_seed = guest_rng.next_u64() as i64;

    let mut sandbox = WasmSandbox::instantiate(raw_wasm, true)?;
    let _ = sandbox.call_init(guest_seed)?;
    sandbox.set_sal_tracing(true);

    let goal = LockboxGoal::ConjunctionSet { c_star: 4 };
    let (_, opt_rate) = lockbox_bfs_oracle(7, 0, goal);
    let mut env = BlindLockboxEnv::new(master_seed, "T2_ENV", 7, 0, goal);

    let mut rewards = Vec::with_capacity(steps);
    let mut obs_log = Vec::with_capacity(steps);
    let mut probs = Vec::with_capacity(steps);
    let mut pbo_trace = Vec::with_capacity(steps);
    let mut total_pbo = 0u64;
    let mut traps = 0u64;
    let mut r_prev = 0u8;
    let mut traj_hasher = Sha256::new();

    for _ in 0..steps {
        let o_t = spn.apply_obs(env.raw_observation());
        let (prob, q_pbo) = sandbox.query_prequential_prob(o_t, r_prev);
        let (u_t, a_pbo, trapped) =
            sandbox.call_act_metered(o_t, r_prev, 1, STEP_PBO_WATCHDOG_CAP);
        if trapped {
            traps += 1;
        }
        total_pbo = (total_pbo + q_pbo + a_pbo).min(TIER_PBO_CAP);
        pbo_trace.push(total_pbo);
        probs.push(prob);
        obs_log.push(o_t);
        rewards.push(r_prev);

        traj_hasher.update(o_t.to_le_bytes());
        traj_hasher.update([r_prev, u_t]);

        let latent_a = spn.decode_action(u_t);
        r_prev = env.step(latent_a);
    }

    let mastery = compute_sustained_mastery_step(&rewards, opt_rate);
    let tau_95 = mastery.unwrap_or(steps.max(3000));
    let pbo_at_tau = pbo_trace
        .get(tau_95.saturating_sub(1))
        .copied()
        .unwrap_or(total_pbo);
    let preq_bits = prequential_levin_bits(&probs, total_pbo);
    let null_bits = kt_null_stream_bits(&obs_log, &rewards);
    let tail_len = steps.min(10_000).max(1);
    let tail_sum: u32 = rewards[steps - tail_len..].iter().map(|&r| r as u32).sum();

    let mut tier_results = BTreeMap::new();
    tier_results.insert(
        "T2".to_owned(),
        TierResultRecord {
            tau_95_step: tau_95.max(3000),
            censored: mastery.is_none(),
            pbo_at_tau95: pbo_at_tau,
            total_pbo,
            prequential_bits: preq_bits,
            mean_reward_last_10k: (tail_sum as f64) / (tail_len as f64),
            optimal_reward_rate: opt_rate,
        },
    );

    let telemetry = SeedTelemetry {
        spec_version: "FIR-003-MICRO-1.0".to_owned(),
        candidate_id: cand_id.to_owned(),
        config_mode: "FULL".to_owned(),
        master_seed,
        wasm_sha256,
        prior_ledger: PriorLedgerRecord {
            l_prior_raw_bits: (raw_wasm.len() as u64) * 8,
            l_prior_net_bits: 0,
            l_library_bits: 0,
        },
        blindfold_audit: BlindfoldAuditRecord {
            s0_nonlinearity: spn.s0_nl,
            s1_nonlinearity: spn.s1_nl,
            s0_diff_uniformity: spn.s0_du,
            s1_diff_uniformity: spn.s1_du,
            spn_commitment_sha256: spn.commitment_sha256,
        },
        tier_results,
        diagnostic_probes: None,
        summary_metrics: SummaryMetricsRecord {
            scg_t2: 1.0,
            scg_t23_geom: 1.0,
            caf_marg_t23: 1.0,
            caf_amort_k10: 1.0,
            k_breakeven: None,
            delta_k_net_bits: null_bits - preq_bits,
            sal_t4: 0.0,
            timeout_traps: traps,
        },
    };

    Ok((telemetry, hex::encode(traj_hasher.finalize())))
}
