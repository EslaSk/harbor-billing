from datetime import date

import pytest

from billing import BillingError, InvoiceNumberer, InvoiceStateError, ValidationError


def finalize_new(book, matter, make_entry, worker, on):
    invoice = book.create_invoice(matter)
    book.add_entry(invoice, make_entry(worker, matter, 6))
    book.finalize(invoice, on=on)
    return invoice


def test_draft_has_no_number(book, hourly_matter):
    assert book.create_invoice(hourly_matter).number is None


def test_numbers_count_up_within_a_year(book, hourly_matter, make_entry, partner):
    a = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 2, 1))
    b = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 2, 2))
    assert (a.number, b.number) == ("INV-2026-0001", "INV-2026-0002")


def test_counter_restarts_in_a_new_year(book, hourly_matter, make_entry, partner):
    finalize_new(book, hourly_matter, make_entry, partner, date(2026, 12, 30))
    dec = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 12, 31))
    jan = finalize_new(book, hourly_matter, make_entry, partner, date(2027, 1, 1))
    assert dec.number == "INV-2026-0002"
    assert jan.number == "INV-2027-0001"


def test_year_comes_from_finalize_date_not_work_date(book, hourly_matter, make_entry, partner):
    invoice = book.create_invoice(hourly_matter)
    book.add_entry(invoice, make_entry(partner, hourly_matter, 6, work_date=date(2026, 12, 30)))
    book.finalize(invoice, on=date(2027, 1, 2))
    assert invoice.number == "INV-2027-0001"


def test_voided_number_is_not_reused(book, hourly_matter, make_entry, partner):
    voided = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 5, 1))
    book.void(voided)
    nxt = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 5, 2))
    assert voided.number == "INV-2026-0001"
    assert nxt.number == "INV-2026-0002"


def test_failed_finalize_does_not_use_up_a_number(book, hourly_matter, make_entry, partner):
    with pytest.raises(InvoiceStateError):
        book.finalize(book.create_invoice(hourly_matter), on=date(2026, 5, 1))
    ok = finalize_new(book, hourly_matter, make_entry, partner, date(2026, 5, 1))
    assert ok.number == "INV-2026-0001"


@pytest.mark.parametrize("bad", ["2026-05-01", None, 2026])
def test_finalize_needs_a_date(book, hourly_matter, make_entry, partner, bad):
    invoice = book.create_invoice(hourly_matter)
    book.add_entry(invoice, make_entry(partner, hourly_matter, 6))
    with pytest.raises(ValidationError):
        book.finalize(invoice, on=bad)


def test_numberer_stops_after_9999_in_a_year():
    numberer = InvoiceNumberer()
    for _ in range(9999):
        last = numberer.next_number(2026)
    assert last == "INV-2026-9999"
    with pytest.raises(BillingError):
        numberer.next_number(2026)
    assert numberer.next_number(2027) == "INV-2027-0001"
