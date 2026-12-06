"""Owns all invoices and enforces the rules that span more than one invoice."""

from datetime import date

from .errors import AlreadyBilledError, BillingError, ValidationError
from .invoice import Invoice
from .models import Matter, TimeEntry

MAX_INVOICES_PER_YEAR = 9999  # INV-YYYY-NNNN has four digits


class InvoiceNumberer:
    """Hands out INV-YYYY-NNNN numbers, counting up within each year.

    Numbers are never reused, even if the invoice is later voided.
    """

    def __init__(self):
        self._last_number_by_year = {}

    def next_number(self, year: int) -> str:
        number = self._last_number_by_year.get(year, 0) + 1
        if number > MAX_INVOICES_PER_YEAR:
            raise BillingError(f"No invoice numbers left for {year}")
        self._last_number_by_year[year] = number
        return f"INV-{year}-{number:04d}"


class InvoiceBook:
    def __init__(self, numberer=None):
        self._invoices = []
        self._numberer = numberer or InvoiceNumberer()

    @property
    def invoices(self) -> tuple:
        return tuple(self._invoices)

    def create_invoice(self, matter: Matter) -> Invoice:
        if matter.is_flat_fee and self._active_invoices_for(matter):
            raise AlreadyBilledError(
                f"Flat-fee matter '{matter.name}' already has an active invoice"
            )
        invoice = Invoice(matter)
        self._invoices.append(invoice)
        return invoice

    def add_entry(self, invoice: Invoice, entry: TimeEntry) -> None:
        self._require_known(invoice)
        holder = self._active_invoice_holding(entry)
        if holder is not None and holder is not invoice:
            raise AlreadyBilledError(
                f"Entry is already on active invoice {holder.number or '(draft)'}"
            )
        invoice._add_entry(entry)

    def remove_entry(self, invoice: Invoice, entry: TimeEntry) -> None:
        self._require_known(invoice)
        invoice._remove_entry(entry)

    def finalize(self, invoice: Invoice, on: date) -> str:
        """Finalize and number the invoice using the year of `on`."""
        self._require_known(invoice)
        if not isinstance(on, date):
            raise ValidationError("Finalization date must be a date")
        invoice._check_can_finalize()  # check first so no number is wasted
        number = self._numberer.next_number(on.year)
        invoice._finalize(number)
        return number

    def void(self, invoice: Invoice) -> None:
        self._require_known(invoice)
        invoice._void()

    def _active_invoices_for(self, matter: Matter) -> list:
        return [i for i in self._invoices if i.matter is matter and i.is_active]

    def _active_invoice_holding(self, entry: TimeEntry):
        for invoice in self._invoices:
            if invoice.is_active and entry in invoice.entries:
                return invoice
        return None

    def _require_known(self, invoice: Invoice) -> None:
        if not any(invoice is known for known in self._invoices):
            raise ValidationError("Invoice was not created by this InvoiceBook")
