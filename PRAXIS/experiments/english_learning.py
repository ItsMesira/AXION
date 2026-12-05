"""E5 learning evaluation: corrections, held-out vocabulary, false accepts,
retention and self-play. Writes runs/language/e5/report.json + report.md."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from praxis.interp import EvalError, run_program
from praxis.lang import learn

from . import closure_sampler, english_eval

DEFAULT_VOCAB = "tests/english/learning/v0/vocab.json"
DEFAULT_ECT = "tests/english/v0"
DEFAULT_REF = "runs/english/v0-parse2-e4/report.json"


def evaluate(memory, heldout):
    passed = wrong = miss = 0
    details = []
    for text, probes in heldout:
        reading = memory.solve_text(text)
        if reading is None:
            miss += 1
            details.append({"text": text, "outcome": "miss"})
            continue
        try:
            good = all(run_program(reading.meaning.term, value) == expected
                       for value, expected in probes)
        except (EvalError, RecursionError):
            good = False
        if good:
            passed += 1
        else:
            wrong += 1
            details.append({"text": text, "outcome": "wrong"})
    total = len(heldout)
    return {"n": total, "pass": passed, "wrong": wrong, "miss": miss,
            "pass_rate": passed / total if total else 0.0, "details": details}


def run(vocab_path=DEFAULT_VOCAB, ect_dir=DEFAULT_ECT, out_dir="runs/language/e5",
        retention_ref=DEFAULT_REF):
    vocab = json.loads(Path(vocab_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    memory_path = out / "aliases.json"
    if memory_path.exists():
        memory_path.unlink()
    memory = learn.LanguageMemory(memory_path)
    before = evaluate(memory, vocab["heldout"])
    admitted = []
    rejected = []
    for correction in vocab["corrections"]:
        try:
            memory.teach_alias(correction["word"], correction["target"],
                               correction["examples"])
            admitted.append(correction["word"])
        except learn.LearningError as exc:
            rejected.append({"word": correction["word"], "reason": str(exc)})
    after = evaluate(memory, vocab["heldout"])
    invalid_admitted = []
    invalid_rejected = []
    for bad in vocab["rejections"]:
        try:
            memory.teach_alias(bad["word"], bad["target"], bad["examples"])
            invalid_admitted.append(bad["word"])
        except learn.LearningError as exc:
            invalid_rejected.append({"word": bad["word"], "reason": str(exc)})
    reloaded = learn.LanguageMemory(memory_path)
    persisted = evaluate(reloaded, vocab["heldout"])
    retention = None
    reference = Path(retention_ref)
    if reference.is_file():
        previous = json.loads(reference.read_text(encoding="utf-8"))["rows"]
        arm = english_eval.Parse2Arm(max_candidates=500000, budget=8.0, cap=10.0)
        current = english_eval.run(
            ect_dir, arm, strict_counts=True,
            command="experiments.english_learning retention")
        flips = []
        for old, new in zip(previous, current["rows"]):
            if old["verdict"] != new["verdict"]:
                flips.append({"id": new["id"], "was": old["verdict"],
                              "now": new["verdict"]})
        retention = {"rows": len(current["rows"]),
                     "pass": current["metrics"]["pass"],
                     "flips": flips}
    selfplay = closure_sampler.run_selfplay(out / "selfplay.json")
    report = {
        "stage": "E5",
        "vocab": str(vocab_path),
        "corrections": {"admitted": admitted, "rejected": rejected},
        "before": before,
        "after": after,
        "persisted": persisted,
        "false_accepts": {"heldout_wrong": after["wrong"],
                          "invalid_admitted": invalid_admitted,
                          "invalid_rejected": invalid_rejected},
        "retention": retention,
        "selfplay": selfplay,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + chr(10),
                                     encoding="utf-8")
    lines = _markdown(report)
    (out / "report.md").write_text(chr(10).join(lines), encoding="utf-8")
    return report


def _markdown(report):
    after = report["after"]
    before = report["before"]
    lines = [
        "# E5 learning report",
        "",
        "- corrections admitted: " + str(len(report["corrections"]["admitted"])),
        "- corrections rejected: " + str(len(report["corrections"]["rejected"])),
        "- held-out before: " + str(before["pass"]) + "/" + str(before["n"]),
        "- held-out after: " + str(after["pass"]) + "/" + str(after["n"])
        + " (" + format(after["pass_rate"], ".3f") + ")",
        "- wrong answers after learning: " + str(after["wrong"]),
        "- invalid corrections admitted: "
        + str(len(report["false_accepts"]["invalid_admitted"])),
        "- persisted after reload: " + str(report["persisted"]["pass"]) + "/"
        + str(report["persisted"]["n"]),
        "",
        "## Retention",
        "",
        str(report["retention"]),
        "",
        "## Self-play",
        "",
        str(report["selfplay"]["counts"]),
        "",
        "## Gate",
        "",
        "1. after >= 0.80: "
        + ("yes" if after["pass_rate"] >= 0.80 else "NO"),
        "2. false accepts zero: "
        + ("yes" if after["wrong"] == 0
           and not report["false_accepts"]["invalid_admitted"] else "NO"),
        "3. retention no flips: "
        + ("yes" if report["retention"] is not None
           and not report["retention"]["flips"] else "NO"),
        "4. self-play recorded: yes",
    ]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m experiments.english_learning")
    parser.add_argument("--vocab", default=DEFAULT_VOCAB)
    parser.add_argument("--ect", default=DEFAULT_ECT)
    parser.add_argument("--out", default="runs/language/e5")
    parser.add_argument("--retention-ref", default=DEFAULT_REF)
    args = parser.parse_args(argv)
    report = run(args.vocab, args.ect, args.out, args.retention_ref)
    print((Path(args.out) / "report.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())