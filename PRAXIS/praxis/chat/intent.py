"""Rule-based intent classification (no model, no network)."""
from __future__ import annotations

import re

from .types import Intent

_META = re.compile(r"^(?:status|info|:status|what do you know)\??$")
_EXPLAIN = re.compile(
    r"^(?:why|why\?|explain|steps|show me the steps|how does it work)\??$")
_CAPS = re.compile(
    r"^(?:help|capabilities|what can you do|what do you do)\??$")
_GREET = re.compile(
    r"^(?:hi|hello|hey|yo|good (?:morning|afternoon|evening))\s*[.!]?$")
_THANKS = re.compile(
    r"^(?:thanks|thank you|nice|great|perfect|okay|ok)\s*[.!]?$")
_TEACH = re.compile(r"^(?:teach|learn|call (?:it|that))\b")
_REFUSE = re.compile(
    r"\b(?:poem|joke|weather|translate|translation|email|summarize|summary|"
    r"react|segmentation fault|capital of|histogram|plot|story|essay|"
    r"write a (?:poem|story|component))\b")
_CORRECTION = re.compile(r"^(?:no|nope|not that|instead)\b[,:\s]+")


def classify(text: str) -> Intent:
    """Classify one user turn.  Deliberately simple and inspectable."""
    norm = " ".join(str(text or "").lower().strip().split())
    if not norm:
        return Intent("unknown", 0.0)
    match = _CORRECTION.match(norm)
    if match:
        payload = norm[match.end():].strip()
        payload = re.sub(r"\s+instead$", "", payload)
        return Intent("correct", 0.90, {"text": payload})
    if _EXPLAIN.match(norm):
        return Intent("explain", 1.0)
    if _CAPS.match(norm):
        return Intent("capabilities", 1.0)
    if _META.match(norm):
        return Intent("meta", 1.0)
    if _GREET.match(norm):
        return Intent("greeting", 1.0)
    if _THANKS.match(norm):
        return Intent("thanks", 1.0)
    if _TEACH.match(norm):
        return Intent("teach", 0.80)
    if _REFUSE.search(norm):
        return Intent("refuse", 0.75)
    # E3b adapter: the language layer can name a boundary the regex misses.
    try:
        from praxis import lang
        understanding = lang.understand(norm)
        if understanding.outcome == "refused":
            return Intent("refuse", 0.85, {"reason": understanding.reason})
    except Exception:
        pass
    return Intent("solve", 0.60)
