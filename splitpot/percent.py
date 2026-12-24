"""Percentage helper for integer minor-unit amounts.

Like :mod:`splitpot.money`, amounts here are integers in the currency's
minor unit. The arithmetic is integer-only -- no floats -- so results are
exact and platform-independent. Halves round away from zero, which keeps
``percent_of(-x, p) == -percent_of(x, p)``.
"""

from __future__ import annotations


def percent_of(amount_minor: int, percent: int) -> int:
    """Return ``percent`` percent of ``amount_minor``, rounded half up."""
    product = amount_minor * percent
    if product < 0:
        return -((-product * 2 + 100) // 200)
    return (product * 2 + 100) // 200
