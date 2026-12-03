# PRAXIS evidence v4 — calibrated transfer audit and real-code repair

This is the evidence document for PRAXIS 2.1. It follows the 2.0.1 correction:
identity functions are now searchable, and the 2.0.0 transfer claim was
retracted because its evaluation set was saturated (see FINDINGS_V3.md).

The question for v2.1 was sharper: can we build a transfer evaluation that
actually has headroom, and does learning transfer across coding families on it?

The short answer: we built the calibration machinery, ran the study, and the
answer is still "not measured" -- the candidate pool turned out to be beyond
every arm of the system at the evaluation budget. The real-code repair
benchmark likewise shows the expressiveness gap explicitly (0/6 stdlib
functions vs 10/10 synthetic fixture). Both are reported as negative results.

## 1. Reference programs and cost calibration

Generated tasks carry the stage chain that produced them. praxis/reference.py
rebuilds that chain as a PRAXIS term, so every task has a computable
reference cost without running search.

Calibration (experiments/calibrate_transfer.py) over unseen families
str, slist and iint, depths 1-6, 6 tasks per bucket (108 candidates):

- identity-degenerate tasks (all sampled pairs x == y) dropped: 5
- baseline solved at evaluation settings (cost 7, 1.2 s, 250k candidates): 78
- excluded because reference cost > 12: 4
- **headroom pool: 21 tasks** (12 search-headroom with reference cost <= 7,
  9 cost-headroom with reference cost 8-12)

The pool JSON is experiments.calibrate_transfer output; the earlier
experiments/check_transfer_headroom.py was the tool that showed the v2.0.0
eval set was saturated.

## 2. Pooled transfer study (4 arms x 5 seeds)

Conditions are paired by seed on the same 21 pool tasks:

- frozen: no learning, chain-composition search off (learning-free baseline)
- chain_only: no learning, generic chain search on
- transfer: full learner trained on ilist/iagg/ipred only (unseen families not practised)
- mixed: full learner trained on all families (in-distribution reference)

| condition | pool solve rate | 95% CI | held-in rate |
|---|---|---|---|
| transfer | 0.019 | [0.000, 0.057] | 0.925 |
| chain_only | 0.000 | [0.000, 0.000] | 0.583 |
| mixed | 0.019 | [0.000, 0.057] | 0.865 |
| frozen | 0.000 | [0.000, 0.000] | 0.583 |

Paired comparisons: transfer - frozen = +0.019 [0.000, 0.057]; transfer -
chain_only = +0.019 [0.000, 0.057]; mixed - transfer = 0.000.

The only nonzero solves are **two iint tasks in one seed of the transfer arm**
(and the same two for mixed). Four of five seeds solve 0/21, the CI includes
zero, and the paired bootstrap p-value is degenerate. This is a suggestive
signal at best and must not be reported as evidence of transfer. Per family:
iint 2/40 task-evaluations (5%), slist 0/65.

## 3. Attainability check: the pool is mostly beyond every arm

A pool whose tasks no learner solves cannot measure transfer. A selection run
(experiments/select_attainable_pool.py) trained a mixed learner (selection
seed 0) and evaluated all 25 frozen-baseline-failure candidates at the
evaluation budget.

**Attainable pool: 2/25 tasks (corrected 2026-12-03; originally published as
0/25).** The original number came from a mixed learner trained on five of the
six families: the selection tool's hand-written family tuple omitted `iint`,
the only family with attainable candidates. With all six families (canonical
order) the check finds two `iint` depth-5 tasks (reference cost 4), solved by
prior-guided search at 95,913 and 65,520 candidates. They are exactly the two
`iint` depth-5 tasks solved by the transfer and mixed arms in seed 4, so that
2/21 result is coherent rather than noise — but it is still two tasks in one
seed.

