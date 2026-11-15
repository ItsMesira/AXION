use std::io::Write;
use std::process::{Command, Stdio};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum InstrumentError {
    InvalidMagicOrVersion,
    UnexpectedEof,
    InvalidLeb128,
    OutOfOrderSection(u8),
    ForbiddenImportSection,
    ForbiddenStartSection,
    MissingRequiredExport(&'static str),
    ForbiddenExport(String),
    UnsupportedNonMvpPrefix(u8),
    UnknownOpcode(u8),
    XzInvocationFailed(String),
}

#[derive(Debug, Clone)]
pub struct InstrumentedWasm {
    pub bytes: Vec<u8>,
    pub has_trace_import: bool,
}

const PERMITTED_EXPORTS: &[&str] = &[
    "memory",
    "init",
    "act",
    "export_state",
    "import_state",
    "query_prequential_q24",
    "core_records_ptr",
    "core_records_len",
];

/// Reference minimal compliant null WASM candidate (`act` always returns 0).
pub fn build_null_reference_wasm() -> Vec<u8> {
    wat::parse_str(
        r#"(module
            (memory (export "memory") 1)
            (func (export "init") (param i64))
            (func (export "act") (param i32 i32 i32) (result i32) i32.const 0)
            (func (export "export_state") (param i32) (result i32) i32.const 0)
            (func (export "import_state") (param i32 i32))
        )"#,
    )
    .expect("valid B_null WAT")
}

/// Measure deterministic LZMA1 bit length via pinned `xz` CLI (`--format=lzma --lzma1=preset=9,...`).
pub fn measure_lzma1_bits(payload: &[u8]) -> Result<u64, InstrumentError> {
    if payload.is_empty() {
        return Ok(0);
    }
    let mut child = Command::new("xz")
        .args([
            "--format=lzma",
            "--lzma1=preset=9,lc=3,lp=0,pb=2,dict=8MiB,nice=273,mf=bt4",
            "--stdout",
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| InstrumentError::XzInvocationFailed(e.to_string()))?;

    if let Some(mut stdin) = child.stdin.take() {
        stdin
            .write_all(payload)
            .map_err(|e| InstrumentError::XzInvocationFailed(e.to_string()))?;
    }
    let out = child
        .wait_with_output()
        .map_err(|e| InstrumentError::XzInvocationFailed(e.to_string()))?;
    if !out.status.success() {
        return Err(InstrumentError::XzInvocationFailed(
            String::from_utf8_lossy(&out.stderr).into_owned(),
        ));
    }
    Ok((out.stdout.len() as u64) * 8)
}

pub fn compute_prior_ledger_bits(cand_wasm: &[u8]) -> Result<(u64, u64), InstrumentError> {
    let raw = measure_lzma1_bits(cand_wasm)?;
    let null_raw = measure_lzma1_bits(&build_null_reference_wasm())?;
    Ok((raw, raw.saturating_sub(null_raw)))
}

// --- LEB128 Readers & Writers ---

fn read_u32_leb(buf: &[u8], pos: &mut usize) -> Result<u32, InstrumentError> {
    let mut result = 0u32;
    let mut shift = 0u32;
    for _ in 0..5 {
        if *pos >= buf.len() {
            return Err(InstrumentError::UnexpectedEof);
        }
        let byte = buf[*pos];
        *pos += 1;
        if shift == 28 && (byte & 0xF0) != 0 {
            return Err(InstrumentError::InvalidLeb128);
        }
        result |= ((byte & 0x7F) as u32) << shift;
        if (byte & 0x80) == 0 {
            return Ok(result);
        }
        shift += 7;
    }
    Err(InstrumentError::InvalidLeb128)
}

fn read_s64_leb_raw<'a>(
    buf: &'a [u8],
    pos: &mut usize,
    max_bytes: usize,
) -> Result<&'a [u8], InstrumentError> {
    let start = *pos;
    for _ in 0..max_bytes {
        if *pos >= buf.len() {
            return Err(InstrumentError::UnexpectedEof);
        }
        let b = buf[*pos];
        *pos += 1;
        if (b & 0x80) == 0 {
            return Ok(&buf[start..*pos]);
        }
    }
    Err(InstrumentError::InvalidLeb128)
}

