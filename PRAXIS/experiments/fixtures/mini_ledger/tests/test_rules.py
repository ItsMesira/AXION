"""Tests for mini_ledger.rules."""

from mini_ledger.rules import fee, half, is_zero, penalty, sorted_desc


def test_penalty():
    assert penalty(5) == 2
    assert penalty(0) == -3
    assert penalty(-1) == -4
    assert penalty(2) == -1


def test_half():
    assert half(4) == 2
    assert half(7) == 3
    assert half(9) == 4
    assert half(10) == 5


def test_sorted_desc():
    assert sorted_desc([1, 2]) == [2, 1]
    assert sorted_desc([3, 1, 2]) == [3, 2, 1]
    assert sorted_desc([-1, 2]) == [2, -1]
    assert sorted_desc([5, 4, 6]) == [6, 5, 4]


def test_is_zero():
    assert is_zero(0) == True
    assert is_zero(2) == False
    assert is_zero(-1) == False
    assert is_zero(5) == False


def test_fee():
    assert fee(0) == 1
    assert fee(5) == 1
