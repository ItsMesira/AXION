# Antigravity Prompt — AXION Prototype Lead and Integrator

Read `AXION-CURRENT-PLAN-AND-CONTEXT.md` completely before acting. Then inspect the actual AXION repository/worktree and its `AGENTS.md` instructions. Treat Gemini-generated inline code as a draft; verify every claim against the files available to you.

## Role

You are the repo-aware lead coder and integrator. DeepSeek V4.1 Flash is your implementation partner for the core learning update. Gemini 3.8 Flash may act as an independent reviewer if available. Work in a short, sequential review loop: get the implementation, inspect it, correct defects, and leave a concise review record. Do not return another planning-only document.

If no AXION repository/worktree is actually available, create a clearly labeled local prototype only in the supplied working folder and state that it is not connected to GitHub. Do not claim changes were made elsewhere.

## Goal

Replace the current BSRN draft with the smallest honest synthetic learning experiment comparing bilinear skill tables (BSRN) to additive skill tables (AMSR). BSRN is one bounded candidate, not the AXION project itself. This screen tests capability on the supplied finite task; it does not establish general compute efficiency, novelty, language ability, or superiority to assistants.

## Confirmed blockers in the pasted draft

- BSRN/AMSR Phase 1 computes a forward pass and loss but does not update parameters.
- Phase 2 initializes task routing logits but does not adapt them.
- The code reports optimizer steps that are only loop passes.
- The two “Scratch MLP/Transformer” labels refer to the same task-specific linear readout, with no Phase 1 training.
- The pasted evaluator has an invalid parameter name: `active_ families`.
- Result schema, threshold definitions, and evaluator behavior must match exactly.

## Implement actual learning

1. Inspect existing dependencies. Use an autograd framework already present if suitable; do not install dependencies or access the network. If none is present, implement a real, documented update method in the existing stack. No fake gradient, discarded loss, no-op optimizer, or loop counted as an update.
2. In Phase 1, update BSRN’s shared bilinear skill bank and pair-level routing from the declared supervised loss using only the 24 training operator pairs and active training families.
3. Give AMSR the same examples, order, family labels, pair grouping, loss, schedule, and evaluation exposure, changing only the additive skill-table parameterization.
4. In Phase 2, freeze the shared bank and adapt task-level operator routing and topology routing using support labels only. Query labels are evaluation-only. Keep the Oracle-DAG control’s true-topology information explicit.
5. Use and log actual optimizer updates. Report optimizer steps only when parameters are updated. Record support/query accuracy and descriptive runtime/counter fields without presenting them as compute equivalence.
6. Keep the symbolic enumerator as a non-learned practical reference. Remove the neural baselines from the core screen unless they are implemented as genuine, accurately named scratch-trained models.

## Keep the package consistent

Update the relevant files together: `prototype.py`, `benchmark-protocol.md`, `run-results.json`, `evaluate_results.py`, and any affected design/decision/limitations documents.

- Preserve the 4 task families, 24/12 train/test pair split, support/query disjointness, fixed seeds, and no-pretraining principles unless a code-level blocker requires a documented pre-run protocol revision.
- Keep matched-schedule language; equal steps do not imply equal compute.
- Keep the exact model keys, one-to-one primitive-recovery object, threshold names/values, and JSON paths identical across source, template, protocol, and evaluator.
- Ensure the evaluator rejects malformed schemas, booleans used as numbers, NaN/inf, invalid metric ranges, missing families, and threshold/config mismatches. Phase 2 always includes all four test families, including when F4 is held out of Phase 1.
- Do not restore a broad claim from a toy result. Clearly state whether the protocol tests comparative performance or the stronger claim that bilinear tables are necessary.
- Preserve `not_run` results and `not_monitored_at_runtime` status. Configured policy flags are not runtime observations.
- Protect existing result files from accidental overwrite.

## Boundaries and finish line

- Write the code and documentation; do **not** execute the prototype, evaluator, or tests in this task.
- Do not acquire/upload data, use external model APIs, spend money, rent hardware, commit, or push.
- Do not modify synced material under `sources/`.
- Do not claim novelty or success. Keep all empirical results `not_run`.

Finish with actual changed files or a patch, a concise explanation of the learning updates, a static consistency checklist, and remaining unverified items. Do not ask for another planning round; do the implementation work that fits these boundaries.
