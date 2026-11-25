"""Skill library: verified solutions, cosine/signature retrieval, deterministic replay (§2)."""
from __future__ import annotations
import hashlib, json, math, pathlib

def cosine(a: list[float], b: list[float]) -> float:
    if not a or len(a) != len(b):
        return 0.0
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)

class SkillLibrary:
    def __init__(self, path: pathlib.Path) -> None:
        self.path = path
        self.entries: list[dict] = []
        if path.is_file():
            self.entries = json.loads(path.read_text(encoding="utf-8"))

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.entries, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    def add_verified(self, task: str, signature: list[float], artifact: dict, cost_ms: float, task_id: str, cost_tokens: int = 0) -> str | None:
        art_canon = json.dumps({"task": task, "artifact": artifact}, sort_keys=True)
        skill_id = "sk_" + hashlib.sha256(art_canon.encode()).hexdigest()[:12]
        if any(e["skill_id"] == skill_id for e in self.entries):
            for e in self.entries:
                if e["skill_id"] == skill_id:
                    e["uses"] = e.get("uses", 0) + 1
            return skill_id
        entry = {
            "skill_id": skill_id,
            "task": task,
            "signature": [round(float(v), 5) for v in signature],
            "artifact": artifact,
            "cost_ms": round(cost_ms, 3),
            "cost_tokens": int(cost_tokens),
            "source_task_id": task_id,
            "uses": 1,
            "replay_cmd": f"python -m seed.solve --replay-skill {skill_id}",
        }
        self.entries.append(entry)
        self.save()
        return skill_id

    def retrieve(self, task: str, query_sig: list[float], top_k: int = 5) -> list[dict]:
        scored = []
        for e in self.entries:
            if e["task"] == task:
                sim = cosine(query_sig, e["signature"])
                scored.append((sim, e))
        scored.sort(key=lambda t: t[0], reverse=True)
        return [e for _, e in scored[:top_k]]