fn write_u32_leb(out: &mut Vec<u8>, mut val: u32) {
    loop {
        let mut byte = (val & 0x7F) as u8;
        val >>= 7;
        if val != 0 {
            byte |= 0x80;
        }
        out.push(byte);
        if val == 0 {
            break;
        }
    }
}

fn write_s64_leb(out: &mut Vec<u8>, mut val: i64) {
    loop {
        let byte = (val as u8) & 0x7F;
        val >>= 7;
        let done = (val == 0 && (byte & 0x40) == 0) || (val == -1 && (byte & 0x40) != 0);
        if done {
            out.push(byte);
            break;
        } else {
            out.push(byte | 0x80);
        }
    }
}

fn write_name(out: &mut Vec<u8>, s: &str) {
    write_u32_leb(out, s.len() as u32);
    out.extend_from_slice(s.as_bytes());
}

fn skip_const_expr(buf: &[u8], pos: &mut usize) -> Result<(), InstrumentError> {
    if *pos >= buf.len() {
        return Err(InstrumentError::UnexpectedEof);
    }
    let op = buf[*pos];
    *pos += 1;
    match op {
        0x41 => {
            read_s64_leb_raw(buf, pos, 5)?;
        }
        0x42 => {
            read_s64_leb_raw(buf, pos, 10)?;
        }
        0x43 => {
            if *pos + 4 > buf.len() {
                return Err(InstrumentError::UnexpectedEof);
            }
            *pos += 4;
        }
        0x44 => {
            if *pos + 8 > buf.len() {
                return Err(InstrumentError::UnexpectedEof);
            }
            *pos += 8;
        }
        0x23 => {
            read_u32_leb(buf, pos)?;
        }
        _ => return Err(InstrumentError::UnknownOpcode(op)),
    }
    if *pos >= buf.len() || buf[*pos] != 0x0B {
        return Err(InstrumentError::UnexpectedEof);
    }
    *pos += 1;
    Ok(())
}

