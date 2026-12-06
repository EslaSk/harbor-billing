from datetime import date
from decimal import Decimal

import pytest

from billing import (
    AlreadyBilledError,
    BillingType,
    Invoice,
    InvoiceStateError,
    InvoiceStatus,
    Matter,
    Role,
    ValidationError,
)

FINAL_DAY = date(2026, 3, 31)


def build_invoice(book, matter, entries):
    invoice = book.create_invoice(matter)
    for entry in entries:
        book.add_entry(invoice, entry)
    return invoice


# --- Hourly amounts -------------------------------------------------------


def test_hourly_invoice_amounts(book, make_entry, hourly_matter, partner, associate, paralegal):
    invoice = build_invoice(book, hourly_matter, [
        make_entry(partner, hourly_matter, 7),     # 0.2 h x 400 = 80.00
        make_entry(associate, hourly_matter, 60),  # 1.0 h x 250 = 250.00
        make_entry(paralegal, hourly_matter, 1),   # 0.1 h x 120 = 12.00
    ])
    assert [line.amount for line in invoice.lines()] == [
        Decimal("80.00"), Decimal("250.00"), Decimal("12.00"),
    ]
    assert invoice.subtotal() == Decimal("342.00")
    assert invoice.total() == Decimal("342.00")


def test_each_entry_is_rounded_separately(book, make_entry, hourly_matter, partner):
    # Two 1-minute entries bill 0.1 h EACH (decision 1), so $80.00, not $40.00.
    invoice = build_invoice(book, hourly_matter, [
        make_entry(partner, hourly_matter, 1),
        make_entry(partner, hourly_matter, 1),
    ])
    assert invoice.subtotal() == Decimal("80.00")


def test_matter_override_rate_is_used(book, make_entry, hourly_matter, associate):
    hourly_matter.set_rate_override(Role.ASSOCIATE, Decimal("300"))
    invoice = build_invoice(book, hourly_matter, [make_entry(associate, hourly_matter, 6)])
    assert invoice.lines()[0].rate == Decimal("300")
    assert invoice.total() == Decimal("30.00")


def test_line_amount_rounds_half_cent_up(book, make_entry, hourly_matter, associate):
    # 0.5 h x 333.33 = 166.665 -> 166.67 (banker's rounding would give 166.66)
    hourly_matter.set_rate_override(Role.ASSOCIATE, Decimal("333.33"))
    invoice = build_invoice(book, hourly_matter, [make_entry(associate, hourly_matter, 30)])
    assert invoice.lines()[0].amount == Decimal("166.67")


# --- Discounts ------------------------------------------------------------


@pytest.mark.parametrize(
    "percent, discount, total",
    [
        (0, "0.00", "342.00"),
        (10, "34.20", "307.80"),
        (Decimal("12.5"), "42.75", "299.25"),
        (100, "342.00", "0.00"),
    ],
)
def test_discount_applies_to_subtotal(
    book, make_entry, hourly_matter, partner, associate, paralegal, percent, discount, total
):
    invoice = build_invoice(book, hourly_matter, [
        make_entry(partner, hourly_matter, 7),
        make_entry(associate, hourly_matter, 60),
        make_entry(paralegal, hourly_matter, 1),
    ])
    invoice.set_discount(percent)
    assert invoice.discount_amount() == Decimal(discount)
    assert invoice.total() == Decimal(total)


def test_discount_amount_rounds_half_cent_up(book, make_entry, hourly_matter, associate):
    # 0.1% of $25.00 = $0.025 -> $0.03 off, total $24.97
    invoice = build_invoice(book, hourly_matter, [make_entry(associate, hourly_matter, 6)])
    invoice.set_discount(Decimal("0.1"))
    assert invoice.discount_amount() == Decimal("0.03")
    assert invoice.total() == Decimal("24.97")


@pytest.mark.parametrize("percent", [-1, 101, Decimal("100.01"), 10.0, "10", True])
def test_invalid_discount_is_rejected(book, hourly_matter, percent):
    invoice = book.create_invoice(hourly_matter)
    with pytest.raises(ValidationError):
        invoice.set_discount(percent)


def test_discount_on_empty_invoice_is_zero(book, hourly_matter):
    invoice = book.create_invoice(hourly_matter)
    invoice.set_discount(50)
    assert invoice.total() == Decimal("0.00")


# --- Flat fee ---------------------------------------------------------------


def test_flat_fee_bills_the_fee_not_the_hours(book, make_entry, flat_matter, partner):
    invoice = build_invoice(book, flat_matter, [make_entry(partner, flat_matter, 600)])
    line = invoice.lines()[0]
    assert line.hours == Decimal("10.0")      # hours still shown
    assert line.amount == Decimal("0.00")     # but not billed
    assert invoice.subtotal() == Decimal("1500")


def test_discount_applies_to_flat_fee(book, flat_matter):
    invoice = book.create_invoice(flat_matter)
    invoice.set_discount(10)
    assert invoice.total() == Decimal("1350.00")


def test_flat_fee_invoice_with_no_entries_can_be_finalized(book, flat_matter):
    invoice = book.create_invoice(flat_matter)
    book.finalize(invoice, on=FINAL_DAY)
    assert invoice.total() == Decimal("1500")


def test_flat_fee_matter_allows_only_one_active_invoice(book, flat_matter):
    first = book.create_invoice(flat_matter)
    with pytest.raises(AlreadyBilledError):
        book.create_invoice(flat_matter)
    book.finalize(first, on=FINAL_DAY)
    with pytest.raises(AlreadyBilledError):
        book.create_invoice(flat_matter)
    book.void(first)
    assert book.create_invoice(flat_matter).status is InvoiceStatus.DRAFT


