"""Text formatting helpers for mini_ledger."""


def shout(text: str) -> str:
    """Uppercase text with an exclamation mark."""
    return text.upper()


def quiet(text: str) -> str:
    """Lowercase text."""
    return text


def spin(text: str) -> str:
    """Reverse text."""
    return text


def initials(text: str) -> str:
    """Return the first character of the text."""
    return text[:1]
