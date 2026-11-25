# AXION — Next-Generation Engine: Phase-0 Research & Pre-Registration Plan (v1.0)

**Date:** 2026-11-09 (Asia/Bangkok).  
**Status:** final synthesis of four research subagent reports (mechanism literature, evaluation protocol, candidate architectures, adversarial red-team). **No compute has been executed for the original v1.0 plan and no run is authorized by it.** The original planned experiments are `not_run`. **Update 2026-11-10:** Parts 11–18 record separately authorized executed gates and runs plus an independent-review correction; Part 18 is the authoritative claim boundary. **Repository handoff (2026-11-10):** the full local snapshot is committed at `5b42abd`, with subsequent handoff commits; the owner publishes to `origin/main` as they choose (verify the current remote with `git ls-remote`; local commits may be unpushed).  
**Owner request:** plan toward a self-learning system that can honestly be argued “better than current models (Claude/ChatGPT)”.  
**Honest framing of this document:** a plan cannot establish superiority. What follows is the strongest defensible version — a pre-registered, compute-matched, verifiable research program that could, if it passes, support a *narrow, benchmark-specific* Pareto claim; it cannot support “better overall than Claude/ChatGPT”. A frontier-model comparison arm is not runnable under the current no-spend/no-API rule and is therefore `not_run`; any frontal claim is explicitly deferred until the owner authorizes a pinned, budgeted evaluation.

---

## Part 0 — Claim discipline (read this before anything else)

**Not claimable — now or from any plan:**
- General intelligence, language ability, open-ended capability, or overall superiority to frontier models.
- Frontier compute-efficiency: pretraining FLOPs are undisclosed and API price ≠ physical cost; only inference tokens/$ are observable.
- Novelty, efficiency, or “better” without a narrow definition, matched budgets, and evidence.

**Why general superiority is arithmetically dead:** frontier pretraining runs are ~10²⁵ FLOPs on internet-scale corpora; one CPU-year at ~30–50 GFLOPS is ~10¹⁸–10¹⁹ FLOPs — 6–7 orders of magnitude, before the data gap and the human-authored-data constraint. Evaluation breadth is the second wall: “better than Claude/ChatGPT” would require the same suites under the same harness, which cannot run here.

**The only defensible target (adopted):**
> On a private, human-authored, machine-verifiable *procedural* task suite, a from-scratch AXION engine achieves a **better sample-efficiency / solve-rate Pareto point at a declared, matched budget** than named baselines (exact/bounded solver, random search, matched scratch neural models, and ablations), measured on **held-out generative programs** with sealed-test hashes committed before the run.

**What this means for the owner’s question:** under the no-spend rule we can measure AXION against scratch and exact baselines only. A true “vs Claude/ChatGPT” statement requires (i) the owner to authorize a pinned model version, token/cost cap, and prompt protocol, and (ii) the AXION result to first clear the local pre-registered gates. Until then the frontier arm is `not_run` and no frontal advantage may be claimed.

**Evidence rules:** pre-register claim, endpoint, splits, baselines, compute ledger, seeds, thresholds, analysis, and falsifier; no post-hoc threshold movement; one sealed-test opening; all seeds and prompt orders reported; evidence classes kept separate (owner instruction, verified local execution, paper claim, agent inference).

---

## Part 1 — Lessons the next candidate must inherit (AXION history)

- **KRΔ:** a learned-looking task had an exact dictionary/rule solution. *Always implement the trivial baseline; a lookup-solvable task teaches nothing.*
- **VPR:** a bounded exact enumerator matched the learned controller at ~1/6 the cost. *The exact solver is a mandatory cost-control, not decoration; if it wins, the task is inadmissible.*
- **BSRN (retired 2026-11-09):** capability passed every accuracy/margin/oracle gate (0.9095 vs 0.3512; within 0.09 of the exact oracle), but exact primitive recovery was 14/18 slots, so frozen C5/H5 failed → protocol FAIL. *Lessons: capability and mechanism-interpretation can dissociate; the exact solver scored 1.0000 cheaply; 3-seed screens are weak; benchmark identifiability must be designed in. Red-team warning: BSRN’s headline margin may partly be a capacity artifact of the additive baseline — successors need matched-capacity baselines and a representability analysis, or must drop the margin claim.*
- **Cross-cutting:** score executable behavior on fresh randomized instances, never weight/table identity; count measured operations and wall time, not steps; human-authored DSL/generator/verifier with recorded seeds.

---

## Part 2 — Constraints and feasibility envelope

- Random init, trained from scratch; no pretrained foundation weights, no distillation, no teacher answers/external assistant APIs counted as capability.
- No paid compute/APIs/cloud; CPU-only; no data acquisition/upload; synthetic or human-authored procedurally specified data.
- Network-free, time-capped, isolated-output runs that do not auto-scale; every run needs explicit owner authorization naming interpreter, cap, output dir, and stop conditions.
- **Envelope implication:** the contribution must be in the *learning loop*, not parameter count. A designed system can only be a narrow vehicle for a compute-to-capability question.

---

## Part 3 — Research synthesis

*Evidence labels: P = paper claim, R = replicated/open-source reproduction, I = inference, X = excluded by AXION constraints.*

### 3.1 Mechanism families (survey)

