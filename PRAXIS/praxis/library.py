"""PRAXIS abstraction library: MDL-style library learning over solved programs.

An *abstraction* is a unary function mined from a solved program: take an open
subterm whose only free variable is the solved program's parameter (de Bruijn
``Var(0)``), wrap it in ``Lam((param_type,), subterm)`` and register it as a new
primitive of kind ``"abstraction"``.  Because the parameter is bound, the
abstraction is a closed unary operator, and because it is registered in
``prims.PRIMS`` the synthesizer can use it exactly like a builtin.

Mining keeps a candidate when it occurs in at least ``min_tasks`` distinct tasks
and its MDL utility is positive::

    utility = (uses - 1) * nodes(body) - (nodes(body) + 1)

i.e. the corpus must save more MDL description length by calling the
abstraction than it costs to define it once.  Candidates that duplicate an
existing entry (structurally or behaviourally) are skipped, and a candidate is
only admitted if it evaluates without error on every applicable trace input, so
mined abstractions cannot turn solved programs into crashing ones.

``refactor`` rewrites solved programs so that maximal matching subterms become
calls to the learned abstraction -- the compression half of a wake-sleep loop.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence

from . import interp
from .prims import PRIMS, PrimSpec, register
from .search import Problem
from .term import (
    App, Const, Lam, PrimRef, Term, Var, alpha_equal, node_count, term_cost,
)
from .types import BOOL, INT, STR, TCon, TFun, TList, Type, arrow, is_data

# Guard rail: mining is linear in subterms, but pathological trace sets should
# not be able to blow up memory before the MDL filter runs.
MAX_CANDIDATES = 4096

# Nested lambda parameters are rendered as a, b, c, ... in this order.
_LAM_NAMES = "abcdefghijklmnopqrstuvwxyz"

# Placeholder used to render an abstraction body as a Python str.format
# template: the abstraction's own parameter (free Var(0)) becomes {0}.
_ARG_SENTINEL = "@PRAXIS_ARG@"


# --------------------------------------------------------------------- traces
@dataclass
class Trace:
    """One solved task: its problem statement and the program that solved it."""
    problem: Problem
    program: Lam
    family: str = ""
    depth: int = 0


# ---------------------------------------------------------------- abstractions
@dataclass(frozen=True)
class Abstraction:
    """A learned unary function registered as a primitive."""
    name: str
    params: tuple[Type, ...]
    body: Term
    ty: Type
    nodes: int
    uses: int


@dataclass
class _Candidate:
    """An open subterm seen across one or more tasks, before MDL filtering."""
    body: Term
    param: Type
    ty: Type
    nodes: int
    tasks: set[str]

    @property
    def uses(self) -> int:
        return len(self.tasks)

    @property
    def utility(self) -> int:
        # Using the abstraction saves (nodes - 1) described operations per
        # use; defining it costs one library slot.  Pay-for-itself rule.
        return self.uses * (self.nodes - 1) - 1


# ------------------------------------------------------------------- utilities
def _free_vars(t: Term, bound: int = 0) -> set[int]:
    """Free de Bruijn indices of t, expressed relative to t itself.

    Indices below bound refer to lambdas inside t; indices >= bound are free
    and are reported shifted down by the binder depth at their position.
    """
    if isinstance(t, Var):
        return {t.idx - bound} if t.idx >= bound else set()
    if isinstance(t, App):
        out = _free_vars(t.fn, bound)
        for a in t.args:
            out |= _free_vars(a, bound)
        return out
    if isinstance(t, Lam):
        return _free_vars(t.body, bound + len(t.params))
    return set()


def _open_subterms(t: Term) -> Iterator[Term]:
    """Yield subterms of a program body that are evaluated at binder depth 0.

    Lambda bodies are not descended into: their de Bruijn indices are relative
    to the lambda's own binder, so they are not candidates for a fresh unary
    abstraction.  The lambda term itself is still yielded (it may be open with
    respect to the program parameter).
    """
    if isinstance(t, App):
        yield t
        yield from _open_subterms(t.fn)
        for a in t.args:
            yield from _open_subterms(a)
    elif isinstance(t, Lam):
        yield t


def _infer(t: Term, env: tuple[Type, ...]) -> Type | None:
    """Best-effort type of t under env (innermost binding last)."""
    if isinstance(t, Var):
        return env[-1 - t.idx] if t.idx < len(env) else None
    if isinstance(t, Const):
        v = t.value
        if isinstance(v, bool):
            return BOOL
        if isinstance(v, int):
            return INT
        if isinstance(v, str):
            return STR
        return None
    if isinstance(t, PrimRef):
        spec = PRIMS.get(t.name)
        return spec.ty if spec is not None else None
    if isinstance(t, App):
        head = t.fn
        if not isinstance(head, PrimRef):
            return None
        spec = PRIMS.get(head.name)
        if spec is None or len(t.args) != spec.arity:
            return None
        for arg, expected in zip(t.args, spec.args):
            got = _infer(arg, env)
            if got is None or got != expected:
                return None
        return spec.ret
    if isinstance(t, Lam):
        body = _infer(t.body, env + tuple(t.params))
        if body is None:
            return None
        ty = body
        for p in reversed(t.params):
            ty = TFun(p, ty)
        return ty
    return None


def _value_key(v: Any) -> tuple:
    """Hashable, type-tagged representation of a runtime value."""
    if isinstance(v, bool):
        return ("b", v)
    if isinstance(v, int):
        return ("i", v)
    if isinstance(v, str):
        return ("s", v)
    if isinstance(v, (list, tuple)):
        return ("l", tuple(_value_key(x) for x in v))
    return ("?", type(v).__name__, repr(v))


def _behavior(body: Term, inputs: Sequence[Any]) -> tuple | None:
    """Behavioral signature of body on inputs, or None on any error."""
    try:
        return tuple(_value_key(interp.eval_term(body, (x,))) for x in inputs)
    except Exception:  # EvalError, RecursionError, unexpected primitive errors
        return None


def _make_fn(body: Term) -> Callable[..., Any]:
    """Primitive callable for an abstraction body (arity 1)."""

    def fn(call: Any, *args: Any) -> Any:
        return interp.eval_term(body, tuple(args))

    return fn


# ----------------------------------------------------------------- rendering
def _render(t: Term, free_names: tuple[str, ...], scope: tuple[str, ...],
            escape_braces: bool) -> str:
    """Render t with scope naming enclosing binders and free_names naming free
    variables (innermost last)."""
    if isinstance(t, Var):
        if t.idx < len(scope):
            return scope[-1 - t.idx]
        outer = t.idx - len(scope)
        return free_names[-1 - outer] if outer < len(free_names) else f"v{t.idx}"
    if isinstance(t, Const):
        text = repr(t.value)
        if escape_braces:
            text = text.replace("{", "{{").replace("}", "}}")
        return text
    if isinstance(t, PrimRef):
        return t.name
    if isinstance(t, App):
        args = tuple(_render(a, free_names, scope, escape_braces) for a in t.args)
        head = t.fn
        if isinstance(head, PrimRef):
            spec = PRIMS.get(head.name)
            if spec is not None:
                try:
                    return spec.src.format(*args)
                except (IndexError, KeyError, ValueError):
                    pass
            return f"{head.name}({', '.join(args)})" if args else head.name
        inner = _render(head, free_names, scope, escape_braces)
        return f"{inner}({', '.join(args)})"
    if isinstance(t, Lam):
        if not t.params:
            return _render(t.body, free_names, scope, escape_braces)
        depth = len(scope)
        binder = tuple(_LAM_NAMES[(depth + j) % len(_LAM_NAMES)]
                       for j in range(len(t.params)))
        inner = _render(t.body, free_names, scope + binder, escape_braces)
        return f"lambda {', '.join(binder)}: {inner}"
    return str(t)


def render_term(term: Term, names: Sequence[str] = ("xs",)) -> str:
    """Readable Python-like rendering using the PRIMS source templates.

    names names the free variables of term (innermost/last first).  A unary
    program Lam((ty,), body) is rendered as "lambda xs: ...".
    """
    free = tuple(names)
    if isinstance(term, Lam):
        k = len(term.params)
        if k == 0:
            return _render(term.body, free, (), False)
        if k <= len(free):
            binder = free[-k:]
            outer = free[:-k]
        else:
            binder = tuple(_LAM_NAMES[(len(free) + j) % len(_LAM_NAMES)]
                           for j in range(k))
            outer = free
        body = _render(term.body, outer, binder, False)
        return f"lambda {', '.join(binder)}: {body}"
    return _render(term, free, (), False)


def _abstraction_src(body: Term) -> str:
    """str.format template for an abstraction's readable rendering."""
    rendered = _render(body, (_ARG_SENTINEL,), (), True)
    return rendered.replace(_ARG_SENTINEL, "{0}")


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


