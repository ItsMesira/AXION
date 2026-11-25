# PLAN — run axion-seed-001

Budget: total 6h. Start 2026-11-23T00:08:00Z (builder delivery) / local start recorded by `run.sh`.
Mode: C (builder chat without shell -> local bash execution) | project: local-only | region: local | model_plan: Gemini 4 Carbon | model_bulk: none (offline runtime)

## Steps
- [ ] env probe            -> runs/axion-seed-001/env.json (10m)
- [ ] venv + freeze        -> runs/axion-seed-001/env.json (15m)
- [ ] harness + selftest   -> HARNESS OK + ISOLATION_OK    (35m)
- [ ] G0a                  -> runs/G0a/result.json         (10m)
- [ ] G0b                  -> runs/G0b/result.json + golden(25m)
- [ ] G1                   -> runs/G1/result.json + 3 arms (60m)
- [ ] G2                   -> runs/G2/result.json + cua    (60m)
- [ ] G3 request frozen    -> runs/G3/result.json + B4     (35m)
- [ ] G4 replay + report   -> runs/G4/result.json + REPORT (35m)
- [ ] final report + CLOUD honesty                         (15m)
(budget 285m + 75m buffer = 6h)

## Decisions log (append only, timestamped)
- 2026-11-23T00:08:00Z: Builder session detected Mode C (no local shell). Per GR7, delivered complete self-contained sandbox tree with all gates marked `NOT_RUN` in `STATE.md`.
- 2026-11-23T00:08:00Z: Selected A.1 (16-bit Parity) for G0b, added A.4 (DSL Program Synthesis) at G1, A.3 (Regime-change Markov stream) for G4 domain shift, and B4 (Deterministic benchmark harness) for G3.

## Blocks (what stopped, what I did instead)
- Builder hosted surface has no terminal/shell on `/Users/blue/Projects/AXION`. Applied GR7 honestly: emitted full zero-stub code tree + `run.sh` + `STATE.md` (`NOT_RUN — builder session had no shell`).
