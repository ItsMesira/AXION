"""Compatibility shim for the W1 chat stage catalog.

The catalog now lives in praxis.lang.stages. This module only re-exports it so
existing chat code and tests keep working while the language layer owns the
follow-up vocabulary.
"""
from praxis.lang.stages import canonical, label, normalize, parse_stage

__all__ = ["canonical", "label", "normalize", "parse_stage"]