The corrected check is training-run sensitive (reordering the family list
reproduces 0/25), so single-seed attainability is not a stable pool
definition. The binding constraint is search/expressiveness under the budget,
not a missing transfer measurement. Conclusion: **cross-family transfer
remains unmeasured**; a two-task effect is not evidence of transfer, and the
reference-cost headroom criterion overestimates attainability. The next study
must select tasks that some in-distribution learner actually solves at
evaluation settings (attainable pool), across several mixed seeds and with
deterministic candidate budgets.

The protocol for that study is pre-registered in docs/PREREG_v2.1.md.

## 4. Real-code repair benchmark (negative, honest)

experiments.repo_mutation_bench.py takes real Python standard-library
functions, replaces their body with an identity stub, derives literal tests
from the original behaviour (ordered so identity cannot pass), and asks
praxis.repair to restore the function from examples.

- testable targets: 6 (shlex.quote, shlex.join, string.capwords,
  fnmatch.translate, glob.escape, textwrap.dedent)
- repaired: **0/6**
- excluded: 1 target (textwrap.dedent) had no discriminating examples for the
  fixed input pool; shlex.split produced no supported deterministic pool.

Failure analysis: these functions use string split/join, regex translation,
shell quoting and whitespace logic, none of which are in the PRAXIS DSL. The
synthetic mini_ledger fixture (10/10 bugs, three modules) is the complementary
bound: when a bug is inside the DSL vocabulary, repository-level repair works;
real code mostly is not. This quantifies the expressiveness limit instead of
hiding it.

## 5. Evaluation-rigor upgrades shipped

- LoopConfig.eval_pool: explicit held-out task triples injected into evaluation
  (uses calibrated pools; no implicit regenerated grid).
- LoopConfig.eval_deterministic: evaluation budget is the candidate cap
  (eval_max_candidates) with a 60 s wall-clock safety valve; candidate counts
  do not depend on machine load.
- LoopConfig.use_chain_search plus the chain_only arm: separates "the learner's
  generic search procedure" from "learned content".
- docs/PREREG_v2.1.md: pre-registered deterministic follow-up protocol with
  primary endpoints, arms, seeds and stopping rules.

## 6. Threats to validity

- The pooled study used wall-clock evaluation budgets (the deterministic
  version is pre-registered for the follow-up); wall-clock budgets depend on
  machine load.
- The pool is 21 tasks, the study 5 seeds; the only solves are 2 tasks in 1
  seed.
- The attainability check used one selection seed of the mixed arm and
  originally omitted `iint` (corrected 2026-12-03: 2/25, not 0/25).
- One machine, one implementation; main five-seed evidence unchanged.
- The real-code benchmark targets a fixed manifest and six testable
  functions; it is a capability probe, not a representative sample of code.

## 7. What changed

- v2.0.0 transfer null: retracted (invalid evaluation, see FINDINGS_V3).
- v2.1: calibrated pool built and run; no measurable transfer because the
  pool has only two attainable tasks (both solved by transfer in seed 4);
  real-code repair measured at 0/6.
- Tooling: reference reconstruction, calibration, headroom audit, pool report,
  attainable-pool selection, mutation benchmark, deterministic eval, chain
  ablation, pre-registration.
- Main five-seed evidence is unchanged and unaffected by these changes.

## Reproduce

    cd PRAXIS && . .venv/bin/activate
    python -m experiments.calibrate_transfer \
        --out runs/transfer_pool.json --families str slist iint \
        --depths 1 2 3 4 5 6 --n 6
    python -m experiments.exp_transfer --out runs/exp_transfer_pool \
        --seeds 0 1 2 3 4 --rounds 100 --time-budget 0.8 --eval-n 2 \
        --eval-budget 1.2 --eval-every 100 --pool runs/transfer_pool.json
    python -m experiments.report_pool --results runs/exp_transfer_pool \
        --out docs/RESULTS_TRANSFER_POOL.md
    python -m experiments.select_attainable_pool \
        --calibration runs/transfer_pool.json --out runs/attainable_pool.json
    python -m experiments.check_transfer_headroom
    python -m experiments.repo_mutation_bench --out docs/REAL_REPAIR.md
