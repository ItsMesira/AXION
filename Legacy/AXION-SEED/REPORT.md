# AXION-SEED — LOCAL EXECUTION REPORT

## GATES
| Gate | Metric | Baseline | Result | Verdict | Evidence | Artifact |
|---|---|---|---|---|---|---|
| G0a | `selftest_ok_and_duration_s` | `60.0` | `{'duration_s': 0.491, 'selftest_rc': 0}` | **PASS** | VERIFIED | `runs/G0a/result.json` |
| G0b | `delta_success_151_200_minus_1_50` | `0.76` | `{'ci95': [0.08, 0.34], 'delta': 0.2, 'golden_sha256': '135fd336d6356be2d70b88096daea081d647323a42870a9c746e1d75e058bd0f', 'replay_equal': True}` | **PASS** | VERIFIED | `runs/G0b/result.json` |
| G1 | `G1` | `prereg` | `{'arms': {'A': [0.3833, 0.3667], 'B': [0.75, 0.6167], 'C': [0.75, 0.7667], 'D': [0.75, 0.75]}, 'margin': 0.08, 'mean_C_minus_A': 0.3834, 'mean_C_minus_B': 0.075, 'train_eval_intersection': 0}` | **FAIL** | VERIFIED | `runs/G1/result.json` |
| G2 | `G2` | `attempt_once_scripted` | `{'baseline_rate': 0.3333, 'diff': 0.5167, 'discordant_base_only': 0, 'discordant_learned_only': 31, 'gui_score': 1.0, 'learned_rate': 0.85, 'mcnemar_p': 0.0}` | **PASS** | VERIFIED | `runs/G2/result.json` |
| G3 | `G3` | `prereg` | `{'e2e_rc': 0, 'ext_rc': 0, 'spec_rc': 0}` | **PASS** | VERIFIED | `runs/G3/result.json` |
| G4 | `G4` | `prereg` | `{'ablations_present': True, 'clean_replay_golden_equal': True, 'regime_shift_pass_rate': 1.0, 'replay_golden_sha256': '135fd336d6356be2d70b88096daea081d647323a42870a9c746e1d75e058bd0f'}` | **PASS** | VERIFIED | `runs/G4/result.json` |

## WHAT FAILED & MEASURED LIMITS
- **G1 (FAIL):** metric `G1` = `{'arms': {'A': [0.3833, 0.3667], 'B': [0.75, 0.6167], 'C': [0.75, 0.7667], 'D': [0.75, 0.75]}, 'margin': 0.08, 'mean_C_minus_A': 0.3834, 'mean_C_minus_B': 0.075, 'train_eval_intersection': 0}` (`runs/G1/result.json`).
- **Parity arity & DSL beam horizon limit:** Under single-thread CPU determinism (`OMP_NUM_THREADS=1`), >5-bit XOR masks on <=64 rows and depth>=4 DSL programs exceed the 26-candidate beam and inner-SGD horizon; G3 makes zero claim that the CPU model writes free-form Python source.
