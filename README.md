# Harbor & Finch: Time and Billing

A small Python module for the time-and-billing spec v0.2. Plain Python, with no
frameworks and no database.

## Run the tests

Needs Python 3.10+.

```
python -m pip install -r requirements.txt
python -m pytest -v
```

## Design

| File | Classes | Responsibility |
|---|---|---|
| `money.py` | functions | The two rounding rules: hours **up** to 0.1, money **half-up** to the cent. All money is `Decimal`; floats are rejected. |
| `models.py` | `Role`, `Worker`, `Matter`, `TimeEntry` | Who did the work, the matter and its rates, one immutable time entry that validates itself. |
| `invoice.py` | `Invoice`, `InvoiceLine`, `InvoiceStatus` | Rules about **one** invoice: amounts, discount, DRAFT → FINALIZED → VOID. |
| `invoice_book.py` | `InvoiceBook`, `InvoiceNumberer` | Rules **across** invoices: an entry on only one active invoice, one active invoice per flat-fee matter, and numbering. |
| `errors.py` | 4 exceptions | Callers can tell *why* something was refused. |

**Why `InvoiceBook`?** An invoice cannot see other invoices, so it cannot know whether
an entry is already billed elsewhere. `InvoiceBook` owns all invoices and enforces that.
Invoice methods that change entries start with `_` and are called through the book.
Python cannot strictly prevent bypassing this, so it is a convention.

**Why `InvoiceLine`?** On finalize, each line's hours, rate and amount are copied into a
frozen snapshot, so a later rate change cannot alter a sent invoice.

**Adding a role** is one line in `Role` and one in `DEFAULT_RATES`.

## Gaps in the spec and my decisions

| # | Gap | Decision | Why |
|---|---|---|---|
| 1 | When does rounding happen? | Each entry is rounded up to 0.1 h; each line amount, and the discount amount, are rounded half-up to the cent. Total = subtotal − discount. | Each line is checkable by the client; rounding at every money step keeps every number shown in whole cents. |
| 2 | Flat fee + discount | Lines show hours at $0; subtotal = flat fee; discount applies to the fee. Only one active invoice per flat-fee matter. | The spec says time is recorded but not billed. One active invoice stops the fee being billed twice. |
| 3 | Voided invoice numbers | Never reused; gaps in the sequence are allowed. | Reusing a number would confuse records if a client disputes an invoice. |
| 4 | Year near New Year | Drafts have no number; the number is assigned at finalize, using the year of the finalize date. | Discarded drafts leave no gaps, and the year is unambiguous. |
| 5 | What is "active"? | DRAFT or FINALIZED. An entry on a draft is taken. | Otherwise two drafts could both bill the same entry. |
| 6 | Changing entries | Time entries are immutable. | Makes "entries cannot be changed" true by design. |
| 7 | Minutes limit | Max 1440 (24 h) per entry. | One entry is one day's work; larger is a typo. |
| 8 | Future dates | Allowed. | Not in the spec; checking needs a "today" clock. Listed under next steps. |
| 9 | Overrides on flat-fee matters | Rejected with an error. | They would have no effect; silently ignoring input hides mistakes. |
| 10 | Changing billing type | Fixed when the matter is created. | Switching would change what is owed on old work. |
| 11 | Amounts in fractions of a cent | Flat fees and rate overrides must be whole cents. | Reject rather than silently round input. |
| 12 | Voiding a draft | Not allowed; remove entries instead. Only finalized invoices are voided. | Matches the spec wording; a draft has no number to keep. |
| 13 | Invalid input types | Floats, bools and strings are rejected for minutes and money. | `True` counts as 1 in Python; floats cannot hold cents exactly. |

## Part 2 and AI log

- Part 2 review of the AI-written code: [PART2_REVIEW.md](PART2_REVIEW.md). Run the
  examples with `python part2/demo.py`.
- AI log: [AI_LOG.md](AI_LOG.md).

## Next steps with more time

- Reject entries dated in the future (pass "today" in, as `finalize` does).
- Allow recurring flat fees (e.g. monthly) instead of one active invoice per matter.
- Store data; today everything is in memory.