/// Inject deterministic Section 4 WASM Opcode Virtual Gate-Count PBO instrumentation.
pub fn instrument_wasm_pbo(
    cand_wasm: &[u8],
    enable_sal_trace: bool,
) -> Result<InstrumentedWasm, InstrumentError> {
    if cand_wasm.len() < 8 || &cand_wasm[0..8] != b"\0asm\x01\x00\x00\x00" {
        return Err(InstrumentError::InvalidMagicOrVersion);
    }

    let mut sections: [Option<&[u8]>; 12] = [None; 12];
    let mut pos = 8usize;
    let mut last_sec_id = 0u8;

    while pos < cand_wasm.len() {
        let sec_id = cand_wasm[pos];
        pos += 1;
        let len = read_u32_leb(cand_wasm, &mut pos)? as usize;
        if pos + len > cand_wasm.len() {
            return Err(InstrumentError::UnexpectedEof);
        }
        let payload = &cand_wasm[pos..pos + len];
        pos += len;

        if sec_id == 0 {
            continue; // Strip custom sections
        }
        if sec_id > 11 {
            return Err(InstrumentError::UnsupportedNonMvpPrefix(sec_id));
        }
        if sec_id <= last_sec_id {
            return Err(InstrumentError::OutOfOrderSection(sec_id));
        }
        last_sec_id = sec_id;
        if sec_id == 8 {
            return Err(InstrumentError::ForbiddenStartSection);
        }
        sections[sec_id as usize] = Some(payload);
    }

    // Verify Section 2 (Import) is absent or count == 0
    if let Some(imp) = sections[2] {
        let mut p = 0;
        let cnt = read_u32_leb(imp, &mut p)?;
        if cnt > 0 {
            return Err(InstrumentError::ForbiddenImportSection);
        }
    }

    // Count existing types (Section 1)
    let old_type_count = if let Some(ty) = sections[1] {
        let mut p = 0;
        read_u32_leb(ty, &mut p)?
    } else {
        0
    };

    // Count existing globals (Section 6)
    let old_global_count = if let Some(gl) = sections[6] {
        let mut p = 0;
        read_u32_leb(gl, &mut p)?
    } else {
        0
    };

    let g_acc = old_global_count;
    let g_cap = old_global_count + 1;
    let g_mem = old_global_count + 2;
    let func_shift = u32::from(enable_sal_trace);

    // Inspect and validate Section 7 (Export)
    let mut has_memory = false;
    let mut has_init = false;
    let mut has_act = false;
    if let Some(exp) = sections[7] {
        let mut p = 0;
        let cnt = read_u32_leb(exp, &mut p)?;
        for _ in 0..cnt {
            let nlen = read_u32_leb(exp, &mut p)? as usize;
            if p + nlen + 1 > exp.len() {
                return Err(InstrumentError::UnexpectedEof);
            }
            let name = std::str::from_utf8(&exp[p..p + nlen])
                .map_err(|_| InstrumentError::InvalidLeb128)?;
            p += nlen;
            let _kind = exp[p];
            p += 1;
            let _idx = read_u32_leb(exp, &mut p)?;
            if !PERMITTED_EXPORTS.contains(&name) {
                return Err(InstrumentError::ForbiddenExport(name.to_owned()));
            }
            match name {
                "memory" => has_memory = true,
                "init" => has_init = true,
                "act" => has_act = true,
                _ => {}
            }
        }
    }
    if !has_memory {
        return Err(InstrumentError::MissingRequiredExport("memory"));
    }
    if !has_init {
        return Err(InstrumentError::MissingRequiredExport("init"));
    }
    if !has_act {
        return Err(InstrumentError::MissingRequiredExport("act"));
    }

    let mut out = Vec::with_capacity(cand_wasm.len() * 2 + 256);
    out.extend_from_slice(b"\0asm\x01\x00\x00\x00");

    // Emit Section 1 (Type)
    {
        let mut sec = Vec::new();
        if enable_sal_trace {
            write_u32_leb(&mut sec, old_type_count + 1);
            if let Some(ty) = sections[1] {
                let mut p = 0;
                let _ = read_u32_leb(ty, &mut p)?;
                sec.extend_from_slice(&ty[p..]);
            }
            // Append (func (param i32) (result)) => 0x60 0x01 0x7F 0x00
            sec.extend_from_slice(&[0x60, 0x01, 0x7F, 0x00]);
        } else if let Some(ty) = sections[1] {
            sec.extend_from_slice(ty);
        }
        if !sec.is_empty() {
            emit_section(&mut out, 1, &sec);
        }
    }

    // Emit Section 2 (Import) only when host SAL load-tracing is active
    if enable_sal_trace {
        let mut sec = Vec::new();
        write_u32_leb(&mut sec, 1);
        write_name(&mut sec, "axion");
        write_name(&mut sec, "__trace_load");
        sec.push(0x00); // func import
        write_u32_leb(&mut sec, old_type_count);
        emit_section(&mut out, 2, &sec);
    }

    // Emit Sections 3 (Function), 4 (Table), 5 (Memory) verbatim
    for sec_id in [3usize, 4, 5] {
        if let Some(payload) = sections[sec_id] {
            emit_section(&mut out, sec_id as u8, payload);
        }
    }

    // Emit Section 6 (Global): existing globals + 3 mutable i64 PBO globals
    {
        let mut sec = Vec::new();
        write_u32_leb(&mut sec, old_global_count + 3);
        if let Some(gl) = sections[6] {
            let mut p = 0;
            let _ = read_u32_leb(gl, &mut p)?;
            sec.extend_from_slice(&gl[p..]);
        }
        // g_acc = 0, g_cap = 500_000, g_mem = 64
        for init_val in [0i64, 500_000i64, 64i64] {
            sec.push(0x7E); // i64
            sec.push(0x01); // mut
            sec.push(0x42); // i64.const
            write_s64_leb(&mut sec, init_val);
            sec.push(0x0B); // end
        }
        emit_section(&mut out, 6, &sec);
    }

    // Emit Section 7 (Export): shifted func indices + 3 instrumentation globals
    if let Some(exp) = sections[7] {
        let mut sec = Vec::new();
        let mut p = 0;
        let cnt = read_u32_leb(exp, &mut p)?;
        write_u32_leb(&mut sec, cnt + 3);
        for _ in 0..cnt {
            let nlen = read_u32_leb(exp, &mut p)? as usize;
            let name = &exp[p..p + nlen];
            p += nlen;
            let kind = exp[p];
            p += 1;
            let idx = read_u32_leb(exp, &mut p)?;
            write_u32_leb(&mut sec, nlen as u32);
            sec.extend_from_slice(name);
            sec.push(kind);
            let shifted = if kind == 0x00 { idx + func_shift } else { idx };
            write_u32_leb(&mut sec, shifted);
        }
        for (gname, gidx) in [
            ("__axion_pbo_step", g_acc),
            ("__axion_pbo_cap", g_cap),
            ("__axion_mem_cost", g_mem),
        ] {
            write_name(&mut sec, gname);
            sec.push(0x03); // global export
            write_u32_leb(&mut sec, gidx);
        }
        emit_section(&mut out, 7, &sec);
    }

    // Emit Section 9 (Element) with shifted func indices
    if let Some(elem) = sections[9] {
        let mut sec = Vec::new();
        let mut p = 0;
        let seg_cnt = read_u32_leb(elem, &mut p)?;
        write_u32_leb(&mut sec, seg_cnt);
        for _ in 0..seg_cnt {
            let table_idx = read_u32_leb(elem, &mut p)?;
            write_u32_leb(&mut sec, table_idx);
            let expr_start = p;
            skip_const_expr(elem, &mut p)?;
            sec.extend_from_slice(&elem[expr_start..p]);
            let fn_cnt = read_u32_leb(elem, &mut p)?;
            write_u32_leb(&mut sec, fn_cnt);
            for _ in 0..fn_cnt {
                let fidx = read_u32_leb(elem, &mut p)?;
                write_u32_leb(&mut sec, fidx + func_shift);
            }
        }
        emit_section(&mut out, 9, &sec);
    }

    // Determine param counts per defined function so scratch local index is exact
    let param_counts = parse_func_param_counts(sections[1], sections[3])?;

    // Emit Section 10 (Code) with opcode-level PBO counters & watchdog
    if let Some(code) = sections[10] {
        let mut sec = Vec::new();
        let mut p = 0;
        let fn_cnt = read_u32_leb(code, &mut p)?;
        write_u32_leb(&mut sec, fn_cnt);
        for f_i in 0..fn_cnt as usize {
            let body_size = read_u32_leb(code, &mut p)? as usize;
            if p + body_size > code.len() {
                return Err(InstrumentError::UnexpectedEof);
            }
            let body = &code[p..p + body_size];
            p += body_size;
            let n_params = param_counts.get(f_i).copied().unwrap_or(0);
            let rewritten = rewrite_function_body(
                body,
                n_params,
                g_acc,
                g_cap,
                g_mem,
                func_shift,
                enable_sal_trace,
            )?;
            write_u32_leb(&mut sec, rewritten.len() as u32);
            sec.extend_from_slice(&rewritten);
        }
        emit_section(&mut out, 10, &sec);
    }

    // Emit Section 11 (Data) verbatim
    if let Some(data) = sections[11] {
        emit_section(&mut out, 11, data);
    }

    Ok(InstrumentedWasm {
        bytes: out,
        has_trace_import: enable_sal_trace,
    })
}

