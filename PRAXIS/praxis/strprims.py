"""Opt-in string primitives for real-code repair (experimental).

PRAXIS 2.1.0 programs in a monomorphic language over Int/Bool/Str and one
level of List.  The real-code repair benchmark (experiments.repo_mutation_bench)
fails 0/6 because the targets need string split/join, case folding, prefix
tests and replacement, none of which are in the language.

These primitives close part of that vocabulary gap.  They are deliberately
**not** registered at import: adding primitives to the global registry changes
the per-cost candidate space, so enabling them by default is a versioned event
that requires re-measuring the five-seed headline (see docs/DSL_EXTENSION.md).

Use them explicitly; importing this module has no side effects:

    from praxis.strprims import string_prims_enabled
    with string_prims_enabled():
        ...  # synthesize/repair calls see the new primitives

`register_string_prims()` is the raw form (idempotent).  The context manager
removes exactly what it added.  Passing the specs as `extra_prims=` without
registering them does **not** work: the interpreter resolves `PrimRef` names
through the global PRIMS registry, so an unregistered spec cannot be
evaluated.

All functions are total: they return a value for every string/sep, never raise,
so the evaluator's ERROR path is not needed for well-typed inputs.
"""
from __future__ import annotations

from contextlib import contextmanager

from .prims import PRIMS, BUILTIN_NAMES, PrimSpec, register
from .types import BOOL, LIST_STR, STR, arrow

__all__ = ["STRING_PRIMS", "STR_PRIM_BY_NAME", "register_string_prims",
           "string_prims_enabled"]


def _split_ws(_call, s: str) -> list[str]:
    return s.split()


def _join_sp(_call, xs) -> str:
    return " ".join(str(x) for x in xs)


def _capwords(_call, s: str) -> str:
    # Same result as string.capwords for whitespace-separated words.
    return " ".join(w.capitalize() for w in s.split())


def _strip(_call, s: str) -> str:
    return s.strip()


def _starts_with(_call, s: str, prefix: str) -> bool:
    return s.startswith(prefix)


def _ends_with(_call, s: str, suffix: str) -> bool:
    return s.endswith(suffix)


def _replace(_call, s: str, old: str, new: str) -> str:
    return s.replace(old, new)


STRING_PRIMS: tuple[PrimSpec, ...] = (
    PrimSpec("split_ws", arrow(STR, LIST_STR), 1, _split_ws, "{0}.split()"),
    PrimSpec("join_sp", arrow(LIST_STR, STR), 1, _join_sp, "' '.join({0})"),
    PrimSpec("capwords", arrow(STR, STR), 1, _capwords,
             "' '.join(w.capitalize() for w in ({0}).split())"),
    PrimSpec("strip", arrow(STR, STR), 1, _strip, "{0}.strip()"),
    PrimSpec("starts_with", arrow(STR, STR, BOOL), 2, _starts_with,
             "{0}.startswith({1})"),
    PrimSpec("ends_with", arrow(STR, STR, BOOL), 2, _ends_with,
             "{0}.endswith({1})"),
    PrimSpec("replace", arrow(STR, STR, STR, STR), 3, _replace,
             "{0}.replace({1}, {2})"),
)

STR_PRIM_BY_NAME: dict[str, PrimSpec] = {s.name: s for s in STRING_PRIMS}


def register_string_prims() -> tuple[str, ...]:
    """Register the string primitives in the global PRIMS registry.

    Idempotent.  Returns the names registered by this call.  Enabling this
    changes the search space; see the module docstring.
    """
    added = []
    for spec in STRING_PRIMS:
        if spec.name not in PRIMS:
            register(spec)
            added.append(spec.name)
    return tuple(added)


@contextmanager
def string_prims_enabled():
    """Register the primitives for the duration of a block, then restore."""
    added = register_string_prims()
    try:
        yield added
    finally:
        for name in added:
            PRIMS.pop(name, None)
            if name in BUILTIN_NAMES:
                BUILTIN_NAMES.remove(name)
