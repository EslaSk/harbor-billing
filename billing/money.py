"""The two rounding rules, kept in one place.

1. Time bills in tenths of an hour, always rounded UP.
2. Money rounds to the nearest cent, halves rounded UP.
"""

from decimal import ROUND_HALF_UP, Decimal

from .errors import ValidationError

CENT = Decimal("0.01")
MINUTES_PER_TENTH = 6


def billable_hours(minutes: int) -> Decimal:
    """Minutes -> billable hours, rounded up to the next 0.1 hour.

    Uses whole-number maths (no division by 60) so there is no precision issue:
    1-6 min -> 0.1, 7-12 min -> 0.2, 60 min -> 1.0.
    """
    tenths = -(-minutes // MINUTES_PER_TENTH)  # ceiling division
    return Decimal(tenths) / Decimal(10)


def to_cents(amount: Decimal) -> Decimal:
    """Round a dollar amount to the cent, halves up (e.g. 10.005 -> 10.01)."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def to_decimal(value, field: str) -> Decimal:
    """Accept int or Decimal only.

    Floats are refused because they cannot hold most cent values exactly
    (0.1 + 0.2 != 0.3). bool is refused because Python treats True as 1.
    """
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        raise ValidationError(
            f"{field} must be an int or Decimal, got {type(value).__name__}"
        )
    return Decimal(value)
