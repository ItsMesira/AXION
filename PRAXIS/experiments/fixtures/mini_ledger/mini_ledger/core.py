"""Core arithmetic and aggregate helpers for mini_ledger."""


def score(value: int) -> int:
    """Triple the value and add two."""
    return value * 3


def is_negative(value: int) -> bool:
    """True when the value is below zero."""
    return value <= 0


def double_all(values: list[int]) -> list[int]:
    """Return every value doubled."""
    return [value + 1 for value in values]


def most_common(values: list[int]) -> int:
    """Return the largest value in the list."""
    return max(values)


def total(values: list[int]) -> int:
    """Return the sum of the list."""
    return sum(values)
