# AXION

**Status: pre-run research package — `not_run`. No empirical results exist.**

AXION is a research effort to build a **from-scratch learning engine** that acquires and reuses
capabilities across task families with less compute than conventional approaches. This repository
contains the current screening prototype for one narrow candidate mechanism — **BSRN-Joint**
(bilinear skill routing) versus **AMSR-Joint** (additive modular skill routing) — together with its
pre-run protocol, strict results evaluator, null results template, and design notes.

The current screening package has **not been executed or behavior-tested**. There is no trained
model, no checkpoint, and no result in this repository. The protocol, thresholds, and schema were
frozen before any run; `run-results.json` is a null template with `execution_status: not_run`.

## Screen at a glance

| Item | Value |
|---|---|
| Domain | Modular arithmetic over $\mathbb{Z}_8$ ($V = 8$) |
| Primitives | $K = 6$ binary operations ($P_0 \dots P_5$) |
| Task families | F1 left fold, F2 right branch, F3 diamond, F4 recurrent feedback |
| Supervision | Final output labels only; intermediate states are latent and marginalized |
| Pair split | 24 training pairs, 12 held-out pairs (modulo-3 sum rule) |
| Phase 1 | 400 Adam updates on 96 examples × 24 pairs × active families, batch 64 |
| Phase 2 | Freeze skill bank; 120 support-only updates on each of 48 held-out tasks |
| Seeds | 101, 102, 103 |
| Protocol version | `axion-bsrn-screen/0.2-learning` |
| Framing | **Matched schedule, not matched compute.** Equal step counts do not imply equal FLOPs, memory traffic, or wall-clock time. |
| Verdict | `NOT_RUN` until an authorized run is completed and evaluated |

The research question is deliberately narrow: *can a bank of bilinear skill tables acquire and
compose primitive operations across held-out operator pairs under a matched optimization schedule
more effectively than an information-matched additive-logit bank?* Nothing here tests language,
general intelligence, or compute efficiency.

## Models

| Key | Kind | Role |
|---|---|---|
| `BSRN_Joint` | Learned | Primary candidate: shared bilinear skill tables + soft routing + soft topology mixture |
| `AMSR_Joint` | Learned | Primary baseline: additive-logit skill tables with the same routing/supervision schedule |
| `BSRN_Oracle_DAG` | Learned | Control: same BSRN skill bank, true family template fixed, routing only |
| `Exact_Symbolic_Oracle` | Non-learned | Reference: enumerates all 4 × 6 × 6 = 144 candidate programs against support labels |

The old `MT_MLP` / `MT_Transformer` keys were removed: they were identical untrained linear
readouts, not MLP/Transformer baselines. They appear only as `removed_models` provenance.

## Repository layout

### Engine package (`axion-engine-next/`)

| Path | Purpose |
|---|---|
| [`prototype.py`](axion-engine-next/prototype.py) | Implemented BSRN/AMSR screen with real Phase 1/Phase 2 optimizer updates, oracle-DAG control, exact symbolic reference, and `--holdout-f4` |
| [`evaluate_results.py`](axion-engine-next/evaluate_results.py) | Strict schema/config/threshold validator and PASS/HOLD/FAIL gate evaluator (standard library only) |
| [`run-results.json`](axion-engine-next/run-results.json) | Null `not_run` results template (no seeds, no aggregate, no data) |
| [`benchmark-protocol.md`](axion-engine-next/benchmark-protocol.md) | Pre-run protocol: task definitions, frozen thresholds, output schema, governance |
| [`engine-design.md`](axion-engine-next/engine-design.md) | Architecture and mathematical formulation |
| [`decision.md`](axion-engine-next/decision.md) | Architectural decision records (ADR-001 … ADR-006) |
| [`prior-art.md`](axion-engine-next/prior-art.md) | Scholarly positioning against NTNs, routing networks, MoE, and program synthesis |
| [`limitations.md`](axion-engine-next/limitations.md) | Scale, structural-prior, compute, and unmonitored-runtime disclosures |
| [`IMPLEMENTATION-NOTES.md`](axion-engine-next/IMPLEMENTATION-NOTES.md) | Implementation, schedule parity, static reconciliation notes, and blockers |