# --- Adding entries -------------------------------------------------------


def test_entry_from_another_matter_is_rejected(book, make_entry, hourly_matter, partner):
    other = Matter("Other Matter", BillingType.HOURLY)
    invoice = book.create_invoice(hourly_matter)
    with pytest.raises(ValidationError):
        book.add_entry(invoice, make_entry(partner, other, 6))


def test_same_entry_twice_on_one_invoice_is_rejected(book, make_entry, hourly_matter, partner):
    entry = make_entry(partner, hourly_matter, 6)
    invoice = build_invoice(book, hourly_matter, [entry])
    with pytest.raises(AlreadyBilledError):
        book.add_entry(invoice, entry)
    assert len(invoice.entries) == 1


def test_entry_on_a_draft_cannot_go_on_another_invoice(book, make_entry, hourly_matter, partner):
    entry = make_entry(partner, hourly_matter, 6)
    build_invoice(book, hourly_matter, [entry])
    second = book.create_invoice(hourly_matter)
    with pytest.raises(AlreadyBilledError):
        book.add_entry(second, entry)


def test_entry_on_a_finalized_invoice_cannot_go_on_another(
    book, make_entry, hourly_matter, partner
):
    entry = make_entry(partner, hourly_matter, 6)
    first = build_invoice(book, hourly_matter, [entry])
    book.finalize(first, on=FINAL_DAY)
    second = book.create_invoice(hourly_matter)
    with pytest.raises(AlreadyBilledError, match="INV-2026-0001"):
        book.add_entry(second, entry)


def test_removing_entry_from_draft_frees_it(book, make_entry, hourly_matter, partner):
    entry = make_entry(partner, hourly_matter, 6)
    first = build_invoice(book, hourly_matter, [entry])
    book.remove_entry(first, entry)
    second = build_invoice(book, hourly_matter, [entry])
    assert second.entries == (entry,)


def test_removing_entry_not_on_invoice_is_rejected(book, make_entry, hourly_matter, partner):
    invoice = book.create_invoice(hourly_matter)
    with pytest.raises(ValidationError):
        book.remove_entry(invoice, make_entry(partner, hourly_matter, 6))


def test_invoice_not_from_this_book_is_rejected(book, make_entry, hourly_matter, partner):
    with pytest.raises(ValidationError):
        book.add_entry(Invoice(hourly_matter), make_entry(partner, hourly_matter, 6))


# --- Finalize and void ----------------------------------------------------


def test_finalized_invoice_cannot_be_changed(book, make_entry, hourly_matter, partner):
    entry = make_entry(partner, hourly_matter, 6)
    invoice = build_invoice(book, hourly_matter, [entry])
    book.finalize(invoice, on=FINAL_DAY)
    with pytest.raises(InvoiceStateError):
        book.add_entry(invoice, make_entry(partner, hourly_matter, 6))
    with pytest.raises(InvoiceStateError):
        book.remove_entry(invoice, entry)
    with pytest.raises(InvoiceStateError):
        invoice.set_discount(10)
    assert invoice.entries == (entry,)


def test_finalized_amounts_do_not_change_when_rate_changes(
    book, make_entry, hourly_matter, associate
):
    invoice = build_invoice(book, hourly_matter, [make_entry(associate, hourly_matter, 60)])
    book.finalize(invoice, on=FINAL_DAY)
    hourly_matter.set_rate_override(Role.ASSOCIATE, Decimal("999"))
    assert invoice.total() == Decimal("250.00")


def test_draft_amounts_follow_rate_changes(book, make_entry, hourly_matter, associate):
    invoice = build_invoice(book, hourly_matter, [make_entry(associate, hourly_matter, 60)])
    hourly_matter.set_rate_override(Role.ASSOCIATE, Decimal("300"))
    assert invoice.total() == Decimal("300.00")


def test_empty_hourly_invoice_cannot_be_finalized(book, hourly_matter):
    with pytest.raises(InvoiceStateError):
        book.finalize(book.create_invoice(hourly_matter), on=FINAL_DAY)


def test_cannot_finalize_twice(book, make_entry, hourly_matter, partner):
    invoice = build_invoice(book, hourly_matter, [make_entry(partner, hourly_matter, 6)])
    book.finalize(invoice, on=FINAL_DAY)
    with pytest.raises(InvoiceStateError):
        book.finalize(invoice, on=FINAL_DAY)


def test_void_frees_entries_to_be_billed_again(book, make_entry, hourly_matter, partner):
    entry = make_entry(partner, hourly_matter, 6)
    first = build_invoice(book, hourly_matter, [entry])
    book.finalize(first, on=FINAL_DAY)
    book.void(first)
    second = build_invoice(book, hourly_matter, [entry])
    assert second.entries == (entry,)
    assert first.entries == (entry,)  # the voided invoice still shows what it held
    assert first.status is InvoiceStatus.VOID


def test_draft_cannot_be_voided(book, hourly_matter):
    with pytest.raises(InvoiceStateError):
        book.void(book.create_invoice(hourly_matter))


def test_cannot_void_twice(book, make_entry, hourly_matter, partner):
    invoice = build_invoice(book, hourly_matter, [make_entry(partner, hourly_matter, 6)])
    book.finalize(invoice, on=FINAL_DAY)
    book.void(invoice)
    with pytest.raises(InvoiceStateError):
        book.void(invoice)
