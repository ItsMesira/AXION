"""Learn English paraphrases from three corrections and measure held-out coverage.

The demo uses the public API only (praxis.paraphrase.LanguageMemory):

1. measure how many held-out phrasings the built-in grammar solves;
2. teach three corrections by demonstration (input/output examples only, no
   canonical phrase), each learning a single unknown word;
3. measure the same held-out phrasings through the learned memory;
4. show the open-ended path: a behaviour no built-in plan matches is
   synthesized from six examples and replayed.

Every accepted paraphrase is execution-verified by praxis.nl.parse (visible
examples plus holdout), so the numbers below are measured, not asserted.

Usage:
  cd PRAXIS && . .venv/bin/activate
  python scripts/paraphrase_demo.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from praxis import nl
from praxis.paraphrase import LanguageMemory

TEACH = {
    "flip the list": (
        ([1, 2, 3, 4], [4, 3, 2, 1]),
        ([2, 1, 3], [3, 1, 2]),
        ([5], [5]),
        ([], []),
    ),
    "retain the positives": (
        ([1, -2, 3], [1, 3]),
        ([2, 4], [2, 4]),
        ([0, 5], [5]),
        ([-1, -2], []),
    ),
    "tally the numbers": (
        ([1, 2, 3], 3),
        ([0], 1),
        ([], 0),
        ([5, 5], 2),
    ),
}

OPEN_EXAMPLES = (
    ([1, 2, 3], [3, 4, 5]),
    ([0], [2]),
    ([-1, 1], [1, 3]),
    ([5, 5], [7, 7]),
    ([2], [4]),
    ([10], [12]),
)

HELDOUT = (
    "flip the numbers",
    "flip the text",
    "flip the string",
    "retain the even numbers",
    "retain the positive numbers",
    "tally the even numbers",
    "tally the odd numbers",
    "tally the positive numbers",
)


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        memory = LanguageMemory(Path(td) / "language_memory.json")
        builtin = sum(nl.parse(p) is not None for p in HELDOUT)
        print(f"built-in grammar: {builtin}/{len(HELDOUT)} held-out phrasings solve")
        for text, examples in TEACH.items():
            result = memory.teach_examples(text, list(examples))
            learned = ", ".join(
                f"{' '.join(sub.src)} -> {' '.join(sub.dst)}"
                for sub in result.learned
            ) or "alias only"
            print(f"taught by example {text!r} -> "
                  f"{result.alias.canonical!r}: {learned}")
        solved = 0
        for phrase in HELDOUT:
            task = memory.parse(phrase)
            solved += task is not None
            status = "OK  " if task is not None else "MISS"
            pattern = task.pattern if task is not None else "-"
            print(f"  {status} {phrase!r:30} -> {pattern}")
        print(f"after {len(TEACH)} corrections: {solved}/{len(HELDOUT)}")

        open_result = memory.teach_examples(
            "add two to every number", list(OPEN_EXAMPLES)
        )
        print(f"open-ended: learned {open_result.program_rule.pattern} "
              f"for 'add two to every number'")
        return 0 if solved == len(HELDOUT) else 1


if __name__ == "__main__":
    raise SystemExit(main())