# -------------------------------------------------------------------- library
class Library:
    """A growing set of learned abstractions (the wake-sleep "library")."""

    def __init__(self, min_tasks: int = 2, max_entries: int = 256) -> None:
        self.min_tasks = max(1, int(min_tasks))
        self.max_entries = max(0, int(max_entries))
        self.entries: list[Abstraction] = []

    # -------------------------------------------------------------- inspection
    def __len__(self) -> int:
        return len(self.entries)

    def specs(self) -> list[PrimSpec]:
        """Registered PrimSpecs for every entry, in insertion order."""
        out: list[PrimSpec] = []
        for entry in self.entries:
            spec = PRIMS.get(entry.name)
            if spec is not None and spec.kind == "abstraction":
                out.append(spec)
        return out

    def nodes(self, program: Lam) -> int:
        """Description length of a program (term.node_count)."""
        return node_count(program)

    def stats(self) -> dict:
        return {
            "entries": len(self.entries),
            "nodes": sum(e.nodes for e in self.entries),
            "uses": sum(e.uses for e in self.entries),
            "registered": sum(1 for e in self.entries if e.name in PRIMS),
            "min_tasks": self.min_tasks,
        }

    # ----------------------------------------------------------------- mining
    def mine(self, traces: Sequence[Trace], max_new: int = 8) -> list[PrimSpec]:
        """Mine abstractions shared across solved traces; return new specs.

        New abstractions are immediately registered in prims.PRIMS and appended
        to entries -- they are part of the language from here on.
        """
        if max_new <= 0 or self.max_entries == 0:
            return []

        # 1. Collect open subterms whose only free variable is the program param.
        groups: dict[tuple[str, Type], _Candidate] = {}
        for trace in traces:
            program = trace.program
            if not isinstance(program, Lam) or len(program.params) != 1:
                continue
            param = program.params[0]
            task = str(trace.problem.name)
            for node in _open_subterms(program.body):
                if term_cost(node) < 1:
                    continue
                if _free_vars(node) != {0}:
                    continue
                if node_count(node) < 3:
                    continue  # trivial wrapper around an existing primitive
                body_ty = _infer(node, (param,))
                if body_ty is None or not is_data(body_ty):
                    continue
                key = (str(node), param)
                cand = groups.get(key)
                if cand is None:
                    if len(groups) >= MAX_CANDIDATES:
                        continue
                    cand = _Candidate(node, param, arrow(param, body_ty),
                                      node_count(node), set())
                    groups[key] = cand
                cand.tasks.add(task)

        # 2. MDL filter, deterministic order: most useful first.
        qualified = [c for c in groups.values()
                     if c.uses >= self.min_tasks and c.utility > 0]
        qualified.sort(key=lambda c: (-c.utility, -c.uses, -c.nodes, str(c.body)))
        if not qualified:
            return []

        # 3. Deduplicate, validate, register.
        new_specs: list[PrimSpec] = []
        batch_behaviors: set[tuple] = set()
        behavior_cache: dict[tuple[str, Type], tuple | None] = {}
        for cand in qualified:
            if len(new_specs) >= max_new or len(self.entries) >= self.max_entries:
                break
            if any(alpha_equal(cand.body, e.body) for e in self.entries):
                continue
            applicable = [
                tr for tr in traces
                if isinstance(tr.program, Lam) and len(tr.program.params) == 1
                and tr.program.params[0] == cand.param
            ]
            inputs = tuple(x for tr in applicable for x, _ in tr.problem.examples)
            inputs += tuple(x for tr in applicable for x, _ in tr.problem.holdout)
            if not inputs:
                continue
            sig = _behavior(cand.body, inputs)
            if sig is None:
                continue
            if sig in batch_behaviors:
                continue
            duplicate = False
            for entry in self.entries:
                cache_key = (entry.name, cand.param)
                if cache_key not in behavior_cache:
                    behavior_cache[cache_key] = _behavior(entry.body, inputs)
                if behavior_cache[cache_key] == sig:
                    duplicate = True
                    break
            if duplicate:
                continue
            name = "abs_" + hashlib.sha1(str(cand.body).encode("utf-8")).hexdigest()[:8]
            if name in PRIMS:
                continue
            spec = PrimSpec(
                name=name,
                ty=cand.ty,
                arity=1,
                fn=_make_fn(cand.body),
                src=_abstraction_src(cand.body),
                kind="abstraction",
            )
            register(spec)
            self.entries.append(Abstraction(
                name=name,
                params=(cand.param,),
                body=cand.body,
                ty=cand.ty,
                nodes=cand.nodes,
                uses=cand.uses,
            ))
            batch_behaviors.add(sig)
            new_specs.append(spec)
        return new_specs

    # ------------------------------------------------------------- refactoring
    def refactor(self, program: Lam) -> Lam:
        """Replace maximal matching subterms with calls to learned abstractions."""
        if not isinstance(program, Lam):
            raise TypeError("refactor expects a term.Lam")
        if not self.entries or len(program.params) != 1:
            return program
        applicable = sorted(
            (a for a in self.entries if a.params == program.params),
            key=lambda a: (-a.nodes, a.name))
        if not applicable:
            return program

        def rewrite(t: Term) -> Term:
            for entry in applicable:
                if alpha_equal(t, entry.body):
                    return App(PrimRef(entry.name), (Var(0),))
            if isinstance(t, App):
                return App(rewrite(t.fn), tuple(rewrite(x) for x in t.args))
            # Lambda bodies are not rewritten: there Var(0) is the binder's
            # parameter, not the program's.
            return t

        return Lam(program.params, rewrite(program.body))

    # ------------------------------------------------------------- persistence
    def save(self, path: str | Path) -> None:
        payload = {
            "version": 1,
            "min_tasks": self.min_tasks,
            "max_entries": self.max_entries,
            "entries": [
                {
                    "name": e.name,
                    "params": [_type_to_json(p) for p in e.params],
                    "body": _term_to_json(e.body),
                    "ty": _type_to_json(e.ty),
                    "nodes": e.nodes,
                    "uses": e.uses,
                }
                for e in self.entries
            ],
        }
        text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        Path(path).write_text(text, encoding="utf-8")

    def load(self, path: str | Path) -> None:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("version") != 1:
            raise ValueError(f"unsupported library version {data.get('version')!r}")
        entries: list[Abstraction] = []
        for row in data.get("entries", []):
            body = _term_from_json(row["body"])
            entries.append(Abstraction(
                name=str(row["name"]),
                params=tuple(_type_from_json(p) for p in row["params"]),
                body=body,
                ty=_type_from_json(row["ty"]),
                nodes=node_count(body),
                uses=int(row["uses"]),
            ))
        # Replace whatever this process had registered for the library.
        self.reset()
        self.min_tasks = max(1, int(data.get("min_tasks", self.min_tasks)))
        self.max_entries = max(0, int(data.get("max_entries", self.max_entries)))
        self.entries = entries
        for entry in entries:
            existing = PRIMS.get(entry.name)
            if existing is not None and existing.kind == "abstraction":
                del PRIMS[entry.name]
            register(PrimSpec(
                name=entry.name,
                ty=entry.ty,
                arity=1,
                fn=_make_fn(entry.body),
                src=_abstraction_src(entry.body),
                kind="abstraction",
            ))

    def reset(self) -> None:
        """Drop all entries and remove abstraction prims from prims.PRIMS."""
        for name in [n for n, spec in PRIMS.items() if spec.kind == "abstraction"]:
            del PRIMS[name]
        self.entries = []
