"""Tests for mini_ledger.format."""

from mini_ledger.format import initials, quiet, shout, spin


def test_shout():
    assert shout("a") == "A!"
    assert shout("z") == "Z!"
    assert shout("az") == "AZ!"
    assert shout("za") == "ZA!"


def test_quiet():
    assert quiet("A") == "a"
    assert quiet("Z") == "z"
    assert quiet("AZ") == "az"
    assert quiet("ZA") == "za"


def test_spin():
    assert spin("az") == "za"
    assert spin("za") == "az"
    assert spin("a!") == "!a"
    assert spin("z!") == "!z"


def test_initials():
    assert initials("az") == "a"
    assert initials("z") == "z"
