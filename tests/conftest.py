"""Shared test helpers. All names and matters are made up."""

from datetime import date
from decimal import Decimal

import pytest

from billing import BillingType, InvoiceBook, Matter, Role, TimeEntry, Worker

WORK_DAY = date(2026, 3, 10)


@pytest.fixture
def partner():
    return Worker("Pat Partner", Role.PARTNER)


@pytest.fixture
def associate():
    return Worker("Alex Associate", Role.ASSOCIATE)


@pytest.fixture
def paralegal():
    return Worker("Lee Paralegal", Role.PARALEGAL)


@pytest.fixture
def hourly_matter():
    return Matter("Test Hourly Matter", BillingType.HOURLY)


@pytest.fixture
def flat_matter():
    return Matter("Test Flat Matter", BillingType.FLAT_FEE, flat_fee=Decimal("1500"))


@pytest.fixture
def book():
    return InvoiceBook()


@pytest.fixture
def make_entry():
    """make_entry(worker, matter, minutes) with sensible defaults for the rest."""

    def _make(worker, matter, minutes, description="Drafted a letter", work_date=WORK_DAY):
        return TimeEntry(worker, matter, work_date, minutes, description)

    return _make
