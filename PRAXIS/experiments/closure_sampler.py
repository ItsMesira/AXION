"""English self-play: render wording variants, parse them back, admit
verified aliases, and record the counts (E5).

This is the language analogue of the T1 loop: generate, attempt, verify,
admit. Admission reuses LanguageMemory.teach_alias, so a candidate is stored
only after the rewritten sentences execute correctly; rejected candidates
are counted, never guessed.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from praxis.interp import EvalError, run_program
from praxis.lang import learn, parser

PAIRS = (
    ("invert", "reverse", "invert the words", "reverse the words",
     ["a", "b"], ["c", "b", "a"]),
    ("magnify", "double", "magnify the numbers", "double the numbers",
     [1, 2], [3, -1]),
    ("tidy", "sort", "tidy the numbers", "sort the numbers",
     [3, 1, 2], [9, -1, 0]),
)

HELDOUT = (
    ("invert", "invert the numbers", "reverse the numbers", [2, 1], [5, 4, 1]),
    ("magnify", "magnify the list", "double the list", [0, 4], [-2, 3]),
    ("tidy", "tidy the words", "sort the words", ["b", "a"], ["z", "y", "a"]),
)


def _expected(canonical: str, inputs):
    reading = parser.parse_best(canonical)
    if reading is None:
        return []
    out = []
    for value in inputs:
        out.append((value, run_program(reading.meaning.term, value)))
    return out


def run_selfplay(out_path=None) -> dict:
    root = Path(tempfile.mkdtemp())
    memory = learn.LanguageMemory(root / "selfplay.json")
    counts = {"attempted": 0, "already_parsed": 0, "admitted": 0,
              "rejected": 0, "heldout": 0, "heldout_ok": 0}
    detail = []
    for word, target, variant, canonical, first, second in PAIRS:
        counts["attempted"] += 1
        probes = _expected(canonical, (first, second))
        existing = parser.parse_best(variant)
        if existing is not None:
            counts["already_parsed"] += 1
            detail.append({"word": word, "result": "already parsed"})
            continue
        try:
            memory.teach_alias(word, target, [(variant, probes)])
            counts["admitted"] += 1
            detail.append({"word": word, "result": "admitted", "target": target})
        except learn.LearningError as exc:
            counts["rejected"] += 1
            detail.append({"word": word, "result": "rejected",
                           "reason": str(exc)})
    for word, text, canonical, first, second in HELDOUT:
        counts["heldout"] += 1
        reading = memory.solve_text(text)
        if reading is None:
            continue
        probes = _expected(canonical, (first, second))
        try:
            good = all(run_program(reading.meaning.term, value) == expected
                       for value, expected in probes)
        except (EvalError, RecursionError):
            good = False
        if good:
            counts["heldout_ok"] += 1
    report = {"counts": counts, "detail": detail,
              "heldout": [{"word": w, "text": t} for w, t, _, _, _ in HELDOUT]}
    if out_path is not None:
        path = Path(out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2) + chr(10), encoding="utf-8")
    return report
