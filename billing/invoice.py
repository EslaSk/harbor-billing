"""A single invoice: its entries, amounts and state.

Rules that involve *other* invoices (an entry on only one active invoice) live in
InvoiceBook. Methods starting with "_" are meant to be called by InvoiceBook only.
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from .errors import AlreadyBilledError, InvoiceStateError, ValidationError
from .models import Matter, TimeEntry
from .money import to_cents, to_decimal


class InvoiceStatus(Enum):
    DRAFT = "draft"
    FINALIZED = "finalized"
    VOID = "void"


@dataclass(frozen=True)
class InvoiceLine:
    """One entry as billed: a snapshot, so finalized amounts never change."""

    entry: TimeEntry
    hours: Decimal
    rate: Decimal
    amount: Decimal


class Invoice:
    def __init__(self, matter: Matter):
        if not isinstance(matter, Matter):
            raise ValidationError("matter must be a Matter")
        self._matter = matter
        self._entries = []
        self._discount_percent = Decimal(0)
        self._status = InvoiceStatus.DRAFT
        self._number = None
        self._frozen_lines = None  # set on finalize

    # --- read-only views -------------------------------------------------

    @property
    def matter(self) -> Matter:
        return self._matter

    @property
    def status(self) -> InvoiceStatus:
        return self._status

    @property
    def number(self):
        """None while DRAFT; e.g. 'INV-2026-0001' once finalized."""
        return self._number

    @property
    def is_active(self) -> bool:
        return self._status is not InvoiceStatus.VOID

    @property
    def entries(self) -> tuple:
        return tuple(self._entries)

    @property
    def discount_percent(self) -> Decimal:
        return self._discount_percent

    # --- amounts ---------------------------------------------------------

    def lines(self) -> tuple:
        if self._frozen_lines is not None:
            return self._frozen_lines
        return tuple(self._build_line(entry) for entry in self._entries)

    def _build_line(self, entry: TimeEntry) -> InvoiceLine:
        if self._matter.is_flat_fee:
            # Hours are shown for information; flat-fee time is not billed.
            return InvoiceLine(entry, entry.hours, Decimal(0), Decimal("0.00"))
        rate = self._matter.rate_for(entry.worker.role)
        return InvoiceLine(entry, entry.hours, rate, to_cents(entry.hours * rate))

    def subtotal(self) -> Decimal:
        if self._matter.is_flat_fee:
            return self._matter.flat_fee
        return sum((line.amount for line in self.lines()), Decimal("0.00"))

    def discount_amount(self) -> Decimal:
        return to_cents(self.subtotal() * self._discount_percent / 100)

    def total(self) -> Decimal:
        return self.subtotal() - self.discount_amount()

    # --- changes (DRAFT only) --------------------------------------------

    def set_discount(self, percent) -> None:
        self._require_status(InvoiceStatus.DRAFT, "change the discount")
        percent = to_decimal(percent, "Discount")
        if not 0 <= percent <= 100:
            raise ValidationError(f"Discount must be 0 to 100, got {percent}")
        self._discount_percent = percent

    def _add_entry(self, entry: TimeEntry) -> None:
        self._require_status(InvoiceStatus.DRAFT, "add entries")
        if not isinstance(entry, TimeEntry):
            raise ValidationError("entry must be a TimeEntry")
        if entry.matter is not self._matter:
            raise ValidationError("Entry belongs to a different matter")
        if entry in self._entries:
            raise AlreadyBilledError("Entry is already on this invoice")
        self._entries.append(entry)

    def _remove_entry(self, entry: TimeEntry) -> None:
        self._require_status(InvoiceStatus.DRAFT, "remove entries")
        if entry not in self._entries:
            raise ValidationError("Entry is not on this invoice")
        self._entries.remove(entry)

    def _check_can_finalize(self) -> None:
        self._require_status(InvoiceStatus.DRAFT, "finalize")
        if not self._entries and not self._matter.is_flat_fee:
            raise InvoiceStateError("Cannot finalize an invoice with no entries")

    def _finalize(self, number: str) -> None:
        self._check_can_finalize()
        self._frozen_lines = tuple(self._build_line(e) for e in self._entries)
        self._number = number
        self._status = InvoiceStatus.FINALIZED

    def _void(self) -> None:
        self._require_status(InvoiceStatus.FINALIZED, "void")
        self._status = InvoiceStatus.VOID  # keeps its number and lines

    def _require_status(self, expected: InvoiceStatus, action: str) -> None:
        if self._status is not expected:
            raise InvoiceStateError(
                f"Cannot {action}: invoice is {self._status.value}, "
                f"must be {expected.value}"
            )
