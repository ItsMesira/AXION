"""AXION-LGS DSL v0.1 (human-authored, 12 binary primitives over Z_16).

Program representation
----------------------
leaf:  (0, "X") or (0, "Y")            -> the first / second task input
node:  (1, op_index, left, right)      -> op(left(x,y), right(x,y))

All values are integers modulo MODULUS. Evaluation is pure and deterministic.
No learning, no pretrained components, no external calls.
"""

from __future__ import annotations

import hashlib

from config import MODULUS

LEAF_X = "X"
LEAF_Y = "Y"


def _make_ops():
    return (
        ("add", lambda a, b: (a + b) % MODULUS),
        ("sub", lambda a, b: (a - b) % MODULUS),
        ("mul", lambda a, b: (a * b) % MODULUS),
        ("xor", lambda a, b: a ^ b),
        ("and", lambda a, b: a & b),
        ("or", lambda a, b: a | b),
        ("max", lambda a, b: a if a >= b else b),
        ("min", lambda a, b: a if a <= b else b),
        ("add_plus_1", lambda a, b: (a + b + 1) % MODULUS),
        ("sub_plus_3", lambda a, b: (a - b + 3) % MODULUS),
        ("two_a_plus_b", lambda a, b: (2 * a + b) % MODULUS),
        ("xor_shift_y", lambda a, b: a ^ ((b + 1) % MODULUS)),
    )


OPS = _make_ops()
OP_NAMES = tuple(name for name, _ in OPS)
N_OPS = len(OPS)


def leaf(name: str):
    if name not in (LEAF_X, LEAF_Y):
        raise ValueError(f"unknown leaf {name!r}")
    return (0, name)


def node(op_index: int, left, right):
    if not 0 <= op_index < N_OPS:
        raise ValueError(f"op_index out of range: {op_index}")
    return (1, op_index, left, right)


def is_leaf(program) -> bool:
    return program[0] == 0


def evaluate(program, x: int, y: int) -> int:
    """Evaluate the program on one input pair."""
    if program[0] == 0:
        return x if program[1] == LEAF_X else y
    _, op_index, left, right = program
    return OPS[op_index][1](evaluate(left, x, y), evaluate(right, x, y))


def program_size(program) -> int:
    """Number of internal (operator) nodes."""
    if program[0] == 0:
        return 0
    return 1 + program_size(program[2]) + program_size(program[3])


def program_depth(program) -> int:
    """Maximum number of internal nodes on any root-to-leaf path."""
    if program[0] == 0:
        return 0
    return 1 + max(program_depth(program[2]), program_depth(program[3]))


def program_repr(program) -> str:
    """Canonical, human-readable serialization used for hashing and logs."""
    if program[0] == 0:
        return program[1]
    return f"{OP_NAMES[program[1]]}({program_repr(program[2])},{program_repr(program[3])})"


def program_sha256(program) -> str:
    return hashlib.sha256(program_repr(program).encode("ascii")).hexdigest()
