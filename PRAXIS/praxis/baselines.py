"""PRAXIS from-scratch transformer baseline (P1).

This module is deliberately *not* a synthesizer: it is the neural foil.  It
trains a small decoder-only transformer on the same self-solved traces the
neural prior sees (problem tokens -> program tokens, causal LM), samples
program token sequences, and type-directed-decodes them into terms.  A sampled
term counts as a solve only if it passes the problem's visible examples.

Nothing here is pretrained and nothing touches the network: the only training
signal is PRAXIS's own solved traces.

Token scheme
------------
Programs are encoded in postfix order, exactly as specified:

    Var(i)                 -> "VAR" + i
    Const(c)               -> "C:" + repr(c)
    App(PrimRef(name), as) -> encode(arg) for each arg, then "P:" + name

For higher-order arguments (a Lam inside App), encode_program additionally
emits a "LAM:<param type tags>" token after the body; the decoder only
guarantees round-trips for the first-order fragment (which is all the
type-directed stack decoder can type without lexical scope).  Problems are
serialized structurally: type tags, then up to MAX_EXAMPLES (input -> output)
example encodings, then a PGM marker; the program tokens follow during
training, terminated by EOS.
"""
from __future__ import annotations

import ast
import json
import math
from pathlib import Path
from typing import Any, Sequence

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import mlx.utils as mx_utils
import numpy as np

from .prims import PRIMS
from .search import Problem, verify_program
from .term import App, Const, Lam, PrimRef, Term, Var
from .types import BOOL, INT, STR, Type, type_tag

# Special tokens, always first in the vocabulary and therefore stable.
PAD = "<pad>"
BOS = "<bos>"
EOS = "<eos>"
UNK = "<unk>"
SPECIAL_TOKENS: tuple[str, ...] = (PAD, BOS, EOS, UNK)

PROGRAM_MARKER = "PGM"
MAX_EXAMPLES = 6
MAX_NEW_TOKENS = 48


# --------------------------------------------------------------- tokenisation
def _const_type(value: Any) -> Type | None:
    if isinstance(value, bool):
        return BOOL
    if isinstance(value, int):
        return INT
    if isinstance(value, str):
        return STR
    return None


def _parse_const(text: str) -> tuple[Any, Any]:
    """Parse a C: payload; returns (value, type) or (None, None) on failure."""
    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None, None
    ty = _const_type(value)
    if ty is None:
        return None, None
    return value, ty


def _encode_term(term: Term) -> list[str]:
    if isinstance(term, Var):
        return ["VAR" + str(term.idx)]
    if isinstance(term, Const):
        return ["C:" + repr(term.value)]
    if isinstance(term, App):
        if not isinstance(term.fn, PrimRef):
            raise ValueError("only primitive applications are encodable")
        tokens: list[str] = []
        for arg in term.args:
            tokens.extend(_encode_term(arg))
        tokens.append("P:" + term.fn.name)
        return tokens
    if isinstance(term, Lam):
        tokens = _encode_term(term.body)
        tokens.append("LAM:" + ",".join(type_tag(p) for p in term.params))
        return tokens
    raise ValueError("unsupported term: " + repr(term))


def encode_program(program: Term) -> list[str]:
    """Encode a unary Lam program (or a bare body term) into postfix tokens."""
    if isinstance(program, Lam):
        if len(program.params) != 1:
            raise ValueError("PRAXIS programs are unary lambdas")
        return _encode_term(program.body)
    if isinstance(program, Term):
        return _encode_term(program)
    raise TypeError("encode_program expects a Term")


def _value_tokens(value: Any) -> list[str]:
    if isinstance(value, bool):
        return ["B:1" if value else "B:0"]
    if isinstance(value, int):
        return ["I:" + str(value)]
    if isinstance(value, str):
        return ["S:" + value]
    if isinstance(value, (list, tuple)):
        tokens = ["LB"]
        for item in value:
            tokens.extend(_value_tokens(item))
        tokens.append("LE")
        return tokens
    return ["?"]


def serialize_problem(problem: Problem, max_examples: int = MAX_EXAMPLES) -> list[str]:
    """Serialize a problem to structural tokens (types, examples, PGM marker)."""
    tokens = [
        BOS,
        "TIN:" + type_tag(problem.input_type),
        "TOUT:" + type_tag(problem.output_type),
    ]
    for x, y in problem.examples[:max_examples]:
        tokens.append("EX")
        tokens.extend(_value_tokens(x))
        tokens.append("IO")
        tokens.extend(_value_tokens(y))
    tokens.append(PROGRAM_MARKER)
    return tokens


