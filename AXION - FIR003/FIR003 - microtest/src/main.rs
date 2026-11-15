#![forbid(unsafe_code)]

use axion_micro_harness::campaign::{
    execute_full_seed_protocol, ConfigMode, ScheduleLengths, CALIBRATION_SEED,
};
use axion_micro_harness::pbo_meter::{
    build_null_reference_wasm, compute_prior_ledger_bits, instrument_wasm_pbo,
};
use sha2::{Digest, Sha256};
use std::{env, fs, process};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!(
            "Usage:\n  {} verify-null\n  {} verify-ledger <candidate.wasm>\n  {} calibrate <candidate.wasm> <CAND_ID>",
            args[0], args[0], args[0]
        );
        process::exit(1);
    }

    match args[1].as_str() {
        "verify-null" => {
            let null_wasm = build_null_reference_wasm();
            let (raw, net) = compute_prior_ledger_bits(&null_wasm).expect("xz Prior Ledger failed");
            println!(
                "B_null verified: raw_bytes={}, l_prior_raw_bits={}, l_prior_net_bits={}",
                null_wasm.len(),
                raw,
                net
            );
        }
        "verify-ledger" => {
            let path = args.get(2).expect("missing <candidate.wasm> path");
            let wasm = fs::read(path).expect("failed to read wasm file");
            let _ = instrument_wasm_pbo(&wasm, true).expect("ABI / MVP instrumentation rejected");
            let (raw, net) = compute_prior_ledger_bits(&wasm).expect("xz Prior Ledger failed");
            let digest = hex::encode(Sha256::digest(&wasm));
            println!(
                "VALID MVP WASM | sha256={} | raw_bits={} | net_prior_bits={}",
                digest, raw, net
            );
        }
        "calibrate" => {
            let path = args.get(2).expect("missing <candidate.wasm> path");
            let cand_id = args.get(3).map(String::as_str).unwrap_or("CALIB_CAND");
            let wasm = fs::read(path).expect("failed to read wasm file");
            let a1 = execute_full_seed_protocol(
                CALIBRATION_SEED,
                cand_id,
                &wasm,
                ConfigMode::A1NoReuse,
                ScheduleLengths::OFFICIAL_1M,
                None,
                None,
            )
            .expect("Calibration A1 run failed");
            let full = execute_full_seed_protocol(
                CALIBRATION_SEED,
                cand_id,
                &wasm,
                ConfigMode::Full,
                ScheduleLengths::OFFICIAL_1M,
                None,
                Some(&a1),
            )
            .expect("Calibration FULL run failed");
            println!("{}", serde_json::to_string_pretty(&full).unwrap());
        }
        other => {
            eprintln!("Unknown subcommand '{other}'");
            process::exit(1);
        }
    }
}
