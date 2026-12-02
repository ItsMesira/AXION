"""Tests for the PRAXIS neural layer.

Covers the learned primitive prior (NeuralPrior: problem-only features, BC
training on self-solved traces, save/load) and the from-scratch transformer
baseline (postfix encode/decode round-trip, causal-LM fitting, sampling).

Runtime target: under a minute.  The module-level fixtures build ~40 tasks,
solve ~20 of them with the enumerative synthesizer, and fit the transformer
only once.
"""
from __future__ import annotations

import math

import mlx.utils as mx_utils
import numpy as np
import pytest

from praxis.baselines import (
    NeuralBaseline,
    TransformerPolicy,
    decode_program,
    encode_program,
)
from praxis.neural_prior import FEATURE_DIM, NeuralPrior, VOCAB, problem_features
from praxis.prims import PRIMS
from praxis.search import Problem, synthesize, verify_program
from praxis.tasks import make_task
from praxis.term import App, Const, Lam, PrimRef, Term, Var
from praxis.types import BOOL, INT, LIST_INT

FAMILIES = ("ilist", "iagg", "ipred")
DEPTHS = (1, 2)
N_SOLVE = 20


def _build_tasks():
    tasks = []
    for family in FAMILIES:
        for depth in DEPTHS:
            for seed in range(1, 8):
                task = make_task(family, depth, seed)
                if task is not None:
                    tasks.append(task)
    return tasks


def _augment_traces(traces, limit=30):
    """Split solved problems into example subsets so the tiny LM gets ~30 items."""
    augmented = []
    for problem, program in traces:
        augmented.append((problem, program))
        examples = list(problem.examples)
        if len(examples) >= 4:
            half = len(examples) // 2
            for chunk in (examples[:half], examples[half:]):
                if len(chunk) >= 2:
                    augmented.append((
                        Problem(
                            name=problem.name + "#split",
                            input_type=problem.input_type,
                            output_type=problem.output_type,
                            examples=tuple(chunk),
                            holdout=problem.holdout,
                            family=problem.family,
                            depth=problem.depth,
                            meta=dict(problem.meta),
                        ),
                        program,
                    ))
    return augmented[:limit]


@pytest.fixture(scope="module")
def solved_traces():
    tasks = _build_tasks()
    assert len(tasks) >= 35, f"expected ~40 tasks, got {len(tasks)}"
    # Curriculum: solve the shallow tasks first so the fixture stays quick.
    ordered = sorted(
        tasks, key=lambda t: (t.depth, FAMILIES.index(t.family), t.seed)
    )
    traces = []
    for task in ordered[:N_SOLVE]:
        problem = task.problem()
        result = synthesize(problem, max_cost=6, time_budget=1.0)
        if result is None:
            continue
        assert verify_program(result.program, problem.examples)
        traces.append((problem, result.program))
    assert len(traces) >= 10, f"only {len(traces)} tasks solved"
    return tasks, traces


@pytest.fixture(scope="module")
def baseline_data(solved_traces):
    _, traces = solved_traces
    data = _augment_traces(traces)
    assert len(data) == 30
    for problem, program in data:
        assert verify_program(program, problem.examples)
    return data


@pytest.fixture(scope="module")
def trained_policy(baseline_data):
    policy = TransformerPolicy(seed=0)
    stats = policy.fit(baseline_data, epochs=2, batch_size=8)
    return policy, stats


# --------------------------------------------------------------- prior tests
def test_problem_features_do_not_leak_family(solved_traces):
    _, traces = solved_traces
    problem, _program = traces[0]
    features = problem_features(problem)
    assert features.shape == (FEATURE_DIM,)
    assert np.isfinite(features).all()
    # Family/depth/meta must not be read: identical examples, same features.
    clone = Problem(
        name="renamed", input_type=problem.input_type, output_type=problem.output_type,
        examples=problem.examples, holdout=problem.holdout,
        family="not-a-family", depth=99, meta={"chain": ["leaked"]},
    )
    assert np.array_equal(features, problem_features(clone))


