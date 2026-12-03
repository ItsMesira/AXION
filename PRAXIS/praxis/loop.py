"""PRAXIS self-learning loop.

Wake phase: the learner proposes its own practice tasks (family, depth, seed),
solves them with search + memory + learned abstractions + learned prior, and
verifies every solution by execution on held-out examples (hidden unit tests).

Sleep phase: every K rounds it consolidates -- mines reusable abstractions from
its own solved programs (MDL compression), retrains the neural prior on its own
traces, and replays earlier failures.

The loop never sees the hidden task chain, never receives labels, and never
uses a pretrained model.  The only supervision signal is executable: a program
passes or it does not.
"""
from __future__ import annotations
import json
import random
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from . import prims, tasks as tasklib
from .dreams import build_dream
from .interp import EvalError, LamVal
from .search import (
    NullPrior, Problem, SearchStats, SolveResult, synthesize, synthesize_chain,
    verify_program,
)
from .term import App, Const, Lam, PrimRef, Var, node_count
from .types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, arrow, is_data

try:  # optional layers; the loop degrades gracefully if a module is absent
    from .library import Library, Trace
except Exception:  # pragma: no cover
    Library = None  # type: ignore
    Trace = None  # type: ignore

try:
    from .memory import EpisodicMemory
except Exception:  # pragma: no cover
    EpisodicMemory = None  # type: ignore

try:
    from .neural_prior import NeuralPrior
except Exception:  # pragma: no cover
    NeuralPrior = None  # type: ignore


TRAIN_FAMILIES = ("ilist", "iagg", "ipred", "str", "slist", "iint")


@dataclass
class LoopConfig:
    families: tuple[str, ...] = TRAIN_FAMILIES
    max_depth: int = 3
    initial_depth: int = 1
    max_cost: int = 7
    time_budget: float = 2.5
    eval_time_budget: float = 4.0
    eval_max_candidates: int = 1_200_000
    eval_max_depth: int = 4
    # Families used for held-out evaluation.  Empty means the
    # training families; set it to disjoint families for a
    # transfer study (train on A, evaluate on unseen B).
    eval_families: tuple[str, ...] = ()
    # Explicit held-out task pool as ((family, depth, seed), ...).  When set it
    # replaces the generated eval grid, which is how calibrated headroom pools
    # are injected into a transfer/ablation study.
    eval_pool: tuple = ()
    # When true, the evaluation budget is the candidate cap
    # (eval_max_candidates) rather than a wall-clock limit; the wall-clock
    # value is kept only as a safety valve.  Candidate counts do not depend on
    # machine load, so this makes evaluation reproducible across machines.
    eval_deterministic: bool = False
    # Chain-composition search over unary builtins/macros.  Disabled for the
    # frozen/learning-free arm so "enabling the learner" and "learned content"
    # can be measured separately.
    use_chain_search: bool = True
    rounds: int = 120
    seed: int = 0
    use_library: bool = True
    use_memory: bool = True
    use_prior: bool = True
    use_curriculum: bool = True
    replay_prob: float = 0.15
    dream_prob: float = 0.25       # fraction of practice drawn from self-generated tasks
    mine_passes: int = 3           # iterated compression passes per consolidation
    library_every: int = 15
    prior_every: int = 30
    eval_every: int = 30
    log_every: int = 10
    eval_n: int = 4
    max_cost_schedule: tuple = ()  # optional [(round, max_cost), ...]


@dataclass
class RoundRecord:
    rnd: int
    family: str
    depth: int
    trial: int
    solved: bool
    method: str
    elapsed: float
    cost: int
    candidates: int
    library_size: int
    memory_size: int


@dataclass
class CurriculumBucket:
    family: str
    depth: int
    attempts: int = 0
    solves: int = 0
    recent: list = field(default_factory=list)  # rolling 0/1

    @property
    def rate(self) -> float:
        if not self.recent:
            return 0.0
        return sum(self.recent) / len(self.recent)


