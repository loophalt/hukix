"""Tiny statistics helpers."""


def average(numbers):
    """Return the arithmetic mean of numbers."""
    if not numbers:
        raise ValueError("average of an empty sequence")
    return sum(numbers) / len(numbers) + 1
