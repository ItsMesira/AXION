"""PRAXIS: a self-learning program synthesizer for code.

The package is intentionally dependency-light at its core (types/terms/prims/
interp/search/tasks); the neural prior and experiment harness are optional
layers built on top.
"""
from .types import (  # noqa: F401
    INT, BOOL, STR, LIST_INT, LIST_BOOL, LIST_STR, DATA_TYPES,
)
from .term import (  # noqa: F401
    Term, Var, Const, PrimRef, App, Lam, term_cost, node_count,
)
from .interp import run_program, EvalError  # noqa: F401
from .prims import PRIMS  # noqa: F401

__version__ = "2.1.0"