def test_neural_prior_fit_score_save_load(solved_traces, tmp_path):
    _, traces = solved_traces
    problem, _program = traces[0]
    prior = NeuralPrior(seed=0)

    # Untrained scores are finite already.
    pre = prior.score(problem, PRIMS[VOCAB[0]])
    assert math.isfinite(pre)

    stats = prior.fit(traces, epochs=200)
    assert stats["n_traces"] == len(traces)
    assert math.isfinite(stats["final_loss"])
    assert stats["final_loss"] >= 0.0
    assert stats["final_loss"] < stats["initial_loss"], "BCE should decrease"
    assert stats["updates"] > 0
    assert prior.stats()["params"] > 0
    assert prior.stats()["vocab_size"] == len(VOCAB) == stats["vocab_size"]

    scores = [prior.score(problem, PRIMS[name]) for name in VOCAB]
    assert len(scores) == len(VOCAB)
    assert all(math.isfinite(s) for s in scores)
    assert all(s <= 1e-5 for s in scores), "log-probabilities must be <= 0"

    unknown = type("UnknownPrim", (), {"name": "__not_a_builtin__"})()
    assert prior.score(problem, unknown) == -10.0

    # The prior actually plugs into the synthesizer.
    result = synthesize(problem, max_cost=6, time_budget=2.0, prior=prior)
    assert result is not None

    path = tmp_path / "prior.npz"
    prior.save(path)
    assert path.exists()
    assert (tmp_path / "prior.npz.json").exists()

    reference = [prior.score(problem, PRIMS[name]) for name in VOCAB[:16]]
    loaded = NeuralPrior(seed=123).load(path)
    reloaded = [loaded.score(problem, PRIMS[name]) for name in VOCAB[:16]]
    assert reloaded == pytest.approx(reference, abs=1e-6)
    assert loaded.stats()["n_traces"] == len(traces)
    assert loaded.stats()["trained"] is True

    class_loaded = NeuralPrior.load(path)  # class-level convenience path
    assert class_loaded.stats()["vocab_size"] == len(VOCAB)


def test_neural_prior_empty_fit_is_safe(tmp_path):
    prior = NeuralPrior(seed=2)
    stats = prior.fit([], epochs=10)
    assert stats["n_traces"] == 0
    assert math.isfinite(stats["loss"])
    problem = Problem(
        "manual", LIST_INT, INT, (((1, 2, 3), 6), ((4, 5), 9)),
    )
    assert math.isfinite(prior.score(problem, PRIMS[VOCAB[0]]))
    # An untrained checkpoint still round-trips through save/load.
    path = tmp_path / "empty.npz"
    prior.save(path)
    loaded = NeuralPrior(seed=9).load(path)
    assert math.isfinite(loaded.score(problem, PRIMS[VOCAB[0]]))


# ------------------------------------------------------------ baseline tests
def _known_first_order_programs():
    """Hand-built typed programs guaranteeing the postfix round-trip coverage."""
    return (
        (LIST_INT, LIST_INT, Lam((LIST_INT,), Var(0))),
        (LIST_INT, LIST_INT, Lam((LIST_INT,), App(PrimRef("rev_LInt"), (Var(0),)))),
        (LIST_INT, INT, Lam((LIST_INT,), App(PrimRef("sum_int"), (Var(0),)))),
        (INT, INT, Lam((INT,), App(PrimRef("add"), (Const(1), Var(0))))),
        (LIST_INT, LIST_INT, Lam((LIST_INT,), App(
            PrimRef("sort_LInt"), (App(PrimRef("rev_LInt"), (Var(0),)),)))),
        (INT, BOOL, Lam((INT,), App(PrimRef("eq_int"), (Var(0), Const(2))))),
    )


