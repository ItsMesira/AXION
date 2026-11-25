# AXION — Current Idea, Context, Evidence, and Next-Work Plan

**Status:** Working context; **not final**, not an approved technical specification.  
**Last consolidated:** 2026-11-09; revisions **2026-11-10** (L1/L2 independent-review correction §32 and a consistency reconciliation of this snapshot and the handoff docs) and **2026-11-11** (AXION-search Stage-2/3 outcome and owner decision, §37) (Asia/Bangkok).  
**Project:** AXION, associated in the conversation with `github.com/Itsmesira/AXION`. The repository itself has not been inspected in this work. A public-page request returned 404; that may mean private, moved, or unavailable and does not establish that the repository does not exist.  
**Current model for next handoff:** Gemini 4 Argon (user said Astra 6 credits were exhausted).  
**Purpose:** Give the next researcher/agent the complete project context currently available, distinguish evidence from claims, and prevent earlier toy experiments or model-generated plans from being mistaken for settled AXION decisions.

---

## 1. AXION in one sentence

AXION is an attempt to create a **genuinely different, from-scratch AI learning engine** that learns and reuses useful capabilities with substantially less compute than conventional approaches. The desired “new thing” is the engine and learning process itself; it is not merely a conventional model trained at smaller scale and compared to assistants.

The ambition is real, but the efficiency claim is still a hypothesis. Research should inform a concrete design and a small falsifiable prototype; research should not become an excuse to postpone building. A tiny synthetic result can test one mechanism, but cannot establish general language ability, broad intelligence, or superiority to current assistants.

## 2. What the project is trying to discover

The core research question is:

> Can a randomly initialized AXION engine learn and reuse skills across distinct task families while requiring materially less total compute to reach the same predeclared capability than strong systems trained from scratch?

“Engine” is intentionally broad. It may involve architecture, learning objective, optimizer, memory, representation, data efficiency, task decomposition, routing, or a combination. Do not assume in advance that the answer is a Transformer, a Mamba/state-space model, MoE, program synthesis, retrieval, or a kernel optimization. Do not call a familiar combination novel merely by renaming it.

Keep these possible resource outcomes separate:

- Fewer training examples or tokens.
- Fewer optimization steps.
- Fewer training arithmetic operations/FLOPs.
- Less memory or communication.
- Less inference computation.
- Faster wall-clock time because of better implementation/hardware use.
- Lower monetary cost.

A faster implementation alone does not prove lower compute-to-capability. Lower training loss alone does not prove task competence. Parameter count alone does not prove efficiency.

## 3. Non-negotiable AXION principles

These principles came from the project conversation and must be preserved unless the owner explicitly changes them:

1. **Random initialization.** AXION's core model starts with randomly initialized trainable weights.
2. **No pretrained foundation-model weights.** Do not initialize the core intelligence from a pretrained foundation model or distill such weights into AXION.
3. **No outsourced core intelligence.** AXION must perform its claimed capability itself. External assistant APIs, hidden model routing, teacher answers, or model-powered retrieval cannot be counted as AXION capability or silently inserted into its runtime/training.
4. **Human-authored initial training data.** Any initial training corpus must be human-authored under a clear policy, with source-level provenance. Unknown, mixed, generated, or unlicensed material is not silently considered eligible. A publication-date cutoff does not prove authorship.
5. **Capability first, scale second.** Define what the engine should learn and test it at the smallest informative scale before considering larger models or data.
6. **No spending or expensive training without explicit approval.** A proposed budget, passed gate, benchmark result, or model recommendation is not authorization.
7. **Research-informed risk is acceptable.** The owner explicitly wants to take a real but bounded design risk, rather than only survey existing work. A small experiment that fails is useful; it should not trigger automatic scale-up.
8. **Continuity and reproducibility.** Record decisions, code/config revisions, data manifests, logs, seeds, checkpoints, hashes, and recovery information so work can be resumed without guessing.

Astra 6 is excluded from any assistant comparator set unless the owner changes that instruction. The near-term engine experiment does not require assistant comparisons.

## 4. Current authorization boundary

The working brief was revised after the owner clarified “why not risk it and just make it?” It permits **design and a narrow, reversible, no-cost prototype using synthetic or explicitly permitted data on local/already available hardware**.

It does **not** authorize:

- Paid APIs as part of AXION's runtime.
- Dataset collection, private-corpus use, or data uploads.
- Cloud/GPU rental or other purchases.
- Paid benchmarks or other material-cost jobs.
- Large-scale language-model training.
- Public release.
- Changes to the principles above.

Any later proposal involving money, external compute, real datasets, large training, or public release needs a separate explicit human decision with exact scope, data, provider, maximum cost, duration, monitoring, stop conditions, and accountable owner. This context document does not authorize those actions.

- **Owner standing approval (2026-11-10, session instruction):** all AXION research work — including bounded local, network-free, time-capped, synthetic experiments under the existing envelope — may proceed **without per-item approval requests**. This standing approval does **NOT** cover destructive or dangerous actions (e.g., mass deletion, irreversible/destructive changes), and it does **not** authorize spending, paid APIs, cloud/GPU rental, data collection or uploads, large-scale training, or public release; those still require separate explicit owner authorization naming exact scope, provider, cost, duration, and stop conditions. Every run remains isolated, time-capped, recorded, and non-auto-scaling, and no frozen threshold may move after seeing results.

## 5. Why the “new engine” idea matters

The owner’s intuition is that current AI may share common foundations and that AXION should attempt a new way to learn, rather than simply repeat the same large-compute recipe. That is the project’s motivating belief, not a verified claim that all current AI systems are identical.

Public evidence offers useful examples of research becoming a concrete engine change:

- Google’s *Attention Is All You Need* proposed a Transformer architecture based on attention instead of recurrence/convolutions and reported improved parallelizability and shorter training on its tested machine-translation tasks. It is an example of a different mechanism being motivated and experimentally evaluated; it does not imply a small team can reproduce that scale of impact. [Google Research paper page](https://research.google/pubs/attention-is-all-you-need/)
- OpenAI’s GPT-4 technical report describes GPT-4 as Transformer-based and discusses scaling infrastructure and optimization, while withholding key model architecture details. Public sources therefore do not reveal everything required to copy or fully explain how a proprietary frontier system was built. [OpenAI GPT-4 technical report](https://cdn.openai.com/papers/gpt-4.pdf)

A new engine must be judged by a testable mechanism and comparable capability/resource accounting, not by a name, diagram, or novelty claim.

## 6. Status at initial context write (2026-11-09; superseded by later sections)

- **Snapshot note:** this section records the status when the context file was first written; later work supersedes it. In particular, `axion-engine-next/` now exists locally, was statically reconciled and exercised once (bounded preflight + one bounded screen), and BSRN was then retired (ADR-007); the workspace now contains the protocol, evaluator, results template, design notes, plans, and handoff documents referenced below.
- AXION’s broad goal is clear: new learning engine, capability reuse, lower compute.
- AXION's first user-facing product/workflow is **not specified** and is not required to define the first engine-level benchmark.
- No repository state, commit, README, architecture, codebase, or project-state file has been verified here.
- The two original AXION research reports have not been fully audited in this work. The second report is referred to in the original conversation and attached there, but its quoted claims remain unverified.
- No AXION language model exists in the evidence reviewed here.
- No assistant comparison has been conducted.
- Two tiny synthetic prototype ideas have been run locally by this assistant (KRΔ and VPR), with detailed results below. Neither supports the broad AXION hypothesis.
- Gemini produced a more ambitious BSRN design and benchmark package in pasted text. Its source has **not** been executed. The current BSRN protocol still has an unresolved compute-accounting flaw; no run should be treated as approved or ready on that basis.

## 7. History of the work and decisions

### 7.1 Original project conversation

The owner established the AXION project/repository idea and said it had been set up. The early proposed milestone was a compute audit followed by a technical specification. The owner wanted a detailed planning brief for Astra 6, followed by an independent model review.

The conversation proposed a development-continuity contract (read project state first, record decisions, do not silently change principles, update state at handoff, and never launch expensive training without explicit approval). This was proposed guidance, not confirmation that the repository currently contains those files.

#### Full “Idea sharing” conversation record

The bounded conversation history has now been read in full. These details were missing or only summarized in the first version of this handoff:

**Repository and source-of-truth idea:** The user first said `github.com/Itsmesira/AXION` sounded cool, then said they had set it up. The assistant suggested using that repository as AXION's central source of truth, with a possible organization:

```text
AXION/
├── docs/
│   ├── research/
│   ├── decisions/
│   └── handoffs/
├── configs/
├── src/
├── experiments/
│   ├── experiment_001/
│   └── experiment_002/
├── evaluations/
├── logs/
└── README.md
```

An earlier suggested top-level layout was `main` for stable/reviewed work, `dev` for active development, `research/`, `specs/`, `experiments/`, and `checkpoints/`. These layouts were **assistant suggestions**, not verified repository structure or owner-approved branch policy. The suggestion was to keep the repository private during research/early development and to store large model checkpoints outside ordinary Git history, recording checkpoint hashes/locations in the repository.

**User's continuity idea:** The user wondered about letting AXION train while an agent commits to GitHub every hour so work can continue elsewhere if an AI usage limit is reached. The assistant separated two kinds of continuity:

- Git preserves development history (source, configs, docs, experiment logs).
- Checkpoints preserve training/learning state (weights, optimizer, scheduler, RNG, progress).

The assistant clarified that reaching an AI chat limit would not automatically stop a remote training process; provider/session interruptions are separate. The user did not resolve whether “let it train” meant autonomous software development or a research model continuing to research/document. That scope distinction remains open.

The assistant's proposed safeguards were: private repo; hourly commits plus milestone commits; training checkpoints every 10–30 minutes initially; record loss, steps, tokens, and hardware; separate experiment branches; test checkpoint resume; never commit API keys/credentials; require review before merging to `main`; store multi-gigabyte checkpoints in external artifact storage rather than ordinary Git. These are recommendations from that conversation, not confirmed infrastructure or an authorization to train, spend, or upload weights.

**Suggested agent contract:** Before working in the repository, every agent should read `README.md` and `PROJECT_STATE.md`; record decisions and reasoning; never silently change core principles; run tests before committing; commit progress regularly; update `PROJECT_STATE.md` before handoff; and never start expensive training without explicit approval. The repository's actual files and policy are still uninspected. No current instruction here authorizes an agent to train or spend.

**Original requested deliverable:** The user asked for the “detailedest” editable file to give Astra 6 to produce a plan, then another model to check it. The assistant described the deliverable as (1) Astra's technical plan, (2) evidence-heavy audit of compute, GPU economics, data provenance, architectures, and unsupported assumptions, and (3) an independent model checklist that challenges calculations, sources, and recommendations. The stated aim was a defensible engineering plan, not an impressive-looking roadmap. At that point the user explicitly framed the task as figuring out what building AXION would require, not yet building it. Later, the user changed that stage: they wanted to take a bounded risk and build a tiny research-backed prototype rather than stay in planning indefinitely.

**Research report attached in that chat:** The assistant said a second report had arrived, titled *AXION Compute Feasibility & Training Economics Research Report* (10 pages). It cited report pages 1 and 3 for the $100–$250 claim. The report itself was attached to that ChatGPT conversation. In this current work, only the conversation summary and claims listed in Section 7.2 were audited; the full report was not verified. The first report was not present in the available thread excerpt. The assistant proposed audits for compute mathematics, budget, data availability, architecture (dense vs. MoE vs. Mamba), and roadmap feasibility, and cautioned against accepting a prior model's recommendation without evidence.

**What is owner-originated vs. assistant-suggested in that chat:**

- Owner-originated: repository setup, hourly GitHub continuity idea, need for an extremely detailed Astra planning file followed by independent review, and the principle that expensive training needs approval (reinforced in the conversation).
- Assistant-suggested: precise repo directories/branch names, checkpoint interval, agent contract wording, and detailed automation safeguards. They remain proposals unless the owner adopts them.

### 7.2 Prior second-report claims captured in conversation

The conversation described the second report as *AXION Compute Feasibility & Training Economics Research Report* (10 pages) and quoted these claims. They remain **unverified report claims**, not approved estimates:

| Claim attributed to report | Status and required audit |
|---|---|
| $100–$250 could fund a 1B-parameter AXION experiment on rented RTX 4090 GPUs | Unverified, not a budget. Needs actual dated quotes, exact GPU/region/config, measured workload throughput, storage, setup/idle, interruptions, retries, fees, and all-in costs. |
| 1B parameters, 20B–50B tokens, 300–800 aggregate GPU-hours | Unverified. Reconstruct FLOPs, throughput, precision, sequence length, utilization, overhead, and meaning of GPU-hours. |
| 50 tokens per parameter is the recommended baseline | Unverified heuristic. Investigate source/scope; do not treat as universal law. |
| 100M-parameter v0.0.1 should train on 5B tokens | Unverified recommendation. Test whether a much smaller pilot answers initial questions. |
| 50B–100B high-quality Python tokens may exist in curated pre-2023 material | Unverified size/quality claim. Need eligible source inventory, rights, authorship evidence, filtering losses, deduplication, and usable token count. |
| Pre-2023 cutoff mathematically guarantees no AI-generated content | Not defensible as stated. Date alone cannot establish authorship or lack of contamination. |

A rough, transparent dense-transformer sanity calculation is `F_train ≈ 6 × N × D`:

- 1B × 20B tokens → approximately 120 EFLOPs.
- 1B × 50B tokens → approximately 300 EFLOPs.
- 100M × 5B tokens → approximately 3 EFLOPs.

This is not a runtime or cost quote. It omits architecture-specific work, sequence/attention details, recomputation, optimizer implementation, communication, data loading, evaluation, checkpoints, restart losses, and utilization. If the quoted GPU-hours endpoints are paired literally, they imply roughly 104–111 sustained TFLOP/s per aggregate GPU over the run, but this arithmetic implication does not verify the report or RTX 4090 throughput.

### 7.3 Research-audit brief and Astra prompt

Created files:

- [AXION research-audit and planning brief](AXION-research-audit-planning-brief.md)
- [Original Astra planning/capability-comparison prompt](AXION-Astra-planning-and-capability-comparison-prompt.md)
- [Independent review of Astra's provisional plan](AXION-Astra-plan-independent-review.md)

The brief covers evidence and claims, compute, economics, data provenance, architecture, evaluation, operations, risks, milestones, gates, and a machine-readable output contract. It has since been amended to make compute-efficient engine creation central and to authorize only a tiny, no-cost synthetic prototype.

### 7.4 Astra's provisional plan and review

Astra returned a provisional plan stating the governing brief, original reports, and repository were missing in its own session. It proposed current assistant candidates but the owner later instructed that Astra 6 must be excluded. Independent review found the plan candid but incomplete: search excerpts were used for pricing; source documents were not inspected; required artifact files were missing; the 8,200-task power/sample-size claim was under-justified. AXION superiority was correctly reported as not established.

### 7.5 KRΔ: Key-Routed Delta Memory toy prototype

The initial toy idea used two learned operation gates for `ASSIGN` and `NO-OP` state updates with explicit key-addressed memory, versus a small MLP transition. It was deliberately narrow and had substantial overlap with gated delta memory work.

**Actual run performed here:** the pasted prototype was extracted unchanged and run in an isolated scratch directory on 2026-11-09. It used synthetic data, no network, no pretrained weights, no external model, and no paid compute.

- Runtime: about 1.00 second.
- Gradient check passed; maximum absolute error approximately `8.07e-11`.
- KRΔ reached the 95% validation threshold in 5/5 seeds (at 1,024 examples for 3 seeds and 2,048 for 2).
- KRΔ held-out accuracy ranged 0.922–0.994; one seed failed its own Wilson lower-bound test requirement for the length-64 group.
- MLP held-out accuracy ranged 0.998–1.000 and passed its test confirmation in 5/5 seeds.
- Source-defined KRΔ training count was 14 arithmetic operations plus one exponential/update; MLP was counted at 238 arithmetic operations plus eight tanh/update. These hand-counted scalar operations are not measured hardware FLOPs or total compute.
- Most decisively, `ASSIGN`/`NO-OP` has an exact dictionary/rule solution requiring no learning.

**Decision:** retire KRΔ as the lead; preserve it as a control. It is not evidence for or against the broader AXION idea.

Files:

- [KRΔ prototype results](AXION-KRDelta-poc-results.json)
- [KRΔ prototype review](AXION-KRDelta-toy-prototype-review.md)

### 7.6 VPR: Verified Patch Reuse program-repair prototype

Gemini/Astra's next idea was a counterexample-conditioned program-edit controller that ranks edits before executing them, with support checking over a tiny DSL. It has substantial overlap with program synthesis, BUSTLE/CrossBeam-style execution-guided search, and repair methods; novelty was not established.

**Actual run performed here:** the code pasted in the Gemini response was extracted unchanged and run in an isolated scratch directory on 2026-11-09. Synthetic programs only, no network, no external model, no pretrained weights, no paid compute.

- Completed 190 training/validation attempts and 70 test evaluations in about 4.61 seconds wall/CPU time.
- VPR test completion by seed: 0.984, 0.969, 0.891, 0.938, 0.969. It missed its 90% threshold in one seed.
- Exact bounded enumerator: 0.969, 0.922, 0.891, 0.969, 0.922.
- Execution-guided control: 1.000, 0.906, 0.891, 0.953, 0.922.
- Append-only VPR ablation: 1.000, 0.969, 0.906, 0.969, 0.922.
- In this implementation, exact enumeration's test CPU time was approximately 0.010 seconds/seed, versus approximately 0.059–0.075 seconds/seed for VPR. These are local Python-process measurements, not portable FLOPs.
- Test family count was small (16 semantic families reused across seeds); the run is screening evidence only.

**Decision:** do not scale VPR. Keep its code/results as a control. If program synthesis is not itself an owner-valued AXION capability, do not keep using it as the engine target.

Files:

- [VPR prototype results](AXION-VPR-run-results.json)
- [VPR prototype review](AXION-VPR-prototype-review.md)

### 7.7 Current proposed engine: BSRN-Joint

Gemini proposed a Bilinear Skill-Routing Network (BSRN) with a shared bank of 3-way discrete operator tables and per-task routing over operator slots and graph templates. Its objective is to discover/reuse primitive-like binary transformations from multi-step composition examples, then adapt routing on held-out operator pairs.

The design is a concrete hypothesis, not a verified novel invention. It borrows modular routing, bilinear tensor representations, and differentiable search over DAGs. At toy vocabulary `V=8`, `K=6`, the full bank `W ∈ R^(K×V×V×V)` has `6×8×8×8 = 3,072` logits, enough to represent six full discrete 8×8→8 lookup tables. This is a toy-scale discrete mechanism; it does not scale as-is (`O(KV³)`). A low-rank factorization is only a proposed future direction and has not been demonstrated.

#### Primitives

For `x,y ∈ Z₈`:

- `P0(x,y) = (x+y) mod 8`
- `P1(x,y) = (x-y) mod 8`
- `P2(x,y) = (x·y) mod 8`
- `P3(x,y) = x XOR y`
- `P4(x,y) = (2x+y+1) mod 8`
- `P5(x,y) = max(x,y)`

#### Four task-family graph templates

1. **F1 left fold:** `Pp2(Pp1(a,b), c)`.
2. **F2 right branch:** `Pp1(a, Pp2(b,c))`.
3. **F3 diamond:** `Pp2(Pp1(a,b), Pp1(b,c))`.
4. **F4 recurrent feedback:** `s1=Pp1(a,b)`, `s2=Pp2(s1,c)`, `y=Pp1(s2,s1)`.

#### Data split

- There are 36 ordered operator pairs `(p1,p2)`.
- Training pairs satisfy `(p1+p2) mod 3 != 0`: 24 pairs.
- Held-out pairs satisfy `(p1+p2) mod 3 == 0`: exactly 12:
  `(0,0), (0,3), (1,2), (1,5), (2,1), (2,4), (3,0), (3,3), (4,2), (4,5), (5,1), (5,4)`.
- Phase 1: 96 examples per training pair/family, with the intermediate states unobserved.
- Phase 2: 48 support triples and 128 query triples per held-out pair/family, sampled without replacement from the 512 input triples; support and query inputs are disjoint.
- Three seeds: 101, 102, 103.

`--holdout-f4` excludes F4 from Phase 1 but retains F4's exact graph equation in the four-candidate Phase 2 graph menu. It tests **F4 held out from training**, not discovery of an unknown graph topology.

#### BSRN parameterization

Each skill table is normalized over outputs:

`M_k[i,j,m] = softmax_m(W_k[i,j,m]/τ)`.

For each task and each of two operator slots, a softmax routing vector over K skills forms effective operators. In Phase 2, BSRN-Joint also uses four topology weights `β ∈ R⁴` to mix the four supplied graph templates. It adapts 12 operator-slot routing logits plus four topology logits (16 values/task) while freezing the skill bank.

The Phase 1 code uses the known `fam` ID to select `fb_single_dag(fam,...)` and ties operator routing across families for each known operator-pair index. Thus BSRN and AMSR have family labels and cross-family pair grouping during Phase 1. This supervision is absent from the current MLP/Transformer baselines.

#### Baselines and comparison scope

- **AMSR-Joint:** additive-logit skill modules `W_L[k,i,m]+W_R[k,j,m]`, same six modules, same family labels/pair grouping, same supplied graph-template set, and same routing framework. This is the primary matched learned baseline.
- **BSRN-Oracle-DAG:** BSRN with true test-time family graph supplied; ablation/upper-bound control.
- **MT-MLP and MT-Transformer:** current code gives these no explicit family ID or cross-family pair grouping and no graph-template menu. They are structurally unmatched and should be exploratory only, never used in the primary pass/fail claim until input/structural information is matched.
- **Exact-Symbolic-Oracle:** knows the six ground-truth primitives and four graph templates, enumerates 4×6×6 = 144 candidate compositions against support. It is a practical reference, not a learned competitor. If primitives/templates are known and this solver is cheap enough, it may make learning unnecessary for this toy task.

#### AMSR expressivity notes (model-generated analysis; recheck if material)

- The corrected report says `P5=max(x,y)` can be represented at the argmax level by one additive logit module. It provides a piecewise construction.
- It argues `P0` through `P4` contain embedded 2×2 checkerboard/Latin sub-squares that a **single** additive-logit module cannot represent with strict unique argmax. This is distinct from the actual six-module mixture.
- The six-module convex mixture can have more expressive power; the corrected report now makes **no closed-form accuracy-ceiling claim** for the full AMSR-Joint mixture.
- These claims were not independently coded/proven in this handoff. The exact-pair enumeration is verified arithmetically; the detailed representability argument remains a model-generated analytical claim.

### 7.8 Current BSRN screening protocol status

The latest Gemini revision frames BSRN-Joint vs. AMSR-Joint as a small **screening test**, not a general compute-efficiency comparison. It proposes:

- BSRN mean accuracy ≥0.85 on every seed; per-family accuracy ≥0.78.
- Mean BSRN-minus-AMSR accuracy margin ≥0.10 and positive per-seed; at least 0.05 family mean margin.
- Primitive table recovery ≥0.90 per seed.
- Within 0.15 of symbolic oracle mean accuracy.
- Conditional compute-to-capability logic based on cumulative analytical operation counts.
- PASS/HOLD/FAIL rules with FAIL as “not PASS and not HOLD.”

The 0.10/0.05 thresholds are labeled provisional pragmatic screening targets, not theoretical consequences. The report’s query-level binomial standard-error calculation does not account for clustering by task/family/seed, so it must not be interpreted as a significance guarantee.

**Unresolved blocker: compute accounting is not sound enough to support the current compute-to-capability gate.** The report says BSRN/AMSR use identical step counts and therefore `ops_ratio = 1.00 by construction`. Identical optimizer step counts do not imply identical operation counts. In the pasted prototype, both counters use broad shared `V³` formulas; AMSR materializes a dense `W_full`, applies dense operations, and has additive-parameter reductions that are not fully itemized. These are source-defined counters, not an independently validated FLOP ledger. The current protocol can potentially compare capability at a fixed schedule, but it cannot honestly claim compute-to-capability efficiency from the stated ratio without corrected operation accounting or measured local CPU time and carefully scoped claims.

The latest instruction to Gemini was: **do not change or run the code; revise the protocol to describe a matched schedule rather than matched compute, remove compute-to-capability PASS/FAIL claims based on incomplete counters, treat time as implementation-specific descriptive evidence, and keep outputs not_run.** This correction is not yet received.

## 8. Current assessment of the BSRN hypothesis

What is promising:

- It is a concrete mechanism, not only a survey.
- It targets compositional transfer across held-out operator pairs and tasks.
- It includes an information-matched modular baseline (AMSR) and an exact symbolic reference.
- It confronts its table-capacity limits and structural priors.
- The benchmark can falsify a specific bilinear representation hypothesis on a controlled synthetic task.

What it cannot establish:

- That BSRN is a genuinely new scholarly invention.
- That it is more compute-efficient than ordinary scratch-trained neural systems (current MLP/Transformer comparisons are structurally unmatched).
- That it beats a practical exact solver when primitives and graph templates are known.
- That it generalizes to language, open-ended learning, or useful real-world capability.
- That the dense table scales to realistic vocabulary/continuous-state problems.

What must be fixed before a run:

1. Remove or correct the `ops_ratio=1.00 by fixed steps` claim and compute-to-capability gate, or implement valid operation accounting for each distinct computation.
2. Clarify that a positive BSRN-vs-AMSR result supports only bilinear-vs-additive skill tables under the supplied modular topology/data regime.
3. Keep the `--holdout-f4` label as held-out-from-training; do not call it unknown-topology discovery.
4. Keep MLP/Transformer outside the primary pass/fail comparison until information exposure is fair.
5. Keep symbolic enumeration visible as the practical baseline. If it solves the intended use cheaply, use it.
6. Treat the 3-seed result as a screen. Do not imply significance based on query-level binomial SE without task/family-clustered uncertainty.
7. Confirm the provided source actually matches the documented experimental protocol before any run; the current pasted package was not executed or independently syntax-validated in this review.

## 9. Recommended sequence from here

### Immediate no-cost work

1. Reconcile the latest Gemini candidate package across the actual `prototype.py`, `benchmark-protocol.md`, `run-results.json`, and `evaluate_results.py` contents. Do not rely on its assertion that files agree; compare the fields and thresholds directly.
2. Preserve the inline package as a draft until it is supplied as separate reviewable files. No package files have been written to this project folder or verified in the GitHub repository.
3. Inspect source against protocol: Phase-1 family labels/pair grouping, Phase-2 graph menu, baseline names, primitive-recovery metric, operation counters, output schema, overwrite behavior, compliance status, and every PASS/HOLD/FAIL calculation.
4. Only after the cross-file audit, decide whether to perform a bounded local synthetic screen. The current status is not authorized to run. Do not frame a positive toy result as a broad AXION compute breakthrough.

### If the protocol and source are internally consistent

5. A local CPU run may be proposed as a synthetic **screening** experiment. It must have a documented time cap, isolated output directory, no network, and no automatic scale-up. Running a script is not authorized by this document; get explicit owner instruction before executing.
6. Review all seeds, each task family, the exact solver's result/cost, and every incomplete/error outcome. Do not report only mean aggregate or best seed.
7. Use the result to keep, revise, or retire BSRN as a mechanism. Do not change thresholds after seeing the result.

### Only after a useful signal

8. Design a truly information-matched comparison against scratch-trained MLP/Transformer baselines, or remove those comparisons from claims.
9. Test a more realistic engine-level benchmark with multiple task families, and test whether gains persist when the engine does not receive known graph labels/groupings.
10. Only then consider any larger training/data/hardware proposal. That proposal would require explicit separate approval.

## 10. Evidence and confidence ledger

| Statement | Evidence class | Confidence / limitation |
|---|---|---|
| AXION's intended central bet is a new from-scratch engine that reduces compute needed for capabilities | Owner intent from conversation | High confidence about intent; precise engine/capability remains open |
| Random initialization/no pretrained foundation weights/no outsourced core intelligence/human-authored initial data | Owner principles from conversation | High confidence; operational definitions still needed |
| The second report made the listed 1B/GPU/token/cost/Python-token claims | Conversation summary of report | The report itself must be audited; claims not verified |
| KRΔ was run here with the listed metrics | Actual local execution of pasted source; saved JSON | High confidence for that exact script/environment, limited to toy task |
| VPR was run here with the listed metrics | Actual local execution of pasted source; saved JSON | High confidence for that exact script/environment, limited to synthetic finite DSL |
| BSRN has a complete prototype and will run correctly | Gemini-generated claim | Not verified; code not run here |
| BSRN is novel | Not established | Strong prior-art overlap acknowledged; no novelty review |
| BSRN beats AMSR or lowers compute-to-capability | Hypothesis only | No run; current counters are insufficient for compute claim |
| Current BSRN pair list under modulo-3 split | Arithmetic check | Verified list of 12 included in Section 7.7 |
| Single additive module cannot represent P0–P4 exactly; P5 can at argmax | Gemini analytical claim | Plausible and partly constructively explained; not independently verified end-to-end |
| Six-module AMSR has a stated theoretical accuracy ceiling | None | Explicitly withdrawn; do not reinstate without proof |
| Astra 6 is excluded from future assistant comparison | Owner instruction | High confidence; no near-term assistant comparison needed |
| No spending/large-scale training is authorized | Owner/project boundary | High confidence |

## 11. Prior-art and source notes available so far

These are source references present in the conversation or prior Gemini plans. They are not all independently inspected here; distinguish citation existence from claim verification.

- Google, *Attention Is All You Need* (2017): [Google Research publication page](https://research.google/pubs/attention-is-all-you-need/). Directly inspected during this work; supports the paper's proposed Transformer mechanism and reported task-specific efficiency/parallelization findings.
- OpenAI, *GPT-4 Technical Report* (2023): [PDF](https://cdn.openai.com/papers/gpt-4.pdf). Directly inspected through search/open excerpt during this work; describes GPT-4 as Transformer-based and discusses scaling/optimization infrastructure, while important architecture details remain undisclosed.
- Gemini's BSRN prior-art references: Routing Networks (Rosenbaum et al., 2018); Soft Modularization (Yang et al., 2020); Neural Tensor Networks (Socher et al., 2013); Sparsely-Gated MoE (Shazeer et al., 2017). Gemini explicitly says it did not inspect live sources in that session. Verify primary papers before relying on detailed comparisons.
- Earlier VPR references: DreamCoder (Ellis et al., 2021), BUSTLE, CrossBeam, SYNGAR. They were cited in generated text; no comprehensive prior-art review was completed here.
- Current-provider pricing/model identifiers in Astra's draft came from search excerpts and were independently judged inadequate for cost planning. Do not use those prices to make spend decisions.

## 12. Artifact inventory

- **Snapshot note (2026-11-10):** most files listed below are **absent** from the current local workspace (see `AGENTS.md`); this section preserves the original inventory. The present artifacts are the context file, `AGENTS.md`, `README.md`, `AXION-NEXT-GENERATION-PLAN.md`, the `axion-engine-next/`, `axion-lgs/`, `axion-deep/`, and `axion-deep2/` packages, the run-output directories, and `review-packet-l1-l2/`.

Created in the local AXION project-context directory:

- `AXION-research-audit-planning-brief.md` — long research/planning brief, later amended for a small no-cost prototype.
- `AXION-Astra-planning-and-capability-comparison-prompt.md` — earlier Astra prompt; partly superseded.
- `AXION-Astra-plan-independent-review.md` — independent review of Astra's initial provisional plan.
- `AXION-next-engine-prompt.md` — earlier program-repair-focused prompt; superseded by the broader engine direction.
- `AXION-KRDelta-poc-results.json` and `AXION-KRDelta-toy-prototype-review.md` — actual local KRΔ toy run/results/review.
- `AXION-VPR-run-results.json` and `AXION-VPR-prototype-review.md` — actual local VPR toy run/results/review.
- `AXION-Antigravity-coding-prompt.md` — current Antigravity lead/integrator prompt.
- `AXION-DeepSeek-coding-prompt.md` — current DeepSeek implementation-partner prompt.
- This file: `AXION-CURRENT-PLAN-AND-CONTEXT.md` — current consolidated handoff; not final.

`AXION-next-engine-prompt.md` is now a superseded-file notice pointing to the current coding prompts; do not use its earlier Astra/KRΔ instructions.

Gemini's BSRN files have been supplied as pasted text attachments rather than verified individual files in the project directory. Their current source claims are “written not run.” The pasted package includes a `prototype.py` with functions and `main()`, but it has not been run or independently syntax-validated here.

The project instruction says all files in `sources/` are read-only. This new context file is at the project root and does not modify synced source material.

## 13. Handoff instructions to the next model

1. Read this file before doing AXION work, then inspect the actual brief and current protocol/source if they are available.
2. Treat owner principles and goals as constraints; treat Astra/Gemini plans as proposals, not facts.
3. BSRN-Joint is **retired as lead candidate** (owner decision 2026-11-09; ADR-007, §24), and its executed screen is retained as exploratory evidence: one bounded three-seed run (§23) produced a payload and evaluator verdict **FAIL**, localized to the C5/H5 primitive-recovery gates; all capability, margin, oracle-gap, and oracle-DAG gates passed. Do not present it as a lead claim, do not claim converged training or general capability, do not change frozen thresholds, and do not run it again without a newly and explicitly pre-registered follow-up approved by the owner. The `--holdout-f4` condition, external independent review, and external reproduction remain unrun.
4. Preserve the matched-schedule framing; equal step counts do not mean equal compute. Static reconciliation is recorded in §19–§22; a bounded preflight (§22) gave small-batch finite-difference agreement; one bounded screening run executed (§23) and the candidate was retired as lead (§24). Thresholds were frozen before the run and were not changed afterwards; keep them unchanged unless the owner explicitly pre-registers a new protocol. Next steps are owner-level; no automatic scale-up.
5. Do not ask for a broad product workflow before continuing the engine research. The immediate target is a learning engine across task families; a future product target can be specified later.
6. Do not change or run code, spend money, acquire/upload data, rent compute, or launch large training without explicit owner authorization. This context file alone authorizes none of those actions.
7. Do not claim “new,” “novel,” “efficient,” or “better” without a narrowly scoped definition and evidence. A small negative result is valuable and does not invalidate AXION's broader ambition.

## 14. Current machine-readable snapshot

```json
{
  "project": "AXION",
  "repository_state": "All current workspace artifacts committed locally (handoff snapshot 5b42abd, 2026-11-10; AXION-search design-line commits continued locally through 2026-11-11; branch main; tracking policy: docs, packages, pre-registrations, manifests, results records, raw run reports, review packets). The owner publishes to origin/main as they choose — verify the current remote state with `git ls-remote` (`origin/main`); local commits may be unpushed. Earlier 'uncommitted' wording in dated records describes run/review-time state.",
  "document_status": "working_context_not_final",
  "central_hypothesis": "A randomly initialized, non-pretrained learning engine can acquire/reuse capabilities across task families with less compute than strong scratch-trained baselines.",
  "current_candidate": "none of the retired candidates; the 60-engine NewIdea set was independently reviewed 2026-11-13 and no engine adopted (§38). AXION-LGS stopped by its K10 rule; AXION-deep (G0c/L1/L2) is an architecture-forced tabular-mechanism demonstration (L2 = mechanism re-instantiation); AXION-deep3 G0d non-forced line closed for the tabular mechanism (ADR-017); AXION-deep4 descriptive data-efficiency curve executed (§34). New line AXION-search (owner decision 2026-11-10, §36): five-stage mechanism-discovery gate; Stage 1 complete (M1); Stage-2 v0.1 killed at the independent Stage-3 review (template-conditioned solver, ADR-018); owner accepted the constructed-label self-supervision regime and authorized one bounded v0.2 redesign; no runs; one-shot dev-only probe only after a fresh Stage-3 review. Plan: root AXION-NEXT-GENERATION-PLAN.md; results §25-§38",
  "previous_candidates": {
    "KRDelta": "retired_as_lead; toy run completed; dictionary baseline solves original task",
    "VPR": "not_scaled; toy run failed its own pass rule; exact enumerator was a strong/fast baseline",
    "BSRN_Joint": "retired_as_lead_2026_11_09 after a single pre-registered screen FAIL localized to C5/H5 primitive recovery; all capability/margin/oracle gates passed; retained as exploratory evidence"
  },
  "BSRN_code_status": "clean_room_prototype_with_real_updates; phase1_callback_arity_fixed_in_second_static_pass; bounded_preflight_passed_2026_11_09; first_bounded_screening_run_executed_2026_11_09; retired_as_lead_2026_11_09; not_independently_reviewed",
  "BSRN_protocol_status": "frozen_thresholds_unchanged; single_three_seed_run_verdict_FAIL_localized_to_C5_H5_primitive_recovery; all_capability_margin_and_oracle_related_gates_passed; matched_schedule_screening_only; no_ops_ratio_or_compute_claims; candidate_retired_as_lead",
  "package_files_present_locally": true,
  "package_runtime_verified": false,
  "bounded_preflight": {
    "status": "passed_all_7_checks",
    "executed_at_utc": "2026-11-09T08:08:51Z",
    "interpreter": "/opt/homebrew/bin/python3.14 (Python 3.14.7, numpy 2.5.3)",
    "cap_seconds": 120,
    "duration_seconds": 1.849,
    "passing_report": "preflight-output/preflight-20261109T080851Z.json",
    "first_report_had_harness_bug": "preflight-output/preflight-20261109T080825Z.json",
    "scope": "small-batch finite-difference gradients (Phase 1 incl. F4; Phase 2 routing + topology); two Phase-1 Adam steps per path; evaluator template/mismatch checks; no benchmark run"
  },
  "first_bounded_screening_run": {
    "status": "executed_by_invoker_not_independently_reviewed",
    "executed_at_utc": "2026-11-09T08:13:59Z",
    "interpreter": "/opt/homebrew/bin/python3.14 (Python 3.14.7, numpy 2.5.3)",
    "cap_seconds": 600,
    "duration_seconds": 26,
    "verdict": "FAIL",
    "pass_gates": {"C1_query_accuracy": true, "C2_family_accuracy": true, "C3_margin_over_amsr": true, "C4_family_margin": true, "C5_primitive_recovery": false, "C6_symbolic_oracle_gap": true, "C7_oracle_dag_consistency": true},
    "hold_gates": {"H1_query_accuracy": true, "H2_family_accuracy": true, "H3_margin_over_amsr": true, "H4_seeds_beating_amsr": true, "H5_primitive_recovery": false},
    "bsrn_query_mean": 0.9095,
    "bsrn_query_min_seed": 0.8621,
    "amsr_query_mean": 0.3512,
    "margin_mean": 0.5583,
    "seed_margins": [0.5137, 0.4985, 0.6626],
    "bsrn_recovery_matched_per_seed": [4, 4, 6],
    "bsrn_recovery_fraction_mean": 0.7778,
    "amsr_recovery_matched_per_seed": [1, 1, 1],
    "exact_symbolic_oracle_query_mean": 1.0,
    "oracle_gap": 0.0905,
    "oracle_dag_margin": -0.00027,
    "payload": "benchmark-output/screen-20261109T081359Z.json",
    "evaluation": "benchmark-output/screen-20261109T081359Z-evaluation.json",
    "summary": "benchmark-output/RESULTS-SUMMARY.md",
    "determinism_repro": {
      "status": "numeric_payload_identical_after_stripping_timestamps_and_wallclock",
      "run_dir": "benchmark-output/repro-20261109T101508Z",
      "differing_fields": 0,
      "evaluation_json_identical": true,
      "elapsed_seconds": 28
    },
    "independent_context_audit": {
      "status": "verdict_FAIL_reconfirmed_no_material_discrepancy",
      "report": "benchmark-output/audit-20261109T102344Z.json",
      "scope": "same-artifact cross-check by another agent instance; not the designated external independent review; not an independent reimplementation",
      "low_findings": [
        "rerun cap wording corrected in IMPLEMENTATION-NOTES",
        "pre-run status text intentionally preserved in executed prototype docstring and frozen protocol header",
        "exact-oracle selected_* not unique on 3/48 tasks per seed; all 9 cases function-equivalent over all 512 triples"
      ]
    },
    "runtime_monitoring": "not_monitored_at_runtime"
  },
  "disposition": {
    "decision": "retire_BSRN_Joint_as_lead_candidate_and_retain_as_exploratory_evidence",
    "decided_at": "2026-11-09",
    "authority": "owner decision",
    "adr": "axion-engine-next/decision.md ADR-007",
    "no_threshold_changes": true,
    "no_further_bsrn_runs_without_new_pre_registered_owner_approval": true,
    "next_directions_drafted": "§24.4",
    "archive_artifacts": [
      "benchmark-output/screen-20261109T081359Z.json",
      "benchmark-output/screen-20261109T081359Z-evaluation.json",
      "benchmark-output/repro-20261109T101508Z/",
      "benchmark-output/audit-20261109T102344Z.json",
      "benchmark-output/review-packet/",
      "preflight-output/"
    ]
  },
  "lgs_direction": {
    "status": "line_at_K10_stop_pivot_recommendation_pending_owner_decision",
    "g0_admissibility": "PASS 2026-11-09 (v1.1 after harness fixes; pooled enumeration 0.227 <= 0.40; thresholds unchanged)",
    "e1_random_family": "FAIL 2026-11-09 (C3 0.2167 vs C0 0.2150, +0.0017 < +0.03 FAIL cutoff; closed ADR-008)",
    "e2_structured_family": "PASS 2026-11-09 (C0 0.275, C1 0.275, C2/C3 1.000, gain +0.725; all seeds recovered 8/8 motif functions; report phase2-output/phase2-g0b-e2-20261109T141741Z.json)",
    "e2b_replication": "PASS 2026-11-09 on fresh seeds 9101-9103 (C0 0.300, C2/C3 1.000, gain +0.700; report phase2-output/phase2-g0b-e2-20261109T141903Z.json)",
    "independent_context_audit_2026_11_10": "FREEZE-VALID + VALID-WITH-CONCERNS + REPRODUCED-WITH-DIVERGENCE; no fatal defect, but claim narrowed: C2/C3=1.000 is structurally forced once 8/8 motif recovery occurs (reuse pass composes exactly the eval grammar), oracle-gap clause vacuous, E2 pre-registration frozen after a dev smoke on the same confirmatory seeds, E2b report does not self-attest its runner/pre-registration/manifest, mean_nodes is load-sensitive. External/human review still absent. Record: axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md",
    "e2c_composition_only": "HOLD 2026-11-10 (C0 0.290, C1 0.290, C2/C3 0.3767, gain +0.0867; FAIL <= +0.05, PASS >= +0.15; pooled motif coverage 4/8; per-seed C3 0.345/0.345/0.440; no claim; isolating curriculum partially load-bearing). Report phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json; prereg axion-lgs/PHASE2C-PRE-REGISTRATION.md",
    "e2d_reuse_pass_ablation": "reuse_composition_only 2026-11-10 (frozen ablation; reuse pass OFF for test conditions; fresh seeds 9301-9303; 8/8 motif coverage every seed; reference-with-reuse 1.000; C0=C1=C2=C3=0.3233; guidance gain C2-C0 = +0.0000; reuse-pass contribution +0.6767; learned abstractions add zero solves without the exhaustive composition step). Report phase2d-output/phase2d-g0b-e2d-20261110T003543Z.json; prereg axion-lgs/PHASE2D-PRE-REGISTRATION.md",
    "k10_status": "stop/pivot condition met in substance: no independently replicated discriminating pass across E1 FAIL, E2 forced/narrowed, E2b uninformative, E2c HOLD, E2d FAIL; recommend stop or narrow to a mechanism niche pending owner decision",
    "claim_ceiling": "narrow synthetic mechanism demonstration only; the guidance hypothesis (learned abstractions improve search) FAILED in E2d (+0.0000 without the reuse pass); no general-capability, efficiency, novelty, frontier, or better-than-Claude claim; no scaling",
    "evidence_status": "invoker-run, single-machine, runtime unmonitored; independent-context model audits plus same-machine re-execution only"
  },
  "axion_deep_line": {
    "status": "l1_l1b_l2_l2b_executed_and_review_corrected_to_architecture_forced_tabular_mechanism_demonstration; no guidance, transfer, or non-forcedness claim",
    "question": "Is there a deep-composition regime where plain search and brute-force composition both fail at the frozen budget, but structured decomposition succeeds?",
    "family": "depth-3 motif chains (11 nodes, depth 5, 24 examples); op2/op3 restricted to first-argument-invertible ops; frozen human-authored DSL and 8-motif library",
    "budget": "480,000 elementary DSL ops/task for every arm (20,000 created nodes x 24 examples)",
    "g0c_v1": "FAIL 2026-11-10 (seeds 9401-9403: plain 0.0467 ok, planner 1.0000 ok, brute lookup 0.1233 > 0.10 limit). Report g0c-output/g0c-gate-20261110T014520Z.json",
    "v1_diagnosis": "all 37 brute solves were true full-domain degeneracies (target function equal to a size-5/8 program) from repeated/cancelling adjacent motifs; E2d-style forcedness did not occur; generator admitted degenerate tasks",
    "g0c_v2": "PASS 2026-11-10 (fresh seeds 9501-9503: plain 0.0133 ok, brute 0.0000 ok, planner 1.0000 ok; 42/342 candidate draws rejected as degenerate = 12.3%; freeze 9/9 + prereg hash matched). Single pre-registered correction: generation-time degeneracy filter (brute at 2M ops = 4x gate budget); thresholds/family/arms unchanged; report g0c2-output/g0c2-gate-20261110T014829Z.json; prereg axion-deep/G0C2-PRE-REGISTRATION.md; manifest axion-deep/manifest-g0c2.json",
    "l1_learned_decomposition": "PASS+replicated 2026-11-10 (seeds 9601-9603 and fresh 9701-9703): on the G0c-v2 depth-3 family at equal 480k-op budget, plain 0.0133/0.0100, brute 0.0000, hand-coded planner 1.0000, LEARNED inverse tables 1.0000, randomized tables 0.0000; gain +0.9867/+0.9900. Learner acquired per-operator (target,right)->left tables from 3,000 self-solved depth-1 tasks/seed and DISCOVERED invertibility from data: usable ops exactly {add,sub,xor,add_plus_1,sub_plus_3,xor_shift_y}; non-invertible ops flagged contradictory; outer coverage 1.000. Independent-context review (2026-11-10) corrected this to a mechanism demonstration: architecture-forced (L1 C2 and C3 mean op counts identical; setup gate guarantees the solve), non-forced only against brute composition (filter-guaranteed), deterministic fresh-seed rerun; clean learned-content contrast C3-C4=+1.0. Reports l1-output/l1-20261110T015813Z.json and l1-output/l1-20261110T020002Z.json; preregs axion-deep/L1-PRE-REGISTRATION.md and L1B-REPLICATION-PRE-REGISTRATION.md; manifests manifest-l1.json / manifest-l1b.json",
    "l1_limits": "human-designed decomposition architecture, level-1 table, DSL, motif library, grammar, budget; learned knowledge is a per-operator 16x16 lookup of a simple algebraic relation; synthetic; single machine; invoker-run; external/human review absent; committed locally 2026-11-10 (5b42abd; pushed to `origin/main` through `b649258`); NOT general capability, efficiency, novelty, robustness, or frontier evidence",
    "l2_result_review_corrected": "PASS + deterministic fresh-seed rerun 2026-11-10 (owner-reviewed frozen registration; seeds 9801-9803 and fresh 9901-9903): new Z13 domain, 12 new affine/multiplicative ops (no L1 ops), new 8-motif library, flipped orientation requiring second-argument inversion; equal 480k-op budget. C0 plain 0.000, C1 brute 0.000, C2 hand-coded ceiling 1.000, C3 LEARNED 1.000, C4 randomized tables 0.000; gain +1.0000 both runs; setup coverage 1.000 in both argument tables. Learner discovered per-argument invertibility from data: arg1 usable exactly the 8 invertible ops; arg2 usable those 8 plus square (correctly second-arg-only invertible); remaining ops flagged contradictory. Reports l2-output/l2-20261110T022209Z.json and l2-output/l2-20261110T022410Z.json; preregs axion-deep2/L2-PRE-REGISTRATION.md and L2B-REPLICATION-PRE-REGISTRATION.md; manifests manifest-l2.json / manifest-l2b.json. Independent-context review correction (authoritative): L2 is mechanism re-instantiation, not knowledge transfer — tables are re-learned from scratch and both domains are the same algebraic class; the result is architecture-forced; frozen prereg has a motif-text erratum (motif #8 written sum, executed shift3). Narrow mechanism evidence only.",
    "what_it_establishes": "G0c-v2 family is admissible for a future, separately pre-registered learned-guidance test; L1/L1b+L2/L2b are a narrow architecture-forced tabular-mechanism demonstration (review-corrected)",
    "what_it_does_not_establish": "no non-forcedness, learned search guidance, knowledge transfer, uncurated discovery, capability, novelty, efficiency, robustness, language, or frontier claim; the inversion planner is hand-coded domain knowledge and is a headroom ceiling",
    "evidence_status": "invoker-run, single-machine, runtime unmonitored, committed locally 2026-11-10 (5b42abd; pushed to `origin/main` through `b649258`); independent-context model review + same-machine re-execution only (no external/human review)",
    "next": "no run authorized. Next options, each needing a new pre-registration frozen before any confirmatory-seed smoke plus explicit owner authorization: designated external/human review of review-packet-l1-l2/; a genuinely non-forced test per §32(a)-(d) (eval template not given; outer-operator set not the hand-coded invertible set; no setup gate that guarantees the solve; fresh seeds); data-efficiency learning curve; depth-4 extrapolation; fewer visible examples; third less-structured domain"
  },
  "static_review_pass_2": "found_and_fixed_bsrn_phase1_callback_arity_mismatch_and_missing_heldout_index_pair_binding_in_evaluator; not_runtime_validated",
  "assistant_comparison": "not_tested; Astra 6 excluded",
  "owner_standing_approval": "2026-11-10 (owner session instruction): research work and bounded local, network-free, time-capped, synthetic experiments under the documented envelope may proceed without per-item approval requests. Destructive/dangerous actions, spending, paid APIs, cloud/GPU, data collection/upload, large-scale training, and public release still require explicit owner authorization (context §4). No frozen threshold moves.",
  "spending_authorized": false,
  "paid_compute_authorized": false,
  "large_scale_training_authorized": false,
  "next_step": "Independent-context review of L1/L1b+L2/L2b completed 2026-11-10 (validity VALID-WITH-CONCERNS; freeze FREEZE-VALID; isolated replay REPRODUCED all four runs, 0 divergent fields). Claims narrowed to an architecture-forced tabular-mechanism demonstration: not non-forced (only vs brute composition, filter-guaranteed), no learned knowledge transfer (L2 re-instantiates the mechanism; tables re-learned), clean content contrast C3-C4, fresh-seed reruns are deterministic-pipeline reruns; records corrected (ADR-015; results-record correction sections; packet v2). L1/L1b+L2/L2b remain a valid but narrow self-supervised tabular inverse-table acquisition/use demonstration on human-designed synthetic families: per-operator tables recovered from ~3,000 self-solved depth-1 tasks; with complete tables the given decomposition template solves 300/300 admitted tasks at the equal 480k-op cap, matching the hand-coded planner; randomized-table and brute-composition controls fail; fresh-seed reruns reproduce payloads. L2 re-instantiates the mechanism in a different synthetic domain of the same algebraic class — no learned knowledge transfers. Still synthetic, human-designed architecture/domains/grammars/budgets, tabular per-operator knowledge, single machine, invoker-run, committed locally 2026-11-10 (5b42abd; pushed to `origin/main` through `b649258`), external/human review absent; no non-forcedness, guidance, transfer, capability, or frontier claim. Next (each needs new pre-registration + owner authorization): designated external/human review of review-packet-l1-l2/; a genuinely non-forced test per §32(a)-(d); data-efficiency learning curve; depth-4 extrapolation; fewer visible examples; third less-structured domain. No scaling; no threshold movement; no HOLD/FAIL-to-PASS reclassification. The non-forced G0d line was dev-piloted twice (v1/v2 rejected: forcedness, then headroom/structural) and is paused; the draft is at axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md. No G0d confirmatory seeds were ever run. AXION-deep4 data-efficiency curve completed (confirmatory, descriptive; §34): pooled learned solve rate 0.000/0.343/0.887/1.000 at N = 100/500/1000/2000, randomized control 0.000 throughout, N50 = 1000, N90 = 2000; no threshold moved, no claim change. The G0d non-forced design line is **closed for the current tabular mechanism** after three rejected dev-only designs (§33); reopening needs a different mechanism proposal whose headroom does not depend on operator invertibility."
}
```

## 15. Latest Gemini handoff and audit status (2026-11-09)

This section supersedes earlier “pending protocol-only correction” language in this file. It records the latest exchange so a fresh model can continue without replaying the prior chat.

### 15.1 What Gemini has now supplied inline

- The first revised BSRN protocol removed the unsupported claim that equal optimizer steps imply equal compute. It narrowed the primary comparison to BSRN-Joint vs. AMSR-Joint under a matched schedule and kept compute counters/runtime descriptive only.
- Gemini then supplied a long inline draft of `benchmark-protocol.md`, `run-results.json`, and `prototype.py`. It marked results unrun, but the source revision at that point still had some issues identified in review.
- The source supplied in that paste used output model keys `MT_MLP` and `MT_Transformer`; its learned primitive metric was emitted as `primitive_recovery_max_match` (a list), and its `main()` hardcoded some compliance values. Gemini later said it revised these, but the latest revised `prototype.py` has not been supplied for audit.
- Four more inline documents were supplied: `decision.md`, `prior-art.md`, `engine-design.md`, and `limitations.md`. Review caught an unrun claim that the symbolic oracle achieves 100% accuracy and a source-defined loop-counter estimate being described as elementary operations. Gemini corrected `limitations.md`: oracle accuracy remains `not_run`, and the 1,327,104 figure is described as a source-defined loop-increment estimate, not hardware operations or total compute.
- Gemini then supplied `evaluate_results.py` and an eight-file manifest. No files were written to this workspace or a verified repository; all were inline text.

### 15.2 Unresolved cross-file defects

The latest evaluator, as pasted, is not compatible with the earlier source/results payload:

1. `evaluate_results.py` requires model keys `Scratch_MT_MLP` and `Scratch_MT_Transformer`; the previously supplied prototype/results use `MT_MLP` and `MT_Transformer`.
2. The evaluator requires a `primitive_recovery` object with one-to-one assignment fields. The previously supplied source emits `primitive_recovery_max_match` as a list.
3. C5.1/H5 primitive-recovery definitions and thresholds changed in the evaluator (for example, C5.1 now combines an across-seed mean, per-seed floor, and count of primitives above threshold; H5 uses a 0.78 recovery floor). These may be deliberate revisions because the user requested reassessment before any run, but the current `benchmark-protocol.md`, `run-results.json`, and revised `prototype.py` must all encode the same new metric and thresholds. The latest response did not include those updated files, so consistency is unverified.
4. The latest evaluator schema has not been tested against the latest results template; no execution or evaluator test has occurred.

Gemini has been asked to return the complete, reconciled contents of `evaluate_results.py`, `prototype.py`, `run-results.json`, and `benchmark-protocol.md`, with numeric schema validation, updated C5/H5 language explicitly identified as a pre-run protocol revision, and all execution statuses left unrun/unverified. That response is pending.

### 15.3 Current package inventory and status

The intended eight-file inline package is:

1. `axion-engine-next/decision.md`
2. `axion-engine-next/prior-art.md`
3. `axion-engine-next/engine-design.md`
4. `axion-engine-next/benchmark-protocol.md`
5. `axion-engine-next/prototype.py`
6. `axion-engine-next/evaluate_results.py`
7. `axion-engine-next/run-results.json`
8. `axion-engine-next/limitations.md`

The count was previously inconsistent (“seven-file” vs. “eight-file”); the manifest now has eight entries. At the time of §15 the contents were inline and not locally present; that was superseded by the local package in §18–§19. Do not state that the source/evaluator are tested, committed, or present in GitHub.

### 15.4 Fresh Argon chat next task

Upload this context file, then ask the new Argon chat to continue with the pending cross-file audit. It should first inspect Gemini’s next response against the four named files, check field names, C5/H5 thresholds, evaluator logic, and result schema, and report exact remaining mismatches. It must not run code or experiments, spend money, acquire data, or claim results. Once internally consistent, return the reviewable files and a read-only validation plan; wait for explicit authorization before any execution.

### 15.5 Latest state (source of truth)

- Research direction: retain AXION’s broad new-engine goal; BSRN is one bounded candidate only.
- BSRN screen: matched schedule, not matched compute; no general compute-efficiency conclusion.
- BSRN results: `not_run`.
- Latest source/evaluator cross-file consistency: unresolved at §15; statically reconciled later, see §19.
- Local BSRN package files: present locally later, see §18–§19; not runtime-verified and not tested.
- Spending, paid compute, large training, and data acquisition: not authorized.

## 16. Latest static audit of Gemini's four-file revision (2026-11-09)

The latest pasted response supplied `evaluate_results.py`, `prototype.py`, `run-results.json`, and `benchmark-protocol.md`. It aligned model keys and one-to-one primitive-recovery fields and explicitly labeled C5.1/H5 as a pre-run revision. A static review found implementation blockers; no code or experiment was run.

### Confirmed blockers in the pasted source

1. **The evaluator has a syntax error:** `validate_primitive_recovery` declares a parameter as `active_ families` (with a space). The evaluator cannot parse until corrected.
2. **BSRN-Joint and AMSR-Joint do not learn in this implementation.** Their Phase-1 loops compute forward predictions and a loss, then discard the loss without gradients or parameter updates. Their Phase-2 loops initialize `alpha_task` and `beta_task` but never update either. The returned fields report 400 Phase-1 and 120 Phase-2 optimizer steps even though no optimizer updates occur. They are loop passes, not optimizer steps.
3. **The named scratch neural baselines are not implemented as described.** Both keys run the same task-specific one-hot linear readout. There is no Phase-1 training; the reported Phase-1 step count is just metadata/loop-counter arithmetic. Remove them from the package or implement actual separate scratch-trained models before calling them MLP/Transformer baselines.
4. **The evaluator does not bind the payload threshold block to its constants.** It checks a protocol version and revision label, then evaluates hardcoded thresholds. A changed threshold block in `run-results.json` could be silently ignored. Validate exact threshold equality or use one canonical threshold source.
5. **The evaluator allows a subset of active test families.** The benchmark always tests all four Phase-2 families; requiring only a nonempty subset could permit a partial, easier evaluation. Validate the exact expected family set (or explicitly revise the protocol and claims).
6. **Protocol decision scope changed beyond C5.1/H5.** An earlier protocol included an AMSR capability-threshold/necessity check. The latest protocol no longer gates PASS on whether AMSR also clears that absolute threshold. Treat the latest claim as “bilinear-versus-additive comparative performance under this schedule,” not “bilinear tables are necessary,” unless a pre-run gate is restored and documented.

The model-key and `primitive_recovery` field mismatches identified in the preceding section appear corrected in this latest paste. They do not cure the absent learning updates or evaluator parse error. Results remain `not_run`; runtime behavior remains `not_monitored_at_runtime`.

## 17. New coding-agent handoff packet

The owner clarified the roles: Codex is the planner; Antigravity and DeepSeek V4.1 Flash are the coding collaborators, with Gemini 3.8 Flash available as an independent reviewer. Three current handoff files are intended for the owner to put together in the agents' working folder:

- `AXION-CURRENT-PLAN-AND-CONTEXT.md` — this full project history, principles, evidence, and latest static audit.
- `AXION-Antigravity-coding-prompt.md` — repo-aware lead/orchestrator assignment.
- `AXION-DeepSeek-coding-prompt.md` — implementation-partner assignment.

These prompts ask for real parameter updates and truthful optimizer accounting. They do not authorize running code or tests, spending money, acquiring data, committing, or pushing. The coder pair should produce code and a static review first; execution requires a separate decision after review.

## 18. Integration and Static Consistency Handoff (2026-11-09)

DeepSeek authored a clean-room `axion-engine-next/prototype.py` implementing genuine Phase 1 parameter updates (400 Adam steps) and Phase 2 support-only adaptation (120 steps/task). Antigravity completed the static mathematical and schema audit, rectified an analytic gradient defect in `prototype.py`, reconciled all model keys and schemas, eliminated all compute-efficiency/`ops_ratio` claims, and created the complete set of package files in `axion-engine-next/`.

### 18.1 Analytic Gradient Audit & Rectification in `prototype.py`
A static line-by-line derivation of `axion-engine-next/prototype.py` confirmed that the analytic gradients for all four task templates (F1, F2, F3, F4) correctly marginalize latent intermediate states. However, an analytic gradient mismatch was identified and corrected in `task_backward`:
- **Discovered Defect:** In line 666, `g_beta` was computed as `np.mean(out["weights"][None, :] * (term_family - term_mix[:, None]), axis=0)`. Because `grad` returned by `cross_entropy_grad` was already divided by `normalizer` ($N = 48$, support size), computing `np.mean` over the batch divided by $N$ a second time ($1/N^2$). This attenuated the gradient on topology logits $\beta$ by a factor of 48 relative to the operator routing logits (which summed $1/N$ terms via `g_t1.sum(axis=0)`).
- **Rectification:** Replaced `np.mean(..., axis=0)` with `np.sum(..., axis=0)` so that both topology logits and operator routing logits share the exact same mean-loss normalization over the support batch.

### 18.2 Complete Package Inventory
The full 9-file package is now physically present in `axion-engine-next/`:
1. `IMPLEMENTATION-NOTES.md` — Implementation notes, schedule parity, and static checklist.
2. `prototype.py` — Clean-room prototype with real Adam updates and corrected analytic gradients.
3. `benchmark-protocol.md` — Formal screening protocol (`axion-bsrn-screen/0.2-learning`) under matched-schedule framing.
4. `evaluate_results.py` — Pure standard-library evaluator with strict schema, range, family, and threshold binding.
5. `run-results.json` — Unrun results template (`execution_status: not_run`, null empirical data).
6. `engine-design.md` — Detailed architectural, mathematical, and gradient formulation.
7. `prior-art.md` — Scholarly positioning relative to NTNs, routing networks, soft modularization, MoE, and program synthesis.
8. `decision.md` — Architectural decision records (ADR-001 through ADR-006 as of that date; current range ADR-001–ADR-015).
9. `limitations.md` — Disclosures on $O(KV^3)$ scaling bottlenecks, finite vocabulary, structural DAG priors, and descriptive metrics.

### 18.3 Cross-File Reconciliation Checklist
- **Model Keys:** Exactly four keys across source, protocol, evaluator, and template: `BSRN_Joint`, `AMSR_Joint`, `BSRN_Oracle_DAG`, `Exact_Symbolic_Oracle`. The fake `MT_MLP` and `MT_Transformer` readouts are permanently eliminated.
- **Primitive Recovery Schema:** Reconciled to the one-to-one assignment schema:
  - Per seed: `{"assignment": list[str], "matched": int, "fraction": float, "entry_accuracy": float}`
  - Aggregate: `{"fraction_mean": float, "fraction_min_seed": float, "entry_accuracy_mean": float, "matched_mean": float}`
- **Threshold Binding:** `evaluate_results.py` strictly validates that payload thresholds match canonical constants, preventing silent drift.
- **Family Completeness:** Enforces all four families `["F1", "F2", "F3", "F4"]` in evaluation; partial subsets are rejected.
- **Framing:** All claims of `ops_ratio = 1.00` or compute-to-capability efficiency are eliminated. Frame is strictly matched schedule (400 Phase 1 updates, 120 Phase 2 updates per task); counters and wall-clock times are descriptive only.
- **Execution & Monitoring Status:** Zero code or experiments executed; zero money spent; zero commits or pushes. All results remain `not_run` and runtime monitoring remains `not_monitored_at_runtime`.

## 19. Post-handoff static reconciliation (2026-11-09)

This section records work completed after §18 and supersedes the stale “not created here” statements in §15.3/§15.5. The package is physically present locally. It is still **unrun** and not behavior-tested.

### 19.1 Changes made in this pass

1. **`prototype.py`**
   - Added an exact `THRESHOLDS` constant and emitted it in `run_experiment` so the source payload is threshold-bound.
   - Added the missing `--holdout-f4` implementation. It excludes F4 from Phase 1 only, emits `holdout_f4`, `active_families`, and the 6,912-example count, while retaining all four Phase 2 families.
   - Added `phase2.families_evaluated` and `verdict: PENDING_EVALUATION` to the executed payload.
   - Preserved the existing real Phase 1 Adam updates, support-only Phase 2 adaptation, Oracle-DAG control, exact symbolic reference, and overwrite protection.

2. **`evaluate_results.py`**
   - Now requires the exact threshold block instead of silently accepting a missing block.
   - Validates execution status, `runtime_monitoring`, declared constraint flags, config values, protocol seeds, train/held-out split, data counts, phase schedules, optimizer settings, initialization, parameter counts, model keys, and claim scope.
   - Rejects malformed `not_run` payloads with non-null seeds/aggregate.
   - Enforces one-to-one primitive assignments and `fraction == matched / 6`.
   - Validates task coverage (all 48 held-out-pair × family tasks), per-task optimizer-step counts, exact model keys, and recomputes aggregate statistics from the seed records.
   - Keeps the `runtime_monitoring: not_monitored_at_runtime` limitation explicit.

3. **`run-results.json`**
   - Added `holdout_f4`, `active_families`, and `phase2.families_evaluated`.
   - Kept `seeds` and `aggregate` null, `execution_status: not_run`, and the exact threshold block.

4. **Documentation**
   - Corrected F4 language: three acyclic templates plus one recurrent-feedback template; F4 is not a DAG.
   - Clarified that BSRN and AMSR share routing initialization, not identical routing values after training.
   - Removed unverified “negligible compute,” “extremely effective,” and “100%” implications; marked analytical representability claims as unverified sketches.
   - Updated `IMPLEMENTATION-NOTES.md` and `AGENTS.md` to reflect the present local package and the remaining unrun status.

### 19.2 Static validation performed

- `prototype.py`: `ast.parse` syntax check passes (1,205 lines).
- `evaluate_results.py`: `ast.parse` syntax check passes (1,054 lines).
- `run-results.json`: JSON parse passes; four model keys; 17 threshold keys; default `holdout_f4: false`.
- Static comparison: source thresholds == evaluator thresholds == template thresholds; schema strings match.

No prototype, evaluator, test, or experiment was executed. No result was produced.

### 19.3 Remaining blockers

- The prototype’s analytic gradients, task indexing, and convergence have not been behavior-tested.
- The evaluator has not been run against the template or any synthetic payload; its branches are statically reviewed only.
- No finite-difference gradient check, smoke run, or independent review has occurred.
- The default `python3` lacks numpy; any future run must use an already-installed interpreter and requires explicit owner authorization naming scope, runtime cap, and output path.
- All empirical claims remain `not_run`; runtime compliance remains `not_monitored_at_runtime`.

### 19.4 Next step

Independent review of the statically reconciled package (completed in §20). That review did not detect the Phase-1 callback arity defect or the missing held-out-index/pair binding, so a second static pass followed in §21. Do not execute, spend, acquire data, commit, or push without separate explicit owner authorization.

## 20. Independent Static Review by Gemini 3.8 Flash (2026-11-09)

As designated by the project role conventions, Gemini 3.8 Flash completed an independent static mathematical, structural, and schema review of the reconciled package in `axion-engine-next/`. Zero code, tests, evaluators, or experiments were executed; all empirical outputs remain `not_run`, and runtime compliance remains `not_monitored_at_runtime`.

### 20.1 Cross-File Schema and Threshold Verification
- **Model Keys:** Exactly four model keys (`BSRN_Joint`, `AMSR_Joint`, `BSRN_Oracle_DAG`, `Exact_Symbolic_Oracle`) are consistently specified across `prototype.py`, `evaluate_results.py`, `run-results.json`, and `benchmark-protocol.md`. The eliminated `MT_MLP` and `MT_Transformer` keys appear strictly in provenance notes (`removed_models`), never in evaluated sets.
- **Frozen Thresholds:** Exactly 17 threshold keys and values match between `prototype.py` (`THRESHOLDS`), `evaluate_results.py` (`CANONICAL_THRESHOLDS`), `run-results.json` (`thresholds`), and `benchmark-protocol.md` §6. `evaluate_results.py` validates this block with a tolerance of $10^{-9}$ and rejects extra, missing, or drifted keys.
- **Configuration & Range Binding:** Protocol version (`axion-bsrn-screen/0.2-learning`), dataset dimensions ($V=8, K=6$), split definitions (24 train, 12 held-out pairs), batch schedules, optimizer hyperparameters, and initialization descriptions are strictly aligned. `run-results.json` complies with all unrun constraints (`seeds: null`, `aggregate: null`, `execution_status: not_run`, `verdict: NOT_RUN`).

### 20.2 Mathematical Verification of Analytic Gradients
Line-by-line derivation confirmed that manual backpropagation matches analytical chain-rule derivatives:
- **Soft Marginalization:** In `forward_family`, intermediate latent states are integrated out analytically across all templates ($F_1$ left fold, $F_2$ right branch, $F_3$ diamond, $F_4$ recurrent feedback). No sampling approximation is used.
- **Family $F_4$ Dual Usage:** Template $F_4$ ($s_1 = P_{p_1}(a, b), s_2 = P_{p_2}(s_1, c), y = P_{p_1}(s_2, s_1)$) uses operator $T_1$ in both the initial step and the final step. The gradient calculation correctly computes the derivative through the transpose $t_{1, ji}$ for the final step and accumulates the first-step gradient $g_p$ into $g_{t_1}$ at index `(idx, a, b, :)`.
- **Family $F_3$ Diamond Accumulation:** Gradients from both parallel branches ($g_p$ for $(a, b)$ and $g_q$ for $(b, c)$) accumulate into $g_{t_1}$ across separate statements, preserving correct sums when $a=b=c$.
- **Topology Mixture Gradient ($g_\beta$):** In `task_backward`, `grad` from `cross_entropy_grad` already incorporates the support-size normalizer $1/N$. Summing `np.sum(..., axis=0)` over the batch yields the correct mean-loss gradient with respect to $\beta$ without double normalization.
- **Skill Bank Parameterizations:**
  - BSRN bilinear softmax backpropagation (`table_backward_bsrn`) correctly contracts effective table gradients $g_t$ against skill routing $r_s$ and applies softmax derivative $M_k \odot (g_{M_k} - \langle g_{M_k}, M_k \rangle) / \tau$.
  - AMSR additive logit decomposition (`table_backward_amsr`) decomposes softmax logit gradients via marginal axis summations `axis=2` for $W_L$ and `axis=1` for $W_R$.
- **Adam Optimizer & Routing Accumulation:** In Phase 1, `np.add.at` correctly accumulates routing gradients across duplicate task pairs in a batch without buffering loss. In Phase 2, per-task Adam instances track exact update counts ($t=120$).

### 20.3 Conditioning & Governance Audit
- **`--holdout-f4` Plumbing:** Verified that setting `--holdout-f4` restricts Phase 1 dataset generation to $F_1, F_2, F_3$ (6,912 examples), while Phase 2 retains all four families ($F_1 \dots F_4$, 48 tasks) and requires full 4-family evaluation in `evaluate_results.py`. This accurately implements holdout from pretraining rather than unconstrained topology discovery.
- **Primitive Recovery Metric:** Optimal one-to-one mapping across $6! = 720$ permutations uses lexicographic sorting `(matched_tables, entry_accuracy)` and strictly enforces $fraction = matched / 6.0$.
- **Exact Symbolic Control:** `Exact_Symbolic_Oracle` correctly evaluates all 144 candidate programs on support sets ($N=48$), evaluates the top candidate on query sets ($N=128$), and logs zero optimizer steps.
- **Framing Compliance:** Zero compute-to-capability claims or `ops_ratio = 1.00` assertions exist. Parity is framed as matched schedule only; FLOP/compute equivalence is disclaimed.

### 20.4 Remaining Risks and Pre-Execution Blockers
1. **No Runtime Validation:** The codebase has only passed static AST parsing and manual code review. No finite-difference numerical gradient checks, unit tests, or smoke runs have been executed.
2. **Environment & Runtime Dependency:** Default system Python (`python3` 3.15) lacks `numpy`; execution must invoke a pre-installed environment (such as `/opt/homebrew/bin/python3.14`).
3. **Optimization Dynamics:** Whether continuous relaxation will smoothly converge to discrete primitives within 400 Phase 1 Adam steps at $\text{lr}=0.05$ on this finite domain is an empirical question that remains unknown.
4. **Execution Gate:** No run is authorized. Any future synthetic screening execution requires separate, explicit human authorization specifying runner binary, process isolation, wall-clock timeout, and destination directory.

**Later correction (see §21):** this independent static review did not detect the Phase-1 `table_backward_bsrn` arity mismatch or the evaluator's missing `heldout_index`/`pair` binding. It is therefore not evidence that all implementation blockers were caught or that the package is run-ready.

## 21. Second static review pass and fixes (2026-11-09)

This section records a further static pass over the local package, prompted by a targeted review of three suspected issues. No code, evaluator, test, or experiment was executed; no result was produced. It supersedes any implication in §19–§20 that the package was run-ready or that the prior static review had caught every implementation blocker.

### 21.1 Findings and minimal fixes

1. **BSRN Phase-1 backward callback arity (blocking).** `_train_phase1` invokes `table_backward_fn(m, g_t, routing, *params)`. For BSRN, `params == [w]` (the skill-bank logits), so the call supplied four positional arguments to `table_backward_bsrn`, which accepted only three. The first batch would have raised `TypeError` before reaching `optimizer.step`; the reported 400 Phase-1 optimizer steps were therefore unreachable for BSRN. The AMSR path was unaffected because its callback accepted its two params. Fix: `table_backward_bsrn` now accepts the skill-bank forward parameter; because the gradient is computed from `m = softmax(w / TAU)`, the parameter is intentionally unused and a comment says so. The shared call site, the AMSR callback, the gradient math, shapes, and the 400-step schedule are unchanged. Static trace: `train_bsrn_phase1` → `_train_phase1` → per-batch forward/backward → `table_backward_bsrn` → `clip_global_norm` → `Adam.step`; gradient count and shapes match `params + [routing_logits]`, so the loop can statically reach the real optimizer update on every one of the 400 batches. Reachability only; this does not establish correct gradients or convergence.
2. **Evaluator held-out index/pair binding (integrity gap).** `validate_phase2_summary` bounded `heldout_index` to `[0, 11]` and required `pair` to be *some* held-out pair, but never required `pair == EXPECTED_HELDOUT_PAIRS[heldout_index]`; a payload could pair the wrong held-out pair with an index and still pass. Fix: one `ValidationError` check now binds the pair to the fixed ordering. The ordering is the same 12-pair modulo-3 sequence in `prototype.py` (`itertools.product(range(6), repeat=2)` filtered by `(p1 + p2) % 3 == 0`) and in `evaluate_results.py` (nested loops with the same filter), so a correct source payload satisfies the binding. Static only; the evaluator was not run.
3. **C5/H5 granularity language.** Each seed's primitive-recovery fraction is exactly `matched/6` with integer `matched ∈ [0, 6]` (enforced by the evaluator), so across exactly three seeds the mean is always `k/18`. The protocol's old parentheticals "≥ 5.4/6" (C5) and "at least 4.7/6" (H5) described values the metric cannot realize. `benchmark-protocol.md` now states the realizable equivalents — C5 mean `≥ 17/18`, C5 minimum seed `≥ 5/6`, H5 mean `≥ 15/18 = 5/6` — while every numeric threshold (0.90, 0.833, 0.95, 0.78) is unchanged.

### 21.2 Static verification performed

- `ast.parse` syntax parse only for `prototype.py` (1,208 lines) and `evaluate_results.py` (1,060 lines); `run-results.json` parses as JSON.
- Threshold block is identical (17 keys/values) across `prototype.py` `THRESHOLDS`, `evaluate_results.py` `CANONICAL_THRESHOLDS`, and `run-results.json` `thresholds`.
- The four evaluated model keys (`BSRN_Joint`, `AMSR_Joint`, `BSRN_Oracle_DAG`, `Exact_Symbolic_Oracle`) remain consistent across source, protocol, template, and evaluator. `MT_MLP`/`MT_Transformer` appear only as removed-model provenance and never in an evaluated set. No `ops_ratio` or compute-to-capability claim is present.
- `run-results.json` remains `execution_status: not_run` with `seeds: null`, `aggregate: null`, and `verdict: NOT_RUN`; `runtime_monitoring` remains `not_monitored_at_runtime`.
- Arithmetic re-derivation of the C5/H5 realizable cutoffs: achievable three-seed means are `k/18`; the smallest mean ≥0.90 is 17/18; the smallest mean ≥0.78 is 15/18; 5/6 ≥ 0.833 while 4/6 fails; the only patterns meeting both C5 fraction conditions are (6,6,5) in any order and (6,6,6).
- Only `prototype.py`, `evaluate_results.py`, `benchmark-protocol.md`, `IMPLEMENTATION-NOTES.md`, and this context file changed in this pass; no other workspace files were modified, and no `sources/` directory is present locally.

No prototype, evaluator, test, or experiment was executed. These fixes are static only.

### 21.3 What remains unknown

- The analytic gradients, indexing, optimizers, convergence, and evaluator branches still have no behavioral evidence. The static trace shows the Phase-1 path can reach `optimizer.step`; it does not show that the gradients are correct or that the model learns.
- The §20 independent review's positive statements are preserved as that review's claims, but it missed both defects above. Static review — including independent model review — is fallible and is not evidence of run-readiness.
- Ordering equivalence between source and evaluator is a property of the current split rule and must be re-checked if that rule changes.
- The C5 minimum-seed threshold (0.833) remains numerically below 5/6 (0.8333…). Threshold values are frozen and were not changed in this pass; the protocol now states the realized cutoff explicitly.
- The intended numpy runner is still unconfirmed in this environment (default `python3` reportedly lacks numpy; `/opt/homebrew/bin/python3.14` reportedly has it), and any execution still requires explicit owner authorization naming scope, runtime cap, and output directory.

### 21.4 Documentation reconciled

- `axion-engine-next/IMPLEMENTATION-NOTES.md`: status, reconciliation list, blockers, and static checklist updated to record the two fixes and to state that the earlier static reconciliation was incomplete.
- This context file: §13 handoff note, §14 snapshot, §19.4/§20 pointers, and this section.
- `axion-engine-next/benchmark-protocol.md`: only the §5/C5/H5 wording changed; thresholds, model keys, schema, and PASS/HOLD/FAIL semantics unchanged.

### 21.5 Next step

Unchanged: do not execute, spend, acquire data, commit, or push without separate explicit owner authorization. If execution is later authorized, a bounded smoke run and a finite-difference gradient check should precede any claim about Phase 1, and the evaluator should be exercised against a synthetic payload that includes a wrong index/pair combination to confirm the new rejection path.

## 22. Bounded preflight executed (2026-11-09)

The owner authorized one bounded preflight run after the harness in `axion-engine-next/preflight.py` was prepared and statically reviewed. Authorized details: interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), hard 120 s wall-clock cap, output directory `preflight-output/`. Command: `python3 axion-engine-next/preflight.py --output-dir preflight-output --cap-seconds 120`. No network, installs, benchmark, commit, or push were involved.

### 22.1 What ran

Seven checks, all executed and passed (elapsed ≈ 1.85 s; exit 0; passing report `preflight-output/preflight-20261109T080851Z.json`):

1. **Environment** — Python 3.14.7 / numpy 2.5.3, macOS arm64.
2. **Protocol constants and template** — 24/12 train/held-out pairs with identical source-evaluator ordering, 17 identical threshold keys/values, four model keys, `not_run` template, callback arities 4 (BSRN) / 5 (AMSR).
3. **Phase-1 gradients** — central finite differences vs. analytic gradients for BSRN and AMSR, on a mixed-family batch and an F4-only batch; max |analytic − numeric| 2.1e-10 to 4.4e-10 (numeric scales 8.7e-4 to 2.2e-2).
4. **Phase-2 gradients** — operator routing, topology-β, and fixed-topology oracle-DAG gradients for F1–F4; max |analytic − numeric| 1.2e-10 to 4.5e-10.
5. **Phase-1 real updates** — two actual Adam steps through `train_bsrn_phase1` and `train_amsr_phase1`; exact step count 2, parameters moved ≈0.1001, routing logits ≈0.1001, effective tables changed, losses finite.
6. **Evaluator template** — accepted the checked-in `run-results.json` and returned `NOT_RUN` with schema/threshold binding valid.
7. **Evaluator mismatch** — rejected held-out index 0 paired with `(0, 3)` (itself a valid held-out pair) through the index/pair binding; a correct summary was accepted.

The first harness run failed only the Phase-2 loss-consistency assertion because the harness compared the evaluator's summed support loss with its own mean loss (ratio exactly 48 = support size). That was a harness defect, not a package defect; the comparison was fixed in `preflight.py` and the run repeated. The failed report is preserved at `preflight-output/preflight-20261109T080825Z.json`.

### 22.2 Evidence boundary

These are verified local execution results for bounded preflight checks only:

- Gradient agreement is demonstrated on small batches (8 mixed-family examples; 4 F4-only examples) at a few fixed parameter draws, not across full training or all parameter regimes.
- The Phase-2 gradient checks use a BSRN skill bank; the AMSR bank enters the same Phase-2 code path through `m` but was not separately finite-difference-checked in Phase 2.
- Real-update evidence is two optimizer steps, not a 400-step Phase 1 or 120-step Phase 2 schedule; no convergence, loss-trend, or accuracy claim is supported.
- Evaluator behavior is verified for the null template and for one deliberately mismatched per-task record; no executed benchmark payload was generated or evaluated, so the full PASS/HOLD/FAIL path remains unexercised.
- The exact symbolic oracle, the `--holdout-f4` execution path, and the overwrite/CLI paths were not executed.

All benchmark results remain `not_run`; runtime policy compliance remains `not_monitored_at_runtime`. The preflight did not change any prototype, evaluator, protocol, or template file.

### 22.3 Artifacts

- `axion-engine-next/preflight.py` — new bounded harness (untracked in git at the time of writing; not staged or committed).
- `preflight-output/preflight-20261109T080825Z.json` — first run; harness loss-comparison defect (Phase-2 checks incomplete).
- `preflight-output/preflight-20261109T080851Z.json` — passing run for all seven checks.

### 22.4 Next step

A three-seed benchmark run is not authorized by this preflight. Any benchmark proposal must name interpreter, hard runtime cap, output directory, and stop conditions, and must be explicitly approved by the owner. Until then, no benchmark result exists.

## 23. First bounded screening run executed (2026-11-09)

After the owner's follow-up instruction on 2026-11-09 (authorizing the proposed bounded screen), one bounded three-seed screening run executed with the proposed scope: interpreter `/opt/homebrew/bin/python3.14` (Python 3.14.7, numpy 2.5.3), 600 s hard wall-clock cap (not hit; **26 s** actual), isolated `benchmark-output/`, no network, no installs, no spend, no commit, no push. The evaluator then ran on the payload. Nothing was retried or re-tuned.

### 23.1 Result: frozen-protocol verdict FAIL, localized to primitive recovery

Frozen thresholds were unchanged before/after the run. C1–C4, C6, C7 and H1–H4 **passed**; **C5 and H5 failed**, so the protocol declares FAIL.

| Gate set | Result |
|---|---|
| C1 mean/min-seed accuracy | PASS — BSRN mean 0.9095, min seed 0.8621 (≥0.85) |
| C2 per-family accuracy | PASS — all families ≥0.78 |
| C3 margin over AMSR | PASS — mean 0.5583 (≥0.10); per-seed 0.5137 / 0.4985 / 0.6626 |
| C4 per-family margin | PASS — F1 0.5946, F2 0.5794, F3 0.6339, F4 0.4251 (≥0.05) |
| **C5 primitive recovery** | **FAIL** — fraction mean 0.7778 (<0.90, realizable cutoff 17/18), min seed 0.6667 (<0.833), entry accuracy mean 0.9175 (<0.95) |
| C6 symbolic-oracle gap | PASS — gap 0.0905 (≤0.15) |
| C7 oracle-DAG consistency | PASS — oracle-DAG − BSRN = −0.00027 (≥−0.02) |
| H1–H4 | PASS |
| **H5 primitive recovery** | **FAIL** — fraction mean 0.7778 (<0.78; realizable cutoff 15/18 = 0.8333) |

Model means: `BSRN_Joint` 0.9095 (0.8662 / 0.8621 / 1.0000 per seed), `AMSR_Joint` 0.3512, `BSRN_Oracle_DAG` 0.9092, `Exact_Symbolic_Oracle` **1.0000** all seeds/families. BSRN primitive recovery matched **4 / 4 / 6** tables per seed → **14 of 18 seed×skill slots** (mean 0.7778); AMSR recovered 1/1/1. Phase-1 final train loss: BSRN 0.3379 / 0.2974 / 0.0277, AMSR 1.4258 / 1.4880 / 1.6670. Descriptive wall time: Phase 1 ≈1.64 s total, Phase 2 learned models ≈23.5 s.

### 23.2 Interpretation (screening only, no post-hoc threshold change)

- BSRN cleared every capability, margin, oracle-gap, and oracle-DAG gate and landed within 0.09 of the exact symbolic oracle mean, while the additive baseline scored far lower under the same schedule.
- The FAIL is caused by exact one-to-one primitive-table recovery: 14/18 slots is below C5's realizable 17/18 cutoff and below H5's realizable 15/18 cutoff. This is a **capability/recovery dissociation** — high held-out accuracy occurred without exact argmax-table recovery in seeds 101/102 (seed 103 recovered 6/6 and scored 1.0000).
- The protocol's frozen rules were applied as written. Thresholds must not be changed after seeing this result; a different question would need a newly pre-registered protocol.
- Single invocation, three fixed seeds: no significance, stability, convergence-robustness, compute-efficiency, or general-capability claim is supported. The exact oracle's 1.0000 accuracy is a measured reference in this run (previously unmeasured) but it remains a non-learned control. AMSR's high Phase-1 loss reflects its additive parameterization under this protocol, not a general additive-vs-bilinear law.

### 23.3 Evidence boundary and artifacts

Evidence class: **verified local execution**, `execution_status: executed_by_invoker_not_independently_reviewed`; runtime compliance remains `not_monitored_at_runtime`. The run is not independently reviewed or reproduced, and the `--holdout-f4` condition was not run.

- `benchmark-output/screen-20261109T081359Z.json` — payload (≈276 KB, 3 seeds, 4 models, frozen thresholds).
- `benchmark-output/screen-20261109T081359Z-evaluation.json` — evaluator verdict; recomputed by the lead and corroborated by a same-artifact cross-check (not the project's designated external independent review).
- `benchmark-output/run-metadata-20261109T081359Z.json` — interpreter, hashes, cap, elapsed, exit codes.
- `benchmark-output/repro-20261109T101508Z/` — determinism rerun (28 s, 300 s cap vs canonical 600 s, neither hit): numeric payload matched the first run exactly after stripping `generated_at_utc` and descriptive wall-clock fields (0 differing fields); evaluator JSON identical; verdict FAIL.
- `benchmark-output/audit-20261109T102344Z.json` — read-only same-artifact audit: FAIL independently reconfirmed, no material numerical/schema discrepancy; low-level findings documented in §23.4 and `IMPLEMENTATION-NOTES.md`.
- `benchmark-output/RESULTS-SUMMARY.md` — human-readable result summary.
- `axion-engine-next/run-results.json` remains the untouched null `not_run` template. These artifacts are untracked; nothing was committed or pushed.

### 23.4 Determinism rerun and independent-context audit (later on 2026-11-09)

- **Determinism rerun.** A second invocation of the identical protocol in `benchmark-output/repro-20261109T101508Z/` (28 s, exit 0; same interpreter, 300 s cap versus the canonical 600 s cap — neither hit) produced a numeric payload identical to the canonical run after stripping only `generated_at_utc` and descriptive wall-clock fields: **0 differing fields**, evaluator JSON byte-identical (SHA-256 `9cfdc5eb…`). This is same-machine run-to-run determinism only, not independent reproduction.
- **Independent-context audit.** A fresh-context auditor performed a read-only, same-artifact cross-check (`benchmark-output/audit-20261109T102344Z.json`). It independently recomputed all 17 frozen thresholds from protocol §6 prose and from AST-parsing `evaluate_results.py`'s constant block, reconfirmed C1–C4/C6/C7 and H1–H4 pass with C5/H5 fail → **FAIL**, and found **no material numerical or schema discrepancy**: seed/model/task counts, held-out index→pair binding and 12×4 coverage, 48/128 support/query granularity, 400/9,216 Phase-1 counts, 120/0 Phase-2 step counts, `holdout_f4: false`, aggregate statistics, and `matched/6` permutations all recomputed cleanly. Static checks confirmed Phase 1 iterates `TRAIN_PAIRS` only, Phase 2 backward uses `support_y` only, query labels are used only after the 120-step loop, `optimizer.step` operates on computed gradients, the exact oracle scores candidates on support labels only, and executed source hashes match HEAD. It also corroborated the determinism comparison.
- **Findings and disposition.** (i) The rerun cap wording (300 s vs 600 s) was a documentation imprecision, corrected in `IMPLEMENTATION-NOTES.md`; the output is unaffected (28 s). (ii) Pre-run status text preserved in `prototype.py`'s docstring and the protocol header is intentional: editing executed source after the run would break its recorded hash provenance, and the protocol is a frozen pre-run specification, so current status is tracked here and in the notes. (iii) On 3 of 48 tasks per seed (positions 1, 29, 31) the exact oracle's `selected_graph`/`selected_p1`/`selected_p2` differ from the generating composition, but exhaustive checking over all 512 input triples shows all 9 cases are function-equivalent (e.g. F1/F2 with (P0,P0) both compute a+b+c) and accuracy is 1.0; `selected_*` is therefore not a unique ground-truth identifier.
- **Audit limitations.** Same-artifact cross-check by another agent instance — not the project's designated external independent review, not an independent reimplementation, and not new evidence beyond the payloads. Provenance metadata is self-attested; runtime remains `not_monitored_at_runtime`; the payload contains no raw triples; determinism is same-machine only.

### 23.5 Owner decision points

1. **Accept the FAIL per frozen rules** and retire/revise the BSRN-Joint screening candidate (no threshold movement after the fact).
2. **Independent review/reproduction** of the executed run before any conclusion; a same-environment rerun with the fixed seeds should be deterministic, but an independent implementation/audit is not the same thing.
3. **Pre-register a new follow-up question** if the capability/recovery dissociation is worth studying (e.g., whether routing mixtures can express primitives without exact table recovery), with new thresholds declared in advance.
4. Optional separate authorization: run the `--holdout-f4` condition.

No automatic scale-up follows from this result.

**Owner decision (path A):** compute is paused and a read-only external independent-review packet has been prepared at `benchmark-output/review-packet/` (`REVIEW-PACKET.md` and `review-manifest.json` with artifact hashes). The run remains `not_independently_reviewed` until that review returns. The packet authorizes no new runs, code or threshold changes, commits, or publication; `--holdout-f4` and external reproduction remain unrun.

## 24. Disposition: BSRN-Joint retired as lead (2026-11-09)

Owner decision (2026-11-09): **retire BSRN-Joint as the lead candidate; keep the executed screen as exploratory evidence; stop compute.**

### 24.1 What is archived/retained

- Implementation and frozen protocol (`axion-engine-next/`), preflight harness and reports, executed payload + evaluator verdict + metadata, determinism rerun, same-artifact audit, result summary, and external-review packet.
- ADR-007 in `axion-engine-next/decision.md` records the rationale and evidence paths.
- No changes to `prototype.py`, `evaluate_results.py`, `benchmark-protocol.md`, or `run-results.json`; frozen thresholds untouched; the null template remains `not_run`.
- Nothing committed or pushed; artifacts are untracked local evidence.

### 24.2 What is closed

- BSRN-Joint is no longer the lead candidate. The screen's **FAIL** stands as the pre-registered outcome; it is not rescaled or rescued by moving C5/H5, rerunning the same seeds (deterministic), or relabeling.
- Any further BSRN-Joint execution requires a newly and explicitly pre-registered follow-up approved by the owner.
- The external independent review remains pending and can still return; it can note but cannot overturn the registered result.

### 24.3 Lessons (screening only; no general claims)

- Capability transfer passed all capability/margin/oracle gates (BSRN 0.9095 vs AMSR 0.3512; within 0.09 of the exact oracle), but exact primitive recovery reached only 14/18 slots, failing C5/H5.
- The capability/recovery dissociation (seeds 101/102 high accuracy with 4/6 recovered tables; seed 103 perfect recovery and accuracy) is the interesting residual question from this run — one run, three fixed seeds.
- Benchmark identifiability: function-equivalent compositions can carry different `selected_*` labels; the recovery metric measures exact tables, not behavioral equivalence. Any future protocol should define recovery/equivalence semantics explicitly before running.
- Evidence class: verified local execution, invoker-run; same-machine determinism; same-artifact audit only; runtime `not_monitored_at_runtime`.

### 24.4 Drafted next-step options (owner to choose; nothing executed)

1. **Next-mechanism planning (no compute; recommended).** Derive the next bounded AXION candidate hypothesis from this result and prior art; deliverable = design note + falsifiable toy protocol + pre-declared thresholds/controls; no run until separately approved.
2. **Protocol/benchmark v0.3 improvements (no compute).** Close the audit-identified gaps before any future candidate: define recovery under function-equivalent compositions (equivalence classes or unique-candidate rules), keep realizable-cutoff wording, add optional learned-table/assignment export for auditability, and add evaluator/schema tests. Deliverable = protocol + evaluator change proposal; owner approval before implementation.
3. **Optional pre-registered robustness replication of the retired candidate (cheap compute; needs run authorization).** New fixed seed set (e.g. 201–206) and/or the `--holdout-f4` condition, declared in advance as exploratory robustness (not a PASS, no threshold changes), to pin down whether the recovery deficit and capability margin are seed-stable.
4. **Stop and write up.** Close the thread with a lessons/negative-result memo and no further compute.

Recommendation: (1) + (2) as the next workstream; (3) only if the dissociation is worth pinning down; (4) if pausing. External review of the archived run should proceed in parallel and does not change the retirement decision.

No automatic scale-up follows from any of this.

## 25. Next-generation direction: AXION-LGS (2026-11-09)

> **Status note (2026-11-10):** this section is now historical. Code and runs exist; the independent-context audit of E2/E2b and the E2c composition-only transfer test are recorded in **§26**, and the frozen E2c artifacts are `axion-lgs/PHASE2C-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase2c.json`, `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`. The pre-audit E2/E2b claims below are superseded by the narrowed claim boundary in §26.1.

- **Research basis:** four subagent reports (mechanism literature survey, evaluation/claim protocol, candidate architectures, adversarial red-team) synthesized into `AXION-NEXT-GENERATION-PLAN.md` v1.0 (local working document, tracked in-repo).
- **Honest framing:** no plan can establish “better than Claude/ChatGPT”. General superiority is arithmetically unsupported (~10²⁵ pretraining FLOPs vs ~10¹⁸–10¹⁹ CPU-year); evaluation breadth cannot be run here; and the frontier comparison arm is **`not_run`** under the no-spend/no-API rule. The only defensible target is a pre-registered, compute-matched, benchmark-specific Pareto claim on a private procedural suite; any frontal comparison is deferred until the owner authorizes a pinned model, token/cost cap, and prompt protocol.
- **Selected hypothesis: AXION-LGS (library-growing search).** A 200k–1M-parameter program-proposal policy over a human-authored ~12-primitive DSL, trained by expert iteration on its own verifier-confirmed solutions, with MDL compression adding execution-verified macros to a reusable library; tasks are (6 I/O examples → consistent program), curriculum at the competence frontier; no pretrained weights, no teacher, no external API. Deliberate non-claim: this is not novel (DreamCoder/BUSTLE/CrossBeam/STOKE/expert-iteration lineage) and is only a controlled vehicle for a compute-to-capability question.
- **Domain admissibility gate G0 (must pass before engine work):** on 200 fresh depth-6 tasks, bounded equivalence-canonicalized enumeration solves **<40%** and uniform random search **<20%** within a fixed node/time cap; otherwise redesign the domain or kill the direction (VPR lesson). The gate runs *before* the engine exists.
- **Pre-registered gates/kill criteria:** G0–G6 (admissibility, validity, capability vs matched baselines, depth/extrapolation floor, budget, learning-vs-search ablation, honesty/parity) and K1–K10 (exact-solver dominance, matched-baseline parity, shift robustness, seed/power, ablation, cost caps, etc.). Claims require ≥10 seeds or a pre-registered power calculation; 3-seed screens are labelled screening-only. No threshold movement after results.
- **Plan phases:** Phase 0a build DSL/generator/interpreter + four baselines + hashed pre-registration (no compute, ~2 days of work); Phase 0b admissibility gate run (needs authorization); Phase 1 engine build; Phase 2 frozen kill test (needs authorization); Phase 3 replication; Phase 4 frontier comparison only with separate owner budget/authorization.
- **Phase-1 E1 (2026-11-09T13:45:06Z): FAIL.** Report `phase1-output/phase1-e1-20261109T134506Z.json`; 47.1 s; 3 seeds × 200 eval tasks × 4 conditions; sanity 10/10; code hashes matched the frozen pre-registration. Pooled solve rates: **C0 plain 0.2150, C1 prior-only 0.2150, C2 macros-only 0.2167, C3 prior+macros 0.2167** → gain C3−C0 = **+0.0017**, below the pre-registered FAIL cutoff (+0.03). Learned operator orders changed per seed and 12 macros were extracted per seed, but neither measurably improved bounded search.
  - **Interpretation (pre-registered):** the lightweight LGS mechanism is unsupported at this scale; heavier neural-policy versions are **not justified** by this evidence. No thresholds moved; the FAIL is a legitimate negative result.
  - **Deeper diagnosis:** the random depth-6 program family is **hard but not learnable/reusable**. Training tasks at the same difficulty are only ~24% solvable, self-solved programs provide little transferable structure, macros extracted from them rarely recur in fresh random targets, and operator ordering cannot overcome the behavior-space explosion within a 20k-node budget. G0 tested hardness only; it did not test learnability. This is a design gap, not evidence that learning guidance can never help.
  - **Consequence:** close the lightweight LGS line **as specified**. Any continuation requires a redesigned task family with **structured, reusable sub-skills** (so self-learned guidance can transfer), a fresh G0-style hardness gate **plus a learnability check** (G0b), and a new pre-registration before any run.
- **Phase 0b run 2 (v1.1, 2026-11-09T13:41:29Z): PASS — domain admissible.** Report `phase0-output/phase0-gate-20261109T134129Z.json`; exit 0; 14.3 s. All 600 tasks completed; harness sanity passed; pooled solve rates: enumeration **0.227** (limit 0.40), worst-seed enumeration **0.260** (limit 0.50), random **0.113** (limit 0.20), trivial **0.080** (limit 0.20). Decision: `admissible_proceed_phase1`. Run-1 (v1.0) remains archived as INCONCLUSIVE with no decision; v1.1 thresholds were unchanged and the only changes were harness correctness/completeness fixes.
- **Phase 0b run 1 (v1.0, 2026-11-09T13:35:55Z): INCONCLUSIVE — no decision.** The v1.0 gate completed all 600 tasks (pooled enumeration 0.192, random 0.113, trivial 0.057) but the harness sanity tier failed (trivial 0.767, enumeration 0.467 versus the frozen ≥0.95 requirement), so the pre-registered rule returned `inconclusive_harness_sanity_failed`. Diagnosis: two **harness** defects — D1 enumeration never checked leaf targets; D2 hand rule omitted 3 of 4 leaf pairings. Both are fixed in v1.1 (`baselines.py` only; the trivial baseline is now stronger, which is conservative for admissibility). **All G0 thresholds, seeds, budgets, and the decision rule are unchanged.** Run-1 rates were not used as an admissibility result.



- **Phase-2 G0b + E2 (2026-11-09T14:17:41Z): PASS — narrow, curated transfer result.** Pre-registered family: 8 human-authored non-degenerate size-2 motifs; training = self-solved *isolated* motif tasks (24 examples); eval = held-out motif-**pair** compositions at equal 20k-node budget, 3 seeds × 200 tasks. G0b passed (plain hardness 0.275 < 0.50; oracle-motif ceiling 1.000 ≥ 0.80). E2 pooled rates: C0 plain **0.275**, C1 prior-only **0.275**, C2 macros-only **1.000**, C3 prior+macros **1.000**; gain **+0.725**. Every seed trained on its own solved tasks recovered all 8 motif functions (400 solved programs). Report: `phase2-output/phase2-g0b-e2-20261109T141741Z.json`; frozen hashes matched (`phase2_config.py`, `structured.py`, `engine.py`, etc.).
- **E2b replication (2026-11-09T14:19:03Z): PASS on fresh seeds 9101–9103.** Identical protocol/code, only the seed set changed. G0b passed (hardness 0.300; oracle 1.000). E2 rates: C0 **0.300**, C1 **0.300**, C2 **1.000**, C3 **1.000**; gain **+0.700**. Report: `phase2-output/phase2-g0b-e2-20261109T141903Z.json`. This is an independent-seed replication within the same machine/code, not independent review.
- **Interpretation and limits (important):** the result shows that *within a deliberately curated family* — motifs human-authored, training tasks designed to isolate them — self-solved easy tasks can yield a function-keyed macro library that transfers to held-out pair compositions at equal search budget (the operator-order prior alone gives no gain; the effect is the learned macro/reuse library). It is **not** general capability, novelty, efficiency, or frontier evidence, and no “better than Claude/ChatGPT” claim is possible from it. The curriculum designs in the reusable structure; the system does not discover motifs from uncurated data. Evidence is invoker-run, single-machine, not independently reviewed, runtime unmonitored.
- **Next step:** commission the project's designated independent review/replication of E2+E2b artifacts; then, only if desired, pre-register a harder transfer hypothesis (learn motifs from *composed* tasks rather than an isolating curriculum, or held-out motif sets) before any run. No thresholds moved; no scaling.

---

## 26. Independent-context audits of E2/E2b and E2c composition-only test (2026-11-10)

Both steps were authorized by the owner instruction of 2026-11-10 ("do it") in response to the Lead's listed next steps (designated independent review/replication of E2+E2b; pre-register a harder transfer test). The E2c run was executed only after the audits returned no fatal finding (pre-registered conditional execution).

### 26.1 Audits of E2/E2b — no fatal defect; claim materially narrowed

Three fresh-context reviewer instances (same model family, no shared conversation; read-only audits + isolated same-machine re-execution) audited the frozen E2/E2b artifacts in parallel. **This is independent-context model review plus same-machine re-execution — not the designated external/human independent review, not a third-party replication, not an independent reimplementation.** Full record: `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`.

- **Verdicts:** metrics/freeze audit **FREEZE-VALID** (hash chain, thresholds 0.50/0.80/0.15/0.15/0.05, decision arithmetic, equal budgets, report integrity all reproduce); validity/leakage audit **VALID-WITH-CONCERNS** (no leakage, oracle access, eval-on-train, or metric artifact; learned library genuinely search-derived); re-execution **REPRODUCED-WITH-DIVERGENCE** (E2b exact 158/158 payload fields; E2 157/158 — one `mean_nodes` cell, −1.22 %, under heavy exogenous load).
- **Material concerns (claim-scope, not integrity):** (M1) the reported 1.000 is **structurally forced** once the library recovers all 8 motif functions — the reuse pass exhaustively composes atom pairs, which is exactly the eval grammar `op(motif_i, motif_j)` — so E2 is a mechanism demonstration, not a discriminating transfer test, and E2b cannot fail and adds little statistical information; (M2) the "C3 ≥ oracle−0.15" clause is vacuous because the G0b oracle ceiling is itself forced to 1.000; (M3) the E2 pre-registration was frozen ~35 s after a dev PASS smoke on the same confirmatory seeds 9001–9003 (first 20 eval tasks/seed), so those seeds were partially observed pre-freeze (disclosed in PHASE2 §10); (M4) the E2b report records the E2 pre-registration/manifest hashes and omits the replication runner, so it cannot self-attest its own governance docs (the pre-run `manifest-phase2b.json` and external hashing do bind it; E2c fixes this class of defect).
- **Minor findings (none decision-affecting):** `family.example_count` recorded 10 while tasks used 24 (metadata-only snapshot bug); pseudocount omitted from snapshot; stale comments describing isolated-motif training as "motif-pair combinations"; engine docstring "v0.2"/"size 2-4" vs frozen v0.2.2/size 2; `mean_nodes` load-sensitive because the 2.0 s/task wall-clock cap overlaps the 20,000-node budget; eval tasks drawn with replacement from 252 possibilities (~126–144 distinct per 200/seed, rate unbiased); E2 sanity never validated `make_easy_structured_task`; §25/§14 were stale; the owner "do it then" authorization remains a recorded owner claim, not a workspace-verifiable artifact.
- **Narrowed claim boundary:** E2/E2b may be cited only as *within a human-curated synthetic family with a human-designed isolating curriculum, the bounded self-supervised pipeline recovered the 8 latent size-2 motif functions from its own solved easy tasks and solved held-out pair compositions at an equal search budget; the operator-order prior contributed nothing; the reuse pass then makes those held-out compositions structurally solvable.* They may **not** be cited as uncertainty-bearing transfer, an informative oracle-gap result, discovery of reusable structure from uncurated data, robustness across designs, general capability, efficiency, novelty, or any frontier comparison.

### 26.2 E2c — composition-only curriculum transfer test: HOLD (no claim)

- **Question (pre-registered):** remove E2's human-designed isolating curriculum. Can the same bounded self-supervised expert iteration bootstrap its function-keyed macro library from **composed TRAIN-pair tasks only** and still transfer to held-out motif-pair compositions? This was the audit's prescribed discriminating direction.
- **Design (frozen before the confirmatory run):** new files only (`axion-lgs/PHASE2C-PRE-REGISTRATION.md` SHA-256 `63f1d652…`, `phase2c_config.py`, `phase2c_experiment.py`, `manifest-phase2c.json`); E2/E2b files untouched and hash-verified; fresh seeds 9201–9203; 200 composed train tasks/seed (from the 43 TRAIN motif pairs; **no isolated-motif task anywhere**); 200 held-out-pair eval tasks/seed; identical family, engine v0.2.2, 20,000-node/2.0 s budgets, 2 expert rounds, C0/C1/C2/C3, and decision thresholds as E2; runtime freeze check passed 8/8 files + pre-registration hash; `dev_mode: false`; 358.6 s; `--dev` smoke preceded freeze on the same seeds at reduced budget and is disclosed in PHASE2C §11.
- **G0b passed:** plain 0.290 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80.
- **Executed result (verified local execution; invoker-run, single machine): HOLD/inconclusive.** C0 plain **0.290**, C1 prior-only **0.290**, C2 macros-only **0.3767**, C3 prior+macros **0.3767**; gain **+0.0867** (PASS needs ≥ +0.15; FAIL if ≤ +0.05; otherwise HOLD). Per-seed C3: 0.345 / 0.345 / 0.440 (C0: 0.245 / 0.335 / 0.290). Operator-order prior again added nothing.
- **Pre-registered diagnostic (explanatory only, not decision-relevant):** the learned library recovered only **4 of the 8** latent motif functions pooled ({1,4,5,7}; per seed {5,7}, {1}, {1,4,5}); every learned macro was a true motif function (no spurious macros). Composition-only self-training solved 84 / 93 / 111 of 200 train tasks over 2 rounds but exposed only a subset of the reusable sub-skills. The bottleneck is **acquisition from composed tasks**, not the reuse step; the partial library still transferred measurably, consistent with reuse working for the recovered sub-skills.
- **Interpretation (pre-registered HOLD):** no claim. Removing the isolating curriculum was **not** sufficient to bootstrap the full library in this family, so E2's 8/8 recovery depends on the human-designed easy curriculum — the isolating curriculum is **partially load-bearing**. E2c is a genuinely discriminating test (unlike E2, its outcome was not forced) that landed in the pre-registered no-claim band.
- **Report:** `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`; prereg `axion-lgs/PHASE2C-PRE-REGISTRATION.md`; manifest `axion-lgs/manifest-phase2c.json`; decision `axion-engine-next/decision.md` ADR-010.

### 26.3 Current LGS status (after E2d; see §27)

- **Established (narrow):** a bounded verifier-grounded self-teaching loop can recover a small set of human-authored reusable sub-skills that it solves itself, and recombine recovered ones on held-out compositions **only through the exhaustive reuse-pass composition table**; the operator-order prior never helps; composition-only self-training recovers only part of the library; without the reuse pass, learned abstractions add zero measured solves (E2d).
- **Not established:** uncertainty-bearing transfer, discovery of reusable structure from uncurated data, learned search guidance, robustness, an informative oracle gap, efficiency, novelty, general capability, or any frontier/assistant comparison. External/human independent review remains absent, runtime unmonitored, single machine, invoker-run, uncommitted.
- **K10 stop/pivot:** across the pre-registered screens there is no independently replicated discriminating pass (E1 FAIL; E2 PASS but forced and narrowed; E2b same-machine deterministic/uninformative; E2c HOLD; E2d FAIL on the guidance hypothesis). The plan's K10 rule therefore applies: stop the engine search or narrow to a mechanism/tool niche. **Recommendation recorded in ADR-011; owner decision pending.** No further LGS run. Threshold movement, scaling, and reclassifying any HOLD/FAIL as PASS are prohibited. The "better than Claude/ChatGPT" objective remains **not_run** under the no-spend/no-API rule.

---

## 27. E2d — reuse-pass ablation (2026-11-10): E2's gain is the composition table, not learned search guidance

- **Why:** the 2026-11-10 audit found that E2's C2/C3 = 1.000 is structurally forced by the engine's reuse pass (it exhaustively composes atom pairs = the eval grammar). The audit prescribed three discriminating follow-ups: deeper/other compositions, held-out motif sets, or a **reuse-pass ablation**. E2c did composition-only acquisition (HOLD, §26.2); E2d does the ablation/attribution test.
- **Hygiene:** owner "continue" 2026-11-10; pre-registration + manifest frozen **before** the confirmatory run; the pre-freeze dev smoke used only disjoint dev seeds 8301–8303; confirmatory seeds 9301–9303 were never generated or scored before the freeze; runtime freeze check passed 9/9 files + pre-registration hash; 314.4 s.
- **Design:** training identical to E2 (200 self-solved isolated-motif tasks/seed, frozen engine v0.2.2 with reuse pass, 2 rounds, recovered 8/8 motifs every seed). Evaluation = 200 fresh held-out motif-pair tasks/seed at the same 20,000-node/2.0 s budget, with the **reuse pass disabled** for the test conditions. Conditions: C0 plain, C1 prior-only, C2 macros, C3 prior+macros (all no-reuse; primary C2−C0), and C4 reference (macros + reuse ON, E2-style). Setup sanity: 8/8 coverage per seed, C4 ≥ 0.80, and outcome-identical equivalence between the ablation engine (reuse ON) and the frozen engine on a 20-task probe per seed — all passed.
- **Result (verified local execution; invoker-run; single machine):** G0b passed (plain 0.3233 ≤ 0.50; oracle ceiling 1.000). With the reuse pass disabled, **C0 = C1 = C2 = C3 = 0.3233** pooled (per-seed 0.325 / 0.355 / 0.290, identical across all four conditions); **guidance gain C2−C0 = +0.0000**. The reference with reuse ON was **1.000** (reuse-pass contribution **+0.6767**). Outcome attribution: the 8 learned macro atoms reclassified 30 of the 194 no-reuse solves from enum-found to atom-found but added **zero** net solves; the operator prior changed nothing. Frozen decision: **`reuse_composition_only`** (exit 1).
- **Interpretation (pre-registered):** the LGS hypothesis that learned abstractions/priors measurably *guide* bounded search **fails on the structured family** (as it already failed on the random family in E1). E2's entire transfer effect is the exhaustive composition table built by the reuse pass from the recovered library; the learning contribution is limited to **library acquisition from a human-designed isolating curriculum**. The only surviving positive statements are the narrow ones in §26.3.
- **K10:** combining E1 FAIL, E2 forced/narrowed, E2b deterministic/uninformative, E2c HOLD, and E2d FAIL, the plan's K10 stop/pivot rule is met in substance. Recommendation: stop the LGS engine-search line or narrow to a documented mechanism niche, pending an explicit owner decision (ADR-011). No thresholds moved; no scaling; no reclassification; no further LGS run.
- **Evidence:** `phase2d-output/phase2d-g0b-e2d-20261110T003543Z.json` (confirmatory), `phase2d-output/phase2d-dev-20261110T003447Z.json` (non-confirmatory dev on disjoint seeds), `axion-lgs/PHASE2D-PRE-REGISTRATION.md` (SHA-256 `6879b823…`), `axion-lgs/manifest-phase2d.json` (`88781652…`), `axion-engine-next/decision.md` ADR-011.

---

## 28. AXION-deep: G0c deep-composition admissibility gate (2026-11-10)

- **Why:** after E2d (ADR-011), any credible "learning guides search" test needs a regime where plain search is hard, brute-force composition is insufficient, and structured decomposition can succeed. G0c measures exactly those three arms. This is an admissibility measurement, not a learning experiment.
- **Family (human-authored, frozen):** depth-3 motif chains `T = op3(op2(op1(motif_i, motif_j), motif_k), motif_l)` (11 internal nodes, depth 5, 24 visible examples); `op2`/`op3` restricted to the six first-argument-invertible DSL ops; the frozen human-authored DSL and 8-motif library imported read-only from `axion-lgs/`; equal budget 480,000 elementary DSL ops/task (= 20,000 created nodes × 24 examples; library-atom behaviors pre-computed for every arm); 2.0 s/task cap; fresh confirmatory seeds 9501–9503; 100 admitted tasks/seed.
- **G0c-v1 FAILED** (`g0c-output/g0c-gate-20261110T014520Z.json`, seeds 9401–9403, 18.8 s): plain 0.0467 ✅ (≤ 0.20), inversion planner 1.0000 ✅ (≥ 0.80), brute-force composition **0.1233 ❌** (limit 0.10). **Diagnosis (declared):** all 37 brute solves were true functional degeneracies — the target's full 256-input function equalled a size-5 or size-8 program because repeated/cancelling adjacent motifs collapsed the composition (e.g. `xor(m,m)=0`); 75.7 % of solved tasks had an adjacent motif repeat vs 32.3 % of all tasks. The brute arm never reached a genuine depth-3 target, so E2d-style forcedness did not occur; the generator admitted degenerate tasks.
- **G0c-v2 PASSED** (`g0c2-output/g0c2-gate-20261110T014829Z.json`, fresh seeds 9501–9503, 82.5 s): the single pre-registered correction is a **generation-time degeneracy filter** — a candidate task is admitted only if the brute arm at 2,000,000 ops (4× the gate budget) cannot solve it (deterministic candidate draw `index*1000+j`; up to 1,000 attempts). Family, arms, budget, and **all thresholds unchanged**; 342 candidate draws produced 300 admitted tasks (42 rejected as degenerate = 12.3 %, matching the v1 diagnosis). Result: plain **0.0133** ✅, brute **0.0000** ✅ (guaranteed by construction and measured), planner **1.0000** ✅; 100/100 distinct tasks per seed; runtime freeze check 9/9 + pre-registration hash matched; report↔manifest↔file hashes verified.
- **What it establishes:** the depth-3 family is **admissible for a future, separately pre-registered guidance-learning test** — it is hard for plain search, useless for budgeted brute-force composition, and solvable by structured decomposition at the same budget. **What it does not establish:** any learning, guidance, capability, novelty, efficiency, robustness, or frontier claim. The inversion planner is hand-coded domain knowledge and is a headroom ceiling, not a learned result.
- **Correction integrity:** v1 failure is retained as-is; v2 is a family-design correction (removes tasks a small program can represent), not threshold movement; no prior result reclassified; fresh seeds; v1 seeds not reused.
- **Next (not run; new pre-registration + explicit owner authorization required):** learned-guidance test on this family — learned arm trained only on the system's own solved shallower tasks (self-supervised; no teacher, oracle answers, or hand-coded inverses), controls plain/random/heuristic/oracle-planner, equal 480k-op budget, frozen PASS margin and oracle gap, fresh seeds, dev seeds disjoint, pre-registration frozen before any confirmatory-seed smoke. If it fails, the deep-composition direction closes. No threshold movement, no scaling, no HOLD/FAIL-to-PASS reclassification. External/human review remains absent; runtime unmonitored; single machine; uncommitted.
- **Evidence:** `axion-deep/G0C-RESULTS-2026-11-10.md`, `axion-deep/G0C-PRE-REGISTRATION.md`, `axion-deep/G0C2-PRE-REGISTRATION.md`, `axion-deep/manifest-g0c2.json`, `g0c-output/`, `g0c2-output/`, `axion-engine-next/decision.md` ADR-012.

---

## 29. AXION-deep L1: learned decomposition from self-solved shallow tasks (2026-11-10)

- **Record status:** the pre-review wording below is retained for the record; §32 (authoritative) corrects the "non-forced" characterization to an architecture-forced tabular-mechanism demonstration.
- **Question:** on the G0c-v2 admissible depth-3 family (plain search 0.0133, brute composition 0.0000, hand-coded planner 1.0000 at equal 480k elementary ops/task), can the system **learn** the decomposition knowledge from its own solved shallow tasks?
- **Design (frozen before each run):** per seed, 3,000 depth-1 tasks `op1(motif_i, motif_j)` are self-solved with the frozen bounded composition search at 480k ops/task — no teacher, labels, oracle answers, or hand-coded inverses in the learned arm. From solved program structures the system harvests per-example `(target, right) -> left` triples, builds per-operator majority tables, and marks an operator usable iff every observed pair is consistent (invertibility discovered from data). Evaluation: 100 G0c-v2 degeneracy-filtered depth-3 tasks per seed (11 nodes, depth 5), same 480k-op budget, 24 examples.
- **Arms:** C0 plain; C1 brute composition; C2 hand-coded inversion planner (ceiling); **C3 learned tables (primary)**; C4 randomized tables (learning control).
- **L1 (seeds 9601–9603, 76.6 s) and L1b replication (fresh seeds 9701–9703, 78.2 s): PASS both.** C0 **0.0133 / 0.0100**; C1 **0.0000**; C2 **1.0000**; **C3 learned 1.0000**; C4 **0.0000**; gain **+0.9867 / +0.9900**. All 3,000/3,000 training tasks solved per seed; outer-op coverage 1.000. The learner's usable operator set was exactly the six first-argument-invertible ops (`add, sub, xor, add_plus_1, sub_plus_3, xor_shift_y`) and it flagged the six non-invertible ops as contradictory — no human told it which were invertible. Runtime freeze checks 10/10 + pre-registration hash matched; report↔manifest↔file hashes verified.
- **What it establishes (narrow):** within a human-designed synthetic family, a system can acquire per-operator inverse decomposition knowledge from its own solved shallow tasks and use it on deeper tasks where plain search and brute-force composition fail at the same budget — depth extrapolation, replicated on fresh seeds, with a randomized-table control showing the learned content carries the effect. **This is the project's first reproduced, non-forced, self-supervised positive mechanism signal.**
- **What it does not establish:** general capability, generalisation beyond this family, novelty, efficiency, robustness, language ability, or any frontier comparison. The decomposition architecture, level-1 enumeration table, DSL, motif library, task grammar, and budget are human-designed; the learned knowledge is a per-operator 16×16 lookup table of a simple algebraic relation. It must be described that way, not as "the system learned to reason". External/human independent review remains absent; runtime unmonitored; single machine; invoker-run; uncommitted.
- **Next options (each needs a new pre-registration + explicit owner authorization):** data-efficiency learning curve; transfer to a different operator set/DSL; depth-4 extrapolation; fewer visible examples; designated independent review/replication. No scaling, no threshold movement, no reclassification.
- **Evidence:** `axion-deep/L1-RESULTS-2026-11-10.md`, `axion-deep/L1-PRE-REGISTRATION.md`, `axion-deep/manifest-l1.json`, `l1-output/l1-20261110T015813Z.json`, `axion-deep/L1B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep/manifest-l1b.json`, `l1-output/l1-20261110T020002Z.json`, `axion-engine-next/decision.md` ADR-013.

---

## 30. AXION-deep2 L2: domain-transfer registration frozen, awaiting owner review (2026-11-10)

- **Record status:** this section records the pre-run state; the registration was later executed after owner review — see §31 for the result and §32 for the review-corrected boundary.
- **Goal:** test whether the L1 learned-decomposition result is a property of the mechanism or of the designed L1 DSL, by moving to a genuinely different domain.
- **New domain (frozen):** Z₁₃ arithmetic (169 input pairs); 12 new affine/multiplicative operator forms with coefficients that are units mod 13 (`sum, diff, shift3, lin2a, lin5a, lin7a, diff4b, lin3a, prod, prod2, square, prod3a`); a new 8-motif human-authored library; flipped composition orientation — depth-1 = `op1(m_i, m_j)` (size 5), depth-3 = `op3(op2(m_k, op1(m_i, m_j)), m_l)` (size 11), so the inner decomposition requires **second-argument** inversion (L1 only needed first-argument inversion). None of L1's operators, motifs, or files is imported or reused by the learned arm.
- **Mechanism/controls (unchanged):** 3,000 self-solved depth-1 tasks per seed → per-operator first- and second-argument inverse tables (majority; usable iff consistent); evaluation on 100 degeneracy-filtered depth-3 tasks/seed; equal 480,000-elementary-op budget; arms C0 plain, C1 brute composition, C2 hand-coded ceiling (evaluation only), **C3 learned**, C4 randomized tables; fresh confirmatory seeds 9801–9803.
- **Frozen rule:** thresholds copied unchanged from L1 — PASS iff learned − plain ≥ +0.30 and learned ≥ 0.50; FAIL iff ≤ +0.10; else HOLD. Setup sanity: plain ≤ 0.20, brute ≤ 0.10, hand-coded ≥ 0.80, and for all eight invertible ops both learned tables cover ≥ 0.98 of the 169 pairs and are usable in both directions.
- **State:** registration and manifest frozen and integrity-verified (`axion-deep2/L2-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2.json`, SHA-256 `a9e23c79…`). **Per owner instruction, the confirmatory run is gated on owner review and has not been executed.** A dev smoke on disjoint dev seeds 8801–8803 (disclosed in the pre-registration) passed: C0 0.0000, C1 0.0000, C2 1.0000, C3 1.0000, C4 0.0000; the learner discovered the eight invertible operators in both argument directions and correctly flagged `square` as second-argument-invertible / first-argument-non-invertible. Confirmatory seeds 9801–9803 were never generated or scored.
- **Evidence status after the (not yet run) confirmatory experiment:** would be invoker-run, single machine, runtime unmonitored, not independently reviewed, uncommitted.
- **Next:** owner reviews the registration; if approved, freeze is already in place and the single confirmatory run plus (if needed) a fresh-seed replication follow. No scaling, no threshold movement.

---

## 31. AXION-deep2 L2: domain-transfer result (2026-11-10)

- **Record status:** pre-review wording retained below; §32 (authoritative) corrects "domain transfer" to mechanism re-instantiation and narrows the result to an architecture-forced tabular-mechanism demonstration.
- **Question:** after L1/L1b, is the learned-decomposition mechanism a property of the learning mechanism or of the designed L1 DSL? L2 moved to a genuinely different domain and tested cross-domain transfer under the owner's requirements (new operator set, new representation, no renames, self-generated shallow training, no hand-coded inverses in the learned arm, same 480k-op budget, randomized-table control, fresh seeds, frozen thresholds, hand-coded ceiling out of training).
- **New domain (frozen):** Z₁₃ arithmetic (169 pairs); 12 new affine/multiplicative operators with unit coefficients mod 13 (no bitwise/selection ops); new 8-motif human-authored library; flipped composition — depth-3 = `op3(op2(mₖ, op1(mᵢ,mⱼ)), mₗ)` requiring **second-argument** inversion (L1 required only first-argument). No L1 operator, motif, or file is used by the learned arm.
- **Method:** 3,000 depth-1 tasks/seed self-solved by the frozen bounded composition search; first- and second-argument inverse tables learned from solved program structures (majority; usable iff consistent); evaluation on 100 degeneracy-filtered depth-3 tasks/seed; equal 480,000-op budget; arms C0 plain, C1 brute composition, C2 hand-coded ceiling (evaluation only), C3 learned, C4 randomized tables.
- **L2 (seeds 9801–9803, 99.7 s) and L2b replication (fresh seeds 9901–9903, 102.6 s): PASS both.** C0 **0.0000**; C1 **0.0000**; C2 **1.0000**; **C3 learned 1.0000**; C4 **0.0000**; gain **+1.0000** both runs. Registration was frozen before the runs and executed only after owner review; runtime freeze checks 7/7 + prereg hash matched; report↔manifest↔file hashes verified; 3,000/3,000 training tasks solved per seed (~2.5 s); both tables covered 1.000 of the 169 value pairs for all eight outer operators.
- **Learner discovery:** first-argument usable operators were exactly the eight invertible ops; second-argument usable operators were those eight **plus `square` (a²+b)**, correctly identified as second-argument-invertible but first-argument-non-invertible; the remaining non-invertible ops were flagged contradictory. Per-argument invertibility was discovered from data in the new domain, not hand-coded.
- **What it establishes (narrow):** the learned-decomposition effect is **not specific to the L1 DSL** — the same self-supervised inverse-table mechanism transferred to a different domain, operator set, motif library, and inverse direction, with a randomized-table control and a fresh-seed replication. It strengthens L1/L1b without raising the claim ceiling. **What it does not establish:** general capability, generalisation beyond these families, novelty, efficiency, robustness, language ability, or any frontier comparison; architecture, domains, DSLs, motifs, grammars, and budgets are human-designed; learned knowledge is a per-operator table of a simple algebraic relation. External/human independent review remains absent; runtime unmonitored; single machine; invoker-run; uncommitted.
- **Next (each needs a new pre-registration + explicit owner authorization):** designated independent review/replication of L1/L1b/L2/L2b (progression step 4); data-efficiency learning curve; depth-4 extrapolation; fewer visible examples; a third, less-structured domain. No scaling; no threshold movement; no reclassification.
- **Evidence:** `axion-deep2/L2-RESULTS-2026-11-10.md`, `axion-deep2/L2-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2.json`, `l2-output/l2-20261110T022209Z.json`, `axion-deep2/L2B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2b.json`, `l2-output/l2-20261110T022410Z.json`, `axion-engine-next/decision.md` ADR-014.

---

## 32. Independent review of L1/L1b + L2/L2b (2026-11-10) — claims narrowed to an architecture-forced tabular-mechanism demonstration

- **What was reviewed:** `review-packet-l1-l2/` (45 files as supplied to the reviewers + bundle; packet v2 now carries 51 files + bundle, SHA-256 in `review-manifest.json`): the L1/L1b learned-decomposition runs on the G0c-v2 family, the L2/L2b domain re-instantiation runs, the G0c/G0c2 admissibility basis, frozen code/pre-registrations/manifests, raw reports, and the decision/claim documents. Full record: `review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`.
- **Reviewers:** three fresh-context reviewer instances (same model family, no shared conversation): read-only validity/leakage/claim-scope review; read-only freeze/metrics/provenance audit; isolated same-machine re-execution of all four runs. This is **independent-context model review plus same-machine re-execution — not external human review**.
- **Verdicts:** validity **VALID-WITH-CONCERNS** (no fatal defect); freeze/metrics **FREEZE-VALID** (no fatal or material integrity/budget/arithmetic/seed/hash defect); re-execution **REPRODUCED** for L1, L1b, L2, L2b (0 divergent decision-relevant fields each; all report↔manifest↔file hashes matched; no time caps).
- **Material corrections (accepted):**
  1. **The 1.000 is architecture-forced, not non-forced.** The family restricts outer operators to the hand-coded invertible set; the eval-time planner enumerates the family grammar; the setup gate requires near-complete learned tables on that set. L1's hand-coded C2 and learned C3 had identical mean op counts, so PASS is a consequence of the setup checks. Non-forcedness holds only against brute composition, which the generation filter guarantees to 0.
  2. **L2 is mechanism re-instantiation, not transfer.** L2 tables are re-learned from scratch; no learned knowledge moves; both domains are instances of the same algebraic class (affine/translation systems with bijective slices). L2's pre-registration claim that none of L1's operators is reused is accurate only in the code-import sense.
  3. **The clean learned-content contrast is C3 − C4 = +1.000**, not C3 − C0 (C0 has no motif library; C1–C4 receive library atoms uncharged).
  4. **Fresh-seed reruns are deterministic-pipeline reruns** (learned-table snapshots identical across seeds), adding determinism evidence, not discrimination.
- **Corrected authoritative boundary:** In two hand-designed synthetic depth-3 composition families, with a human-designed decomposition template whose levels mirror the family grammar, per-operator inverse tables can be **recovered without hand-coded inverses** from ~3,000 self-solved depth-1 tasks per seed; with complete tables the template solves 300/300 admitted tasks at a 480k-elementary-op cap, matching the hand-coded planner; randomized-table and brute-composition controls fail; fresh-seed reruns reproduce payloads exactly. L2 adds re-instantiation in a different synthetic domain of the same algebraic kind. **Not supported:** non-forcedness, learned search guidance, knowledge transfer, discrimination beyond these families, general capability, novelty, efficiency, robustness, language, frontier performance, or any "better than Claude/ChatGPT" claim.
- **Minor findings recorded:** L2 pre-registration motif #8 text erratum (`sum` written vs `shift3` executed; mechanism-neutral; frozen prereg not edited); L1/L2 reports omit filter diagnostics; "distinct task hash" claims vacuous and removed; `--cap-seconds` recorded but the internal deadline uses the 1800 s default; op-cap reporting overshoot +24; training compute outside the 480k eval budget; owner-review gate is an owner-instruction claim (session: owner replied "do it" after the frozen registration was presented); L1b/L2b runner-attestation gap (pre-disclosed; mitigated by pre-run manifests); packet v1 omitted five manifest-referenced files (fixed in packet v2).
- **Actions taken:** corrected the L1/L2 results records (correction sections: L1 §7, L2 §6), appended ADR-015 with the authoritative boundary and correction pointers on ADR-013/ADR-014, updated this context file and `AGENTS.md`/`README.md`/plan, re-issued the packet as v2 with the audit record and previously omitted files. No frozen artifact was edited; no threshold moved; no new experiment was run.
- **Post-review reconciliation (2026-11-10):** §14 machine-readable snapshot and residual stale headline wording in `README.md`, `AGENTS.md`, `AXION-NEXT-GENERATION-PLAN.md`, and the `decision.md` header were reconciled to this §32 boundary; packet v2 cosmetic fixes (manifest audit-record path, artifact map, review-time file count, replay-timing typo) were applied and the bundle re-issued. No frozen artifact, threshold, or run report was edited; no new run. **Repository handoff (2026-11-10):** the full workspace snapshot was committed locally at `5b42abd` (branch `main`); the owner publishes subsequent commits to `origin/main` as they choose (verify the current remote state with `git ls-remote`; local commits may be unpushed).
- **Remaining external step:** the designated external/human review is still absent. A genuinely non-forced test would need a new pre-registration with (a) an evaluation template that is not given, (b) an outer-operator set that is not the hand-coded invertible set, (c) no setup gate that guarantees the solve, and (d) fresh seeds — plus explicit owner authorization.
- **Evidence:** `review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`, `review-packet-l1-l2/review-manifest.json`, `review-output/l1l2-rerun/REPLAY-REPORT.md`, `axion-engine-next/decision.md` ADR-015.

---

## 33. Next-direction draft: G0d/NF1 non-forced test (2026-11-10; draft only)

- **Owner decisions still pending:** LGS K10 disposition (stop vs narrow to a mechanism niche), and whether to pursue a genuinely non-forced test or one of the cheaper options (data-efficiency curve, depth-4 extrapolation, fewer visible examples, third less-structured domain). Each needs its own pre-registration + explicit owner authorization.
- **Draft created:** `axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md` responds to §32(a)–(d): evaluation template not given (generic bounded solver, no grammar-enumerating planner), full 12-operator DSL with no invertibility restriction, no coverage/setup gate that guarantees the solve (learned arm may fail; coverage descriptive only), fresh seed ranges 11101–11503 reserved. Proposed thresholds are explicitly marked *proposed* and unfrozen.
- **Status:** DRAFT v0.1 — not frozen, no confirmatory-harness code written, no run performed, no authorization implied. A final pre-registration (hashes + manifest) and explicit owner run authorization are required before any execution; dev smoke only on declared dev seeds; no threshold movement.
- **Evidence:** `axion-deep3/G0D-NF1-DRAFT-PRE-REGISTRATION.md` (this draft).
- **G0d v1 dev pilot (2026-11-10; dev only, no freeze/confirmatory):** harness built (`axion-deep3/g0d_{config,family,engine,gate}.py`); the draft family failed its own forcedness probe — C0 0.0, C1 0.0, C2 1.0 (filter-guaranteed), P1 **0.9833** → `gate_failed_forcedness`; the C2-solvable admission filter re-imposed the invertible-outer-operator restriction (admitted op3 first-invertible fraction 1.0). Records: `axion-deep3/G0D-V1-DEV-PILOT-NOTES.md`, `g0d-output/g0d-gate-dev-20261110T121904Z.json`.
- **G0d v2 dev pilot (2026-11-10; dev only, no freeze/confirmatory):** variable-shape family broke template dominance (P1 **0.4667** < 0.95, all 5 shapes and all 12 ops present) but failed headroom and structural non-forcedness: C2@gate **0.6333** < 0.80 and non-first-invertible root fraction **0.2333** < 0.25; C0/C1 0.0. New residual risk recorded: example-level shallow representations (27/38 gate solves are depth-4; one size-7 alternative on 24 examples) are not caught by the degeneracy filters; balanced shape is depth 4 vs 5 for the others. Records: `axion-deep3/G0D-V2-DEV-PILOT-NOTES.md`, `g0d-output/g0d-v2-gate-dev-20261110T123812Z.json`.
- **Next:** one bounded G0d-v3 design attempt (equal-depth shapes; filter for example-level shallow representations; a headroom rule consistent with the gate-budget solver), or stop the non-forced line and record the negative design result. NF1 remains unregistered; no confirmatory seeds have ever been run on G0d; no threshold was moved.
- **Decision (2026-11-10, under owner standing approval):** **pause the G0d non-forced design line** after two admissibility designs were rejected by dev-only pilots (v1 template-forced, P1 = 0.983; v2 C2@gate = 0.633 < 0.80 and non-first-invertible-root fraction 0.233 < 0.25). The negative design result is retained (`axion-deep3/G0D-V{1,2}-DEV-PILOT-NOTES.md`); no pre-registration was frozen, no confirmatory seeds were ever run, no threshold was moved. **Next pre-registered step:** a descriptive **data-efficiency curve** for the existing architecture-forced learned-table mechanism (how few self-solved depth-1 tasks still yield usable tables; randomized-table control; no non-forcedness/capability claim). Reopening the non-forced line requires a new design note.
- **G0d v3 dev pilot + non-forced line closure (2026-11-10; dev only):** v3 (4 equal-depth shapes, 2× admission tier, invertibility-aware C2 scheduling, shallow-representation probe) passed **6 of 7** checks — C2@gate **0.8000** (marginal; per-seed 0.60/0.90/0.90), P1 0.4667, all 12 ops at composition positions, all 4 shapes, homogeneous program depth 5, C0/C1 0.0 — but failed structural (i): non-first-invertible root fraction **11/60 = 0.1833 < 0.25**. Mechanism: every equal-depth shape forces a root+middle decomposition, so truly non-invertible ops {mul, and, or, max, min} have no generic structured route; they enter only through accidental alternative 24-example representations (8 tasks), which is also the residual shallow channel. **Decision (owner standing approval): close the G0d non-forced design line for the tabular inverse-table mechanism after three rejected dev-only designs** (v1 template-forced; v2 headroom/structural; v3 structural root-operator bias). No G0d confirmatory run ever occurred, no G0d pre-registration was frozen, no threshold was moved, no NF1 arm exists. Reopening requires a **different mechanism proposal whose headroom does not depend on operator invertibility** (e.g. learned search guidance over a general solver, which needs its own design — E2d found no guidance signal in LGS), or an explicit owner decision to change the family spec/thresholds before any freeze with the bias disclosed. Records: `axion-deep3/G0D-V3-DEV-PILOT-NOTES.md`, `g0d-output/g0d-v3-gate-dev-20261110T134048Z.json`.

---

## 34. AXION-deep4: data-efficiency curve of the learned inverse-table mechanism (2026-11-10; confirmatory, descriptive)

- **Question (audit-listed option, descriptive only):** how does the frozen L1 learned inverse-table mechanism's depth-3 solve rate vary with N, the number of self-solved depth-1 training tasks per seed?
- **Frozen registration/design:** `axion-deep4/DATAEFF-PRE-REGISTRATION.md` (SHA-256 `5fc44319…`), `axion-deep4/manifest-dataeff.json` (status frozen; 12/12 file hashes matched; pre-registration hash matched); the frozen G0c-v2 family reused read-only; 100 eval tasks/seed at 480,000 elementary ops; N ∈ {50, 100, 250, 500, 1000, 2000, 3000}; fresh confirmatory seeds 12001–12003; arms C0 plain, C2 hand-coded headroom, **C3 learned tables**, C4 randomized tables; training compute reported separately and outside the eval budget.
- **Result** (confirmatory run `dataeff-output/dataeff-20261110T131541Z.json`, 263.6 s, 3/3 seeds completed, 900 s cap not reached, freeze verified, 6/6 sanity): pooled C3 = 0.000 at N ≤ 100, 0.017 at 250, 0.343 at 500, **0.887 at 1000**, **1.000 at 2000 and 3000**; per-seed C3 at N=1000 = 0.93 / 0.89 / 0.84; C4 = 0.000 at every N; C0 = 0.010; C2 = 1.000; mean outer-op coverage 0.2407 → 1.000. Descriptive endpoints: **N50 = 1000**, **N90 = 2000**; mean cumulative training ops ≈ 7.93 M at N=1000 and ≈ 16.17 M at N=2000 (outside the eval budget).
- **What it establishes (narrow, descriptive):** on this frozen family/mechanism, near-complete learned tables become sufficient for the frozen template at roughly 1,000–2,000 self-solved shallow tasks per seed; randomized tables never solve; plain search stays ≈ 0.01. **What it does not establish:** no non-forcedness (the L1/L2 audit correction applies: architecture-forced; non-forced only against brute composition), no capability, learned guidance, transfer, novelty, or compute-efficiency claim; deterministic-pipeline measurement; single machine; invoker-run; runtime unmonitored; not independently reviewed.
- **No threshold moved; no claim change.** Results record: `axion-deep4/DATAEFF-RESULTS-2026-11-10.md`; ADR-016.
- **Independent-context read-only audit (2026-11-10):** provenance **PASS** (12/12 manifest hashes and the pre-registration hash independently recomputed; freeze ordering prereg < manifest < run verified); numbers **PASS** (pooled rates, per-seed rates, C4=0, coverage, training ops and endpoints N50/N90 independently recomputed); claim boundary **PASS-WITH-CONCERNS** — no overclaim, but the report carries frozen dev-scope metadata strings that self-contradict in a confirmatory report and a few reporting items (per-seed C0/C2, table diagnostics, report hash) were missing from the record; documentation erratum applied in `DATAEFF-RESULTS-2026-11-10.md`, frozen files untouched, no rerun. This is independent-context model review, **not** external/human review.

---

## 35. Feasibility assessment (2026-11-10; owner question "will this even be possible?")

- **Assessment memo:** `FEASIBILITY-ASSESSMENT-2026-11-10.md` (linked from the README). It is a judgment document, not a result; no new run was performed. Claim levels are separated:
  - **Overall superiority to frontier models under current constraints:** **not feasible** — documented constraint arithmetic (~10²⁵ FLOPs frontier pretraining vs ~10¹⁸–10¹⁹ for a CPU-year; 6–7 orders of magnitude before the data gap) plus the no-spend/no-GPU/no-data-upload/from-scratch/human-authored-data rules. [DC/J]
  - **General capability (language/agent):** not feasible under the current rules.
  - **Narrow mechanism claim on synthetic/procedural tasks at a matched budget:** **possible in principle but unproven** — every positive signal to date is architecture-forced, exact-search, or forced composition; no genuinely non-forced positive result exists.
  - **Non-forced learned guidance/transfer:** **open**; needs a new mechanism class (the inverse-table route is closed for this program, ADR-017; E2d found no guidance signal in the LGS line).
- **Meter semantics:** the 35% README meter is claim-readiness, not the probability that the program succeeds; it may never reach 100% under the current constraints.
- **Explicit decisions recorded in the memo:** (1) pursue the narrow mechanism-science goal (recommended if research continues; accept no frontier claim), (2) change the constraints with a named owner authorization (compute/data/evaluation scope with cost/duration/stop conditions — not currently authorized), or (3) close with a lessons/negative memo. Continuing descriptive local studies while leaving the frontier claim implicit is explicitly discouraged.

---

## 36. Owner decision (2026-11-10): pursue Option 1 — discover a new learning mechanism, five-stage gated design

- **Owner instruction (2026-11-10, session):** adopts **Option 1** from the feasibility memo. The project question changes from *"can we build something better than Claude/ChatGPT?"* to *"can we discover a genuinely new learning mechanism that demonstrates non-forced capability under controlled conditions?"* The owner explicitly does **not** treat the 35% claim-readiness meter as a failure indicator; the willingness to reject our own claims is treated as progress in rigor.
- **Five stages, gated, no executions until the design survives scrutiny:**
  1. **Mechanism-class proposal** — explore learned search policies that do not rely on operator invertibility.
  2. **Headroom proof** — demonstrate mathematically that the proposed mechanism has room to succeed without violating the audit constraints (template not given; no hand-coded invertible outer set; no setup gate that guarantees the solve; fresh seeds).
  3. **Adversarial review** — actively try to show the mechanism could be architecture-forced, memorizing, or exploiting the benchmark.
  4. **Pre-registration** — freeze hypotheses, metrics, controls, and rejection criteria.
  5. **Execution** — only after independent review of the design.
- **Owner's hard requirement:** no more experiments that produce impressive numbers but fail to establish the intended mechanism (the BSRN/LGS/L1-L2 lesson). **The next experiment must earn its positive result.**
- **Status:** Stage 1 started 2026-11-10. New line artifacts live under `axion-search/` (`MECHANISM-CLASS-PROPOSAL.md`, `PROGRAM-PROTOCOL.md`). **No run of any kind for this line is authorized until the design passes Stages 2–4 and an independent design review.** Existing frozen artifacts and prior lines are unchanged; the closed G0d non-forced line for the tabular mechanism remains closed (ADR-017).
- **Stage 1 outcome (2026-11-10):** independent `mechanism-scout` input integrated into `axion-search/MECHANISM-CLASS-PROPOSAL.md` v0.2. **M1 selected as primary mechanism class** — distance-conditioned learned on-path value ranking driving a generic construction searcher (invertibility-free; self-imitation training from the system's own solved depth-1/2 tasks; graded hints instead of a vacuous binary oracle; equal-information atoms; frozen accounting contract closing the surrogate-evaluator loophole). M3-B1 is a component/ablation of M1; M2 and M4 are controls only. Scout's honest forecast recorded: best of a weak candidate set; a clean negative on depth-3/4 is plausible and cheap. **Stage 2 (headroom proof) started**; per protocol amendment one bounded dev-only signal-feasibility probe (dev seeds only, AUC/top-k precision, disclosed as design diagnostic, not evidence) may be used to test the learnability premise; no confirmatory/eval-seed run is permitted until Stage 4 freeze + Stage 5 independent design review.

## 37. AXION-search Stage 2/3 outcome and owner decision (2026-11-11): M1 v0.1 rejected at review; one bounded v0.2 redesign authorized

- **Stage-2 v0.1 delivered** (`axion-search/HEADROOM-PROOF.md`, committed `9ce5bac`; 2026-11-10; analysis only, no runs). Contents: formal family/accounting contract; Lemma 1 plain strict-order unattainability (1,200 constructions = 28,800 ops; L₁ = 840; level-2 201,600 constructions = 4,838,400 ops; cumulative 202,800 = 10.14× the 20,000-construction budget; 134,400 = 6.72× after commutativity canonicalization); Lemma 2 batch-oracle cost (1,680/1,920 constructions = 40,320/46,080 ops = 8.4%/9.6%); corrected random floors (C1: old "random ≈6%" withdrawn; fixed-priority ≈1.1×10⁻³, resampled ≈1.5×10⁻⁴); cutoff cost Lemma 3 (C2: solve iff Σm ≤ 78 batches ⇒ m ≤ 39 depth-3 / ≤26 depth-4); C3 label-class gap (no composite k=2 labels in the shallow curriculum; self-composition augmentation proposed); C4 generic value-domain-inversion shortcut (B_inv ≈213,120 ops ≈44.4% of budget; admission filter F4 required); graded m-ladder; attribution/coverage controls; 13-row forcedness/leakage ledger; ST1–ST9 stop rules; one bounded dev-only probe specified but **not run**. No code was executed; no claim made.
- **Stage-3 independent adversarial review** (`axion-search/ADVERSARIAL-REVIEW.md`, committed `f1c0078`; 2026-11-11; independent-context reviewer, no shared conversation with the designer, read-only, no runs): verdict **`DOES-NOT-SURVIVE`**. **FATAL A1:** the guided arms' realized action set is `E(s) = {op(s,a), op(a,s)}` — atom-extension-only; the depth-homogeneous family is that action's closure, so the batch oracle's completeness and the absolute headroom are template-conditioned. This directly contradicts the Stage-1 requirement "the solver may compose any two pool states with any operator (not atom-extension-only — that would silently encode the chain template and repeat G0d v1)" and protocol audit condition (a) "template not given". The required template probe was missing; the proof's own §9(iii) conceded it could not establish the restriction was innocent. **15 MATERIAL findings** recorded and accepted by the designer: plain is a provable hardness bound, not a fair primary control; C3 augmentation is construction-derived and shape-biased; probe fit list included dev depth-3 instances (leakage path); probe ranked a canonical trajectory not the dynamic one; probe gate marginal-only and depth-4 threshold 0.50 below the β-implied 0.585; ST4/§5.4 contradiction and "one redesign" against the one-probe amendment; C4/B_inv count off 2× (240 combos ⇒ ≈213,120 ops ≈44.4%, not ≈121k/25%); AC5 honor-system feature route; hidden k = target depth; family/filters underspecified; probe cap likely ≈1,240 s > 900 s; stop rules mostly not Stage-2-firable; power/per-seed/CI not pre-declared. 1 MINOR (Lemma 3 boundary wording, independence assumptions, evidence tags, seed wording). **3 PASS:** Lemma 1/2 arithmetic independently verified (1,200/28,800; 840; 201,600/4,838,400; 202,800 = 10.14×; 134,400 = 6.72×; 1,680/40,320/8.4%; 1,920/46,080/9.6%; 78 batches); no-run evidence consistent with the workspace; the batch is paid and the learned-vs-random contrast isolates V. Counting/accounting core retained; v0.1 cannot go to Stage 4.
- **Designer point-by-point response** (`axion-search/DESIGNER-RESPONSE.md`, committed `921297f`; 2026-11-11; analysis only): A1 accepted as fatal; all material findings accepted with concrete fixes; one sub-claim partially contested without changing the verdict — a *shape-aware, no-ranking* P1 template probe is expected ≈0 at budget (chain-like level-2 enumeration 100,800 constructions = 5.04× budget; balanced root pairs ≈4.23–8.47M = 211–423×); a probe that supplies the on-path ranking is the oracle ceiling (Lemma 2), not a forcedness test. Key generic-action arithmetic: oracle = 1,202/1,203 constructions = 28,848/28,872 ops = **6.0%** of budget (cheaper than the batch oracle); chain-like shell Σr ≤ 78 (240·Σr ≤ 18,800); balanced depth-3 expected ≈13,680 constructions ≈68% (81.3% partner affordability); depth-4 mixed shapes with a composite+composite level likely infeasible for the learned arm; one-shot probe ≈1.6B counted ops ≈470 s at the prior L1 throughput < 900 s. Recommendation: one bounded v0.2.
- **Owner decision (2026-11-11, from the owner's answer):** **accept the constructed-label self-supervision regime** for this line and authorize **exactly one bounded Stage-2 v0.2 redesign**. Regime scope: synthetic depth-3/4 training tasks constructed by composing the system's own solved depth-2 programs with atoms on the human-authored DSL/8-motif library; labels known by construction; no teacher/oracle-answer/external data; derived from training seeds only; never from eval tasks. The owner was told this is what the k=2 composite label class requires (C3) and that v0.2 stops at its own STOP-8 without it. v0.1 remains a recorded Stage-3 negative design result; no threshold is moved and no template-conditioned reframing is accepted.
- **v0.2 scope (authorized; analysis only, no runs):** mixed-shape non-comb-closed family (5 depth-3 + 14 depth-4 Catalan shapes); genuinely generic any-two-state construction action for every arm; a declared shell policy heuristic over that action set (not a restricted action set); specified P1 template probe expected ≈0; corrected B_inv (≈213,120 ops ≈44.4%) + branching-variant arm + F4; hash-bound feature annex + surrogate audit; operational ρ replacing hidden k ("level-conditioned" naming; "distance-conditioned" withdrawn); corrected stop-rule split; pre-declared n/per-seed/CI/power; one-shot dev-only probe with frozen joint/dynamic statistic and cap-hit = STOP.
- **Gates still in force:** (1) fresh **independent-context Stage-3 review** of v0.2 (new reviewer instance) before any run; (2) only if that passes: the single bounded dev-only diagnostic probe (dev seeds 13001–13003; ≈470 s; `axion-search/dev-probe-output/`; `dev_diagnostic_not_evidence`; cannot move thresholds; cap-hit = STOP); (3) Stage 4 frozen pre-registration; (4) Stage 5 independent design review; (5) at most one confirmatory run. A fresh-review FATAL or probe STOP ends M1 with a documented negative design result; no further redesign is authorized.
- **Honest odds (designer judgment, not evidence):** fresh-Stage-3 survival ≈0.35–0.45; probe PROCEED ≈0.25–0.35; eventual non-forced positive ≈0.10–0.15 (≈0 if the constructed-label regime were refused, which the owner did not do).
- **Retained lessons:** headroom must not live in the solver's action-set closure; template/setup probes must be specified and derived in Stage 2, not mentioned in a ledger; constructed-label self-supervision is a governance decision; probe statistics must be joint/dynamic and frozen one-shot; hidden conditioning variables (k/depth) are leaks; plain = 0 is a hardness bound, not a measured control.
- **Evidence classes:** review and response are model analysis ([J]); no run of any kind has occurred for this line; prior lines' frozen artifacts are untouched (deep/deep2/deep3/deep4 unchanged). The review packet is resynced only for the context/decision copies.

## 38. Independent review of the three NewIdea proposals, and the equal-information probe attempt (2026-11-13; no engine adopted)

- **Inputs (owner-supplied, 2026-11-13):** `NewIdea - carbon.md` (497 lines, 20 engines), `NewIdea - gpt6.1sol.md` (1,046 lines, 20 engines), `NewIdea - Geminisomething.md` (562 lines, 20 engines, **truncated** — ends mid-sentence in §6; the promised ranking and roadmap were never delivered). Owner instruction: act as an independent scientific reviewer; verify claims, citations, mathematics; detect duplication and renamed algorithms; challenge every claimed proof; assess zero-start learning, feasibility, overlooked approaches; rank. **No engine was adopted and no proposal is treated as an approval.**
- **Deliverable:** `AXION-INDEPENDENT-REVIEW-2026-11-13.md` (~8.5k words). Evidence class **model-generated analysis** (`[J]`), not independent human review; ten external claims were checked against primary sources, the rest are marked unverified.
- **Verdict headline:** sixty engines, **zero demonstrated learning mechanisms**; the 60 collapse to **six families and ~nine distinct mechanisms**; ~75% are direct adaptations, several literally the same engine under two acronyms (carbon's Pure-Stitch ≈ Gemini's WS-Stitch; carbon's VSA-Resonator ≈ Gemini's HD-EDAS). **None of the three engages with this project's own negative results** (E2c/E2d: +0.0000 without the exhaustive composition pass; L1/L2: 1.000 architecture-forced; ADR-015). Two proposals (carbon ESSC, Gemini ABM) generate tasks **by construction from the solver's current library**, i.e. they are forcedness machines in the E2c sense. carbon's ESSC additionally rewards the curriculum for *slowness* (`log₂ T_solve` term), selecting search-hard but concept-shallow tasks.
- **Verified as correct** (10 checks, primary sources): Stitch 3–4 orders faster / 2 orders less memory (POPL 2023); E-Stitch exists (EGRAPHS 2026 **workshop**, not PLDI); BFF self-replicators in ~40% of runs within 16k epochs (arXiv:2406.19108); OOPS 30-disk Hanoi + ~1000× speedup (MLJ 54:211–254, 2004); TPG matches/exceeds DQN on three Atari games on CPU (IJCAI 2018); Tsetlin clause-indexing up to 15× (**classification**, not synthesis); DreamCoder rediscovers Newton/Coulomb (PLDI 2021; Phil. Trans. R. Soc. A 2023); AlphaDev sort-3/4/5 merged into LLVM libc++ (Nature 618:257–263 — Gemini said 3 and 5 only); Rice/Gödel/halting; carbon's BFF throughput claim (consistent with the reference implementation).
- **Found wrong:** Cassel et al. is **Formal Aspects of Computing 28(2):233–263 (2016)**, not JACM, and the O(kn²+n log m) bound carbon attaches to it is the **DFA/L\*** bound — register-automata learning has no such bound (SL^λ 2024 exists because of exactly this); Gemini's budget table is **internally inconsistent by 16×** ($10 row ⇒ $0.04/vCPU-hour; $100 row ⇒ $0.0025/core-hour) and both docs' $10–$1,000 tiers assume **paid cloud spot**, outside standing authorization.
- **Proof audit (11 results, 0 about an engine).** carbon Thm 1 is a counting fact mislabelled as an AIT lower bound, with a non-sequitur attached ("cumulative abstraction is mathematically mandatory" — false; a better prior escapes the same bound, which would equally refute the CEGIS engines in the same document). carbon Thm 2's parametrisation is self-contradictory (S=b^k with fixed b,k ⇒ S fixed) and its "polynomial" claim is false (S^{log_b M} = M^k). carbon Thm 4's premise (identifying the mid-state within W^m) carries all the cost; the worked example (W=16, m=3) is from the trivial regime; §2 and Thm 4 give incompatible cost formulas. carbon's OEQS soundness claim ("verified over symbolic intervals") is not achievable for a general DSL, and its own <1%-contamination acceptance criterion contradicts congruence closure (one unsound law propagates). Gemini Thm 1 is correct **only given an oracle** the engine replaces with a compression heuristic; it also equivocates between *program length* (what Levin search pays) and *conditional output complexity*. Gemini Thm 2's algebra is correct on a toy uniform-branching model and is then used to "explain" unmeasured real degradation. GPT's five results are all correct, standard, and correctly scoped.
- **Shared error, both carbon and Gemini (the consensus-is-not-evidence exemplar):** both claim `H(x) ⊕ H(y)` "isolates the transformation operator". It does not — XOR recovers a bound filler from a composite you built; it cannot invert a function, and the pair (x,y) carries no information distinguishing the infinitely many programs that agree on it. The machinery is a **kernel classifier over task features** replacing DreamCoder's *trained* recognition network with an untrained one; "1000× faster" is a claim about doing less work.
- **Prior art missed by all three:** QuickSpec (TAP 2010 / JFP 2017) — law conjecturing by testing; Ruler (OOPSLA 2021) — rewrite-rule inference via equality saturation; POWERPLAY (2011) — "simplest still unsolvable problem", the direct ancestor of ESSC / ABM-SP / POET-Code; Manna–Waldinger intermediate assertions for CEICA. None cited. Also refuted by inspection: Gemini's Operad-Synth premise (α-renaming tax) is already eliminated by the de Bruijn + hash-consing baseline it proposes to compare against.
- **Genuinely new, after scrutiny (3 candidates, ~1.5 survive):** (a) **EB-MDL eviction** — pricing library admission by branching cost plus non-monotonic backward ablation, against an append-only literature (DreamCoder/Stitch/Babble); modest, plausibly novel, cheap to test. (b) **learned intermediate-state ranking** (carbon CEICA / Gemini ET-CIB) — the only family that changes the search *exponent* rather than its constant, and the only learned object not already implied by the task grammar. (c) **GPT's proof-indexed repair algebra** — the most interesting *new thing to learn* (operators indexed by formal obligation, not code shape); GPT itself says novelty is unverified.
- **Ranking (reviewer judgement, criteria declared in the review §8.1):** 1 WS-Stitch+EB-MDL, 2 CEICA/ET-CIB, 3 GPT-E20, 4 library+e-graph as infrastructure, 5 ESSC/ABM, 6 GD-Archive, 7 formal cores, … 11 HDC (both), 15 exotic substrates. Weighting: discriminating power ×3 because this project's history is a sequence of results that failed that test.
- **Feasibility yardstick recorded:** ~10⁸ VM ops/s/core ⇒ one dedicated month on 8 cores ≈ 2.2×10¹⁴ ops; 2⁵⁰ evaluations ≈ 130 core-days, outside the envelope. Every "depth-12+ where enumeration solves 0%" claim sits at 10¹²–10¹⁵ per arm ⇒ one arm, one seed, no ablations at $0. Gemini's AXION-Omega ablation alone needs ≈108 core-hours before the composite runs.
- **Owner then instructed "then test it" (2026-11-13).** Under the standing bounded-experiment approval, an equal-information 2×2 probe was pre-registered and attempted (`review-probe/`): arms U (size-order), A (hand-coded, frozen weights), B (ridge on the same 6 features, trained only on its own solved shallower tasks), primary metric solve rate at a dev-selected budget. **All three pre-registered versions STOPPED at their own dev gates** — union solve rate 1.0 / 1.0 / 0.9 against the frozen `[0.15, 0.85]` band — so **no evaluation run occurred and no evaluation seed was ever generated**. Records: `output/probe-stopped.json`, `output/probe-v2-stopped.json`, `output/probe-v3-stopped.json`; write-up `review-probe/RESULTS-2X2-PROBE-2026-11-13.md`.
- **Diagnosis (instrument, not hypothesis):** (a) observational dedup collapses small DSLs (absorbing normalisers, then a small permutation subgroup) to 10²–10⁵ behaviours; (b) arm U was size-ordered, i.e. breadth-first, which is already near-optimal on size-stratified targets, so solve-rate-vs-budget is a **step function** with no smooth band; (c) solve rate is the wrong statistic at this scale — right-censored evaluations-to-solve is, with a **random-order** baseline, and ≥100 instances per arm. The v4 specification is recorded; it needs its own freeze and is **not authorized by this entry**. The third pre-registration pre-committed to "no fourth family" and that commitment was honoured.
- **Review corrected on its own claim:** the review's §10.1 called this measurement "cheap". That was too optimistic and is flagged in the review itself. The recommendation stands (the equal-information 2×2 is still the right next measurement); only its cost estimate was wrong. Nothing in the failed attempts bears on whether learned guidance can beat an equal-information hand-coded heuristic.
- **Claims made:** none about capability, novelty, efficiency, robustness, language, or frontier position, and none about any of the 60 engines. No threshold moved; no frozen artifact edited; no prior line reopened; **no engine adopted**. Evidence classes: review, ranking, and diagnosis are `[J]` model analysis; the three dev passes are `executed_locally_by_reviewer`; the probe outcome is `instrument_design_failure`.
- **Open items for the owner (no decision taken here):** whether to (i) record the review as an ADR (ADR-019 does so, as a record of the review, not an approval of anything), (ii) authorize a v4 instrument build as its own pre-registration, (iii) carry EB-MDL and/or learned intermediate-state ranking into the existing `axion-search` v0.2 harness as *candidate bias sources* once its fresh Stage-3 review passes, or (iv) treat the whole NewIdea set as closed.
- **Probe line outcome (v4, 2026-11-13, same session; owner instruction "what next? just do it").** v4 implemented the spec (random-order unguided arm, size-order reference, oracle ceiling, ~10⁶ nominal behaviour space, censored-cost reporting) under `review-probe/PREREG-2X2-PROBE-V4.md`. **One implementation defect found and fixed before any evaluation seed existed**: priorities were pushed un-negated into a min-heap, inverting every guided arm; the oracle ceiling exposed it (`s_O = 0.0` for an arm that knows the target). Corrected gate: **invalid** — size-order solve rate 0.833 / 0.833 / 1.000 at budgets 1,500 / 3,000 / 6,000 against a frozen ≤0.45 requirement; oracle 1.000. **No evaluation run; no evaluation seed consumed; no fifth family attempted** (pre-committed). Instrument characterisation (`diagnose_space.py`, dev seeds only, no hypothesis): 12 dev tasks of target size 4–8, all solved 12/12 by every ordering; median evals-to-solve **7 oracle / 157 size-order / 1,237 random**, max 3,264. **Finding:** at 10–25-primitive DSL scale with 3–10-node targets — the regime the library-learning literature occupies — size-ordered enumeration with observational dedup is near-exhaustive at ~10³ evaluations, so guidance effects are search-order *constants*, not reachable depth. This is consistent with E2d and is a caution for any "beats enumeration at depth 8" claim. A discriminating equal-information test needs minimal target size ≥12–14 and ~5×10⁸ evaluations (~1.5–5 h optimised): the review's "cheap" was wrong by 2–3 orders in evaluations, and the review has been corrected accordingly. Records: `review-probe/output/probe-v4-stopped.json` (pre-fix gate), `review-probe/output/diagnose-space.json`, `review-probe/RESULTS-2X2-PROBE-2026-11-13.md` §6, ADR-019 addendum. No claim for or against learned guidance; probe line closed for this session.
- **Acquisition-cost arithmetic over the existing L1/L2 payloads (2026-11-13; `[J]` derived arithmetic, no run, no threshold moved).** Note: `AXION-ACQUISITION-COST-NOTE-2026-11-13.md`. Family geometry confirmed from frozen sources (8 motifs, op1∈12, op2/op3∈6 first-arg-invertible ⇒ 1,769,472 task programs; 24×11 = 264 ops per full evaluation ⇒ full enumeration 4.67×10⁸ ops = **973× the 480,000 budget**, so the family is genuinely non-exhaustible by plain search). Per-arm means from the frozen payloads: C0 plain 471k–480k (0–2%), C1 480k (0%), C2 hand-coded 41,352 / 43,354.80 / 52,102.32 / 49,286.64, **C3 learned identical to C2 to the op in L1** (41,352 / 40,282.56 / 41,784.96) and **~5% more expensive than C2 in L2** (+3,668 / +2,508 / +2,202), C4 randomized tables 74,880 / 130,560 (0%). **New finding:** the learned arm's acquisition (3,000 training tasks × 480,000 op cap = 1.44×10⁹ ops/seed = 3,000 evaluation-task budgets) is charged to nothing in the reported comparison; per-task saving is 438,648 ops, so **break-even is ≈3,283 evaluation tasks** against **100 actually run per seed** ⇒ at 100 tasks the learned arm is **≈33× net-negative in counted ops**. L1/L2 therefore demonstrate acquisition-and-use of a per-operator inverse table, **not net benefit at the protocol's task count**. Caveats recorded: 1.44×10⁹ is an upper bound because **actual training ops are not recorded in the L1/L2 payloads** (reporting gap, consistent with the 2026-11-10 audit's missing filter diagnostics); using the plain-arm cap as its cost *understates* the saving, so the conclusion is conservative. Reporting fix proposed (schema addition only): record `train_ops_actual` per seed. Research consequence: the cheapest open question in the record is now "can the table be acquired for less than 3,000 × 480,000 ops at equal solve rate?" — measurable on the existing family with the existing harness, and exactly what a library-pricing mechanism would have to show. No claim about forcedness, capability, novelty, or the correctness of L1/L2 (ADR-013/014/015 stand unchanged).