class Curriculum:
    """Autotelic proposal distribution over (family, depth).

    Keeps each family at the frontier of its competence: buckets whose success
    rate is near the target band are sampled most; a family whose rate exceeds
    the unlock threshold gains a deeper bucket.  This is how the learner
    generates its own increasingly hard practice.
    """

    def __init__(self, cfg: LoopConfig, rng: random.Random):
        self.cfg = cfg
        self.rng = rng
        self.buckets: dict[tuple[str, int], CurriculumBucket] = {}
        for f in cfg.families:
            for d in range(1, cfg.initial_depth + 1):
                self.buckets[(f, d)] = CurriculumBucket(f, d)

    def _unlock(self) -> None:
        for (f, d), b in list(self.buckets.items()):
            if b.depth >= self.cfg.max_depth:
                continue
            if (f, d + 1) in self.buckets:
                continue
            if len(b.recent) >= 6 and b.rate >= 0.65:
                self.buckets[(f, d + 1)] = CurriculumBucket(f, d + 1)

    def update(self, family: str, depth: int, solved: bool) -> None:
        b = self.buckets.get((family, depth))
        if b is None:
            return
        b.attempts += 1
        b.solves += int(solved)
        b.recent.append(1 if solved else 0)
        if len(b.recent) > 10:
            b.recent.pop(0)
        self._unlock()

    def next(self) -> tuple[str, int]:
        if not self.cfg.use_curriculum:
            f = self.rng.choice(self.cfg.families)
            d = self.rng.randint(1, self.cfg.max_depth)
            self.buckets.setdefault((f, d), CurriculumBucket(f, d))
            return f, d
        keys = list(self.buckets)
        target = 0.45
        weights = []
        for k in keys:
            b = self.buckets[k]
            if b.attempts < 3:
                w = 1.5  # explore new buckets
            else:
                w = 1.0 + 3.0 * max(0.0, 1.0 - abs(b.rate - target) / 0.6)
            weights.append(w)
        total = sum(weights)
        x = self.rng.random() * total
        acc = 0.0
        for k, w in zip(keys, weights):
            acc += w
            if x <= acc:
                return k
        return keys[-1]


