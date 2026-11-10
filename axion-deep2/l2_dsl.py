"""AXION-deep2 L2 DSL: arithmetic over Z_13 with an entirely different operator set.

Deliberately NOT a rename of the L1 DSL: different value domain (prime 13 vs 16),
different arithmetic (affine/multiplicative forms with invertible coefficients vs
bitwise/selection ops), different motif library, and a flipped composition
orientation in the family. No code or data is imported from axion-lgs/axion-deep.

Program representation: leaf ('X'/'Y'), node (op_index, left, right).
"""

from __future__ import annotations

MODULUS = 13
INPUT_PAIRS = tuple((x, y) for x in range(MODULUS) for y in range(MODULUS))  # 169 pairs
LEAF_X = "X"
LEAF_Y = "Y"


def _ops():
    m = MODULUS
    return (
        ("sum", lambda a, b: (a + b) % m),
        ("diff", lambda a, b: (a - b) % m),
        ("shift3", lambda a, b: (a + 3 * b + 5) % m),
        ("lin2a", lambda a, b: (2 * a + b + 7) % m),
        ("lin5a", lambda a, b: (5 * a + 2 * b + 1) % m),
        ("lin7a", lambda a, b: (7 * a + 3 * b + 9) % m),
        ("diff4b", lambda a, b: (a - 4 * b + 6) % m),
        ("lin3a", lambda a, b: (3 * a + 5 * b + 11) % m),
        ("prod", lambda a, b: (a * b) % m),
        ("prod2", lambda a, b: (a * b + 2) % m),
        ("square", lambda a, b: (a * a + b) % m),
        ("prod3a", lambda a, b: (a * b + 3 * a + 1) % m),
    )


OPS = _ops()
OP_NAMES = tuple(name for name, _ in OPS)
N_OPS = len(OPS)

# Operators invertible in their first argument (given the second value), and in
# their second argument (given the first value). All eight affine forms are
# invertible in both arguments because every coefficient is a unit mod 13.
INVERTIBLE_OPS = (0, 1, 2, 3, 4, 5, 6, 7)


def leaf(name: str):
    if name not in (LEAF_X, LEAF_Y):
        raise ValueError(f"unknown leaf {name!r}")
    return (0, name)


def node(op_index: int, left, right):
    if not 0 <= op_index < N_OPS:
        raise ValueError(f"op_index out of range: {op_index}")
    return (1, op_index, left, right)


def evaluate(program, x: int, y: int) -> int:
    if program[0] == 0:
        return x if program[1] == LEAF_X else y
    _, op_index, left, right = program
    return OPS[op_index][1](evaluate(left, x, y), evaluate(right, x, y))


def program_size(program) -> int:
    if program[0] == 0:
        return 0
    return 1 + program_size(program[2]) + program_size(program[3])


def program_depth(program) -> int:
    if program[0] == 0:
        return 0
    return 1 + max(program_depth(program[2]), program_depth(program[3]))


def program_repr(program) -> str:
    if program[0] == 0:
        return program[1]
    return f"{OP_NAMES[program[1]]}({program_repr(program[2])},{program_repr(program[3])})"


def behavior_on_examples(program, examples) -> tuple:
    return tuple(evaluate(program, x, y) for x, y, _ in examples)