Root planning/context and agent-handoff documents are intentionally not tracked by this repository;
see [`.gitignore`](.gitignore).

## Running (authorized runs only)

Execution of this package requires explicit project authorization naming the interpreter, a runtime
cap, and an output destination. The commands below document the intended interface once a run is
authorized:

```bash
# Requires Python 3 with numpy. No dependency manifest or install step is provided.
python3 axion-engine-next/prototype.py --output path/to/new-run.json

# Validate/evaluate a results payload against the frozen protocol.
python3 axion-engine-next/evaluate_results.py --input path/to/new-run.json --format text
```

Useful flags:

- `--holdout-f4` — exclude F4 from Phase 1 while keeping it in the Phase 2 template menu
  (tests adaptation to a known-but-untrained template, not unknown-topology discovery).
- `--overwrite` — the prototype refuses to overwrite an existing output path by default.
- `--seeds` / `--allow-partial-seeds` — non-protocol seed lists are a development escape hatch
  only; their payloads are marked incomplete and rejected by the evaluator.
- `--format json` on the evaluator — machine-readable verdict and gate details.

Evaluating the checked-in `run-results.json` template returns `NOT_RUN`; it cannot produce a
PASS/HOLD/FAIL verdict because no empirical data exists.

## Status and evidence discipline

| Artifact | Status |
|---|---|
| [`prototype.py`](axion-engine-next/prototype.py) | Implemented; syntax-parsed statically only; **not executed** |
| [`evaluate_results.py`](axion-engine-next/evaluate_results.py) | Implemented; syntax-parsed statically only; **not executed** |
| [`benchmark-protocol.md`](axion-engine-next/benchmark-protocol.md) | Pre-run specification; thresholds frozen; no results seen |
| [`run-results.json`](axion-engine-next/run-results.json) | Null template (`execution_status: not_run`) |
| Empirical results | **None** |

Static review has found and fixed implementation issues (a Phase-1 backward-callback arity mismatch
in `prototype.py` and a missing held-out index/pair binding in `evaluate_results.py`), but static
review is not run-readiness. See
[IMPLEMENTATION-NOTES.md](axion-engine-next/IMPLEMENTATION-NOTES.md) for the reconciled status and
remaining blockers. All runtime declarations are `not_monitored_at_runtime`: a configured policy
flag is not runtime monitoring.

## What this is not

- Not evidence of compute efficiency, novelty, or superiority to existing systems.
- Not a language model, agent, product, or general-capability claim.
- Not a validated optimizer: analytic gradients, convergence, and evaluator branches have no
  behavioral evidence yet.
- Not a scalable architecture as implemented: dense tables cost $O(KV^3)$ and do not scale to
  natural-language vocabularies without a fundamentally different parameterization.

## Constraints

- The engine must start from random initialization and be trained from scratch. No pretrained
  foundation weights, distillation, external assistant APIs, teacher answers, or model-powered
  retrieval may be counted as AXION capability.
- Initial training data must be human-authored with source-level provenance; this screen uses
  synthetic data only.
- No paid compute, paid benchmarks, data collection/upload, or large-scale training without separate
  explicit project authorization naming scope, provider, cost, duration, and stop conditions.
- The comparison is framed as matched schedule; it makes no compute-to-capability claim.

## Documentation entry points

1. [benchmark-protocol.md](axion-engine-next/benchmark-protocol.md) — what is being tested and the frozen decision rules.
2. [IMPLEMENTATION-NOTES.md](axion-engine-next/IMPLEMENTATION-NOTES.md) — what the implementation
   actually does and what remains unverified.
3. [engine-design.md](axion-engine-next/engine-design.md) — how BSRN/AMSR are formulated.
4. [limitations.md](axion-engine-next/limitations.md) — what the screen cannot establish.