def decode_program(tokens: Sequence[str], input_type: Type, output_type: Type) -> Term | None:
    """Type-directed stack decoder: tokens -> a well-typed Term of output_type.

    Starts with a single stack entry Var(0) : input_type (the input binding).
    VAR0 pushes a Var(0) : input_type reference, C:<literal> pushes a typed
    constant, and P:<name> pops the primitive's arity arguments (in reverse,
    checking each type) and pushes the application.  Returns the remaining
    program term iff exactly one well-typed term above the input binding is
    left and it has output_type; otherwise None.
    """
    stack: list[tuple[Term, Type]] = [(Var(0), input_type)]
    for token in tokens:
        if token == EOS or token == PAD:
            break
        if token == BOS or token == UNK:
            continue
        if token.startswith("VAR"):
            try:
                idx = int(token[3:])
            except ValueError:
                return None
            if idx != 0:
                return None
            stack.append((Var(0), input_type))
        elif token.startswith("C:"):
            value, ty = _parse_const(token[2:])
            if ty is None:
                return None
            stack.append((Const(value), ty))
        elif token.startswith("P:"):
            spec = PRIMS.get(token[2:])
            if spec is None or len(stack) - 1 < spec.arity:
                return None
            args: list[Term] = []
            for expected in reversed(spec.args):
                term, ty = stack.pop()
                if ty != expected:
                    return None
                args.append(term)
            args.reverse()
            stack.append((App(PrimRef(spec.name), tuple(args)), spec.ret))
        else:
            return None
    if len(stack) != 2:
        return None
    term, ty = stack[1]
    if ty != output_type:
        return None
    return term


def _coerce_trace(trace: Any) -> tuple[Problem, Term] | None:
    problem = getattr(trace, "problem", None)
    program = getattr(trace, "program", None)
    if problem is None and isinstance(trace, (tuple, list)) and len(trace) == 2:
        problem, program = trace
    if isinstance(problem, Problem) and isinstance(program, Term):
        return problem, program
    return None


# --------------------------------------------------------------------- model
def _causal_mask(length: int) -> mx.array:
    row = mx.arange(length)[:, None]
    col = mx.arange(length)[None, :]
    return mx.where(row < col, mx.array(-1e9, mx.float32), mx.array(0.0, mx.float32))


class _Attention(nn.Module):
    def __init__(self, d_model: int, n_heads: int) -> None:
        super().__init__()
        if d_model % n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads")
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.proj = nn.Linear(d_model, d_model)

    def _split_heads(self, tensor: mx.array, batch: int, length: int) -> mx.array:
        shaped = tensor.reshape(batch, length, self.n_heads, self.head_dim)
        return mx.transpose(shaped, (0, 2, 1, 3))

    def __call__(self, x: mx.array, mask: mx.array) -> mx.array:
        batch, length, d_model = x.shape
        qkv = self.qkv(x)
        q = self._split_heads(qkv[:, :, :d_model], batch, length)
        k = self._split_heads(qkv[:, :, d_model:2 * d_model], batch, length)
        v = self._split_heads(qkv[:, :, 2 * d_model:], batch, length)
        scale = 1.0 / math.sqrt(self.head_dim)
        scores = (q @ mx.transpose(k, (0, 1, 3, 2))) * scale + mask
        probs = mx.softmax(scores, axis=-1)
        out = probs @ v
        out = mx.transpose(out, (0, 2, 1, 3)).reshape(batch, length, d_model)
        return self.proj(out)


class _Block(nn.Module):
    def __init__(self, d_model: int, n_heads: int, mlp_ratio: int = 4) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = _Attention(d_model, n_heads)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, mlp_ratio * d_model),
            nn.GELU(),
            nn.Linear(mlp_ratio * d_model, d_model),
        )

    def __call__(self, x: mx.array, mask: mx.array) -> mx.array:
        x = x + self.attn(self.ln1(x), mask)
        x = x + self.mlp(self.ln2(x))
        return x


class _TransformerLM(nn.Module):
    """Small pre-norm decoder-only transformer (causal LM over token ids)."""

    def __init__(self, vocab_size: int, d_model: int = 64, n_layers: int = 2,
                 n_heads: int = 2, ctx: int = 256) -> None:
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.n_layers = n_layers
        self.n_heads = n_heads
        self.ctx = ctx
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(ctx, d_model)
        self.blocks = [_Block(d_model, n_heads) for _ in range(n_layers)]
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size)

    def __call__(self, idx: mx.array, key_padding: mx.array | None = None) -> mx.array:
        batch, length = idx.shape
        if length > self.ctx:
            raise ValueError("sequence longer than context")
        x = self.tok_emb(idx) + self.pos_emb(mx.arange(length))[None, :, :]
        mask = _causal_mask(length)
        if key_padding is not None:
            pad = key_padding[:, None, None, :]
            mask = mask[None, None, :, :] + mx.where(
                pad, mx.array(-1e9, mx.float32), mx.array(0.0, mx.float32)
            )
        for block in self.blocks:
            x = block(x, mask)
        x = self.ln_f(x)
        return self.head(x)


