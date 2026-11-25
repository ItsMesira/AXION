"""Memory consolidation: deduplicate skills, evict low-marginal-value entries, refit weights (§2, §3)."""
from __future__ import annotations
from seed.core import AutotelicModel
from seed.skills import SkillLibrary

def consolidate_step(
    model: AutotelicModel,
    skills: SkillLibrary,
    buffer: list[dict],
    synth_seed: int,
    update_weights: bool = True,
    max_skills: int = 96,
) -> dict:
    # Deduplicate and evict lowest marginal utility (uses / (1 + deterministic token cost)).
    # wall_ms stays telemetry-only: using it here would make the retained set timing-dependent.
    if len(skills.entries) > max_skills:
        skills.entries.sort(
            key=lambda e: (
                e.get("uses", 1) / (1.0 + 0.01 * float(e.get("cost_tokens", 0))),
                e["skill_id"],
            ),
            reverse=True,
        )
        skills.entries = skills.entries[:max_skills]
        skills.save()
    loss = model.last_loss
    if update_weights:
        loss = model.refit_on_buffer(buffer, synth_seed=synth_seed)
    return {"skills_retained": len(skills.entries), "refit_loss": round(loss, 6)}