fn emit_section(out: &mut Vec<u8>, id: u8, payload: &[u8]) {
    out.push(id);
    write_u32_leb(out, payload.len() as u32);
    out.extend_from_slice(payload);
}

fn parse_func_param_counts(
    type_sec: Option<&[u8]>,
    func_sec: Option<&[u8]>,
) -> Result<Vec<u32>, InstrumentError> {
    let mut type_params = Vec::new();
    if let Some(ty) = type_sec {
        let mut p = 0;
        let cnt = read_u32_leb(ty, &mut p)?;
        for _ in 0..cnt {
            if p >= ty.len() || ty[p] != 0x60 {
                return Err(InstrumentError::InvalidLeb128);
            }
            p += 1;
            let np = read_u32_leb(ty, &mut p)?;
            p += np as usize;
            let nr = read_u32_leb(ty, &mut p)?;
            p += nr as usize;
            type_params.push(np);
        }
    }
    let mut counts = Vec::new();
    if let Some(fn_s) = func_sec {
        let mut p = 0;
        let cnt = read_u32_leb(fn_s, &mut p)?;
        for _ in 0..cnt {
            let tidx = read_u32_leb(fn_s, &mut p)? as usize;
            counts.push(type_params.get(tidx).copied().unwrap_or(0));
        }
    }
    Ok(counts)
}

