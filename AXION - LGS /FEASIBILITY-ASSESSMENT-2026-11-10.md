# AXION — Feasibility assessment (2026-11-10)

**Status: assessment memo (owner question: "will this even be possible?"). This is a judgment document, not an experiment or a result.**
Evidence classes are tagged: **[OI]** owner instruction/constraint, **[VLE]** verified local execution recorded in this repo,
**[DC]** documented claim in project records, **[J]** judgment/inference. No new run was performed for this memo.

## 1. The question has to be split

"Possible" means very different things at four different levels:

| Level | Goal | Feasible under current constraints? |
|---|---|---|
| **A. Overall superiority** | "better than Claude/ChatGPT" overall, from scratch, no pretrained weights | **No — effectively infeasible** (constraint arithmetic, §2) |
| **B. General capability** | a general language/agent capability comparable to frontier systems | **No** under current rules (compute, data, evaluation access) |
| **C. Narrow mechanism claim** | a from-scratch mechanism that acquires and reuses capability on human-authored synthetic/procedural tasks, at matched budget, better than named scratch baselines | **Possible in principle, unproven** — no candidate has survived a genuinely discriminating test yet (§3–§4) |
| **D. Non-forced learned guidance/transfer** | the mechanism's advantage survives removal of human-designed scaffolding/template/setup gates | **Open** — the one line that tried it is closed for the current tabular mechanism; needs a new mechanism class (§4) |

The 35% meter in the README tracks **claim-readiness at levels C/D**, not the feasibility of the project as an activity.

## 2. Why A (and B) are out under the current rules

- The project's own plan documents the arithmetic: a frontier pretraining run is ~10²⁵ FLOPs; one CPU-year at ~30–50 GFLOPS is
  ~10¹⁸–10¹⁹ FLOPs — a gap of **6–7 orders of magnitude before the data gap and the human-authored-data constraint**, plus an
  evaluation-breadth wall. [DC] (`AXION-NEXT-GENERATION-PLAN.md` Part 0.)
- The hard constraints are explicit: no spend, no paid APIs/cloud/GPU, no data collection/upload, no pretrained foundation weights,
  no distillation/teacher answers, human-authored initial data, no public release without named authorization. [OI] (`AGENTS.md`;
  context §4.)
- A from-scratch, CPU-only, synthetic-data research effort **can** produce real mechanism-level findings, but it cannot produce
  frontier-scale capability or overall-superiority evidence. The plan said so in its first paragraph; nothing since has changed that.
- Making A feasible would require an explicit owner decision to change the constraints (compute budget, data provenance policy,
  evaluation access), with named scope/provider/cost/duration/stop conditions. That has not been authorized. [OI]

**Verdict A/B: no.** Not "hard" — arithmetically and by constraint, out of scope. Any implicit pursuit of the frontier claim should
be dropped rather than left as an unstated hope.

## 3. What the evidence actually shows for C

All of the following are **[VLE]** (executed and recorded in this repo; none is an external/human independent review):

| Candidate | What happened | Lesson |
|---|---|---|
| KRΔ (retired) | High accuracy, but an exact dictionary/rule solved the task with zero learning | If the trivial baseline wins, the task teaches nothing |
| VPR (retired) | Exact bounded enumerator matched the learned controller at ~1/6 the cost | The exact solver is a mandatory cost control, not decoration |
| BSRN-Joint (retired) | Capability/margin/oracle gates passed; exact primitive recovery 14/18 failed the frozen C5/H5 gates | Capability can be real while the claimed mechanism is not identified |
| AXION-LGS (stopped by K10) | E1 no gain; E2/E2b forced by the reuse pass; E2c HOLD; E2d showed learned guidance +0.0000 without the reuse pass | The "learning" was the composition table built from recovered atoms, not guidance |
| AXION-deep L1/L2 | Recovered inverse tables from self-solved shallow tasks matched the hand-coded planner at 1.000 | Self-supervised tabular knowledge **is** recoverable — but the result was architecture-forced; L2 was a re-instantiation, not transfer |
| AXION-deep3 G0d v1–v3 | Three non-forced admissibility designs failed (template-forced; headroom; structural root-operator bias) | For an inverse-table mechanism, invertibility-based headroom and "no hand-coded invertible outer set" are in direct tension |
| AXION-deep4 | Descriptive curve: learned tables become sufficient at N50 = 1000, N90 = 2000 self-solved tasks/seed; randomized control 0 | Useful data-efficiency characterization; explicitly **not** a capability/efficiency claim |

**Pattern:** every positive signal so far reduces to (a) human-designed scaffolding/architecture, (b) exact search or a lookup
table, or (c) a task whose trivial solver wins. That does not prove a narrow mechanism claim is impossible — it proves **no
candidate has yet earned one**. The honest current status is: *methods and negative results*, not a demonstrated learning mechanism.

## 4. Why D is the real frontier of this program (and why it is open)

The audit's four conditions for a genuinely non-forced test are the right bar: template not given, non-hand-coded operator set, no
setup gate that guarantees the solve, fresh seeds. Three attempts showed the difficulty is not just design sloppiness:

- an inverse-table mechanism is powerful precisely where operators are invertible, and that same property is what re-imposes the
  forbidden structural bias;
- the remaining "non-invertible" task coverage arrives through shallow/alternative representations — i.e. degeneracy, not structure;
- learned search guidance, the obvious alternative, already failed once in this repo (E2d: +0.0000 without the reuse pass).

A credible D would need a **different mechanism class** (e.g. a learned search policy/ordering whose gain is measured against a
matched-budget solver with the same operator access, on a family where the policy, not the template, does the work), its own
pre-registered non-forced test, and eventually external validation. That is a real research program with an uncertain outcome — not
a guaranteed path to a capability claim.

## 5. So: will it be possible? (judgment, [J])

- **As a frontier-competitive engine under current constraints: no.** This is a constraint/arithmetic conclusion, not a temporary
  difficulty.
- **As a general capability claim: no** under the current no-data/no-compute rules.
- **As a narrow, honest mechanism-level result: possible but unproven.** The project has produced genuine design lessons and one
  narrow self-supervised recovery demonstration (with the claims correctly narrowed by review); it has not produced a non-forced
  positive mechanism result. A new mechanism class and external review are the gating steps; neither exists yet.
- **As rigorous research output: yes.** Negative results, frozen protocols, audit corrections, and the data-efficiency curve are real
  contributions to the project's own record — but they are not an AXION capability, and should never be described as one.
- The 35% meter may never reach 100% under the current constraints. It is a claim-readiness meter, not a probability of success.

## 6. Recommended decision

Pick one explicitly, and record it in the context file:

1. **Pursue the narrow mechanism-science goal** (recommended if research continues): accept no frontier claim; next work = a new
   mechanism-class design proposal + non-forced pre-registration + external review. The meter can rise (+20, +15) only this way.
2. **Change the constraints** (owner-only): authorize a named compute/data/evaluation scope with cost, duration, and stop conditions.
   Only then does any larger claim become meaningful.
3. **Close with a lessons/negative memo** (context §24.4 option 4): the project has already produced usable negative results; closing
   is a legitimate outcome, not a failure.

What should not happen: continuing to run descriptive local studies while leaving the frontier claim implicit. That combination is
neither honest nor informative.