- **Fast weights / test-time training / meta-learning** ([MAML](https://arxiv.org/abs/1703.03400), [TTT](https://arxiv.org/abs/1909.13231), [Titans](https://arxiv.org/abs/2501.00663), [SRWM](https://arxiv.org/abs/2202.05780)) [P]: adaptation evidence, but headline results use pretrained/GPU-scale models [I]; drift without external signal; [EWC](https://www.pnas.org/doi/10.1073/pnas.1611835114) fails without task identity, replay is the robust retention mechanism [P]. Overlaps KRΔ/BSRN.
- **Memory-augmented** ([NTM](https://arxiv.org/abs/1410.5401), [DNC](https://www.nature.com/articles/nature20101)) [P]: synthetic recall demos, unstable training/addressing collapse, no self-improvement story [I]. Overlaps KRΔ.
- **Modular / skill libraries** (progressive nets, [NPI](https://arxiv.org/abs/1511.06279), [option-critic](https://arxiv.org/abs/1609.05140), routing/MoE) [P]: transfer/forgetting evidence, not self-improvement; routing collapse and negative transfer. **BSRN is this family and failed its screen.**
- **Program induction + library learning** ([DreamCoder](https://arxiv.org/abs/2006.08381), [Stitch](https://arxiv.org/abs/2211.16605)) [P/R]: DreamCoder’s wake–sleep grows abstractions and trains neural search guidance on self-solved tasks; Stitch makes library learning 3–4 orders faster; CPU-feasible at toy DSL scale [I]. Failures: exact enumeration can dominate (VPR), DSL leakage, compression ≠ capability.
- **Self-generated curricula / self-play** ([POET](https://arxiv.org/abs/1901.01753), [PAIRED/UED](https://arxiv.org/abs/2012.02096), [PLR](https://arxiv.org/abs/2010.03934), [AlphaZero](https://arxiv.org/abs/1712.01815)/[AlphaGo Zero](https://www.nature.com/articles/nature24270), [KataGo](https://arxiv.org/abs/1902.10565)) [P/R]: AlphaZero/AlphaGo Zero are the cleanest tabula-rasa self-improvement evidence but GPU/TPU-scale (KataGo: 19 days, <30 GPUs); curriculum drift, unsolvable tasks, self-play cycling; search may do the work.
- **World models** ([Ha & Schmidhuber](https://arxiv.org/abs/1803.10122), [DreamerV3](https://arxiv.org/abs/2301.04104)) [P]: powerful, GPU-scale, reward-dependent; an amplifier, not a self-improvement mechanism [I].
- **Neurosymbolic / verifier-grounded** ([DeepProbLog](https://arxiv.org/abs/1805.10872), [Scallop](https://arxiv.org/abs/2304.04812)) [P]: clean exact signals; mostly supervised, scaling/brittleness concerns [I].
- **Self-training / self-rewarding LMs** ([STaR](https://arxiv.org/abs/2203.14465), [Self-Rewarding](https://arxiv.org/abs/2401.10020)) [P]: need a pretrained LM [X]; sharpening cannot add information without coverage/exploration [P]; collapse risk [P, contested]. **Excluded as substrate.**

### 3.2 Feasibility triage

**Include:** small-game self-play/expert iteration; program induction + library learning on a hand-authored DSL; UED/PAIRED-lite + replay; small world models/memories/fast-weight modules as components.  
**Exclude:** LLM self-training/self-rewarding; full AlphaZero/MuZero/XLand/POET/DreamerV3-Minecraft; LLM-based library learning (LILO/Voyager); AlphaGeometry; retrieval/memorizing transformers — pretrained dependence and/or internet-scale compute/data.

### 3.3 What counts as self-improvement

Only loops where the system generates the signal and a **fixed verifier** scores it qualify [I]. AlphaZero/AlphaGo Zero is the cleanest tabula-rasa case, with open-source replications [R]. DreamCoder library transfer is a paper claim [P]; Stitch reproduces compression, not the full loop. EWC fails class-incremental; replay is the robust retention mechanism [P/R]. Titans/TTT/SRWM show adaptation, not from-scratch self-improvement. Continual learning improves retention from external data — not self-improvement.

### 3.4 Ranked shortlist

1. **Verifier-grounded self-play + expert iteration** — only family with end-to-end from-scratch self-improvement evidence; risks: CPU sample cost, self-play stability, proving learning beats search, narrow skill; kill risk: exact solver dominates.
2. **Program induction + library learning** (DreamCoder/Stitch-lite) — CPU-native, explicit reusable skills, exact verifier, changes its own hypothesis language; risks: enumeration, DSL leakage, search cost, neural-guidance ablation.
3. **Self-generated curricula + replay** (PAIRED/PLR-lite) — directly self-directed; replay best-supported; risks: curriculum drift, generator-specific gains, reward hacking.

Fast weights/TTT, world models, memory are **components**; modular routing (BSRN’s family) failed at toy scale. Feasible core = **search + exact verifier + reusable abstractions + replay + a small learned heuristic** — not a new LLM. Two ways it dies: the task is too easy (exact solver wins) or search, not learning, produces the gains.

### 3.5 Adversarial review (red-team)

- **Steelman:** defensible “better” is scoped and machine-verifiable; strongest honest claim is “amortized inference over a combinatorial space too large to enumerate but structured enough to learn”. Real niches: exactness where LLMs are probabilistic (competitor = a short program), sample efficiency where exact search is intractable, continual adaptation with measured retention, on-device cost.
- **Pre-mortem:** renamed known method; benchmark encodes the answer; capability/mechanism metric dissociation then post-hoc redefinition; trivial exact solution dominates; unmatched budgets sold as parity; V=8 toy win with “scale later”; synthetic circularity (generator = hypothesis); underpowered statistics; scope creep; **planning theater** (elegant protocol never run).
- **Mechanism attacks:** skill libraries (option collapse; meta-learning gains mostly feature reuse; composition compounds errors); program induction (hand-built DSLs, costly search; enumerators beat VPR); self-play/curricula (need perfect simulator; curriculum gains may be limited-compute artifacts; plasticity decay); world models (rollout error; no language/reasoning evidence); continual learning (forgetting baseline; replay costs).
- **Required evidence bar:** pre-registration; exact + information-matched + parameter-matched controls; count FLOPs/wall for train+search+inference; iso-capability curves; ≥10 seeds or power calc; clustered bootstrap; construct-valid mechanism metric; stress longer compositions/larger alphabets/relabeling; independent reimplementation from protocol + artifact release; frontier comparison only on the narrow property, same test/hardware/date; red-team the generator.

---

## Part 4 — Candidate designs generated by the architecture review

| Design | Mechanism | Data | Verification | Compute | Key risk | Kill test |
|---|---|---|---|---|---|---|
| **D1 Library-growing search (LGS)** | policy proposes DSL programs from I/O examples; expert iteration; MDL compression adds macros | human-authored DSL generator; self-solved programs | interpreter on fresh probes | 1–4 CPU-h/seed (engine); ~2 d to gate | enumeration wins | 200 fresh depth-6 tasks: LGS ≥70%, enumerator <40% |
| **D2 Streaming modular skill engine (Mosaic)** | 16-skill bank + controller; per-task adapts ≤256 params; masks protect retention; no replay | generator compositions | execute on 64 fresh inputs | 10–20 CPU-min/seed | joint training matches | 40-task stream: within 3 pts of joint, +20 vs sequential |
| **D3 Amortized world-model planner (Atlas)** | learned model + value; MCTS/CEM planning; self-play improves model/value | self-generated interaction | true simulator | 1–4 CPU-h/seed; 8–10 d | tabular + BFS wins | 30 held-out worlds: ≥70% vs tabular ≤40% |

**Ranking (information gain per effort):** D1 first (cheapest decisive kill, cleanest abstraction test, baseline gate runs *before* the engine exists); D2 second (closest to AXION’s reuse thesis but engine must exist before it can be killed and joint training is a strong baseline); D3 last (most expensive, noisiest, heaviest prior-art overlap).

**Selected: D1 — AXION-LGS** (also the literature survey’s recommendation for a first CPU experiment).

---

## Part 5 — Selected system hypothesis: AXION-LGS

**One-sentence hypothesis:** a small learned program-proposal policy plus a persistent, execution-verified macro library, trained by expert iteration on its own verified solutions, can solve fresh compositional program-induction tasks with fewer verifier calls than random/bounded enumeration and scratch sequence models — and the macro library is necessary for that gain.

**Deliberate non-claims:** this is not novel (closest systems: DreamCoder, BUSTLE, CrossBeam, STOKE, expert iteration); it is a controlled vehicle for a compute-to-capability question. It is not a language model, not an assistant, and not evidence about general intelligence.

### 5.1 Domain (must satisfy G0 before any engine work)

- Human-authored DSL (~12 primitives) over small data structures; programs ≤16 nodes; target composition depth 6; tasks are **(6 input/output examples → find a program consistent with them)**.
- Verifier: source-level interpreter; candidate must match all 6 examples **and 4 fresh probes** drawn from the generator’s semantics.
- Generator: human-authored knob space (depth, primitive subset, input size, constructor arity); **held-out slices are generative**: unseen primitive combinations/depths, never instance splits. All generator seeds and code hashed in the pre-registration.
- Admissibility requires: bounded bottom-up enumeration (equivalence-canonicalized) solves **<40%** of 200 fresh depth-6 tasks within a fixed node/time cap, and uniform random search **<20%**. If enumeration ≥40%, increase depth/primitive space or kill the suite (VPR lesson). This gate runs **before** the engine is built.

### 5.2 Learning loop

1. **Policy:** 200k–1M-parameter program-proposal model (sequence/grammar decoder) over the author’s DSL; inputs are I/O examples; no pretrained weights.
2. **Solve:** sample programs from the policy; interpreter verifies; keep first correct (or best-scoring) program.
3. **Expert iteration:** fine-tune the policy on its own verified solutions; count all verifier calls and wall time.
4. **Consolidate (library):** frequent/reusable subtrees are canonicalized and added as new DSL macros under an MDL criterion; macros are single tokens and are **execution-verified**; library grows only from verified programs.
5. **Curriculum:** sample tasks with a target success band (≈0.2–0.7) plus primitive-pair coverage; reject tasks that random search solves >50% at 100 calls or that enumeration solves within <10⁴ nodes; no human task list is supplied to the model.
6. **Self-generated signal only:** the system’s training labels are its own verified solutions; no teacher, no external API, no unverified pseudolabels.

### 5.3 Compute envelope and implementation size

- Engine: 1–4 CPU-hours/seed, 200 tasks/round, ≤2×10⁴ verifier calls/task, 12-primitive DSL, ≤16-node programs, target depth 6. Pure Python/numpy; no GPU; no external dependencies beyond numpy.
- Implementation estimate: DSL/generator/interpreter + four baselines ≈ 2 days; policy + expert iteration + library ≈ 3–5 days. Every stage separately authorized before execution.

### 5.4 What would count as the narrow advantage

At the frozen kill test (200 fresh depth-6 tasks, seeds per protocol): LGS solve rate ≥70% with bounded enumeration <40% and random search <20%; median score ≥1.1× symbolic oracle (as a performance anchor where computable) and ≤1/10 of random search’s verifier calls; **no-library and no-policy ablations lose ≥15 points** (learning-vs-search evidence); results hold under a pre-registered depth/primitive shift. Any of these failing kills the design — no threshold movement.

---

## Part 6 — Evaluation protocol (AXION-T1, adapted to LGS)

- **Splits:** families/tiers defined by *generative structure* (held-out primitive combinations, depths, symbol maps); dev/val/sealed-test; sealed-test hash committed before the run. Sealed test opened once.
- **Seeds:** pre-registered power calculation; **≥10 seeds for any “better” claim**; a 3-seed gate is labelled *screening-only* and requires replication.
- **Caps:** declared CPU-hours/seed and verifier-call caps; no frontier model anywhere in AXION’s loop.
- **Baselines:** uniform random search; nearest-neighbour / memoriser; hand rule (if one exists); bounded equivalence-canonicalized enumeration (cost-compared control + ceiling estimate); symbolic oracle where computable; scratch sequence model matched on parameters and counted FLOPs; ablated AXION (no library, no curriculum, no learned policy). **Frontier in-context arm: `not_run`** under the no-spend/no-API rule — deferred until the owner authorizes a pinned model, token cap, and cost envelope.
- **Primary metric:** sealed-test solve rate with paired bootstrap CI. **Secondary:** verifier calls/time-to-solution, sample-efficiency AUC, depth extrapolation, library-transfer score, learning-vs-search ablation, isomorphism gap (renamed symbols).
- **Frozen gates:** G0 admissibility; G1 validity (oracle/anchor high, memoriser low); G2 capability vs scratch baseline with CI excluding 0; G3 depth/extrapolation floor; G4 budget; G5 learning-vs-search ablation; G6 honesty (one test opening, all seeds, no threshold movement). PASS only if all hold; otherwise HOLD/FAIL with no rescale.
- **Analysis:** paired bootstrap/Wilcoxon, Nadeau–Bengio correction, Holm across families, effect sizes, distributions not means.
- **Meaningless-result modes pre-empted:** generator leakage/test tuning; matched-step illusion; post-hoc family selection; pass@k inflation; seed shopping; threshold drift; floor/ceiling; verifier exploitation (predict the verifier instead of solving).

---

## Part 7 — Falsification gates and kill criteria (pre-register before any code run)

**Gates:** G0 admissibility (enumeration <40%, random <20% of fresh depth-6 tasks); G1 validity (bounded solver/ceiling sane, memoriser low); G2 capability vs matched scratch + ablations; G3 depth/primitive-shift floor; G4 budget; G5 learning-vs-search ablation; G6 honesty/parity.

**Kill criteria:**
- **K1:** exact/bounded solver or a hand rule matches at lower measured cost → “learning necessary” dies.
- **K2:** any information/compute/parameter-matched baseline within the pre-declared equivalence margin → mechanism claim dies.
- **K3:** advantage disappears under ≥2 of 3 pre-registered shifts (deeper compositions, larger primitive set, relabeling/unseen compositions) → generality dies.
- **K4:** fewer seeds than pre-registered pass, clustered CI includes null, or effect < minimum meaningful → FAIL, no rescale, no threshold movement.
- **K5:** capability passes but mechanism/ablation fails → explanation unsupported; publish negative.
- **K6:** advantage requires hand-supplied structure the baseline lacks → supervision, not learning.
- **K7:** cost/time cap exceeded → stop.
- **K8:** single-run/unreplicated past deadline → “exploratory” forever.
- **K9:** success requires violating a project principle → premise fails at that scale.
- **K10:** after three pre-registered screens with no independently replicated pass → stop the engine search or narrow to a tool niche.

---

## Part 8 — Phased plan (each compute step needs separate owner authorization)

- **Phase 0a — Build (no compute; ~2 days work):** human-authored DSL/generator/interpreter + four baselines (enumeration, random, nearest-neighbour, hand rule) + hashed pre-registration document with AXION-T1 metrics/gates/seeds/caps. Writing code does not authorize execution.
- **Phase 0b — Admissibility gate (authorization needed):** run G0 on 200 fresh depth-6 tasks × 3 seeds; proceed only if enumeration <40% and random <20%; otherwise redesign the domain or stop (cheap, decisive kill).
- **Phase 1 — Engine build (no run authorization needed for writing):** policy + expert iteration + macro library, ablations wired, unit checks only.
- **Phase 2 — Bounded screening run (authorization needed):** frozen kill test on the sealed test, 3 seeds labelled screening-only, full budget ledger; report all seeds/ablations.
- **Phase 3 — Replication (authorization needed):** ≥10 seeds or power calculation on fresh seeds/hardware. Only then may a *narrow, benchmark-specific* better-than-baselines claim be drafted.
- **Phase 4 — Frontier comparison (separate, explicit authorization + budget):** pinned model version, token/cost cap, prompt protocol; the only path to any “better than Claude/ChatGPT” sentence — and even then scoped to this suite/budget.

---

## Part 9 — Open questions / risks

1. Will G0 pass at depth 6 (enumeration intractable but DSL small enough to implement)? If not, depth/primitive space must increase and implementation cost grows.
2. Does expert iteration beat plain search on CPU at this scale, or does search alone suffice? (G5 is the key discriminator.)
3. Does the macro library transfer beyond the generator knobs it was grown on? (depth/primitive shifts are the real test.)
4. Small learned proposal models can collapse or overfit the generator; mitigation: held-out generative slices, all seeds reported.
5. Compute honesty: count verifier calls, interpreter operations, wall time, and CPU-hours; never report steps as compute.
6. The frontier arm remains `not_run`; no frontal claim until separately funded/authorized.
7. Novelty: none claimed; the contribution would be empirical and narrow, and only if independently replicated.

---

## Part 10 — Recommendation and immediate next action

**Recommendation:** proceed with **AXION-LGS** and its protocol, in the order above. The first concrete deliverable is *not* an engine: it is the Phase-0a build (DSL/generator/interpreter + four baselines + hashed pre-registration), which itself decides whether the domain is admissible. If the domain fails G0, the plan dies cheaply and honestly — which is the point.

**Immediate next action (no compute):** implement Phase 0a and prepare a single authorization request for the Phase-0b admissibility gate (interpreter, hard CPU cap, output dir, stop conditions). No prototype/benchmark run of any kind is authorized by this document.

---

## Part 11 — Executed results and revision (2026-11-09)

This plan is no longer purely prospective; two pre-registered runs have executed. Neither authorizes a capability or frontier claim.

### 11.1 G0 admissibility gate (executed)

- **Run 1 (v1.0) — INCONCLUSIVE, no decision.** All 600 tasks completed (pooled enumeration 0.192, random 0.113, trivial 0.057), but the harness sanity tier failed because of two harness bugs (D1 enumeration never checked leaf targets; D2 hand rule omitted three of four leaf pairings). Report: `phase0-output/phase0-gate-20261109T133555Z.json`.
- **Run 2 (v1.1) — PASS.** Harness fixes only; thresholds/seeds/budgets unchanged; trivial baseline strengthened (conservative). Pooled enumeration **0.227** (limit 0.40), worst seed 0.260 (limit 0.50), random 0.113 (limit 0.20), trivial 0.080 (limit 0.20); sanity 30/30; 600/600 tasks. Report: `phase0-output/phase0-gate-20261109T134129Z.json`. Decision: **domain admissible**.

### 11.2 E1 lightweight LGS screen (executed) — FAIL

Pre-registered hypothesis: learned operator-order prior + macro library extracted from self-solved tasks improves bounded-search solve rate on fresh depth-target tasks at equal counted budget.

- 3 seeds × 200 fresh eval tasks × 4 conditions; 20,000 created-node budget; code hashes matched the freeze; harness sanity 10/10; 47.1 s.
- Pooled solve rates: **C0 plain 0.2150, C1 prior-only 0.2150, C2 macros-only 0.2167, C3 prior+macros 0.2167.**
- C3−C0 = **+0.0017**, below the pre-registered +0.03 FAIL cutoff → **E1 FAIL**. Thresholds were not moved.
- Report: `phase1-output/phase1-e1-20261109T134506Z.json`; pre-registration/hashes: `axion-lgs/PHASE1-SCREEN-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase1.json`.

### 11.3 Diagnosis and revision

The random depth-6 program family is hard for bounded search **but provides little learnable/reusable structure**: same-difficulty training tasks are only ~24% solvable, self-solved programs share few transferable patterns, extracted macros rarely recur in fresh random targets, and operator ordering cannot overcome the behavior-space explosion within budget. G0 tested *hardness*, not *learnability* — a design gap.

**Revised direction (proposed; no run yet):** redesign the task family so that a hidden set of **structured, reusable sub-skills** is shared across tasks (e.g., programs composed from latent primitives/templates with held-out combinations). Then pre-register a new gate **G0b = hardness AND learnability** (bounded search still weak, but self-solved training data must demonstrably improve a held-out signal), followed by a new engine screen E2. Per the pre-registered ladder, a second consecutive failure of this design line triggers the stop/pivot rule (K10). No thresholds may be moved; all future runs need a fresh pre-registration and explicit owner authorization.

---

## Part 12 — Executed E2 and replication (2026-11-09)

After the E1 negative result, the task family was redesigned around a reusable-skill hypothesis and pre-registered as G0b + E2.

- **Family:** 8 human-authored, non-degenerate size-2 motifs; training tasks are self-solved *isolated* motifs (24 examples); eval tasks are held-out motif-**pair** compositions (5 internal nodes, 24 examples); equal 20,000-created-node budget; seeds 9001–9003.
- **G0b (hardness + learnability): PASS** — plain bounded search on 600 eval tasks 0.275 ≤ 0.50; oracle-motif-library ceiling 1.000 ≥ 0.80.
- **E2: PASS** — C0 plain 0.275, C1 prior-only 0.275, C2 macros-only 1.000, C3 prior+macros 1.000; gain +0.725. Every seed recovered all 8 motif functions from its own self-solved training tasks.
- **E2b replication (seeds 9101–9103): PASS** — C0 0.300, C1 0.300, C2 1.000, C3 1.000; gain +0.700. Same code/hashes, fresh seeds.
- **What it means (narrow):** within a curated synthetic family, a verifier-grounded self-teaching loop can harvest reusable macros from easy self-solved tasks and recombine them on held-out compositions at equal search budget. The learned macro/reuse library drives the gain; the operator-order prior alone has no effect.
- **What it does not mean:** no general capability, novelty, efficiency, or frontier claim; the motif library and isolating curriculum are human-designed (the system does not discover motifs from uncurated data); single machine, invoker-run, not independently reviewed, runtime unmonitored.
- **Next:** designated independent review/replication; optionally pre-register a harder transfer test (motifs learned from composed tasks / held-out motif sets). No scaling, no threshold movement, no further run without a new pre-registration.

Executed runs are `not_run` for every unexecuted condition (frontier comparison, other families, holdout variants); only the above reports count as executed evidence.

---

## Part 13 — Independent-context audit and the composition-only test (2026-11-10)

This part revises Part 12's interpretation. No claim is upgraded; one is materially narrowed.

### 13.1 Independent-context audit of E2/E2b

Three fresh-context reviewers audited the frozen E2/E2b artifacts in parallel (read-only validity audit, read-only freeze/metrics audit, isolated same-machine re-execution). This is independent-context model review plus re-execution — **not** the designated external/human independent review. Record: `axion-lgs/INDEPENDENT-AUDIT-2026-11-10.md`.

- **Verdicts:** freeze/metrics **FREEZE-VALID** (hash chain, thresholds, decision arithmetic, budgets, report integrity reproduce); validity **VALID-WITH-CONCERNS** (no leakage/oracle/eval-on-train/metric artifact); re-execution **REPRODUCED-WITH-DIVERGENCE** (E2b exact 158/158 payload fields; E2 157/158 — one load-sensitive `mean_nodes` cell).
- **The claim narrows to a mechanism demonstration.** Once the library recovers all 8 motif functions (near-deterministic under the isolated-motif curriculum), the engine's reuse pass composes atom pairs — exactly the eval grammar `op(motif_i, motif_j)` — so C2 = C3 = 1.000 is structurally forced for any seed. E2b therefore cannot fail and adds little statistical information. The "C3 ≥ oracle−0.15" clause is vacuous (oracle ceiling forced to 1.000). The E2 pre-registration was frozen after a dev smoke on the same confirmatory seeds (partially observed pre-freeze; disclosed in PHASE2 §10).
- **Evidence-quality findings:** the E2b report does not self-attest its replication runner/pre-registration/manifest (the harness hardcodes E2 paths; `manifest-phase2b.json` binds it externally); `config.family.example_count` is misreported as 10 vs 24 (metadata-only); `mean_nodes` is load-sensitive because the 2.0 s/task cap overlaps the node budget; eval tasks are drawn with replacement (effective precision lower than nominal).
- **Consequence:** E2/E2b may be cited only as a narrow mechanism demonstration under a human-designed isolating curriculum. Not uncertainty-bearing transfer, not an informative oracle gap, not evidence about uncurated discovery, general capability, efficiency, or frontiers.

### 13.2 E2c — composition-only curriculum transfer test: HOLD

The audit's prescribed discriminating direction: remove the isolating curriculum. Frozen files: `axion-lgs/PHASE2C-PRE-REGISTRATION.md` + `phase2c_config.py` + `phase2c_experiment.py` + `manifest-phase2c.json`; frozen E2 files untouched; fresh seeds 9201–9203; training = 200 composed TRAIN-pair tasks/seed only; eval = 200 held-out-pair tasks/seed; otherwise identical to E2; runtime freeze check passed; 358.6 s.

- **G0b: PASS** (plain 0.290 ≤ 0.50; oracle ceiling 1.000 ≥ 0.80).
- **E2c: HOLD** — C0 0.290, C1 0.290, C2 0.3767, C3 0.3767; gain **+0.0867** (PASS ≥ +0.15, FAIL ≤ +0.05). Per-seed C3 0.345 / 0.345 / 0.440.
- **Diagnostic:** only **4/8** motif functions were recovered pooled ({1,4,5,7}); every learned macro was a true motif function. Composition-only training solved 84 / 93 / 111 of 200 train tasks but exposed only a subset of sub-skills. Bottleneck = **acquisition from composed tasks**, not reuse.
- **Interpretation:** no claim (pre-registered HOLD band). Removing the isolating curriculum was insufficient to bootstrap the full library in this family; E2's 8/8 recovery depends on the human-designed easy curriculum — the curriculum is **partially load-bearing**. E2c is discriminating in a way E2 was not: its outcome was not forced.
- Report: `phase2c-output/phase2c-g0b-e2c-20261110T001258Z.json`; ADR-010 in `axion-engine-next/decision.md`.

### 13.3 Revised state of the LGS line

- **Established (narrow):** bounded verifier-grounded self-teaching can recover human-authored reusable sub-skills it solves itself, and recombine recovered ones on held-out compositions; the operator-order prior never helps; composition-only self-training recovers only part of the library.
- **Not established:** uncertainty-bearing transfer, uncurated discovery, robustness, informative oracle gap, efficiency, novelty, general capability, any frontier/assistant comparison. External/human independent review absent; runtime unmonitored; single machine; invoker-run; uncommitted.
- **Next run (if any) must:** pre-register before any dev smoke on its confirmatory seeds, evaluate outside the reuse pass's exact hypothesis class (deeper/other compositions, held-out motif sets, or reuse-pass ablation), and keep the no-spend/no-API rule. No scaling, no threshold movement, no HOLD-to-PASS reclassification.
- **The original objective is unchanged and unmet:** no evidence supports "better than Claude/ChatGPT"; that arm remains `not_run`.

---

## Part 14 — E2d reuse-pass ablation and K10 (2026-11-10)

This part closes the loop on the audit's critique. It stops the LGS engine-search line by the plan's own kill rule; no claim is added.

### 14.1 The ablation

The 2026-11-10 audit showed E2's 1.000 is forced by the engine's reuse pass (exhaustive atom-pair composition = the eval grammar). E2d therefore kept E2's training (isolated-motif curriculum, frozen engine, 8/8 motif recovery every seed) and evaluated with the **reuse pass disabled** for the test conditions, at the same 20,000-node/2.0 s budget, on fresh seeds 9301–9303. New frozen files only; pre-registration and manifest frozen before the confirmatory run; dev smoke on disjoint seeds 8301–8303; runtime freeze check 9/9; 314.4 s. Setup sanity (8/8 coverage, reference ≥ 0.80, ablation-vs-frozen equivalence on a 20-task probe) all passed.

### 14.2 Result

| Condition (reuse pass OFF unless noted) | Pooled solve rate |
|---|---|
| C0 plain | 0.3233 |
| C1 learned operator prior | 0.3233 |
| C2 learned macros (primary) | 0.3233 |
| C3 learned prior + macros | 0.3233 |
| C4 reference: learned macros, reuse ON | **1.0000** |

- **Guidance gain C2−C0 = +0.0000** → frozen decision **`reuse_composition_only`**.
- Reuse-pass contribution (C4−C2) = **+0.6767**.
- Outcome attribution: the 8 learned macro atoms reclassified 30 of 194 no-reuse solves from enum-found to atom-found but added zero net solves; the operator prior changed nothing.
- G0b passed (plain 0.3233; oracle ceiling 1.000). Per-seed no-reuse rates were identically flat.

### 14.3 What this means, and K10

- The LGS hypothesis that learned abstractions/priors **guide** bounded search fails on the structured family, as it already failed on the random family in E1. E2's entire effect is the composition table built by the reuse pass from the recovered library. The learning contribution is limited to **library acquisition** from a human-designed isolating curriculum.
- Across the pre-registered screens there is **no independently replicated discriminating pass**: E1 FAIL; E2 PASS but forced and narrowed by audit; E2b same-machine deterministic and uninformative; E2c HOLD; E2d FAIL. This meets the plan's **K10** stop/pivot rule ("after three pre-registered screens with no independently replicated pass → stop the engine search or narrow to a tool niche").
- **Recommendation:** stop the LGS engine-search line (or narrow it to a documented mechanism niche) pending an explicit owner decision. No further LGS run; no threshold movement; no scaling; no reclassification of HOLD/FAIL as PASS.
- **What survives as narrow, honest knowledge:** (i) a bounded verifier-grounded loop can recover the human-authored reusable sub-skills it trains on when a curriculum isolates them; (ii) recovered motifs enable an exhaustive composition lookup that solves exactly that composition class; (iii) composition-only training recovers only a subset (4/8, E2c); (iv) without the composition lookup, learned abstractions add no measurable search guidance (E2d); (v) the operator-order prior never helped in any screen.
- **What remains unmet:** the project's stated ambition (a from-scratch system that learns and reuses capabilities better than frontier assistants) has no supporting evidence under the no-spend/no-API rule; that comparison arm remains `not_run`. Any continuation needs a different mechanism hypothesis, a new pre-registration frozen before any confirmatory-seed dev smoke, and separate owner authorization.

### 14.4 Evidence

`phase2d-output/phase2d-g0b-e2d-20261110T003543Z.json` (confirmatory), `phase2d-output/phase2d-dev-20261110T003447Z.json` (dev, disjoint seeds), `axion-lgs/PHASE2D-PRE-REGISTRATION.md`, `axion-lgs/manifest-phase2d.json`, `axion-engine-next/decision.md` ADR-011, project context §27.

---

## Part 15 — New line: deep-composition admissibility gate (G0c, 2026-11-10)

After E2d closed the original LGS mechanism (Part 14), a new line was opened with the audit-prescribed design: build a family where brute-force composition cannot help, before testing learned guidance.

- **Family:** human-authored depth-3 motif chains `T = op3(op2(op1(motif_i, motif_j), motif_k), motif_l)` (11 nodes, depth 5, 24 examples); `op2`/`op3` restricted to six first-argument-invertible DSL ops; frozen DSL/motif library imported read-only from `axion-lgs/`; equal budget 480,000 elementary ops/task; 2.0 s/task; fresh seeds.
- **G0c-v1 (seeds 9401–9403): FAILED.** plain 0.0467 ✅, planner 1.0000 ✅, brute lookup 0.1233 ❌. Declared diagnosis: all brute solves were true full-domain degeneracies (target function equal to a size-5/8 program) caused by repeated/cancelling adjacent motifs — a generator defect, not E2d-style forcedness.
- **G0c-v2 (fresh seeds 9501–9503): PASSED.** Single pre-registered correction: admit a task only if brute-force composition at 2,000,000 ops (4× gate budget) cannot solve it. Family/arms/budget/thresholds unchanged; 300/300 admitted tasks solved by the hand-coded inversion planner, 4/300 by plain search, 0/300 by brute lookup; 42/342 candidate draws rejected as degenerate (12.3%).
- **What it establishes:** the family is admissible for a *future, separately pre-registered* learned-guidance test — hard for plain search, useless for budgeted brute-force composition, solvable by structured decomposition at the same budget. It establishes no learning, guidance, capability, novelty, efficiency, robustness, or frontier claim; the planner is hand-coded domain knowledge and serves only as a headroom ceiling.
- **Next:** pre-register the learned-guidance test (learned arm trained only on the system's own solved shallower tasks — no teacher, oracle answers, or hand-coded inverses; controls plain/random/heuristic/oracle-planner; equal 480k-op budget; frozen PASS margin and oracle gap; fresh seeds; dev seeds disjoint). A fail closes the deep-composition direction. No threshold movement, no scaling, no reclassification; explicit owner authorization required before any run.
- **Evidence:** `axion-deep/G0C-RESULTS-2026-11-10.md`, `axion-deep/G0C-PRE-REGISTRATION.md`, `g0c-output/g0c-gate-20261110T014520Z.json`, `axion-deep/G0C2-PRE-REGISTRATION.md`, `axion-deep/manifest-g0c2.json`, `g0c2-output/g0c2-gate-20261110T014829Z.json`, ADR-012, context §28.

---

## Part 16 — AXION-deep L1: learned decomposition, reproduced (2026-11-10)

> **Superseded in part by Part 18 (2026-11-10):** the `non-forced` wording below was narrowed by the independent-context review to an architecture-forced tabular-mechanism demonstration. The measurements stand; Part 18 is the authoritative claim boundary.

First reproduced, non-forced, self-supervised positive mechanism signal of the project — narrow and synthetic.

- **Setup:** on the G0c-v2 admissible depth-3 family (Part 15), where plain search solves 0.013, brute-force composition 0.000 by construction, and a hand-coded inversion planner solves 1.000 at 480,000 elementary ops/task, test whether the planner's knowledge can be learned from the system's own solved shallow tasks.
- **Method:** 3,000 depth-1 tasks per seed self-solved by the frozen bounded composition search (no teacher, labels, oracle answers, or hand-coded inverses in the learned arm); harvest per-example `(target, right) -> left` triples from solved program structures; build per-operator majority tables; operator usable iff all observed pairs consistent. Evaluation: 100 G0c-v2 filtered depth-3 tasks/seed, equal budget, five arms (plain, brute, hand-coded, learned, randomized-table control).
- **Result:** L1 (seeds 9601–9603, 76.6 s) **PASS** and L1b replication (fresh seeds 9701–9703, 78.2 s) **PASS**. C0 plain **0.0133 / 0.0100**; C1 brute **0.0000**; C2 hand-coded **1.0000**; **C3 learned 1.0000**; C4 randomized tables **0.0000**; gain **+0.9867 / +0.9900**. All 3,000/3,000 training tasks solved per seed; outer-op coverage 1.000. The learner discovered invertibility from data (usable ops exactly the six invertible ones; non-invertible flagged contradictory). Runtime freeze checks 10/10 + pre-registration hashes matched; report↔manifest↔file hashes verified.
- **Interpretation:** within a human-designed synthetic family, a system can acquire per-operator inverse decomposition knowledge from its own solved shallow tasks and use it on deeper tasks where plain search and brute-force composition fail at the same budget — depth extrapolation, replicated, with a randomized-table control. It is a tabular 16×16 per-operator lookup of a simple algebraic relation, not general reasoning; no capability, novelty, efficiency, robustness, language, or frontier claim.
- **Next options (each needs a new pre-registration + explicit owner authorization):** data-efficiency learning curve; transfer to a different operator set/DSL; depth-4 extrapolation; fewer visible examples; designated independent review/replication. No scaling, no threshold movement, no reclassification.
- **Evidence:** `axion-deep/L1-RESULTS-2026-11-10.md`, `axion-deep/L1-PRE-REGISTRATION.md`, `axion-deep/manifest-l1.json`, `l1-output/l1-20261110T015813Z.json`, `axion-deep/L1B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep/manifest-l1b.json`, `l1-output/l1-20261110T020002Z.json`, ADR-013, context §29.

---

## Part 17 — AXION-deep2 L2: domain transfer, reproduced (2026-11-10)

> **Superseded in part by Part 18 (2026-11-10):** `domain transfer` below was corrected to mechanism re-instantiation — tables are re-learned from scratch and no learned knowledge moves. The measurements stand; Part 18 is the authoritative claim boundary.

Tests whether the L1 learned-decomposition mechanism is specific to the L1 DSL or is a property of the learning mechanism.

- **New domain (owner-reviewed frozen registration):** Z₁₃ arithmetic (169 pairs); 12 new affine/multiplicative operators with unit coefficients mod 13 (no bitwise/selection ops); new 8-motif human-authored library; flipped composition orientation — depth-3 = `op3(op2(mₖ, op1(mᵢ,mⱼ)), mₗ)` requires **second-argument** inversion (L1 only required first-argument). No L1 operator, motif, or file is used by the learned arm. Same 480k-op budget, randomized-table control, hand-coded ceiling (evaluation only), fresh seeds, thresholds copied unchanged from L1.
- **Method:** 3,000 self-solved depth-1 tasks/seed → first- and second-argument inverse tables (majority; usable iff consistent); 100 degeneracy-filtered depth-3 eval tasks/seed; arms C0 plain, C1 brute, C2 hand-coded ceiling, C3 learned, C4 randomized tables.
- **Result:** L2 (seeds 9801–9803, 99.7 s) **PASS** and L2b replication (fresh seeds 9901–9903, 102.6 s) **PASS**. C0 **0.0000**; C1 **0.0000**; C2 **1.0000**; **C3 learned 1.0000**; C4 **0.0000**; gain **+1.0000** both runs. 3,000/3,000 training tasks solved per seed; both tables 1.000 coverage for all eight outer ops; runtime freeze checks 7/7 + prereg hashes matched; report↔manifest↔file hashes verified.
- **Learner discovery:** per-argument invertibility recovered from data in the new domain — arg1 usable = exactly the eight invertible ops; arg2 usable = those eight plus `square` (correctly second-argument-only invertible); remaining non-invertible ops flagged contradictory.
- **Interpretation (narrow):** the learned-decomposition effect is **not specific to the L1 DSL**; self-supervised acquisition of decomposition knowledge transferred across a different domain, operator set, motif library, and inverse direction. It strengthens L1/L1b but does not raise the claim ceiling: architecture, domains, DSLs, motifs, grammars, and budgets are human-designed; learned knowledge is a per-operator table of a simple algebraic relation; synthetic; single machine; invoker-run; external/human review absent; uncommitted. No capability, novelty, efficiency, robustness, language, or frontier claim.
- **Next (each needs a new pre-registration + explicit owner authorization):** designated independent review/replication (progression step 4); data-efficiency learning curve; depth-4 extrapolation; fewer visible examples; third less-structured domain. No scaling, no threshold movement, no reclassification.
- **Evidence:** `axion-deep2/L2-RESULTS-2026-11-10.md`, `axion-deep2/L2-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2.json`, `l2-output/l2-20261110T022209Z.json`, `axion-deep2/L2B-REPLICATION-PRE-REGISTRATION.md`, `axion-deep2/manifest-l2b.json`, `l2-output/l2-20261110T022410Z.json`, ADR-014, context §31.

---

## Part 18 — Independent review correction (2026-11-10): L1/L2 narrowed to an architecture-forced tabular-mechanism demonstration

- **Review:** three fresh-context reviewers (validity/leakage/claim-scope; freeze/metrics/provenance; isolated re-execution of all four runs). Packet: `review-packet-l1-l2/` (45 files + bundle). Verdicts: validity **VALID-WITH-CONCERNS**, freeze **FREEZE-VALID**, replay **REPRODUCED** (0 divergent fields per run). This is independent-context model review + same-machine re-execution, not external human review.
- **Corrections (accepted):** (1) the 1.000 is **architecture-forced** — family restricts outer ops to the hand-coded invertible set, eval template mirrors the grammar, setup gate requires near-complete tables; L1 C2/C3 mean op counts identical; non-forced only vs brute composition (filter-guaranteed). (2) **L2 = mechanism re-instantiation, not transfer** (tables re-learned; same algebraic class). (3) learned-content contrast is **C3−C4**, not C3−C0. (4) fresh-seed reruns are deterministic-pipeline reruns.
- **Corrected boundary:** in two hand-designed synthetic families with a human-designed decomposition template, per-operator inverse tables can be recovered without hand-coded inverses from ~3,000 self-solved depth-1 tasks and then used by that template (300/300 admitted tasks at 480k-op cap, matching the hand-coded planner; randomized-table and brute controls fail; reruns reproduce). Not supported: learned search guidance, transfer, non-forcedness, capability, novelty, efficiency, robustness, language, frontier.
- **Minor findings:** L2 prereg motif-text erratum (`sum` vs `shift3`); filter diagnostics absent from L1/L2 reports; vacuous distinct-task-hash claims; `--cap-seconds` recorded but internal deadline uses the 1800 s default; op-cap +24; training compute outside eval budget; owner-review gate is owner-instruction evidence; L1b/L2b runner-attestation gap (pre-disclosed); packet v1 omissions fixed in v2.
- **Next (no run authorized):** a genuinely non-forced test would need a new pre-registration with (a) an eval template that is not given, (b) an outer-operator set that is not the hand-coded invertible set, (c) no setup gate that guarantees the solve, (d) fresh seeds; plus explicit owner authorization. Designated external/human review still absent.
- **Records:** `review-packet-l1-l2/AUDIT-RECORD-2026-11-10.md`, ADR-015, context §32, corrected L1/L2 results records §6.

