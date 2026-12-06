import dataclasses
from datetime import date, datetime
from decimal import Decimal

import pytest

from billing import BillingType, Matter, Role, TimeEntry, ValidationError, Worker

# --- TimeEntry: minutes -------------------------------------------------


@pytest.mark.parametrize("minutes", [1, 1440])
def test_minutes_at_the_limits_are_accepted(make_entry, partner, hourly_matter, minutes):
    assert make_entry(partner, hourly_matter, minutes).minutes == minutes


@pytest.mark.parametrize("minutes", [0, -5, 1441, 2.5, 30.0, True, "30", None])
def test_invalid_minutes_are_rejected(make_entry, partner, hourly_matter, minutes):
    with pytest.raises(ValidationError):
        make_entry(partner, hourly_matter, minutes)


# --- TimeEntry: description ---------------------------------------------


def test_description_of_200_chars_is_accepted(make_entry, partner, hourly_matter):
    entry = make_entry(partner, hourly_matter, 6, description="x" * 200)
    assert len(entry.description) == 200


def test_description_of_201_chars_is_rejected(make_entry, partner, hourly_matter):
    with pytest.raises(ValidationError, match="201"):
        make_entry(partner, hourly_matter, 6, description="x" * 201)


@pytest.mark.parametrize("description", ["", "   ", "\n\t", None])
def test_missing_or_blank_description_is_rejected(
    make_entry, partner, hourly_matter, description
):
    with pytest.raises(ValidationError):
        make_entry(partner, hourly_matter, 6, description=description)


def test_description_is_trimmed_before_length_check(make_entry, partner, hourly_matter):
    entry = make_entry(partner, hourly_matter, 6, description="  " + "x" * 200 + "  ")
    assert entry.description == "x" * 200


# --- TimeEntry: other fields --------------------------------------------


@pytest.mark.parametrize("work_date", [datetime(2026, 3, 10, 9, 0), "2026-03-10", None])
def test_work_date_must_be_a_plain_date(make_entry, partner, hourly_matter, work_date):
    with pytest.raises(ValidationError):
        make_entry(partner, hourly_matter, 6, work_date=work_date)


def test_future_date_is_allowed(make_entry, partner, hourly_matter):
    # Decision C: future dates are allowed (see README).
    assert make_entry(partner, hourly_matter, 6, work_date=date(2099, 1, 1))


def test_entry_cannot_be_changed_after_creation(make_entry, partner, hourly_matter):
    entry = make_entry(partner, hourly_matter, 6)
    with pytest.raises(dataclasses.FrozenInstanceError):
        entry.minutes = 600


def test_two_entries_with_same_details_are_different_entries(
    make_entry, partner, hourly_matter
):
    a = make_entry(partner, hourly_matter, 6)
    b = make_entry(partner, hourly_matter, 6)
    assert a != b


# --- Worker ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["", "   ", None])
def test_worker_needs_a_name(name):
    with pytest.raises(ValidationError):
        Worker(name, Role.PARTNER)


def test_worker_role_must_be_a_role_not_a_string():
    with pytest.raises(ValidationError):
        Worker("Pat", "partner")


# --- Matter ---------------------------------------------------------------


def test_default_rates(hourly_matter):
    assert hourly_matter.rate_for(Role.PARTNER) == Decimal("400")
    assert hourly_matter.rate_for(Role.ASSOCIATE) == Decimal("250")
    assert hourly_matter.rate_for(Role.PARALEGAL) == Decimal("120")


def test_override_replaces_only_that_role(hourly_matter):
    hourly_matter.set_rate_override(Role.ASSOCIATE, Decimal("300"))
    assert hourly_matter.rate_for(Role.ASSOCIATE) == Decimal("300")
    assert hourly_matter.rate_for(Role.PARTNER) == Decimal("400")


def test_override_can_be_given_when_creating_matter():
    matter = Matter("M", BillingType.HOURLY, rate_overrides={Role.PARALEGAL: 95})
    assert matter.rate_for(Role.PARALEGAL) == Decimal("95")


@pytest.mark.parametrize("rate", [0, -100, 250.0, Decimal("250.005"), "250"])
def test_invalid_override_is_rejected(hourly_matter, rate):
    with pytest.raises(ValidationError):
        hourly_matter.set_rate_override(Role.ASSOCIATE, rate)


def test_override_on_flat_fee_matter_is_rejected(flat_matter):
    with pytest.raises(ValidationError):
        flat_matter.set_rate_override(Role.PARTNER, Decimal("500"))


def test_hourly_matter_cannot_have_a_flat_fee():
    with pytest.raises(ValidationError):
        Matter("M", BillingType.HOURLY, flat_fee=Decimal("1000"))


@pytest.mark.parametrize("fee", [None, 0, -1, 1000.0, Decimal("1000.005")])
def test_invalid_flat_fee_is_rejected(fee):
    with pytest.raises(ValidationError):
        Matter("M", BillingType.FLAT_FEE, flat_fee=fee)


def test_billing_type_must_be_a_billing_type():
    with pytest.raises(ValidationError):
        Matter("M", "hourly")


def test_matter_needs_a_name():
    with pytest.raises(ValidationError):
        Matter("  ", BillingType.HOURLY)