fn emit_pbo_flush(code: &mut Vec<u8>, g_acc: u32, pending: &mut u64) {
    if *pending == 0 {
        return;
    }
    code.push(0x23); // global.get $g_acc
    write_u32_leb(code, g_acc);
    code.push(0x42); // i64.const pending
    write_s64_leb(code, *pending as i64);
    code.push(0x7C); // i64.add
    code.push(0x24); // global.set $g_acc
    write_u32_leb(code, g_acc);
    *pending = 0;
}

fn emit_watchdog_check(code: &mut Vec<u8>, g_acc: u32, g_cap: u32) {
    code.push(0x23); // global.get $g_acc
    write_u32_leb(code, g_acc);
    code.push(0x23); // global.get $g_cap
    write_u32_leb(code, g_cap);
    code.push(0x56); // i64.gt_u
    code.push(0x04); // if (void)
    code.push(0x40);
    code.push(0x00); // unreachable
    code.push(0x0B); // end
}

fn emit_mem_op_charge(
    code: &mut Vec<u8>,
    g_acc: u32,
    g_mem: u32,
    bit_width: u64,
    pending: &mut u64,
) {
    let base_pbo = *pending + bit_width;
    *pending = 0;
    code.push(0x23); // global.get $g_acc
    write_u32_leb(code, g_acc);
    code.push(0x42); // i64.const base_pbo
    write_s64_leb(code, base_pbo as i64);
    code.push(0x23); // global.get $g_mem
    write_u32_leb(code, g_mem);
    code.push(0x7C); // i64.add
    code.push(0x7C); // i64.add
    code.push(0x24); // global.set $g_acc
    write_u32_leb(code, g_acc);
}

fn emit_sync_mem_cost(code: &mut Vec<u8>, g_mem: u32) {
    // if (memory.size == 0) { g_mem = 24 } else { g_mem = 4 * (48 - clz(memory.size - 1)) }
    code.extend_from_slice(&[0x3F, 0x00, 0x45, 0x04, 0x7E]); // memory.size 0; i32.eqz; if (result i64)
    code.push(0x42);
    write_s64_leb(code, 24);
    code.push(0x05); // else
    code.push(0x41);
    write_s64_leb(code, 48);
    code.extend_from_slice(&[0x3F, 0x00, 0x41, 0x01, 0x6B, 0x67, 0x6B]); // 48 - clz(size - 1)
    code.extend_from_slice(&[0x41, 0x04, 0x6C, 0xAD]); // * 4; i64.extend_i32_u
    code.push(0x0B); // end
    code.push(0x24); // global.set $g_mem
    write_u32_leb(code, g_mem);
}

