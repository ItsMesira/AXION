"""PRAXIS command line interface.

Commands
--------
  info                      show language/engine statistics
  solve                     solve one task and print the synthesized Python
  learn                     run the self-learning loop and report
  demo                      short end-to-end demonstration
  synth-bench               measure solver speed on a task sample
  ask                       ask in English and write pytest-verified Python
  teach                     learn a paraphrase of a supported phrase
  repo                      repair (or scan) a repository's failing tests
"""
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path

from . import prims, tasks as tasklib
from .library import Library, render_term
from .loop import LoopConfig, PraxisLearner
from .search import NullPrior, synthesize, verify_program
from .types import DATA_TYPES


def _print_task(task) -> None:
    print(f"task {task.tid}  family={task.family} depth={task.depth}")
    print(f"  type: {task.input_type} -> {task.output_type}")
    print(f"  hidden chain: {task.chain}")
    for i, (x, y) in enumerate(task.examples[:6]):
        print(f"  example {i}: {x!r} -> {y!r}")
    print(f"  ({len(task.examples)} visible examples, {len(task.holdout)} hidden unit tests)")


def _print_program(program, task=None) -> None:
    src = render_term(program.body, names=("xs",))
    print("  synthesized Python:")
    print("    def solve(xs):")
    print(f"        return {src}")
    if task is not None:
        print("    # checked against the visible examples and the hidden tests")
        for x, y in list(task.examples[:3]) + list(task.holdout[:2]):
            print(f"    assert solve({x!r}) == {y!r}")
    print(f"  cost={program_body_cost(program)} nodes={program_body_nodes(program)}")


def program_body_cost(p) -> int:
    from .term import term_cost
    return term_cost(p)


def program_body_nodes(p) -> int:
    from .term import node_count
    return node_count(p)


def cmd_info(args) -> int:
    print("PRAXIS engine")
    print(f"  primitives: {len(prims.PRIMS)} ({len(prims.BUILTIN_NAMES)} builtin)")
    print(f"  data types: {', '.join(str(t) for t in DATA_TYPES)}")
    print("  search: type-directed bottom-up enumeration + observational equivalence")
    print("  memory: hyperdimensional episodic recall")
    print("  neural: MLX prior (Metal) trained only on self-solved traces")
    try:
        import mlx.core as mx
        print(f"  mlx: {mx.__version__}  metal={mx.metal.is_available()}")
    except Exception as exc:  # pragma: no cover
        print(f"  mlx: unavailable ({exc})")
    return 0