def test_encode_decode_roundtrip(solved_traces):
    _, traces = solved_traces

    # Explicit checks of the specified postfix token scheme.
    identity = Lam((LIST_INT,), App(PrimRef("rev_LInt"), (Var(0),)))
    assert encode_program(identity) == ["VAR0", "P:rev_LInt"]
    increment = Lam((INT,), App(PrimRef("add"), (Const(1), Var(0))))
    assert encode_program(increment) == ["C:1", "VAR0", "P:add"]

    # At least the five requested programs always round-trip, independent of
    # which traces the synthesizer happened to solve.
    for input_type, output_type, program in _known_first_order_programs():
        body = decode_program(encode_program(program), input_type, output_type)
        assert body == program.body, str(program)
    # Decoder must reject ill-typed / malformed token sequences.
    assert decode_program(["VAR0", "P:sum_int"], INT, INT) is None
    assert decode_program(["BOGUS"], LIST_INT, LIST_INT) is None
    assert decode_program(["VAR0"], LIST_INT, INT) is None

    checked = 0
    for problem, program in traces:
        tokens = encode_program(program)
        assert isinstance(tokens, list) and all(isinstance(t, str) for t in tokens)
        body = decode_program(tokens, problem.input_type, problem.output_type)
        if body is None:
            continue  # higher-order lambdas are outside the postfix fragment
        assert body == program.body
        wrapped = Lam((problem.input_type,), body)
        assert verify_program(wrapped, problem.examples)
        checked += 1
    assert checked >= 5, f"only {checked} first-order programs round-tripped"


def test_transformer_policy_fit_and_generate(trained_policy, solved_traces):
    policy, stats = trained_policy
    tasks, _traces = solved_traces
    assert stats["n_traces"] == 30
    assert math.isfinite(stats["loss"])
    assert stats["loss"] < stats["initial_loss"], "LM loss should decrease"
    assert stats["vocab_size"] > 4
    assert stats["params"] > 1_000

    problem = tasks[0].problem()
    programs = policy.generate(problem, k=32, temperature=0.8, top_k=8)
    assert isinstance(programs, list)
    # Sampling must produce at least one decodable program somewhere (the
    # number of unique decodable samples depends on the learned distribution).
    total_generated = 0
    for task in tasks[:6]:
        total_generated += len(policy.generate(task.problem(), k=32))
    assert total_generated >= 1
    for program in programs:
        assert isinstance(program, Term) and isinstance(program, Lam)
        assert program.params == (problem.input_type,)
        # Everything generate() returns is genuinely decodable, first-order.
        body = decode_program(
            encode_program(program), problem.input_type, problem.output_type
        )
        assert body is not None and body == program.body


def test_transformer_policy_save_load(trained_policy, solved_traces, tmp_path):
    policy, _stats = trained_policy
    tasks, _traces = solved_traces
    problem = tasks[0].problem()
    path = tmp_path / "policy.npz"
    policy.save(path)
    assert path.exists() and (tmp_path / "policy.npz.json").exists()

    loaded = TransformerPolicy(seed=7).load(path)
    assert loaded.stats()["vocab_size"] == policy.stats()["vocab_size"]
    assert loaded.vocab == policy.vocab

    def flat(model):
        return {k: np.asarray(v) for k, v in mx_utils.tree_flatten(model.parameters())}

    original, restored = flat(policy.model), flat(loaded.model)
    assert set(original) == set(restored)
    for key in original:
        assert np.array_equal(original[key], restored[key]), key

    first = [str(p) for p in policy.generate(problem, k=16)]
    second = [str(p) for p in loaded.generate(problem, k=16)]
    assert first == second


def test_neural_baseline_sample_and_check(trained_policy, solved_traces):
    policy, _stats = trained_policy
    tasks, _traces = solved_traces
    baseline = NeuralBaseline(policy=policy)
    problem = tasks[0].problem()
    result = baseline.solve(problem, k=32)
    if result is not None:
        assert isinstance(result, Lam)
        assert verify_program(result, problem.examples)
    assert baseline.stats()["trained"] is True
