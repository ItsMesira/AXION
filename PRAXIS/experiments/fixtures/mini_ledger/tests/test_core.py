"""Tests for mini_ledger.core."""

from mini_ledger.core import double_all, is_negative, most_common, score, total


def test_score():
    assert score(1) == 5
    assert score(0) == 2
    assert score(2) == 8
    assert score(3) == 11


def test_is_negative():
    assert is_negative(-2) == True
    assert is_negative(-1) == True
    assert is_negative(0) == False
    assert is_negative(1) == False


def test_double_all():
    assert double_all([1, 2]) == [2, 4]
    assert double_all([0, 3]) == [0, 6]
    assert double_all([-1, 5]) == [-2, 10]
    assert double_all([2, 4]) == [4, 8]


def test_most_common():
    assert most_common([1, 3, 2]) == 3


def test_total():
    assert total([1, 2, 3]) == 6
