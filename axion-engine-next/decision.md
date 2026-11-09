# AXION Engineering Decisions: Architecture, Benchmarks, and Controls

**Document Status:** Architectural decision record, 2026-11-09. Historical ADR-001/ADR-002 observations are not re-run or verified by this package; all current BSRN screening results remain `not_run`.  
**Decisions Covered:** ADR-001 through ADR-006.

---

## ADR-001: Retirement of KRΔ as Primary Lead
- **Context:** The initial prototype investigated KRΔ (Key-Routed Delta Memory), utilizing learned `ASSIGN` and `NO-OP` state updates.
- **Evaluation:** KRΔ achieved high accuracy, but empirical analysis revealed that `ASSIGN`/`NO-OP` memory updates admit a trivial exact deterministic dictionary solution requiring zero gradient updates. Furthermore, scalar operation counting showed substantial overlap with existing gated delta memory architectures.
- **Decision:** KRΔ is retired as the primary AXION engine lead. It is preserved strictly as a historical control.

---

## ADR-002: Rejection of VPR (Verified Patch Reuse) Scale-up
- **Context:** Gemini and Astra proposed VPR, a counterexample-guided program-repair controller operating over a small finite DSL.
- **Evaluation:** In local benchmark runs, VPR failed its pre-declared pass rule in one seed. More critically, an exact bounded enumerator achieved equal or superior test completion in roughly one-sixth the runtime (0.010 s vs. 0.059 s/seed).
- **Decision:** Do not scale VPR. Bounded program repair over synthetic DSLs does not represent the owner-valued from-scratch learning engine target.

---

## ADR-003: Adoption of BSRN-Joint Screening Benchmark
- **Context:** AXION requires a falsifiable prototype to test capability acquisition and compositional transfer across distinct task families without pretrained weights.
- **Decision:** Adopt the Bilinear Skill-Routing Network (BSRN-Joint) on a controlled modular arithmetic domain ($\mathbb{Z}_8$, 6 primitives, 4 graph templates). BSRN provides explicit representation capacity to isolate 2-argument discrete primitives and recombine them across 12 held-out operator pairs.
- **Scope Limit:** BSRN is adopted as a screening mechanism, not as the final AXION foundation.

---

## ADR-004: Purge of Unmatched "Scratch MT_MLP / MT_Transformer" Baselines
- **Context:** Early drafts included `MT_MLP` and `MT_Transformer` baselines.
- **Audit Finding:** Code inspection revealed that both keys executed the exact same untrained, task-specific linear readout with zero Phase 1 training. They were not genuine MLP or Transformer implementations, lacked structural information matching, and created a misleading impression of superiority.
- **Decision:** Completely remove `MT_MLP`, `MT_Transformer`, `Scratch_MT_MLP`, and `Scratch_MT_Transformer` from the primary model-key sets, results template model keys, protocol claims, and evaluator expectations. They appear only in the template/config `removed_models` provenance note, never as evaluated models. Baselines must be genuine, information-matched systems.

---

## ADR-005: Enforcement of Matched-Schedule Framing (Removal of `ops_ratio = 1.00`)
- **Context:** Earlier reports asserted `ops_ratio = 1.00 by construction` based on equal optimizer step counts between BSRN and AMSR, and used this to claim compute-to-capability efficiency.
- **Audit Finding:** Equal optimizer step counts do not imply equal compute. BSRN evaluates 3,360 parameters; AMSR evaluates 1,056 parameters. Their internal contraction dimensions and arithmetic graphs differ.
- **Decision:**
  1. Retract all claims of `ops_ratio = 1.00`.
  2. Reframe the benchmark strictly as a **matched-schedule** comparison (400 Phase 1 updates, 120 Phase 2 updates/task).
  3. Treat all step counters and wall-clock times as implementation-specific descriptive metrics.
  4. Remove compute-to-capability gates from the decision criteria.

---

## ADR-006: Inclusion of Exact Symbolic Oracle as an Anchor
- **Context:** Continuous neural relaxations of discrete tasks risk massive computational inefficiency compared to exact combinatorial search.
- **Decision:** Include `Exact_Symbolic_Oracle` as a mandatory non-learned control. The symbolic solver tests whether continuous modular learning is even competitive with bounded discrete search over the candidate hypothesis space. BSRN must finish within 0.15 accuracy of the symbolic oracle (Gate C6) to be considered viable.
