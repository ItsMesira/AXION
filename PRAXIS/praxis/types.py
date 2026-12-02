"""PRAXIS type system.

A small, *concrete* type universe: base types Int/Bool/Str and one level of
List over them. Function types are first class so higher-order primitives
(map/filter/fold) and learned abstractions can have functional arguments.

No type variables. Polymorphic library primitives are instantiated into a
finite family of monomorphic primitives instead, which keeps synthesis
complete over the universe while avoiding unification machinery.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Type:
    """Base class for PRAXIS types."""


@dataclass(frozen=True)
class TCon(Type):
    """A base type constructor: Int, Bool, Str."""
    name: str

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class TList(Type):
    """List[t] for data element types only (one level of nesting)."""
    elem: Type

    def __str__(self) -> str:
        return f"List[{self.elem}]"


@dataclass(frozen=True)
class TFun(Type):
    """Function type."""
    arg: Type
    ret: Type

    def __str__(self) -> str:
        return f"({self.arg} -> {self.ret})"


INT = TCon("Int")
BOOL = TCon("Bool")
STR = TCon("Str")

LIST_INT = TList(INT)
LIST_BOOL = TList(BOOL)
LIST_STR = TList(STR)

BASE_TYPES: tuple[Type, ...] = (INT, BOOL, STR)
LIST_TYPES: tuple[Type, ...] = (LIST_INT, LIST_BOOL, LIST_STR)
DATA_TYPES: tuple[Type, ...] = BASE_TYPES + LIST_TYPES
DATA_TYPE_SET = frozenset(DATA_TYPES)


def arrow(*parts: Type) -> Type:
    """Right-associative arrow from a tuple of types."""
    if not parts:
        raise ValueError("arrow needs at least one type")
    if len(parts) == 1:
        return parts[0]
    return TFun(parts[0], arrow(*parts[1:]))


def fn_args(ty: Type) -> tuple[Type, ...]:
    """Argument types of a function type, outermost first."""
    out = []
    while isinstance(ty, TFun):
        out.append(ty.arg)
        ty = ty.ret
    return tuple(out)


def fn_ret(ty: Type) -> Type:
    while isinstance(ty, TFun):
        ty = ty.ret
    return ty


def is_data(ty: Type) -> bool:
    return ty in DATA_TYPE_SET


def type_tag(ty: Type) -> str:
    """Short stable tag used in primitive names."""
    if isinstance(ty, TList):
        return "L" + type_tag(ty.elem)
    if isinstance(ty, TCon):
        return ty.name
    raise ValueError(f"not a data type: {ty}")


def base_type_of(ty: Type) -> Type:
    if isinstance(ty, TList):
        return ty.elem
    return ty