def cmd_solve(args) -> int:
    task = tasklib.make_task(args.family, args.depth, args.seed)
    if task is None:
        print("could not generate that task (try another seed)")
        return 1
    _print_task(task)
    lib = Library()
    if args.library and Path(args.library).exists():
        lib.load(args.library)
        print(f"  loaded library: {len(lib)} abstractions")
    prior = NullPrior()
    t0 = time.perf_counter()
    res = synthesize(task.problem(), max_cost=args.max_cost,
                     time_budget=args.budget, prior=prior,
                     extra_prims=lib.specs())
    dt = time.perf_counter() - t0
    if res is None:
        print(f"  NO PROGRAM FOUND in {dt:.2f}s")
        return 1
    print(f"  solved in {dt:.2f}s ({res.candidates} candidates)")
    _print_program(res.program, task)
    ok = verify_program(res.program, task.holdout)
    print(f"  hidden unit tests: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def _learner_config(args) -> LoopConfig:
    families = tuple(args.families) if args.families else ("ilist", "iagg", "ipred", "str", "slist", "iint")
    return LoopConfig(
        families=families,
        initial_depth=1,
        max_depth=args.max_depth,
        rounds=args.rounds,
        seed=args.seed,
        time_budget=args.time_budget,
        eval_time_budget=1.5,
        eval_max_candidates=150_000,
        eval_n=args.eval_n,
        eval_max_depth=args.eval_max_depth,
        eval_every=max(1, args.rounds // 3),
        log_every=max(1, args.rounds // 6),
        library_every=8,
        prior_every=25,
    )


def cmd_learn(args) -> int:
    cfg = _learner_config(args)
    out = Path(args.out)
    print(f"PRAXIS self-learning: {args.rounds} rounds, families={cfg.families}, "
          f"train depth<={cfg.max_depth}, eval depth<={cfg.eval_max_depth}")
    learner = PraxisLearner(cfg, run_dir=str(out))
    summary = learner.run()
    final = learner.evals[-1]
    print()
    print(f"wall: {summary['wall']:.1f}s   traces: {summary['n_traces']}   "
          f"library: {len(learner.library.entries)}   memory: {len(learner.memory)}")
    print(f"final eval overall: {final['overall']:.3f}   "
          f"unlocked: {final['unlocked']}/{final['initial_failed_n']}")
    print("per depth:")
    for d in range(1, cfg.eval_max_depth + 1):
        rows = [r for r in final["rows"] if r["depth"] == d]
        if not rows:
            continue
        n = sum(r["n"] for r in rows); s = sum(r["solved"] for r in rows)
        print(f"  depth {d}: {s}/{n} = {s/n:.2f}")
    if learner.library.entries:
        print("learned abstractions (new Python functions the system invented):")
        for a in learner.library.entries[:12]:
            src = render_term(a.body, names=("xs",))
            print(f"  def {a.name}(xs): return {src}    # {a.ty}, uses={a.uses}")
    print(f"saved run to {out}")
    if getattr(args, "state", ""):
        from .state import save_state
        save_state(learner, args.state)
        print(f"saved resumable state to {args.state}")
    return 0


def cmd_demo(args) -> int:
    print("=" * 66)
    print("PRAXIS demo: a coding system that learns from its own practice")
    print("=" * 66)
    cfg = LoopConfig(families=("ilist", "iagg", "ipred"), initial_depth=1, max_depth=2,
                     rounds=args.rounds, seed=args.seed, time_budget=0.8,
                     eval_time_budget=1.2, eval_max_candidates=120_000,
                     eval_n=2, eval_max_depth=3, eval_every=10 ** 9, log_every=max(1, args.rounds // 5),
                     library_every=8, prior_every=25)
    learner = PraxisLearner(cfg)
    print(f"\n[before] evaluating a fresh learner on {sum(len(b['tasks']) for b in learner.eval_sets)} held-out tasks...")
    before = learner.evaluate("demo_before")
    print(f"  solve rate {before['overall']:.3f}")
    print(f"\n[practice] {args.rounds} self-proposed tasks...")
    learner.run(rounds=args.rounds, eval_every=10**9, initial_eval=False)
    after = learner.evaluate("demo_after")
    print(f"\n[after] solve rate {after['overall']:.3f}  "
          f"unlocked {after['unlocked']}/{after['initial_failed_n']} initially-unsolved tasks")
    print(f"  learned abstractions: {len(learner.library.entries)}")
    for a in learner.library.entries[:8]:
        print(f"    {a.ty}  {render_term(a.body, names=('xs',))}")
    print(f"  episodic memory: {len(learner.memory)} solved programs")
    print("=" * 66)
    return 0


def _wrap_real_task(rt):
    from .tasks import Task
    return Task(tid=rt.tid, family="real", depth=0,
                input_type=rt.input_type, output_type=rt.output_type,
                examples=tuple(rt.examples), holdout=tuple(rt.holdout),
                chain=(), seed=0)


def cmd_build(args) -> int:
    """Learn for a while, then write real Python files and run their tests."""
    from .codegen import write_and_verify
    from .tasks_real import REAL_TASKS

    cfg = _learner_config(args)
    cfg.rounds = args.rounds
    cfg.eval_every = 10 ** 9
    print(f"PRAXIS build: {args.rounds} self-practice rounds, then writing "
          f"{len(REAL_TASKS)} real Python solutions")
    learner = PraxisLearner(cfg)
    before = learner.evaluate("before")
    learner.run(rounds=args.rounds, eval_every=10 ** 9, initial_eval=False)
    after = learner.evals[-1]
    print(f"held-out eval: {before['overall']:.3f} -> {after['overall']:.3f} "
          f"(unlocked {after.get('unlocked', 0)}/{after.get('initial_failed_n', 0)}, "
          f"library {len(learner.library.entries) if learner.library else 0})")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    passed = 0
    for rt in REAL_TASKS:
        task = _wrap_real_task(rt)
        prog, method, elapsed, cands, cost = learner.solve(
            task, budget=args.budget, max_candidates=None)
        ok = False
        path = ""
        if prog is not None:
            info = write_and_verify(prog, task, out)
            ok = bool(info.get("passed"))
            path = str(info.get("path", ""))
        passed += int(ok)
        rows.append((rt.tid, method, cost, round(elapsed, 2), ok, path))
        print(f"  {rt.tid:34s} method={method:7s} cost={cost} "
              f"{'PASS' if ok else 'fail'}  {path}")
    print(f"\nwrote {passed}/{len(REAL_TASKS)} real Python programs that pass their pytests")
    print(f"solutions in {out}")
    print(f"library: {len(learner.library.entries) if learner.library else 0} abstractions, "
          f"memory: {len(learner.memory) if learner.memory else 0} programs")
    return 0 if passed else 1


def cmd_codegen(args) -> int:
    from .codegen import program_to_source, write_and_verify
    from .tasks_real import get_task
    from .search import synthesize
    rt = get_task(args.task)
    if rt is None:
        print(f"unknown real task {args.task!r}")
        return 1
    task = _wrap_real_task(rt)
    print(f"task {rt.tid}: {rt.description}")
    for x, y in rt.examples[:4]:
        print(f"  {x!r} -> {y!r}")
    res = synthesize(task.problem(), max_cost=args.max_cost,
                     time_budget=args.budget)
    if res is None:
        print("no program found")
        return 1
    print(f"solved in {res.elapsed:.2f}s, cost={res.cost}")
    print(program_to_source(res.program, docstring=rt.description))
    info = write_and_verify(res.program, task, args.out)
    print(f"pytest: {'PASS' if info['passed'] else 'FAIL'}")
    print(info.get("stdout", "")[-800:])
    return 0 if info["passed"] else 1


def cmd_resume(args) -> int:
    from .state import load_state, save_state
    cfg = _learner_config(args)
    cfg.rounds = args.rounds
    path = Path(args.state)
    print(f"resuming PRAXIS from {path}")
    learner = PraxisLearner(cfg)
    load_state(learner, path)
    print(f"restored: library={len(learner.library.entries) if learner.library else 0}, "
          f"memory={len(learner.memory) if learner.memory else 0}, traces={len(learner.traces)}")
    before = learner.evaluate("before_resume")
    learner.run(rounds=args.rounds, eval_every=10 ** 9, initial_eval=False)
    after = learner.evals[-1]
    print(f"held-out: {before['overall']:.3f} -> {after['overall']:.3f} "
          f"(library {len(learner.library.entries) if learner.library else 0})")
    save_state(learner, path, meta={"last_cli": "resume"})
    print(f"saved state to {path}")
    return 0


def cmd_daemon(args) -> int:
    from .state import load_state, save_state
    cfg = _learner_config(args)
    cfg.rounds = args.chunk
    path = Path(args.state)
    if path.exists() and (path / "meta.json").exists():
        learner = PraxisLearner(cfg)
        load_state(learner, path)
        print(f"daemon: resumed from {path}")
    else:
        learner = PraxisLearner(cfg)
        print(f"daemon: new learner at {path}")
    deadline = time.time() + args.minutes * 60
    chunk = 0
    try:
        while time.time() < deadline:
            chunk += 1
            learner.run(rounds=args.chunk, eval_every=10 ** 9,
                        initial_eval=False, final_eval=False)
            save_state(learner, path, meta={"daemon_chunks": chunk})
            print(f"  chunk {chunk}: rounds={len(learner.rounds)} "
                  f"library={len(learner.library.entries) if learner.library else 0} "
                  f"memory={len(learner.memory) if learner.memory else 0}", flush=True)
    except KeyboardInterrupt:
        print("daemon: stopped by user")
    save_state(learner, path, meta={"daemon_chunks": chunk, "stopped": True})
    print(f"daemon: state saved to {path}")
    return 0


def cmd_dashboard(args) -> int:
    from .dashboard import build_dashboard
    out = build_dashboard(args.dir, args.out, refresh=args.refresh,
                          title=args.title)
    print(f"dashboard written to {out}")
    return 0


def _open_memory(path: str):
    """Open the learned-paraphrase memory, degrading to built-in only."""
    from .paraphrase import LanguageMemory
    if not path:
        return LanguageMemory()
    try:
        return LanguageMemory(path)
    except ValueError as exc:
        print(f"warning: {exc}; continuing without learned paraphrases",
              file=sys.stderr)
        return LanguageMemory()


def cmd_ask(args) -> int:
    """Natural language -> task -> synthesized Python -> pytest."""
    from .codegen import program_to_source, write_and_verify
    from .nl import supported_phrases, to_task

    text = (" ".join(args.text) if isinstance(args.text, (list, tuple))
            else str(args.text))
    memory = _open_memory(getattr(args, "memory", ""))
    task_nl, rewritten = memory.resolve(text)
    if task_nl is None:
        print(f"PRAXIS does not understand yet: {text!r}")
        print("supported examples:")
        for phrase in supported_phrases()[:20]:
            print(f"  - {phrase}")
        print("hint: teach a paraphrase with: "
              "praxis teach '<phrase>' --as '<supported phrase>'")
        return 1
    if rewritten is not None:
        print(f"learned paraphrase: {text!r} -> {rewritten!r}")
    task = to_task(task_nl)
    print(f"task: {task_nl.name}  ({task_nl.input_type} -> {task_nl.output_type})")
    print(f"pattern: {task_nl.pattern}")
    for x, y in task_nl.examples[:4]:
        print(f"  {x!r} -> {y!r}")
    program = None
    method = "search"
    elapsed = 0.0
    learned = memory.program_for(text)
    if learned is not None:
        program, task_nl = learned
        task = to_task(task_nl)
        method = "learned"
        print(f"learned program: {task_nl.pattern}")
    elif getattr(args, "state", ""):
        from .state import load_state
        learner = PraxisLearner(_learner_config(args))
        load_state(learner, args.state)
        program, method, elapsed, _c, _cost = learner.solve(
            task, budget=args.budget)
        print(f"library: {len(learner.library.entries)} abstractions, method={method}")
    else:
        program, task_nl, elapsed = memory.solve_text(
            text, max_cost=args.max_cost, budget=args.budget)
        method = "search"
        task = to_task(task_nl) if task_nl is not None else task
    if program is None:
        print(f"no program found within {elapsed:.2f}s")
        return 1
    print(f"solved in {elapsed:.2f}s ({method})")
    print(program_to_source(program, docstring=f"PRAXIS: {task_nl.description}"))
    info = write_and_verify(program, task, args.out)
    print(f"wrote {info.get('path')}   pytest: {'PASS' if info['passed'] else 'FAIL'}")
    if not info["passed"]:
        print(info.get("stdout", "")[-800:])
    return 0 if info["passed"] else 1


def cmd_teach(args) -> int:
    """Teach a paraphrase by naming a supported phrase or by example."""
    import ast

    from .paraphrase import LanguageMemory, TeachError

    text = (" ".join(args.text) if isinstance(args.text, (list, tuple))
            else str(args.text))
    try:
        memory = LanguageMemory(args.memory)
    except ValueError as exc:
        print(f"cannot open language memory: {exc}")
        return 1
    try:
        if getattr(args, "example", None):
            pairs = []
            for raw_input, raw_output in args.example:
                try:
                    pairs.append((ast.literal_eval(raw_input),
                                  ast.literal_eval(raw_output)))
                except (ValueError, SyntaxError) as exc:
                    print(f"not learned: bad example {raw_input!r} -> "
                          f"{raw_output!r}: {exc}")
                    return 1
            result = memory.teach_examples(
                text, pairs,
                max_cost=getattr(args, "max_cost", 8),
                budget=getattr(args, "budget", 5.0),
            )
        else:
            result = memory.teach(text, args.canonical)
    except (TeachError, OSError) as exc:
        print(f"not learned: {exc}")
        return 1
    if result.program_rule is not None:
        print(f"learned program: {result.program_rule.pattern}  "
              f"({len(result.program_rule.examples)} examples)")
    elif result.alias is not None:
        print(f"learned by example: {text!r} -> {result.alias.canonical!r}")
    for sub in result.learned:
        print(f"learned: {' '.join(sub.src)} -> {' '.join(sub.dst)}")
    if result.program_rule is not None:
        print(f"verified: {text!r}  ({result.task.pattern})")
    else:
        print(f"verified: {text!r} -> {result.rewritten!r}  ({result.task.pattern})")
    if memory.path is not None:
        print(f"memory: {memory.path}  "
              f"({len(memory)} substitutions, {len(memory.aliases())} aliases, "
              f"{len(memory.programs())} programs)")
    return 0


def cmd_fix(args) -> int:
    """Repair a buggy Python file against its pytest tests."""
    from .repair import repair_file
    res = repair_file(args.file, args.tests, max_cost=args.max_cost,
                      budget=args.budget, out_path=args.out or None)
    print(res.log)
    print(f"repaired={res.repaired} function={res.function} "
          f"failures {res.failures_before} -> {res.failures_after} "
          f"examples={res.examples} elapsed={res.elapsed:.2f}s")
    if res.repaired:
        print(f"fixed file: {res.path}")
    return 0 if res.repaired else 1


def cmd_repo(args) -> int:
    """Repair (or scan) the pytest suite of a whole repository."""
    from .repo import fix_repo, scan_repo
    if args.scan:
        scan = scan_repo(args.path)
        print(scan.log)
        for nodeid in scan.failed_ids:
            print(f"  FAILED {nodeid}")
        return 0 if scan.ok else 1
    res = fix_repo(args.path, apply=args.apply, max_rounds=args.max_rounds,
                   max_cost=args.max_cost, budget=args.budget,
                   out_dir=args.out or None)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    else:
        print(res.log)
        print(f"repo={res.root} tests {res.tests_before} -> {res.tests_after} "
              f"passing={res.passed_after} fixes={len(res.fixes)} "
              f"rounds={res.rounds} elapsed={res.elapsed:.2f}s")
        for fix in res.fixes:
            print(f"  {fix.module_file}::{fix.function}  {fix.program}")
        if res.applied:
            print(f"applied to {res.root}")
        else:
            print(f"repaired copy: {res.repo_copy}")
    return 0 if res.ok else 1


def cmd_tui(args) -> int:
    """Launch PRAXIS Studio (terminal UI)."""
    from .tui import PraxisApp
    app = PraxisApp()
    if args.state:
        app.state_path = args.state
    app.run()
    return 0


def cmd_language(args) -> int:
    """Inspect the English layer: parse a sentence, list coverage, show the card."""
    from pathlib import Path
    action = getattr(args, "action", "")
    if action == "parse":
        from . import lang
        understanding = lang.understand(args.text)
        print("outcome: " + understanding.outcome)
        if understanding.reading is not None:
            meaning = understanding.reading.meaning
            print("pattern: " + meaning.pattern)
            print("types: " + str(meaning.in_ty) + " -> " + str(meaning.out_ty))
            print("term: " + str(meaning.term))
            for step in meaning.derivation:
                print("  step: " + step)
        if understanding.clarify is not None:
            print("question: " + understanding.clarify.question)
        if understanding.outcome == "refused":
            print("boundary: " + understanding.reason)
        return 0
    if action == "coverage":
        from collections import Counter
        from .lang import lexicon
        entries = lexicon.entries()
        counts = Counter(entry.cat for entry in entries)
        print("fragment v1.0: " + str(len(entries)) + " lexical entries")
        for category, count in sorted(counts.items()):
            print("  " + category + ": " + str(count))
        return 0
    if action == "card":
        from experiments import language_report
        report = str(args.report)
        out = str(args.out)
        if args.check:
            ok, message = language_report.check_card(out, report)
            print(message)
            return 0 if ok else 1
        report_path = Path(report)
        if not report_path.is_file():
            print("missing report: " + report)
            return 2
        import json
        data = json.loads(report_path.read_text(encoding="utf-8"))
        card = language_report.build_card(data, report_path)
        out_path = Path(out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(card, encoding="utf-8")
        print("wrote " + out)
        return 0
    print("usage: praxis language {parse TEXT|coverage|card}")
    return 2


def cmd_release_check(args) -> int:
    import subprocess
    import sys
    from pathlib import Path as _Path
    root = _Path(__file__).resolve().parents[1]
    from . import __version__
    ver = (root / "VERSION").read_text(encoding="utf-8").strip()
    problems = []
    if ver != __version__:
        problems.append(f"VERSION {ver} != __version__ {__version__}")
    for rel in ("README.md", "DESIGN.md", "CHANGELOG.md", "RELEASE_NOTES.md",
                "CONTRIBUTING.md", "pyproject.toml", "docs/FINDINGS_V2.md",
                "docs/RESULTS_V2.md", "docs/REPO.md", "docs/NL.md",
                "docs/RELEASE.md", "docs/RESULTS_TRANSFER.md",
                "docs/FINDINGS_V4.md", "docs/RESULTS_TRANSFER_POOL.md",
                "docs/REAL_REPAIR.md", "docs/PREREG_v2.1.md",
                "docs/dashboard.html", "reproduce.sh"):
        if not (root / rel).exists():
            problems.append(f"missing {rel}")
    card = root / "docs" / "LANGUAGE_CARD.md"
    sealed = root / "runs" / "english" / "v1-parse2" / "report.json"
    if card.exists() or sealed.exists():
        from experiments import language_report
        ok, message = language_report.check_card(card, sealed)
        if not ok:
            problems.append(message)
    else:
        print("  language card: not present (pre-E6)")
    print(f"PRAXIS {__version__}")
    for p in problems:
        print(f"  FAIL {p}")
    if problems:
        return 1
    print("  docs/version: OK")
    if args.skip_tests:
        print("  tests: skipped")
        return 0
    proc = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q"],
                          cwd=root, capture_output=True, text=True)
    tail = "\n".join(proc.stdout.strip().splitlines()[-3:])
    print(tail)
    return 0 if proc.returncode == 0 else 1


def cmd_bench(args) -> int:
    from .tasks import FAMILIES
    rows = []
    for fam in FAMILIES:
        for depth in (1, 2):
            ok = 0
            tot = 0.0
            for seed in range(args.n):
                task = tasklib.make_task(fam, depth, seed)
                if task is None:
                    continue
                t0 = time.perf_counter()
                res = synthesize(task.problem(), max_cost=7, time_budget=args.budget)
                tot += time.perf_counter() - t0
                tot += 0
                ok += int(res is not None and verify_program(res.program, task.holdout))
            rows.append((fam, depth, ok, args.n, tot))
    print(f"{'family':8s} {'depth':5s} {'solved':8s} {'mean_s':8s}")
    for fam, depth, ok, n, tot in rows:
        print(f"{fam:8s} {depth:<5d} {ok}/{n:<6d} {tot/max(n,1):8.3f}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="praxis", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info").set_defaults(fn=cmd_info)

    p = sub.add_parser("solve")
    p.add_argument("--family", default="iagg")
    p.add_argument("--depth", type=int, default=1)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--max-cost", type=int, default=7)
    p.add_argument("--budget", type=float, default=10.0)
    p.add_argument("--library", default="")
    p.set_defaults(fn=cmd_solve)

    p = sub.add_parser("learn")
    p.add_argument("--state", default="")
    p.add_argument("--rounds", type=int, default=60)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--eval-max-depth", type=int, default=4)
    p.add_argument("--eval-n", type=int, default=3)
    p.add_argument("--time-budget", type=float, default=0.9)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--families", nargs="*", default=None)
    p.add_argument("--out", default="runs/cli_learn")
    p.set_defaults(fn=cmd_learn)

    p = sub.add_parser("demo")
    p.add_argument("--rounds", type=int, default=40)
    p.add_argument("--seed", type=int, default=0)
    p.set_defaults(fn=cmd_demo)

    p = sub.add_parser("synth-bench")
    p.add_argument("--n", type=int, default=4)
    p.add_argument("--budget", type=float, default=2.0)
    p.set_defaults(fn=cmd_bench)

    p = sub.add_parser("resume")
    p.add_argument("--state", required=True)
    p.add_argument("--rounds", type=int, default=100)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--eval-max-depth", type=int, default=4)
    p.add_argument("--eval-n", type=int, default=2)
    p.add_argument("--time-budget", type=float, default=0.8)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--families", nargs="*", default=None)
    p.set_defaults(fn=cmd_resume)

    p = sub.add_parser("daemon")
    p.add_argument("--state", default="runs/learner_state")
    p.add_argument("--minutes", type=float, default=10.0)
    p.add_argument("--chunk", type=int, default=25)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--eval-max-depth", type=int, default=2)
    p.add_argument("--eval-n", type=int, default=1)
    p.add_argument("--time-budget", type=float, default=0.8)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--families", nargs="*", default=None)
    p.set_defaults(fn=cmd_daemon)

    p = sub.add_parser("ask")
    p.add_argument("text", nargs="+")
    p.add_argument("--max-cost", type=int, default=7)
    p.add_argument("--budget", type=float, default=5.0)
    p.add_argument("--state", default="")
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--eval-max-depth", type=int, default=2)
    p.add_argument("--eval-n", type=int, default=1)
    p.add_argument("--time-budget", type=float, default=0.8)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--families", nargs="*", default=None)
    p.add_argument("--memory", default="runs/language_memory.json",
                   help="learned paraphrase memory ('' disables)")
    p.add_argument("--out", default="solutions")
    p.set_defaults(fn=cmd_ask)

    p = sub.add_parser("teach", help="teach a paraphrase of a supported phrase")
    p.add_argument("text", nargs="+", help="new phrasing to learn")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--as", dest="canonical",
                        help="supported phrase with the same meaning")
    source.add_argument("--example", nargs=2, action="append",
                        metavar=("INPUT", "OUTPUT"),
                        help="input/output Python literal; repeat for more")
    p.add_argument("--memory", default="runs/language_memory.json")
    p.add_argument("--max-cost", type=int, default=8)
    p.add_argument("--budget", type=float, default=5.0)
    p.set_defaults(fn=cmd_teach)

    p = sub.add_parser("fix")
    p.add_argument("--file", required=True)
    p.add_argument("--tests", required=True)
    p.add_argument("--max-cost", type=int, default=7)
    p.add_argument("--budget", type=float, default=5.0)
    p.add_argument("--out", default="")
    p.set_defaults(fn=cmd_fix)

    p = sub.add_parser("repo")
    p.add_argument("path", help="repository directory to repair")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--scan", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--max-rounds", type=int, default=24)
    p.add_argument("--max-cost", type=int, default=7)
    p.add_argument("--budget", type=float, default=3.0)
    p.add_argument("--out", default="")
    p.set_defaults(fn=cmd_repo)

    p = sub.add_parser("tui")
    p.add_argument("--state", default="")
    p.set_defaults(fn=cmd_tui)

    p = sub.add_parser("release-check")
    p.add_argument("--skip-tests", action="store_true")
    p.set_defaults(fn=cmd_release_check)

    p = sub.add_parser("language")
    language_sub = p.add_subparsers(dest="action", required=True)
    q = language_sub.add_parser("parse")
    q.add_argument("text")
    q.set_defaults(fn=cmd_language)
    q = language_sub.add_parser("coverage")
    q.set_defaults(fn=cmd_language)
    q = language_sub.add_parser("card")
    q.add_argument("--report", default="runs/english/v1-parse2/report.json")
    q.add_argument("--out", default="docs/LANGUAGE_CARD.md")
    q.add_argument("--check", action="store_true")
    q.set_defaults(fn=cmd_language)

    p = sub.add_parser("dashboard")
    p.add_argument("--dir", default="runs/learner_state")
    p.add_argument("--out", default="dashboard.html")
    p.add_argument("--refresh", type=int, default=0)
    p.add_argument("--title", default="PRAXIS")
    p.set_defaults(fn=cmd_dashboard)

    p = sub.add_parser("build")
    p.add_argument("--rounds", type=int, default=120)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--eval-max-depth", type=int, default=2)
    p.add_argument("--eval-n", type=int, default=1)
    p.add_argument("--time-budget", type=float, default=0.8)
    p.add_argument("--budget", type=float, default=3.0)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--families", nargs="*", default=None)
    p.add_argument("--out", default="solutions")
    p.set_defaults(fn=cmd_build)

    p = sub.add_parser("codegen")
    p.add_argument("--task", default="real-double_every")
    p.add_argument("--max-cost", type=int, default=7)
    p.add_argument("--budget", type=float, default=10.0)
    p.add_argument("--out", default="solutions")
    p.set_defaults(fn=cmd_codegen)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
