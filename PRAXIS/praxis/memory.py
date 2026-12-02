"""PRAXIS episodic memory: hyperdimensional task -> program recall.

A problem is encoded as a bipolar (+1/-1) hyperdimensional vector.  Type and
value tokens are hashed to deterministic random base vectors (a seeded PRNG
keyed by a stable digest, cached per memory instance); a type token and a value
token are bound by element-wise product, each binding is bound to an
input/output position role, examples are bundled by summing, and the bundle is
reduced to a sign vector and normalized.

Exact problems are additionally keyed by a canonical signature string, so a
repeat of a memorized task is recalled in O(1) with score 1.0.  Approximate
recall is one matrix-vector product (cosine similarity) plus a top-k selection,
which keeps 10k entries well under 20 ms.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .search import Problem
from .term import App, Const, Lam, PrimRef, Term, Var
from .types import TCon, TFun, TList, Type


# ------------------------------------------------------------------------ hits
@dataclass
class Hit:
    """One recalled memory entry."""
    score: float
    program: Lam
    problem_name: str
    family: str
    depth: int
    meta: dict


# -------------------------------------------------------------------- encoding
def _stable(value: Any) -> str:
    """Deterministic, type-tagged text form of a runtime value."""
    if isinstance(value, bool):
        return "b1" if value else "b0"
    if isinstance(value, int):
        return "i" + str(value)
    if isinstance(value, float):
        return "f" + repr(value)
    if isinstance(value, str):
        return "s" + json.dumps(value)
    if isinstance(value, (list, tuple)):
        return "l[" + ",".join(_stable(x) for x in value) + "]"
    return "?" + type(value).__name__ + ":" + repr(value)


# --------------------------------------------------------------- serialisation
def _type_to_json(ty: Type) -> dict:
    if isinstance(ty, TCon):
        return {"k": "con", "n": ty.name}
    if isinstance(ty, TList):
        return {"k": "list", "e": _type_to_json(ty.elem)}
    if isinstance(ty, TFun):
        return {"k": "fun", "a": _type_to_json(ty.arg), "r": _type_to_json(ty.ret)}
    raise TypeError(f"cannot serialise type {ty!r}")


def _type_from_json(row: dict) -> Type:
    kind = row["k"]
    if kind == "con":
        return TCon(row["n"])
    if kind == "list":
        return TList(_type_from_json(row["e"]))
    if kind == "fun":
        return TFun(_type_from_json(row["a"]), _type_from_json(row["r"]))
    raise ValueError(f"unknown type encoding {kind!r}")


def _const_to_json(v: Any) -> dict:
    if isinstance(v, bool):
        return {"b": v}
    if isinstance(v, int):
        return {"i": v}
    if isinstance(v, float):
        return {"f": v}
    if isinstance(v, str):
        return {"s": v}
    if v is None:
        return {"z": True}
    if isinstance(v, (list, tuple)):
        return {"l": [_const_to_json(x) for x in v], "t": isinstance(v, tuple)}
    raise TypeError(f"cannot serialise constant {v!r}")


def _const_from_json(row: dict) -> Any:
    if "b" in row:
        return row["b"]
    if "i" in row:
        return row["i"]
    if "f" in row:
        return row["f"]
    if "s" in row:
        return row["s"]
    if "z" in row:
        return None
    if "l" in row:
        vals = [_const_from_json(x) for x in row["l"]]
        return tuple(vals) if row.get("t") else vals
    raise ValueError(f"unknown constant encoding {row!r}")


def _term_to_json(t: Term) -> dict:
    if isinstance(t, Var):
        return {"t": "var", "i": t.idx}
    if isinstance(t, Const):
        return {"t": "const", "v": _const_to_json(t.value)}
    if isinstance(t, PrimRef):
        return {"t": "prim", "n": t.name}
    if isinstance(t, App):
        return {"t": "app", "f": _term_to_json(t.fn),
                "a": [_term_to_json(x) for x in t.args]}
    if isinstance(t, Lam):
        return {"t": "lam", "p": [_type_to_json(p) for p in t.params],
                "b": _term_to_json(t.body)}
    raise TypeError(f"cannot serialise term {t!r}")


def _term_from_json(row: dict) -> Term:
    kind = row["t"]
    if kind == "var":
        return Var(row["i"])
    if kind == "const":
        return Const(_const_from_json(row["v"]))
    if kind == "prim":
        return PrimRef(row["n"])
    if kind == "app":
        return App(_term_from_json(row["f"]),
                   tuple(_term_from_json(x) for x in row["a"]))
    if kind == "lam":
        return Lam(tuple(_type_from_json(p) for p in row["p"]),
                   _term_from_json(row["b"]))
    raise ValueError(f"unknown term encoding {kind!r}")


# ------------------------------------------------------------------------ memory
class EpisodicMemory:
    """A content-addressable store of (problem -> solved program) episodes."""

    def __init__(self, dim: int = 2048, seed: int = 0) -> None:
        if dim <= 0:
            raise ValueError("dim must be positive")
        self.dim = int(dim)
        self.seed = int(seed)
        self._base_cache: dict[str, np.ndarray] = {}
        self._entries: list[dict[str, Any]] = []
        self._exact: dict[str, int] = {}
        self._vectors = np.zeros((64, self.dim), dtype=np.float32)
        self._n = 0

    # ------------------------------------------------------------- encoding
    def _base(self, key: str) -> np.ndarray:
        """Deterministic bipolar base vector for a token (cached)."""
        vec = self._base_cache.get(key)
        if vec is None:
            digest = hashlib.blake2b(
                f"{self.seed}|{key}".encode("utf-8"), digest_size=8).digest()
            rng = np.random.default_rng(int.from_bytes(digest, "little"))
            vec = (rng.integers(0, 2, size=self.dim, dtype=np.int8)
                   .astype(np.float32) * 2.0 - 1.0)
            self._base_cache[key] = vec
        return vec

    def _signature(self, problem: Problem) -> str:
        """Canonical signature: types plus the unordered example set."""
        pairs = sorted(_stable(x) + "=>" + _stable(y)
                       for x, y in problem.examples)
        head = str(problem.input_type) + "|" + str(problem.output_type)
        return head + "|" + "|".join(pairs)

    def _encode(self, problem: Problem) -> np.ndarray:
        """Bipolar HD vector for a problem."""
        in_ty = str(problem.input_type)
        out_ty = str(problem.output_type)
        acc = np.zeros(self.dim, dtype=np.float32)
        # Problem-level type / family tokens give a same-family signal even
        # when example values differ (and type identity when examples are few).
        acc += self._base("type:" + in_ty)
        acc += self._base("type:" + out_ty)
        if problem.family:
            acc += self._base("family:" + problem.family)
        if problem.depth:
            acc += self._base("depth:" + str(problem.depth))
        role_in = self._base("role:input")
        role_out = self._base("role:output")
        type_in = self._base("type:" + in_ty)
        type_out = self._base("type:" + out_ty)
        for x, y in problem.examples:
            acc += role_in * type_in * self._base("value:" + _stable(x))
            acc += role_out * type_out * self._base("value:" + _stable(y))
        vec = np.sign(acc)
        vec[vec == 0.0] = 1.0
        vec /= np.float32(np.linalg.norm(vec))
        return vec

    # ------------------------------------------------------------------- add
    def add(self, problem: Problem, program: Lam, extra: dict | None = None) -> str:
        """Remember one solved task; return its memory id."""
        if not isinstance(program, Lam):
            raise TypeError("program must be a term.Lam")
        signature = self._signature(problem)
        vector = self._encode(problem)
        self._ensure_capacity()
        index = self._n
        self._vectors[index] = vector
        self._n += 1
        meta: dict[str, Any] = {
            "examples": len(problem.examples),
            "input_type": str(problem.input_type),
            "output_type": str(problem.output_type),
        }
        meta.update(problem.meta)
        if extra:
            meta.update(extra)
        self._entries.append({
            "signature": signature,
            "program": program,
            "problem_name": problem.name,
            "family": problem.family,
            "depth": problem.depth,
            "meta": meta,
        })
        self._exact[signature] = index
        return f"m{index:06d}"

    # ----------------------------------------------------------------- query
    def query(self, problem: Problem, k: int = 5) -> list[Hit]:
        """Return up to k most similar memorized episodes, best first."""
        if k <= 0 or self._n == 0:
            return []
        query_vec = self._encode(problem)
        scores = self._vectors[: self._n] @ query_vec
        order = np.argsort(-scores, kind="stable")
        exact = self._exact.get(self._signature(problem))
        if exact is not None:
            ranked = [exact]
            for index in order:
                candidate = int(index)
                if candidate != exact:
                    ranked.append(candidate)
                if len(ranked) >= k:
                    break
        else:
            ranked = [int(index) for index in order[:k]]
        hits: list[Hit] = []
        for index in ranked:
            entry = self._entries[index]
            score = 1.0 if index == exact else float(np.clip(scores[index], -1.0, 1.0))
            hits.append(Hit(
                score=score,
                program=entry["program"],
                problem_name=entry["problem_name"],
                family=entry["family"],
                depth=entry["depth"],
                meta=dict(entry["meta"]),
            ))
        return hits

    # ------------------------------------------------------------ inspection
    def __len__(self) -> int:
        return self._n

    def stats(self) -> dict:
        families: dict[str, int] = {}
        for entry in self._entries:
            families[entry["family"]] = families.get(entry["family"], 0) + 1
        return {
            "entries": self._n,
            "dim": self.dim,
            "seed": self.seed,
            "exact_signatures": len(self._exact),
            "families": dict(sorted(families.items())),
        }

    def _ensure_capacity(self) -> None:
        if self._n < self._vectors.shape[0]:
            return
        capacity = max(64, self._vectors.shape[0] * 2)
        grown = np.zeros((capacity, self.dim), dtype=np.float32)
        grown[: self._n] = self._vectors[: self._n]
        self._vectors = grown

    # ------------------------------------------------------------ persistence
    def save(self, path: str | Path) -> None:
        """Write vectors + metadata to a single .npz file."""
        payload = {
            "version": 1,
            "dim": self.dim,
            "seed": self.seed,
            "entries": [
                {
                    "signature": entry["signature"],
                    "program": _term_to_json(entry["program"]),
                    "problem_name": entry["problem_name"],
                    "family": entry["family"],
                    "depth": entry["depth"],
                    "meta": entry["meta"],
                }
                for entry in self._entries
            ],
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         default=str).encode("utf-8")
        with open(path, "wb") as fh:
            np.savez(
                fh,
                vectors=self._vectors[: self._n],
                payload=np.frombuffer(raw, dtype=np.uint8),
            )

    def load(self, path: str | Path) -> None:
        """Replace all state from a file written by save()."""
        with open(path, "rb") as fh:
            data = np.load(fh, allow_pickle=False)
            vectors = np.asarray(data["vectors"], dtype=np.float32)
            raw = np.asarray(data["payload"], dtype=np.uint8).tobytes()
        payload = json.loads(raw.decode("utf-8"))
        if payload.get("version") != 1:
            raise ValueError(f"unsupported memory version {payload.get('version')!r}")
        entries: list[dict[str, Any]] = []
        for row in payload["entries"]:
            entries.append({
                "signature": str(row["signature"]),
                "program": _term_from_json(row["program"]),
                "problem_name": row["problem_name"],
                "family": row["family"],
                "depth": int(row["depth"]),
                "meta": dict(row.get("meta") or {}),
            })
        if vectors.ndim != 2 or vectors.shape[0] != len(entries):
            raise ValueError("memory file is inconsistent: vectors vs entries")
        self.dim = int(payload["dim"])
        self.seed = int(payload["seed"])
        if vectors.shape[1] != self.dim:
            raise ValueError("memory file is inconsistent: vector dimension")
        self._base_cache.clear()
        capacity = 64
        while capacity < max(1, len(entries)):
            capacity *= 2
        self._vectors = np.zeros((capacity, self.dim), dtype=np.float32)
        self._vectors[: len(entries)] = vectors
        self._entries = entries
        self._n = len(entries)
        self._exact = {entry["signature"]: i for i, entry in enumerate(entries)}