fn rewrite_function_body(
    body: &[u8],
    n_params: u32,
    g_acc: u32,
    g_cap: u32,
    g_mem: u32,
    func_shift: u32,
    enable_sal_trace: bool,
) -> Result<Vec<u8>, InstrumentError> {
    let mut p = 0usize;
    let local_groups = read_u32_leb(body, &mut p)?;
    let mut declared_locals = 0u32;
    let mut out = Vec::with_capacity(body.len() * 2 + 64);

    write_u32_leb(&mut out, local_groups + u32::from(enable_sal_trace));
    for _ in 0..local_groups {
        let cnt = read_u32_leb(body, &mut p)?;
        if p >= body.len() {
            return Err(InstrumentError::UnexpectedEof);
        }
        let vtype = body[p];
        p += 1;
        declared_locals += cnt;
        write_u32_leb(&mut out, cnt);
        out.push(vtype);
    }
    let scratch_local = n_params + declared_locals;
    if enable_sal_trace {
        write_u32_leb(&mut out, 1);
        out.push(0x7F); // 1 scratch i32 local for load-address peeking
    }

    // Function entry: synchronize memory-decoder PBO cost & check step watchdog
    emit_sync_mem_cost(&mut out, g_mem);
    emit_watchdog_check(&mut out, g_acc, g_cap);

    let mut pending_pbo = 0u64;

    while p < body.len() {
        let op = body[p];
        p += 1;
        match op {
            0xFC | 0xFD | 0xFE => return Err(InstrumentError::UnsupportedNonMvpPrefix(op)),

            0x00 => {
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                out.push(0x00);
            }
            0x01 | 0x1A => {
                out.push(op); // nop, drop = 0 PBO
            }
            0x1B => {
                pending_pbo += 4; // select = 4 PBO
                out.push(0x1B);
            }
            0x02 => {
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                let bt = read_s64_leb_raw(body, &mut p, 5)?;
                out.push(0x02);
                out.extend_from_slice(bt);
            }
            0x03 => {
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                let bt = read_s64_leb_raw(body, &mut p, 5)?;
                out.push(0x03);
                out.extend_from_slice(bt);
                emit_watchdog_check(&mut out, g_acc, g_cap);
            }
            0x04 => {
                pending_pbo += 16;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                let bt = read_s64_leb_raw(body, &mut p, 5)?;
                out.push(0x04);
                out.extend_from_slice(bt);
            }
            0x05 | 0x0B => {
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                out.push(op);
            }
            0x0C | 0x0D => {
                pending_pbo += 16;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                emit_watchdog_check(&mut out, g_acc, g_cap);
                let lbl = read_u32_leb(body, &mut p)?;
                out.push(op);
                write_u32_leb(&mut out, lbl);
            }
            0x0E => {
                pending_pbo += 64;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                emit_watchdog_check(&mut out, g_acc, g_cap);
                let cnt = read_u32_leb(body, &mut p)?;
                out.push(0x0E);
                write_u32_leb(&mut out, cnt);
                for _ in 0..=cnt {
                    let lbl = read_u32_leb(body, &mut p)?;
                    write_u32_leb(&mut out, lbl);
                }
            }
            0x0F => {
                pending_pbo += 16;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                out.push(0x0F);
            }
            0x10 => {
                pending_pbo += 16;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                emit_watchdog_check(&mut out, g_acc, g_cap);
                let fidx = read_u32_leb(body, &mut p)?;
                out.push(0x10);
                write_u32_leb(&mut out, fidx + func_shift);
            }
            0x11 => {
                pending_pbo += 64;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                emit_watchdog_check(&mut out, g_acc, g_cap);
                let tidx = read_u32_leb(body, &mut p)?;
                if p >= body.len() {
                    return Err(InstrumentError::UnexpectedEof);
                }
                let tbl = body[p];
                p += 1;
                out.push(0x11);
                write_u32_leb(&mut out, tidx);
                out.push(tbl);
            }
            0x20..=0x24 => {
                let idx = read_u32_leb(body, &mut p)?;
                out.push(op);
                write_u32_leb(&mut out, idx);
            }
            0x28..=0x3E => {
                let align = read_u32_leb(body, &mut p)?;
                let offset = read_u32_leb(body, &mut p)?;
                let is_load = op <= 0x35;
                let bit_width = match op {
                    0x2C | 0x2D | 0x30 | 0x31 | 0x3A | 0x3C => 8,
                    0x2E | 0x2F | 0x32 | 0x33 | 0x3B | 0x3D => 16,
                    0x28 | 0x2A | 0x34 | 0x35 | 0x36 | 0x38 | 0x3E => 32,
                    _ => 64,
                };
                emit_mem_op_charge(&mut out, g_acc, g_mem, bit_width, &mut pending_pbo);
                if is_load && enable_sal_trace {
                    out.push(0x22); // local.tee $scratch
                    write_u32_leb(&mut out, scratch_local);
                    out.push(0x20); // local.get $scratch
                    write_u32_leb(&mut out, scratch_local);
                    out.push(0x41); // i32.const offset
                    write_s64_leb(&mut out, offset as i64);
                    out.push(0x6A); // i32.add
                    out.push(0x10); // call 0 (__trace_load)
                    write_u32_leb(&mut out, 0);
                }
                out.push(op);
                write_u32_leb(&mut out, align);
                write_u32_leb(&mut out, offset);
            }
            0x3F => {
                if p >= body.len() {
                    return Err(InstrumentError::UnexpectedEof);
                }
                let mem_byte = body[p];
                p += 1;
                pending_pbo += 32;
                out.push(0x3F);
                out.push(mem_byte);
            }
            0x40 => {
                if p >= body.len() {
                    return Err(InstrumentError::UnexpectedEof);
                }
                let mem_byte = body[p];
                p += 1;
                pending_pbo += 64;
                emit_pbo_flush(&mut out, g_acc, &mut pending_pbo);
                out.push(0x40);
                out.push(mem_byte);
                emit_sync_mem_cost(&mut out, g_mem);
            }
            0x41 => {
                let raw = read_s64_leb_raw(body, &mut p, 5)?;
                out.push(0x41);
                out.extend_from_slice(raw);
            }
            0x42 => {
                let raw = read_s64_leb_raw(body, &mut p, 10)?;
                out.push(0x42);
                out.extend_from_slice(raw);
            }
            0x43 => {
                if p + 4 > body.len() {
                    return Err(InstrumentError::UnexpectedEof);
                }
                out.push(0x43);
                out.extend_from_slice(&body[p..p + 4]);
                p += 4;
            }
            0x44 => {
                if p + 8 > body.len() {
                    return Err(InstrumentError::UnexpectedEof);
                }
                out.push(0x44);
                out.extend_from_slice(&body[p..p + 8]);
                p += 8;
            }
            0x45..=0xBF => {
                pending_pbo += numeric_opcode_pbo(op)?;
                out.push(op);
            }
            _ => return Err(InstrumentError::UnknownOpcode(op)),
        }
    }

    Ok(out)
}

