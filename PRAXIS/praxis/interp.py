"""PRAXIS evaluator.

Values are plain Python values: int, bool, str, list for data, and LamVal
closures for functions passed to higher-order primitives.

Errors inside primitives become EvalError; synthesis treats them as the ERROR
sentinel instead of crashing the search.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

from .prims import PRIMS
from .term import App, Const, Lam, PrimRef, Term, Var


class EvalError(Exception):
    pass


class _Error:
    __slots__ = ()

    def __repr__(self) -> str:
        return "ERROR"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Error)

    def __hash__(self) -> int:
        return 0xE44


ERROR = _Error()


@dataclass
class LamVal:
    params: tuple
    body: Term
    env: tuple


def call_closure(f: Any, args: tuple) -> Any:
    if not isinstance(f, LamVal):
        raise EvalError(f"cannot call non-function value {f!r}")
    if len(args) != len(f.params):
        raise EvalError(f"arity mismatch: {len(f.params)} vs {len(args)}")
    return eval_term(f.body, f.env + tuple(args))


def eval_term(t: Term, env: tuple = ()) -> Any:
    if isinstance(t, Var):
        if t.idx >= len(env):
            raise EvalError(f"unbound variable v{t.idx}")
        return env[-1 - t.idx]
    if isinstance(t, Const):
        return t.value
    if isinstance(t, Lam):
        return LamVal(t.params, t.body, env)
    if isinstance(t, PrimRef):
        raise EvalError(f"bare primitive {t.name} cannot be evaluated")
    if isinstance(t, App):
        head = t.fn
        if not isinstance(head, PrimRef):
            raise EvalError("application head must be a primitive reference")
        spec = PRIMS.get(head.name)
        if spec is None:
            raise EvalError(f"unknown primitive {head.name}")
        if len(t.args) != spec.arity:
            raise EvalError(f"{spec.name}: expected {spec.arity} args, got {len(t.args)}")
        vals = tuple(eval_term(a, env) for a in t.args)
        try:
            return spec.fn(call_closure, *vals)
        except EvalError:
            raise
        except ZeroDivisionError as exc:
            raise EvalError("division by zero") from exc
        except (IndexError, KeyError, TypeError, ValueError, OverflowError) as exc:
            raise EvalError(f"{spec.name}: {exc}") from exc
    raise EvalError(f"cannot evaluate {t!r}")


def safe_eval(t: Term, env: tuple = ()) -> Any:
    """Evaluate, returning ERROR instead of raising."""
    try:
        return eval_term(t, env)
    except EvalError:
        return ERROR
    except RecursionError:
        return ERROR


def run_program(program: Term, input_value: Any) -> Any:
    """Run a unary program on one input; raises EvalError on failure."""
    if not isinstance(program, Lam):
        raise EvalError("program must be a lambda")
    if len(program.params) != 1:
        raise EvalError("program must take exactly one argument")
    return eval_term(program.body, (input_value,))
