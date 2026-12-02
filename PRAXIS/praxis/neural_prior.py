"""PRAXIS learned primitive prior (P0).

A tiny MLX model that predicts which primitive names are likely to appear in a
solved program, conditioned **only on features of the Problem** (types and
example statistics).  It is trained exclusively on traces the synthesizer
itself has already solved, so it is a self-supervised ordering heuristic, not a
pretrained model and not a source of task/family information.

The class implements praxis.search.Prior, so it can be passed directly to
praxis.search.synthesize as prior=....  score() is the log-softmax probability
of a primitive's name under the model; unknown names (e.g. learned abstractions
outside the fixed builtin vocabulary) score a constant -10.0.

Reproducibility: the MLX RNG is seeded from seed before parameter
initialisation and at the start of every fit(); batch order comes from a numpy
PCG64 generator seeded the same way.  On the same machine, fitting the same
traces twice yields the same loss.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Sequence

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import mlx.utils as mx_utils
import numpy as np

from .prims import BUILTIN_NAMES
from .search import Prior, Problem
from .term import PrimRef, Term, subterms
from .types import DATA_TYPES, Type

# Fixed label vocabulary: every builtin primitive name, sorted, captured once
# at import time.  Learned abstractions registered later are *not* added, so
# the label space (and therefore saved checkpoints) stays stable.
VOCAB: tuple[str, ...] = tuple(sorted(BUILTIN_NAMES))
VOCAB_INDEX: dict[str, int] = {name: i for i, name in enumerate(VOCAB)}

# Feature layout (must stay stable: checkpoints depend on it):
#   [0:6]   input type one-hot  over DATA_TYPES
#   [6:12]  output type one-hot over DATA_TYPES
#   [12]    fraction of bool outputs
#   [13]    fraction of list outputs
#   [14]    mean output length (squashed)
#   [15]    mean output/input length ratio (squashed)
#   [16]    fraction of list outputs that are sorted
#   [17]    distinct-output fraction
#   [18]    min int output (squashed)
#   [19]    max int output (squashed)
#   [20]    mean input length (squashed)
#   [21]    int range over inputs (squashed)
#   [22]    fraction of negative ints in inputs
#   [23]    mean string length in inputs (squashed)
TYPE_SLOTS = 6
FEATURE_DIM = 2 * TYPE_SLOTS + 8 + 4  # = 24, see layout above
_TYPE_INDEX: dict[Type, int] = {ty: i for i, ty in enumerate(DATA_TYPES)}

_UNKNOWN_SCORE = -10.0


# ------------------------------------------------------------------ features
def _squash(x: float, scale: float) -> float:
    """Bounded, finite feature value in (-1, 1)."""
    if not math.isfinite(x) or scale <= 0:
        return 0.0
    return math.tanh(x / scale)


def _length(value: Any) -> int:
    if isinstance(value, (list, tuple, str)):
        return len(value)
    return 0


def _collect_ints(value: Any, out: list[int]) -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        out.append(value)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_ints(item, out)


def _collect_strs(value: Any, out: list[str]) -> None:
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_strs(item, out)


def _is_sorted(value: Any) -> bool:
    if not isinstance(value, (list, tuple)):
        return False
    try:
        return list(value) == sorted(value)
    except TypeError:
        return False


def _value_key(value: Any) -> str:
    try:
        return repr(value)
    except Exception:  # pragma: no cover - values are plain Python data
        return "?"


def problem_features(problem: Problem) -> np.ndarray:
    """Fixed-length float32 feature vector computed from the Problem only."""
    feats = np.zeros(FEATURE_DIM, dtype=np.float32)
    in_ty = _TYPE_INDEX.get(problem.input_type)
    out_ty = _TYPE_INDEX.get(problem.output_type)
    if in_ty is not None:
        feats[in_ty] = 1.0
    if out_ty is not None:
        feats[TYPE_SLOTS + out_ty] = 1.0

    inputs = [x for x, _ in problem.examples]
    outputs = [y for _, y in problem.examples]
    n = len(problem.examples)
    if n == 0:
        return feats

    # ---- output statistics
    feats[12] = sum(isinstance(y, bool) for y in outputs) / n
    feats[13] = sum(isinstance(y, (list, tuple)) for y in outputs) / n
    feats[14] = _squash(sum(_length(y) for y in outputs) / n, 8.0)

    ratios = []
    for x, y in problem.examples:
        if isinstance(x, (list, tuple, str)) and isinstance(y, (list, tuple, str)):
            ratios.append(_length(y) / max(1, _length(x)))
    feats[15] = _squash(sum(ratios) / len(ratios), 4.0) if ratios else 0.0

    list_outs = [y for y in outputs if isinstance(y, (list, tuple))]
    if list_outs:
        feats[16] = sum(_is_sorted(y) for y in list_outs) / len(list_outs)
    feats[17] = len({_value_key(y) for y in outputs}) / n

    ints_out: list[int] = []
    _collect_ints(outputs, ints_out)
    if ints_out:
        feats[18] = _squash(min(ints_out), 10.0)
        feats[19] = _squash(max(ints_out), 10.0)

    # ---- input statistics
    feats[20] = _squash(sum(_length(x) for x in inputs) / n, 8.0)

    ints_in: list[int] = []
    _collect_ints(inputs, ints_in)
    if ints_in:
        feats[21] = _squash(max(ints_in) - min(ints_in), 10.0)
        feats[22] = sum(1 for v in ints_in if v < 0) / len(ints_in)

    strs_in: list[str] = []
    _collect_strs(inputs, strs_in)
    if strs_in:
        feats[23] = _squash(sum(len(s) for s in strs_in) / len(strs_in), 8.0)
    return feats


def _label_vector(program: Term) -> np.ndarray:
    """Multi-hot label: which builtin primitive names occur in the program."""
    labels = np.zeros(len(VOCAB), dtype=np.float32)
    for sub in subterms(program):
        if isinstance(sub, PrimRef):
            idx = VOCAB_INDEX.get(sub.name)
            if idx is not None:
                labels[idx] = 1.0
    return labels


def _coerce_trace(trace: Any) -> tuple[Problem, Term] | None:
    """Accept (Problem, Term) tuples or objects with .problem/.program."""
    problem = getattr(trace, "problem", None)
    program = getattr(trace, "program", None)
    if problem is None and isinstance(trace, (tuple, list)) and len(trace) == 2:
        problem, program = trace
    if isinstance(problem, Problem) and isinstance(program, Term):
        return problem, program
    return None


# --------------------------------------------------------------------- model
class _PriorMLP(nn.Module):
    """Two-hidden-layer MLP mapping problem features to primitive logits."""

    def __init__(self, in_dim: int, hidden: int, out_dim: int) -> None:
        super().__init__()
        self.fc1 = nn.Linear(in_dim, hidden)
        self.fc2 = nn.Linear(hidden, hidden)
        self.out = nn.Linear(hidden, out_dim)

    def __call__(self, x: mx.array) -> mx.array:
        x = nn.gelu(self.fc1(x))
        x = nn.gelu(self.fc2(x))
        return self.out(x)


def _bce_with_logits(logits: mx.array, targets: mx.array) -> mx.array:
    """Numerically stable mean binary cross-entropy with logits."""
    loss = mx.maximum(logits, 0) - logits * targets + mx.log1p(mx.exp(-mx.abs(logits)))
    return mx.mean(loss)


class _DualLoad:
    """Descriptor: Model.load(path) builds one; instance .load(path) loads in place."""

    def __init__(self, fn):
        self._fn = fn
        self.__doc__ = fn.__doc__

    def __get__(self, obj, objtype=None):
        def load(path):
            target = obj if obj is not None else objtype()
            return self._fn(target, path)

        load.__name__ = "load"
        load.__doc__ = self._fn.__doc__
        return load


def _flat_params(model: nn.Module) -> dict[str, np.ndarray]:
    return {k: np.asarray(v) for k, v in mx_utils.tree_flatten(model.parameters())}


def _load_flat_params(model: nn.Module, arrays: dict[str, np.ndarray]) -> None:
    weights = {k: mx.array(np.asarray(v, dtype=np.float32)) for k, v in arrays.items()}
    model.update(mx_utils.tree_unflatten(list(weights.items())))


# ------------------------------------------------------------------- public
class NeuralPrior(Prior):
    """Learned ordering prior over primitive names, trained on solved traces.

    Usage::

        prior = NeuralPrior(seed=0)
        stats = prior.fit([(problem, program), ...])
        result = search.synthesize(problem, prior=prior)
        prior.save("prior.npz")
        loaded = NeuralPrior(seed=0).load("prior.npz")   # or NeuralPrior.load("prior.npz")
    """

    def __init__(self, seed: int = 0, hidden: int = 64, lr: float = 1e-3) -> None:
        self.seed = int(seed)
        self.hidden = int(hidden)
        self.lr = float(lr)
        self._n_traces = 0
        self._epochs = 0
        self._last_loss: float | None = None
        self._initial_loss: float | None = None
        self._trained = False
        mx.random.seed(self.seed)
        self.model = _PriorMLP(FEATURE_DIM, self.hidden, len(VOCAB))
        mx.eval(self.model.parameters())

    # -- training
    def fit(self, traces: Sequence[Any], epochs: int = 200, verbose: bool = False) -> dict:
        """Train on traces of (Problem, Lam) pairs (or .problem/.program objects).

        Returns a stats dict with keys loss/final_loss, initial_loss, n_traces,
        epochs, updates, vocab_size, params.  Empty trace lists are handled
        without crashing (no optimisation step).
        """
        pairs = [pair for pair in (_coerce_trace(t) for t in traces) if pair is not None]
        self._n_traces = len(pairs)
        if not pairs:
            self._epochs = 0
            self._initial_loss = 0.0
            self._last_loss = 0.0
            return {
                "loss": 0.0,
                "final_loss": 0.0,
                "initial_loss": 0.0,
                "n_traces": 0,
                "epochs": 0,
                "updates": 0,
                "vocab_size": len(VOCAB),
                "feature_dim": FEATURE_DIM,
                "params": self._param_count(),
                "history": [],
            }

        x_np = np.stack([problem_features(problem) for problem, _ in pairs]).astype(np.float32)
        y_np = np.stack([_label_vector(program) for _, program in pairs]).astype(np.float32)

        # Re-initialise from the same seed, so fit() is a pure function of
        # (traces, seed, hidden, lr, epochs) regardless of prior calls.
        mx.random.seed(self.seed)
        self.model = _PriorMLP(FEATURE_DIM, self.hidden, len(VOCAB))
        mx.eval(self.model.parameters())

        optimizer = optim.Adam(learning_rate=self.lr)
        optimizer.init(self.model.trainable_parameters())
        loss_and_grad = nn.value_and_grad(
            self.model, lambda model, xb, yb: _bce_with_logits(model(xb), yb)
        )

        n = len(pairs)
        batch = min(8, n)
        rng = np.random.default_rng(self.seed)
        self._initial_loss = self._eval_loss(loss_and_grad, x_np, y_np)
        history: list[float] = []
        updates = 0
        for epoch in range(int(epochs)):
            order = rng.permutation(n)
            total = 0.0
            seen = 0
            for start in range(0, n, batch):
                idx = order[start:start + batch]
                xb = mx.array(x_np[idx])
                yb = mx.array(y_np[idx])
                loss, grads = loss_and_grad(self.model, xb, yb)
                optimizer.update(self.model, grads)
                mx.eval(self.model.parameters(), optimizer.state, loss)
                total += float(loss) * len(idx)
                seen += len(idx)
                updates += 1
            history.append(total / max(1, seen))
            if verbose and (epoch % 20 == 0 or epoch == int(epochs) - 1):
                print(f"[NeuralPrior] epoch {epoch + 1}/{epochs} loss {history[-1]:.5f}")

        self._epochs = int(epochs)
        self._last_loss = history[-1] if history else self._initial_loss
        self._trained = True
        return {
            "loss": self._last_loss,
            "final_loss": self._last_loss,
            "initial_loss": self._initial_loss,
            "n_traces": n,
            "epochs": self._epochs,
            "updates": updates,
            "vocab_size": len(VOCAB),
            "feature_dim": FEATURE_DIM,
            "params": self._param_count(),
            "history": history,
        }

    def _eval_loss(self, loss_and_grad, x_np: np.ndarray, y_np: np.ndarray) -> float:
        losses = []
        for start in range(0, len(x_np), 8):
            xb = mx.array(x_np[start:start + 8])
            yb = mx.array(y_np[start:start + 8])
            loss, _grads = loss_and_grad(self.model, xb, yb)
            mx.eval(loss)
            losses.append(float(loss))
        return sum(losses) / max(1, len(losses))

    # -- inference
    def score(self, problem: Problem, spec: Any) -> float:
        """Log-softmax probability of spec.name; -10.0 for unknown names."""
        name = getattr(spec, "name", spec if isinstance(spec, str) else None)
        if not isinstance(name, str):
            return _UNKNOWN_SCORE
        idx = VOCAB_INDEX.get(name)
        if idx is None:
            kind = getattr(spec, "kind", "")
            if kind == "abstraction":
                # Learned abstraction: score neutrally instead of burying it.
                return -1.0
            return _UNKNOWN_SCORE
        feats = mx.array(problem_features(problem)[None, :])
        logits = self.model(feats)[0]
        log_probs = logits - mx.logsumexp(logits, axis=0)
        mx.eval(log_probs)
        value = float(np.asarray(log_probs, dtype=np.float32)[idx])
        if not math.isfinite(value):
            return _UNKNOWN_SCORE
        return float(max(-60.0, min(0.0, value)))

    def score_all(self, problem: Problem) -> dict[str, float]:
        """Log-softmax scores for every name in the fixed vocabulary."""
        feats = mx.array(problem_features(problem)[None, :])
        logits = self.model(feats)[0]
        log_probs = logits - mx.logsumexp(logits, axis=0)
        mx.eval(log_probs)
        values = np.asarray(log_probs, dtype=np.float32)
        return {name: float(max(-60.0, min(0.0, values[i]))) for i, name in enumerate(VOCAB)}

    # -- persistence
    def save(self, path: str | Path) -> Path:
        """Save weights plus fixed-vocab metadata; writes path and path.json."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "format": "praxis-neural-prior",
            "version": 1,
            "vocab": list(VOCAB),
            "feature_dim": FEATURE_DIM,
            "hidden": self.hidden,
            "seed": self.seed,
            "lr": self.lr,
            "n_traces": self._n_traces,
            "epochs": self._epochs,
            "last_loss": self._last_loss,
            "initial_loss": self._initial_loss,
            "trained": self._trained,
        }
        with open(path, "wb") as fh:
            np.savez(fh, **_flat_params(self.model))
        path.with_name(path.name + ".json").write_text(
            json.dumps(meta, indent=2, sort_keys=True, default=str), encoding="utf-8"
        )
        return path

    @_DualLoad
    def load(self, path: str | Path) -> "NeuralPrior":
        """Load a checkpoint saved by save() (works on the class or an instance)."""
        path = Path(path)
        meta = json.loads(path.with_name(path.name + ".json").read_text(encoding="utf-8"))
        if tuple(meta.get("vocab", ())) != VOCAB:
            raise ValueError("checkpoint vocabulary does not match this build's builtin vocabulary")
        self.seed = int(meta.get("seed", self.seed))
        self.hidden = int(meta.get("hidden", self.hidden))
        self.lr = float(meta.get("lr", self.lr))
        mx.random.seed(self.seed)
        self.model = _PriorMLP(FEATURE_DIM, self.hidden, len(VOCAB))
        with np.load(path) as data:
            arrays = {key: data[key] for key in data.files}
        _load_flat_params(self.model, arrays)
        mx.eval(self.model.parameters())
        self._n_traces = int(meta.get("n_traces", 0))
        self._epochs = int(meta.get("epochs", 0))
        self._last_loss = meta.get("last_loss")
        self._initial_loss = meta.get("initial_loss")
        self._trained = bool(meta.get("trained", False))
        return self

    # -- introspection
    def _param_count(self) -> int:
        return int(sum(v.size for _, v in mx_utils.tree_flatten(self.model.parameters())))

    def stats(self) -> dict:
        return {
            "feature_dim": FEATURE_DIM,
            "vocab_size": len(VOCAB),
            "hidden": self.hidden,
            "seed": self.seed,
            "lr": self.lr,
            "params": self._param_count(),
            "trained": self._trained,
            "n_traces": self._n_traces,
            "epochs": self._epochs,
            "initial_loss": self._initial_loss,
            "last_loss": self._last_loss,
            "device": str(mx.default_device()),
        }