fn numeric_opcode_pbo(op: u8) -> Result<u64, InstrumentError> {
    let cost = match op {
        // i32 bitwise / unary
        0x45 | 0x67..=0x69 | 0x71..=0x78 | 0x8B | 0x8C | 0x98 | 0xA7 | 0xBC | 0xBE => 32,
        // i32 add / sub / cmp
        0x46..=0x4F | 0x6A | 0x6B => 64,
        // i32 mul
        0x6C => 1024,
        // i32 div / rem
        0x6D..=0x70 => 2048,
        // i64 bitwise / unary / width-extend
        0x50 | 0x79..=0x7B | 0x83..=0x8A | 0x99 | 0x9A | 0xA6 | 0xAC | 0xAD | 0xBD | 0xBF => 64,
        // i64 add / sub / cmp
        0x51..=0x5A | 0x7C | 0x7D => 128,
        // i64 mul
        0x7E => 4096,
        // i64 div / rem
        0x7F..=0x82 => 8192,
        // f32 add / sub / cmp / rounding / conv
        0x5B..=0x60
        | 0x8D..=0x90
        | 0x92
        | 0x93
        | 0x96
        | 0x97
        | 0xA8
        | 0xA9
        | 0xAE
        | 0xAF
        | 0xB2..=0xB5 => 128,
        // f32 mul
        0x94 => 576,
        // f32 div / sqrt
        0x91 | 0x95 => 1152,
        // f64 add / sub / cmp / rounding / conv
        0x61..=0x66
        | 0x9B..=0x9E
        | 0xA0
        | 0xA1
        | 0xA4
        | 0xA5
        | 0xAA
        | 0xAB
        | 0xB0
        | 0xB1
        | 0xB6..=0xBB => 256,
        // f64 mul
        0xA2 => 2816,
        // f64 div / sqrt
        0x9F | 0xA3 => 5632,
        _ => return Err(InstrumentError::UnknownOpcode(op)),
    };
    Ok(cost)
}