class PraxisLearner:
    def __init__(self, cfg: LoopConfig, run_dir: Optional[str] = None,
                 prior=None):
        self.cfg = cfg
        # A new learner starts from the builtin language only: clear any
        # abstractions registered by a previous learner in this process.
        prims.prune_registry("builtin")
        self.rng = random.Random(cfg.seed)
        self.run_dir = Path(run_dir) if run_dir else None
        if self.run_dir:
            self.run_dir.mkdir(parents=True, exist_ok=True)
        self.library = Library(max_entries=64) if (cfg.use_library and Library) else None
        self.memory = EpisodicMemory() if (cfg.use_memory and EpisodicMemory) else None
        # The neural prior is only switched on after the first consolidation,
        # so the initial evaluation is a genuinely learning-free baseline for
        # every arm (uniform heuristic).
        self._neural_prior = (NeuralPrior(seed=cfg.seed)
                              if (cfg.use_prior and NeuralPrior is not None) else None)
        self.prior = NullPrior()
        self._prior_fit = False
        self._dream_seen: set = set()
        self._dream_count = 0
        self.curriculum = Curriculum(cfg, self.rng)
        self.rounds: list[RoundRecord] = []
        self.evals: list[dict] = []
        self._initial_failed: set = set()
        self.traces: list = []
        self.failures: list = []  # (family, depth, seed) retried later
        self._task_counter = 0
        self._train_seed_base = 1_000_000 * (cfg.seed + 1)
        self._next_seed = 0
        self.t0 = time.perf_counter()
        self.eval_sets = self._build_eval_sets()

    # ---------------------------------------------------------------- tasks
    def _make(self, family: str, depth: int, seed: int):
        return tasklib.make_task(family, depth, seed)

    def propose_task(self):
        """Self-proposed practice: dreams, failure replay, or curriculum."""
        if (self.library is not None and len(self.library.entries) >= 3
                and self.rng.random() < self.cfg.dream_prob):
            dream = build_dream(self.library.specs(), self.rng, self._dream_seen)
            if dream is not None:
                self._dream_count += 1
                return dream
        # replay a past (environment) failure sometimes
        if self.failures and self.rng.random() < self.cfg.replay_prob:
            fam, dep, seed = self.rng.choice(self.failures)
            return self._make(fam, dep, seed)
        fam, dep = self.curriculum.next()
        self._next_seed += 1
        seed = self._train_seed_base + self._next_seed
        return self._make(fam, dep, seed)

    def _build_eval_sets(self, n_per_bucket: Optional[int] = None) -> list[dict]:
        n_per_bucket = n_per_bucket or self.cfg.eval_n
        """Fixed held-out eval buckets, disjoint seeds from training."""
        if self.cfg.eval_pool:
            groups: dict[tuple[str, int], list] = {}
            for family, depth, seed in self.cfg.eval_pool:
                task = self._make(str(family), int(depth), int(seed))
                if task is not None:
                    groups.setdefault((str(family), int(depth)),
                                      []).append(task)
            return [
                {"family": fam, "depth": dep, "tasks": tasks}
                for (fam, dep), tasks in groups.items()
            ]
        out = []
        # Fixed across training seeds: every seed is evaluated on exactly the
        # same held-out tasks, so multi-seed means are comparable.
        eval_seed_base = 900_000_000
        for fam in (self.cfg.eval_families or self.cfg.families):
            for dep in range(1, self.cfg.eval_max_depth + 1):
                ts = []
                for i in range(n_per_bucket):
                    seed = eval_seed_base + 1000 * i + dep
                    t = self._make(fam, dep, seed)
                    if t is not None:
                        ts.append(t)
                if ts:
                    out.append({"family": fam, "depth": dep, "tasks": ts})
        return out

    # ---------------------------------------------------------------- solve
    def solve(self, task, budget: Optional[float] = None,
              max_candidates: Optional[int] = None) -> tuple[Optional[Lam], str, float, int, int]:
        budget = self.cfg.time_budget if budget is None else budget
        problem = task.problem()
        t0 = time.perf_counter()
        # 1) episodic recall
        if self.memory is not None:
            for hit in self.memory.query(problem, k=4):
                if verify_program(hit.program, problem.examples) and (
                        not problem.holdout
                        or verify_program(hit.program, problem.holdout)):
                    return hit.program, "memory", time.perf_counter() - t0, 0, 0
        # 2) compose learned abstractions into a pipeline (the payoff of
        # abstraction learning); full search remains the fallback.
        extra = self.library.specs() if self.library is not None else ()
        if self.cfg.use_chain_search:
            # Stage vocabulary = learned macros first, then unary builtins,
            # then map/filter over the closed unary function pool.  The last
            # group is what lets a chain use a composed lambda such as
            # "map(x - 1)" even when the miner never minted it as a macro.
            stages = list(extra)
            stages += [s for s in prims.PRIMS.values()
                       if s.kind == "builtin" and s.arity == 1
                       and is_data(s.ret) and is_data(s.args[0])]
            stage_builders = {}
            # Constant maps are a common missing stage: the miner may learn
            # map(+1) but not map(-1), after which a four-stage chain cannot be
            # assembled.  Ten deterministic add/mul maps complete the chain
            # vocabulary; the terms stay inline (no new global primitives).
            for k in (-1, 0, 1, 2, 3):
                for op in ("add", "mul"):
                    name = f"stage_{op}_{k}"
                    lam = Lam((INT,), App(PrimRef(op), (Var(0), Const(k))))
                    lam_val = LamVal(lam.params, lam.body, ())
                    def _map_fn(call, xs, _f=lam_val):
                        return [call(_f, (x,)) for x in xs]
                    stages.append(prims.PrimSpec(
                        name, arrow(LIST_INT, LIST_INT), 1, _map_fn, "map"))
                    stage_builders[name] = (
                        lambda inner, _l=lam: App(PrimRef("map_Int_Int"),
                                                  (_l, inner)))
            # Predicate stages, but only for predicates the library did not
            # already mint as macros (avoids paying for redundant stages in
            # runs that learned them).
            lib_bodies = (" ".join(str(e.body) for e in self.library.entries)
                          if self.library is not None else "")
            wanted = [
                ("pos", App(PrimRef("lt"), (Const(0), Var(0))),
                 ("filter_Int", "lt 0, v0")),
                ("even", App(PrimRef("eq_int"),
                             (App(PrimRef("mod"), (Var(0), Const(2))), Const(0))),
                 ("filter_Int", "mod v0, 2")),
            ]
            for label, body, markers in wanted:
                if all(m in lib_bodies for m in markers):
                    continue
                name = f"stage_filter_{label}"
                lam = Lam((INT,), body)
                lam_val = LamVal(lam.params, lam.body, ())
                def _filter_fn(call, xs, _f=lam_val):
                    return [x for x in xs if call(_f, (x,))]
                stages.append(prims.PrimSpec(
                    name, arrow(LIST_INT, LIST_INT), 1, _filter_fn, "filter"))
                stage_builders[name] = (
                    lambda inner, _l=lam: App(PrimRef("filter_Int"),
                                              (_l, inner)))
            chain = synthesize_chain(
                problem, stages,
                max_stages=self._max_cost(),
                time_budget=min(1.2, budget),
                max_states_per_layer=80_000,
                verify_holdout=True,
                stage_builders=stage_builders,
            )
            if chain is not None:
                return (chain.program, "chain",
                        time.perf_counter() - t0, chain.candidates, chain.cost)
        # 3) full synthesis with learned abstractions + prior
        st = SearchStats()
        res = synthesize(
            problem,
            max_cost=self._max_cost(),
            time_budget=budget,
            max_candidates=max_candidates,
            prior=self.prior,
            extra_prims=extra,
            stats=st,
            verify_holdout=True,
        )
        if res is None and self.prior is not None and not isinstance(self.prior, NullPrior):
            # The learned prior reorders the enumeration.  A bad ordering can
            # push a low-cost solution past the candidate cap, so retry in the
            # neutral order before declaring failure.  This keeps learned
            # guidance an accelerator rather than a hard dependency.
            st_neutral = SearchStats()
            res = synthesize(
                problem,
                max_cost=self._max_cost(),
                time_budget=budget,
                max_candidates=max_candidates,
                prior=None,
                extra_prims=extra,
                stats=st_neutral,
                verify_holdout=True,
            )
            if res is not None:
                st = st_neutral
        if res is None and extra:
            # Last resort: search the base language without learned macros.
            # A bad abstraction can shadow the correct program; this keeps the
            # learner no worse than an untrained searcher at the same budget.
            st_base = SearchStats()
            res = synthesize(
                problem,
                max_cost=self._max_cost(),
                time_budget=budget,
                max_candidates=max_candidates,
                prior=None,
                extra_prims=(),
                stats=st_base,
                verify_holdout=True,
            )
            if res is not None:
                st = st_base
        if res is None:
            return None, "fail", time.perf_counter() - t0, st.candidates, 0
        return res.program, "search", time.perf_counter() - t0, st.candidates, res.cost

    def _max_cost(self) -> int:
        mc = self.cfg.max_cost
        for start, cost in self.cfg.max_cost_schedule:
            if len(self.rounds) >= start:
                mc = cost
        return mc

    # ---------------------------------------------------------------- learn
    def learn(self, task, program: Lam, method: str) -> None:
        if self.library is not None and Trace is not None:
            self.traces.append(Trace(problem=task.problem(), program=program,
                                     family=task.family, depth=task.depth))
        if self.memory is not None:
            try:
                self.memory.add(task.problem(), program,
                                extra={"family": task.family, "depth": task.depth})
            except Exception:
                pass

    def consolidate(self) -> dict:
        info: dict[str, Any] = {}
        if self.library is not None and self.traces:
            before = len(self.library.entries)
            total_new = 0
            # Iterated compression: mine, refactor the solved programs in terms
            # of the new macros, mine again.  This is what lets the library
            # discover macros over macros within a single sleep phase.
            for _pass in range(max(1, self.cfg.mine_passes)):
                new = self.library.mine(self.traces, max_new=12)
                if not new:
                    break
                total_new += len(new)
                rewritten = []
                for tr in self.traces:
                    try:
                        prog = self.library.refactor(tr.program)
                    except Exception:
                        prog = tr.program
                    rewritten.append(Trace(problem=tr.problem, program=prog,
                                           family=tr.family, depth=tr.depth))
                self.traces = rewritten
            info["library_new"] = total_new
            info["library_size"] = len(self.library.entries)
            info["library_before"] = before
            info["refactored_nodes"] = sum(
                self.library.nodes(tr.program) for tr in self.traces)
        if (self.cfg.use_prior and self._neural_prior is not None
                and self.traces and not self._prior_fit):
            try:
                # refit on the most recent traces (bounded memory)
                recent = self.traces[-250:]
                info["prior"] = self._neural_prior.fit(
                    [(t.problem, t.program) for t in recent], epochs=60)
                self.prior = self._neural_prior   # switch on learned heuristic
                self._prior_fit = True
            except Exception as exc:  # pragma: no cover
                info["prior_error"] = repr(exc)
        return info

    # ---------------------------------------------------------------- eval
    def evaluate(self, tag: str = "") -> dict:
        first_eval = len(self.evals) == 0
        rows = []
        for bucket in self.eval_sets:
            solved = 0
            unlocked = 0
            methods: dict[str, int] = {}
            elapsed = 0.0
            for ti, task in enumerate(bucket["tasks"]):
                problem = task.problem()
                t0 = time.perf_counter()
                prog = None
                method = "fail"
                if self.memory is not None:
                    for hit in self.memory.query(problem, k=2):
                        if verify_program(hit.program, problem.examples) and (
                                not problem.holdout
                                or verify_program(hit.program, problem.holdout)):
                            prog, method = hit.program, "memory"
                            break
                if prog is None:
                    eval_budget = (60.0 if self.cfg.eval_deterministic
                                   else self.cfg.eval_time_budget)
                    prog, method, _el, _c, _cost = self.solve(
                        task, budget=eval_budget,
                        max_candidates=self.cfg.eval_max_candidates)
                    method = method if prog is not None else "fail"
                ok = prog is not None and verify_program(prog, task.holdout)
                key = (bucket["family"], bucket["depth"], ti)
                if ok and key in self._initial_failed:
                    unlocked += 1
                if first_eval and not ok:
                    self._initial_failed.add(key)
                solved += int(ok)
                methods[method] = methods.get(method, 0) + 1
                elapsed += time.perf_counter() - t0
            rows.append({
                "family": bucket["family"],
                "depth": bucket["depth"],
                "n": len(bucket["tasks"]),
                "solved": solved,
                "rate": solved / len(bucket["tasks"]),
                "unlocked": unlocked,
                "methods": methods,
                "elapsed": round(elapsed, 3),
            })
        total_n = sum(r["n"] for r in rows)
        total_solved = sum(r["solved"] for r in rows)
        total_unlocked = sum(r["unlocked"] for r in rows)
        n_initial_failed = len(self._initial_failed) if not first_eval else total_n - total_solved
        rec = {
            "round": len(self.rounds),
            "tag": tag,
            "overall": total_solved / total_n if total_n else 0.0,
            "unlocked": total_unlocked,
            "initial_failed_n": n_initial_failed,
            "unlock_rate": (total_unlocked / n_initial_failed) if n_initial_failed else 0.0,
            "rows": rows,
            "library_size": len(self.library.entries) if self.library else 0,
            "memory_size": len(self.memory) if self.memory else 0,
            "wall": round(time.perf_counter() - self.t0, 2),
        }
        self.evals.append(rec)
        return rec

    # ---------------------------------------------------------------- run
    def run(self, rounds: Optional[int] = None, eval_every: Optional[int] = None,
            stop_at: Optional[float] = None, initial_eval: bool = True,
            final_eval: bool = True, should_stop=None) -> dict:
        n = rounds or self.cfg.rounds
        ee = eval_every if eval_every is not None else self.cfg.eval_every
        if initial_eval:
            self.evaluate("initial")
        for rnd in range(n):
            if should_stop is not None and should_stop():
                break
            if stop_at is not None and time.perf_counter() - self.t0 > stop_at:
                break
            task = self.propose_task()
            if task is None:
                continue
            fam, dep = task.family, task.depth
            seed = task.seed
            prog, method, elapsed, cands, cost = self.solve(task)
            solved = prog is not None and verify_program(prog, task.holdout)
            if solved:
                self.learn(task, prog, method)
                if self.failures and self.rng.random() < 0.2:
                    self.failures.pop(self.rng.randrange(len(self.failures)))
            else:
                if fam != "dream":
                    self.failures.append((fam, dep, seed))
                    if len(self.failures) > 200:
                        self.failures = self.failures[-200:]
            self.curriculum.update(fam, dep, solved)
            self.rounds.append(RoundRecord(
                rnd=rnd, family=fam, depth=dep, trial=self._next_seed,
                solved=solved, method=method, elapsed=round(elapsed, 3),
                cost=cost, candidates=cands,
                library_size=len(self.library.entries) if self.library else 0,
                memory_size=len(self.memory) if self.memory else 0))
            if (rnd + 1) % self.cfg.library_every == 0:
                self.consolidate()
            if (rnd + 1) % self.cfg.prior_every == 0 and not self._prior_fit:
                pass
            if (rnd + 1) % self.cfg.log_every == 0:
                recent = self.rounds[-self.cfg.log_every:]
                rate = sum(r.solved for r in recent) / len(recent)
                print(f"[{rnd+1:4d}] solve={rate:.2f} "
                      f"lib={len(self.library.entries) if self.library else 0} "
                      f"mem={len(self.memory) if self.memory else 0} "
                      f"wall={time.perf_counter()-self.t0:.0f}s", flush=True)
            if (rnd + 1) % ee == 0:
                rec = self.evaluate(f"round_{rnd+1}")
                print(f"    EVAL overall={rec['overall']:.3f}", flush=True)
        if final_eval:
            self.evaluate("final")
        summary = self.summary()
        if self.run_dir:
            self.save(self.run_dir)
        return summary

    # ---------------------------------------------------------------- io
    def summary(self) -> dict:
        return {
            "config": {k: v for k, v in asdict(self.cfg).items()},
            "rounds": [asdict(r) for r in self.rounds],
            "evals": self.evals,
            "final_eval": self.evals[-1] if self.evals else None,
            "wall": round(time.perf_counter() - self.t0, 2),
            "library_stats": self.library.stats() if self.library else {},
            "memory_stats": self.memory.stats() if self.memory else {},
            "n_traces": len(self.traces),
        }

    def save(self, run_dir) -> None:
        d = Path(run_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / "summary.json").write_text(json.dumps(self.summary(), indent=1))
        if self.library is not None:
            self.library.save(str(d / "library.json"))
        if self.memory is not None:
            self.memory.save(str(d / "memory.json"))