# ---------------------------------------------------------------- save/load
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


# ------------------------------------------------------------------- policy
class TransformerPolicy:
    """From-scratch causal transformer over problem + program tokens.

    __init__ stores hyperparameters; the vocabulary is built from the traces
    during fit().  Use generate() to sample programs for a problem.
    """

    def __init__(self, seed: int = 0, d_model: int = 64, n_layers: int = 2,
                 n_heads: int = 2, ctx: int = 256, lr: float = 1e-3) -> None:
        self.seed = int(seed)
        self.d_model = int(d_model)
        self.n_layers = int(n_layers)
        self.n_heads = int(n_heads)
        self.ctx = int(ctx)
        self.lr = float(lr)
        self.vocab: list[str] = []
        self._token_to_id: dict[str, int] = {}
        self.model: _TransformerLM | None = None
        self._trained = False
        self._n_traces = 0
        self._epochs = 0
        self._initial_loss: float | None = None
        self._last_loss: float | None = None

    # -- vocab / ids
    def _build_vocab(self, pairs: Sequence[tuple[Problem, Term]]) -> None:
        tokens: set[str] = set()
        for problem, program in pairs:
            tokens.update(serialize_problem(problem))
            tokens.update(encode_program(program))
        self.vocab = list(SPECIAL_TOKENS) + sorted(tokens)
        self._token_to_id = {token: i for i, token in enumerate(self.vocab)}

    @property
    def pad_id(self) -> int:
        return self._token_to_id[PAD]

    @property
    def eos_id(self) -> int:
        return self._token_to_id[EOS]

    @property
    def unk_id(self) -> int:
        return self._token_to_id[UNK]

    def _ids(self, tokens: Sequence[str]) -> list[int]:
        return [self._token_to_id.get(token, self.unk_id) for token in tokens]

    # -- training
    def fit(self, traces: Sequence[Any], epochs: int = 8, batch_size: int = 8,
            verbose: bool = False) -> dict:
        pairs = [pair for pair in (_coerce_trace(t) for t in traces) if pair is not None]
        self._n_traces = len(pairs)
        if not pairs:
            self._trained = False
            return {
                "loss": 0.0,
                "final_loss": 0.0,
                "initial_loss": 0.0,
                "n_traces": 0,
                "epochs": 0,
                "updates": 0,
                "vocab_size": 0,
                "params": 0,
            }

        self._build_vocab(pairs)
        mx.random.seed(self.seed)
        self.model = _TransformerLM(
            len(self.vocab), self.d_model, self.n_layers, self.n_heads, self.ctx
        )
        mx.eval(self.model.parameters())

        sequences = []
        for problem, program in pairs:
            ids = self._ids(serialize_problem(problem) + encode_program(program) + [EOS])
            if len(ids) > self.ctx:
                ids = [ids[0]] + ids[-(self.ctx - 1):]
            sequences.append(ids)

        optimizer = optim.Adam(learning_rate=self.lr)
        optimizer.init(self.model.trainable_parameters())
        loss_and_grad = nn.value_and_grad(self.model, self._masked_loss)

        batch_size = max(1, int(batch_size))
        rng = np.random.default_rng(self.seed)
        self._initial_loss = self._eval_loss(loss_and_grad, sequences, batch_size)
        history: list[float] = []
        updates = 0
        n = len(sequences)
        for epoch in range(int(epochs)):
            order = rng.permutation(n)
            total = 0.0
            seen = 0
            for start in range(0, n, batch_size):
                chosen = [sequences[i] for i in order[start:start + batch_size]]
                x_np, y_np, pad_np = self._make_batch(chosen)
                loss, grads = loss_and_grad(
                    self.model, mx.array(x_np), mx.array(y_np), mx.array(pad_np)
                )
                optimizer.update(self.model, grads)
                mx.eval(self.model.parameters(), optimizer.state, loss)
                total += float(loss) * len(chosen)
                seen += len(chosen)
                updates += 1
            history.append(total / max(1, seen))
            if verbose and (epoch % 5 == 0 or epoch == int(epochs) - 1):
                print(f"[TransformerPolicy] epoch {epoch + 1}/{epochs} loss {history[-1]:.5f}")

        self._trained = True
        self._epochs = int(epochs)
        self._last_loss = history[-1] if history else self._initial_loss
        return {
            "loss": self._last_loss,
            "final_loss": self._last_loss,
            "initial_loss": self._initial_loss,
            "n_traces": n,
            "epochs": self._epochs,
            "updates": updates,
            "vocab_size": len(self.vocab),
            "params": self._param_count(),
            "history": history,
        }

    def _make_batch(self, sequences: Sequence[Sequence[int]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        width = max(len(seq) for seq in sequences) - 1
        x = np.full((len(sequences), width), self.pad_id, dtype=np.int32)
        y = np.full((len(sequences), width), self.pad_id, dtype=np.int32)
        key_padding = np.zeros((len(sequences), width), dtype=bool)
        for i, seq in enumerate(sequences):
            length = len(seq) - 1
            x[i, :length] = seq[:-1]
            y[i, :length] = seq[1:]
            key_padding[i, len(seq) - 1:] = True
        return x, y, key_padding

    def _masked_loss(self, model: _TransformerLM, x: mx.array, y: mx.array,
                     key_padding: mx.array) -> mx.array:
        logits = model(x, key_padding=key_padding)
        log_probs = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        picked = mx.take_along_axis(log_probs, y[..., None], axis=-1)[..., 0]
        target_mask = (y != self.pad_id).astype(mx.float32)
        return -mx.sum(picked * target_mask) / mx.maximum(mx.sum(target_mask), 1.0)

    def _eval_loss(self, loss_and_grad, sequences: Sequence[Sequence[int]],
                   batch_size: int) -> float:
        losses = []
        for start in range(0, len(sequences), batch_size):
            x_np, y_np, pad_np = self._make_batch(sequences[start:start + batch_size])
            loss, _grads = loss_and_grad(
                self.model, mx.array(x_np), mx.array(y_np), mx.array(pad_np)
            )
            mx.eval(loss)
            losses.append(float(loss))
        return sum(losses) / max(1, len(losses))

    # -- inference
    def generate(self, problem: Problem, k: int = 32, temperature: float = 0.8,
                 top_k: int = 8) -> list[Term]:
        """Sample up to k decodable unary programs for problem (may return fewer)."""
        if self.model is None:
            raise RuntimeError("TransformerPolicy.generate called before fit()/load()")
        prompt_ids = self._ids(serialize_problem(problem))
        if len(prompt_ids) > self.ctx - 8:
            prompt_ids = prompt_ids[:3] + prompt_ids[-(self.ctx - 56):]
        max_new = min(MAX_NEW_TOKENS, self.ctx - len(prompt_ids))
        batch = max(1, int(k))
        rng = np.random.default_rng(self.seed)
        rows = [list(prompt_ids) for _ in range(batch)]
        active = [True] * batch
        for _step in range(max_new):
            arr = mx.array(np.asarray(rows, dtype=np.int32))
            logits = self.model(arr)[:, -1, :]
            mx.eval(logits)
            next_ids = _sample_next(np.asarray(logits, dtype=np.float64),
                                    temperature, top_k, rng)
            for i in range(batch):
                if active[i]:
                    token = int(next_ids[i])
                    rows[i].append(token)
                    active[i] = token != self.eos_id
                else:
                    rows[i].append(self.pad_id)
            if not any(active):
                break

        programs: list[Term] = []
        seen: set[str] = set()
        start = len(prompt_ids)
        for row in rows:
            generated: list[str] = []
            for token_id in row[start:]:
                if token_id == self.eos_id or token_id == self.pad_id:
                    break
                generated.append(self.vocab[token_id])
            body = decode_program(generated, problem.input_type, problem.output_type)
            if body is None:
                continue
            program = Lam((problem.input_type,), body)
            key = str(program)
            if key in seen:
                continue
            seen.add(key)
            programs.append(program)
        return programs

    # -- persistence
    def save(self, path: str | Path) -> Path:
        if self.model is None:
            raise RuntimeError("TransformerPolicy.save called before fit()/load()")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "format": "praxis-transformer-policy",
            "version": 1,
            "vocab": self.vocab,
            "seed": self.seed,
            "d_model": self.d_model,
            "n_layers": self.n_layers,
            "n_heads": self.n_heads,
            "ctx": self.ctx,
            "lr": self.lr,
            "trained": self._trained,
            "n_traces": self._n_traces,
            "epochs": self._epochs,
            "initial_loss": self._initial_loss,
            "last_loss": self._last_loss,
        }
        with open(path, "wb") as fh:
            np.savez(fh, **_flat_params(self.model))
        path.with_name(path.name + ".json").write_text(
            json.dumps(meta, indent=2, sort_keys=True, default=str), encoding="utf-8"
        )
        return path

    @_DualLoad
    def load(self, path: str | Path) -> "TransformerPolicy":
        path = Path(path)
        meta = json.loads(path.with_name(path.name + ".json").read_text(encoding="utf-8"))
        self.vocab = list(meta["vocab"])
        self._token_to_id = {token: i for i, token in enumerate(self.vocab)}
        self.seed = int(meta.get("seed", self.seed))
        self.d_model = int(meta.get("d_model", self.d_model))
        self.n_layers = int(meta.get("n_layers", self.n_layers))
        self.n_heads = int(meta.get("n_heads", self.n_heads))
        self.ctx = int(meta.get("ctx", self.ctx))
        self.lr = float(meta.get("lr", self.lr))
        mx.random.seed(self.seed)
        self.model = _TransformerLM(
            len(self.vocab), self.d_model, self.n_layers, self.n_heads, self.ctx
        )
        with np.load(path) as data:
            arrays = {key: data[key] for key in data.files}
        _load_flat_params(self.model, arrays)
        mx.eval(self.model.parameters())
        self._trained = bool(meta.get("trained", False))
        self._n_traces = int(meta.get("n_traces", 0))
        self._epochs = int(meta.get("epochs", 0))
        self._initial_loss = meta.get("initial_loss")
        self._last_loss = meta.get("last_loss")
        return self

    # -- introspection
    def _param_count(self) -> int:
        if self.model is None:
            return 0
        return int(sum(v.size for _, v in mx_utils.tree_flatten(self.model.parameters())))

    def stats(self) -> dict:
        return {
            "vocab_size": len(self.vocab),
            "d_model": self.d_model,
            "n_layers": self.n_layers,
            "n_heads": self.n_heads,
            "ctx": self.ctx,
            "seed": self.seed,
            "params": self._param_count(),
            "trained": self._trained,
            "n_traces": self._n_traces,
            "epochs": self._epochs,
            "initial_loss": self._initial_loss,
            "last_loss": self._last_loss,
            "device": str(mx.default_device()) if self.model is not None else None,
        }


def _sample_next(logits: np.ndarray, temperature: float, top_k: int,
                 rng: np.random.Generator) -> np.ndarray:
    """Temperature + top-k sampling from a (batch, vocab) logits array."""
    scaled = logits / max(float(temperature), 1e-6)
    if top_k and 0 < int(top_k) < scaled.shape[-1]:
        keep = int(top_k)
        index = np.argpartition(-scaled, keep - 1, axis=-1)[:, :keep]
        filtered = np.full_like(scaled, -np.inf)
        np.put_along_axis(filtered, index,
                          np.take_along_axis(scaled, index, axis=-1), axis=-1)
        scaled = filtered
    shifted = scaled - np.max(scaled, axis=-1, keepdims=True)
    probs = np.exp(shifted)
    probs /= np.sum(probs, axis=-1, keepdims=True)
    sampled = np.empty(probs.shape[0], dtype=np.int64)
    for i in range(probs.shape[0]):
        sampled[i] = int(rng.choice(probs.shape[1], p=probs[i]))
    return sampled


class NeuralBaseline:
    """Sample-and-check neural baseline: generate programs, keep the first one
    that agrees with the problem's visible examples (holdout never consulted)."""

    def __init__(self, policy: TransformerPolicy | None = None, seed: int = 0) -> None:
        self.policy = policy if policy is not None else TransformerPolicy(seed=seed)

    def fit(self, traces: Sequence[Any], epochs: int = 8, batch_size: int = 8,
            verbose: bool = False) -> dict:
        return self.policy.fit(traces, epochs=epochs, batch_size=batch_size, verbose=verbose)

    def solve(self, problem: Problem, k: int = 32, temperature: float = 0.8,
              top_k: int = 8) -> Term | None:
        for program in self.policy.generate(
                problem, k=k, temperature=temperature, top_k=top_k):
            if verify_program(program, problem.examples):
                return program
        return None

    def save(self, path: str | Path) -> Path:
        return self.policy.save(path)

    @_DualLoad
    def load(self, path: str | Path) -> "NeuralBaseline":
        self.policy.load(path)
        return self

    def stats(self) -> dict:
        return self.policy.stats()
