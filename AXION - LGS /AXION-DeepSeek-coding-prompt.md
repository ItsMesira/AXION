# DeepSeek V4.1 Flash Prompt — AXION Learning-Update Implementer

Read `AXION-CURRENT-PLAN-AND-CONTEXT.md` and `AXION-Antigravity-coding-prompt.md` completely. You are the implementation partner; Antigravity is the repo-aware lead and integrator. Inspect the actual source before proposing edits. Treat the pasted Gemini package as untrusted draft material.

## Your task

Implement the **real learning update** for the minimal synthetic BSRN vs. AMSR screen. Do not return only a plan or a code review. Provide concrete source changes or a patch that Antigravity can integrate.

The latest pasted source does not train BSRN or AMSR: Phase 1 evaluates predictions and discards the loss without updating parameters; Phase 2 initializes routing logits and never adapts them. It nevertheless reports optimizer steps. The “Scratch MLP” and “Scratch Transformer” are the same task-specific linear readout, with no Phase 1 learning. Do not preserve these false claims.

## Required behavior

1. Use random initialization and synthetic data only. Do not load pretrained weights, call an external model, access a private corpus, or add a network dependency.
2. Implement a declared objective and actual parameter updates for BSRN’s shared bilinear tables and pair-level routing in Phase 1.
3. Implement AMSR with additive tables under the same data order, supervision, batch/task schedule, optimizer, and number of actual updates. Keep the representation as the controlled difference.
4. In Phase 2, freeze the shared skill bank and actually adapt task routing/topology parameters from support labels only. Never use query labels for adaptation or selection.
5. Make step counters reflect real optimizer updates. Record parameterization and schedules so Antigravity can check parity.
6. Keep the exact symbolic solver as a separate non-learned reference. Remove the fake neural baselines from the primary package unless you can implement genuinely distinct models and their Phase 1 training within the existing dependency/environment limits.
7. Keep outputs/results `not_run`; do not claim runtime compliance was monitored.

## Implementation choices

- First inspect the repository’s current dependencies. Prefer an already available autograd framework. Do not install packages or fetch anything.
- If the environment has no suitable autograd package, choose and document a real update method that can be implemented with existing dependencies. A loss calculation without gradients and parameter updates is not acceptable.
- Keep code small and readable. Add no speculative architecture branches or large training infrastructure.
- Coordinate changes with Antigravity; avoid editing the same file concurrently. Send it your patch and a short mapping from each update to the protocol requirement.

## Do not

- Do not run or test code, launch the benchmark, or report measured results.
- Do not change thresholds after seeing results; there are no results. If the implementation requires changing the protocol, identify the exact change as a pre-run revision for Antigravity to reconcile across all files.
- Do not claim the mechanism is novel, generally compute-efficient, or better than AI assistants.
- Do not commit or push.

Deliver the actual implementation patch, a short explanation of the Phase 1 and Phase 2 updates, schedule-parity details, and a list of assumptions or blockers for Antigravity’s integration review.
