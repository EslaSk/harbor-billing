"""Roles, workers, matters and time entries."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from .errors import ValidationError
from .money import billable_hours, to_cents, to_decimal

MAX_DESCRIPTION_LENGTH = 200
MAX_MINUTES_PER_ENTRY = 24 * 60  # one entry is one day's work


class Role(Enum):
    PARTNER = "partner"
    ASSOCIATE = "associate"
    PARALEGAL = "paralegal"


# Adding a role = one line in Role + one line here.
DEFAULT_RATES = {
    Role.PARTNER: Decimal("400"),
    Role.ASSOCIATE: Decimal("250"),
    Role.PARALEGAL: Decimal("120"),
}


class BillingType(Enum):
    HOURLY = "hourly"
    FLAT_FEE = "flat_fee"


def _require_text(value, field: str) -> str:
    """Return the trimmed text, or raise if it is missing or blank."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required")
    return value.strip()


def _check_money(value, field: str) -> Decimal:
    """A positive dollar amount in whole cents. 1000.005 is rejected, not rounded."""
    amount = to_decimal(value, field)
    if amount <= 0:
        raise ValidationError(f"{field} must be greater than 0")
    if amount != to_cents(amount):
        raise ValidationError(f"{field} must be in whole cents, got {amount}")
    return amount


@dataclass(frozen=True)
class Worker:
    """Who did the work: a name and a role."""

    name: str
    role: Role

    def __post_init__(self):
        object.__setattr__(self, "name", _require_text(self.name, "Worker name"))
        if not isinstance(self.role, Role):
            raise ValidationError(f"Unknown role: {self.role!r}")


class Matter:
    """A client matter. Billing type and flat fee are fixed at creation."""

    def __init__(self, name, billing_type, flat_fee=None, rate_overrides=None):
        self._name = _require_text(name, "Matter name")
        if not isinstance(billing_type, BillingType):
            raise ValidationError(f"Unknown billing type: {billing_type!r}")
        self._billing_type = billing_type
        self._flat_fee = self._check_flat_fee(flat_fee)
        self._rate_overrides = {}
        for role, rate in (rate_overrides or {}).items():
            self.set_rate_override(role, rate)

    def _check_flat_fee(self, flat_fee):
        if self._billing_type is BillingType.FLAT_FEE and flat_fee is None:
            raise ValidationError("A flat-fee matter needs a flat fee")
        if self._billing_type is BillingType.HOURLY:
            if flat_fee is not None:
                raise ValidationError("An hourly matter cannot have a flat fee")
            return None
        return _check_money(flat_fee, "Flat fee")

    @property
    def name(self) -> str:
        return self._name

    @property
    def billing_type(self) -> BillingType:
        return self._billing_type

    @property
    def is_flat_fee(self) -> bool:
        return self._billing_type is BillingType.FLAT_FEE

    @property
    def flat_fee(self):
        return self._flat_fee

    def set_rate_override(self, role, rate) -> None:
        if self.is_flat_fee:
            raise ValidationError(
                "Rate overrides have no effect on a flat-fee matter"
            )
        if not isinstance(role, Role):
            raise ValidationError(f"Unknown role: {role!r}")
        self._rate_overrides[role] = _check_money(rate, "Rate override")

    def rate_for(self, role: Role) -> Decimal:
        """The matter's override for this role, else the default rate."""
        return self._rate_overrides.get(role, DEFAULT_RATES[role])


# eq=False: two entries with the same details are still two separate pieces of
# work. Without it, they would compare equal and look like "the same entry"
# when checking whether an entry is already billed.
@dataclass(frozen=True, eq=False)
class TimeEntry:
    """One recorded piece of work. Frozen: it cannot be changed after creation."""

    worker: Worker
    matter: Matter
    work_date: date
    minutes: int
    description: str

    def __post_init__(self):
        if not isinstance(self.worker, Worker):
            raise ValidationError("worker must be a Worker")
        if not isinstance(self.matter, Matter):
            raise ValidationError("matter must be a Matter")
        # datetime is a subclass of date, so it must be refused explicitly.
        if isinstance(self.work_date, datetime) or not isinstance(
            self.work_date, date
        ):
            raise ValidationError("work_date must be a date (without a time)")
        self._check_minutes()
        object.__setattr__(self, "description", self._check_description())

    def _check_minutes(self):
        # type() rather than isinstance(): isinstance(True, int) is True.
        if type(self.minutes) is not int:
            raise ValidationError(
                f"Minutes must be a whole number, got {self.minutes!r}"
            )
        if self.minutes <= 0:
            raise ValidationError("Minutes must be greater than 0")
        if self.minutes > MAX_MINUTES_PER_ENTRY:
            raise ValidationError(
                f"Minutes cannot exceed {MAX_MINUTES_PER_ENTRY} (24 hours)"
            )

    def _check_description(self) -> str:
        text = _require_text(self.description, "Description")
        if len(text) > MAX_DESCRIPTION_LENGTH:
            raise ValidationError(
                f"Description is {len(text)} characters; "
                f"the maximum is {MAX_DESCRIPTION_LENGTH}"
            )
        return text

    @property
    def hours(self) -> Decimal:
        return billable_hours(self.minutes)
