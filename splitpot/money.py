"""Money helpers.

Amounts are stored and passed around as integers in the currency's minor
unit (cents for USD, paise for INR, whole yen for JPY). Floats are only ever
accepted at the edge, in ``parse_amount``, and are converted through
``Decimal`` straight away.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal, InvalidOperation
from typing import List, Sequence, Union

from .errors import ValidationError

Number = Union[int, float, str, Decimal]


@dataclass(frozen=True)
class Currency:
    code: str
    symbol: str
    decimals: int

    @property
    def factor(self) -> int:
        return 10 ** self.decimals


CURRENCIES = {
    "USD": Currency("USD", "$", 2),
    "EUR": Currency("EUR", "€", 2),
    "GBP": Currency("GBP", "£", 2),
    "INR": Currency("INR", "₹", 2),
    "CAD": Currency("CAD", "CA$", 2),
    "AUD": Currency("AUD", "A$", 2),
    "JPY": Currency("JPY", "¥", 0),
}


def get_currency(code: str) -> Currency:
    if not isinstance(code, str):
        raise ValidationError("currency must be a 3-letter code", field="currency")
    currency = CURRENCIES.get(code.strip().upper())
    if currency is None:
        supported = ", ".join(sorted(CURRENCIES))
        raise ValidationError(
            f"unsupported currency {code!r} (supported: {supported})", field="currency"
        )
    return currency


def parse_amount(value: Number, currency: str = "USD", *, field: str = "amount",
                 allow_zero: bool = False) -> int:
    """Turn a user-supplied amount like ``"12.50"`` into minor units (1250).

    Rejects negatives, more decimal places than the currency allows, and
    anything that is not a number.
    """
    cur = get_currency(currency)
    if isinstance(value, bool) or value is None:
        raise ValidationError(f"{field} must be a number", field=field)
    try:
        if isinstance(value, float):
            amount = Decimal(repr(value))
        else:
            amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValidationError(f"{field} must be a number", field=field) from None
    if not amount.is_finite():
        raise ValidationError(f"{field} must be a number", field=field)
    if amount < 0:
        raise ValidationError(f"{field} cannot be negative", field=field)
    if amount == 0 and not allow_zero:
        raise ValidationError(f"{field} must be greater than zero", field=field)

    exponent = amount.normalize().as_tuple().exponent
    if isinstance(exponent, int) and -exponent > cur.decimals:
        raise ValidationError(
            f"{field} has more than {cur.decimals} decimal places for {cur.code}",
            field=field,
        )
    minor = amount * cur.factor
    if minor > 10 ** 12:
        raise ValidationError(f"{field} is too large", field=field)
    return int(minor)


def to_plain(minor: int, currency: str = "USD") -> str:
    """``1250`` -> ``"12.50"``. Used in JSON and CSV output."""
    cur = get_currency(currency)
    if cur.decimals == 0:
        return str(minor)
    sign = "-" if minor < 0 else ""
    whole, frac = divmod(abs(minor), cur.factor)
    return f"{sign}{whole}.{frac:0{cur.decimals}d}"


def format_amount(minor: int, currency: str = "USD") -> str:
    """``123450`` -> ``"$1,234.50"``. Used for display only."""
    cur = get_currency(currency)
    sign = "-" if minor < 0 else ""
    whole, frac = divmod(abs(minor), cur.factor)
    text = f"{whole:,}"
    if cur.decimals:
        text += f".{frac:0{cur.decimals}d}"
    return f"{sign}{cur.symbol}{text}"


def allocate(total: int, weights: Sequence[Number]) -> List[int]:
    """Split ``total`` minor units in proportion to ``weights``.

    Uses the largest-remainder method, so the parts always add up to exactly
    ``total``: every part is rounded down first, and the leftover units go to
    the parts that lost the most in rounding (ties go to the earlier part).
    """
    if not weights:
        raise ValueError("allocate() needs at least one weight")
    dec_weights = [Decimal(str(w)) for w in weights]
    if any(w < 0 for w in dec_weights):
        raise ValueError("weights cannot be negative")
    weight_sum = sum(dec_weights)
    if weight_sum == 0:
        raise ValueError("weights cannot all be zero")

    exact = [Decimal(total) * w / weight_sum for w in dec_weights]
    parts = [int(x.to_integral_value(rounding=ROUND_FLOOR)) for x in exact]
    leftover = total - sum(parts)
    order = sorted(range(len(parts)), key=lambda i: (exact[i] - parts[i], -i), reverse=True)
    for i in order[:leftover]:
        parts[i] += 1
    return parts
