from decimal import Decimal

import pytest

from billing import ValidationError, billable_hours, to_cents
from billing.money import to_decimal


@pytest.mark.parametrize(
    "minutes, expected",
    [
        (1, "0.1"),    # any time at all bills at least 0.1
        (5, "0.1"),
        (6, "0.1"),    # exactly one tenth: no rounding
        (7, "0.2"),    # one minute over rounds UP, not to nearest
        (12, "0.2"),
        (13, "0.3"),
        (59, "1.0"),
        (60, "1.0"),
        (61, "1.1"),
        (1440, "24.0"),
    ],
)
def test_billable_hours_round_up_to_tenth(minutes, expected):
    assert billable_hours(minutes) == Decimal(expected)


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.005", "10.01"),  # half rounds UP
        ("0.025", "0.03"),    # Python's round() / banker's rounding gives 0.02
        ("0.035", "0.04"),
        ("10.004", "10.00"),
        ("10.0049999", "10.00"),
    ],
)
def test_to_cents_rounds_half_up(amount, expected):
    assert to_cents(Decimal(amount)) == Decimal(expected)


@pytest.mark.parametrize("bad", [0.1, 10.0, True, "10", None])
def test_to_decimal_rejects_float_bool_and_text(bad):
    with pytest.raises(ValidationError):
        to_decimal(bad, "Amount")
