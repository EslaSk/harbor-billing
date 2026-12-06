# Part 2: Review of the AI-written code

The code under review is copied unchanged into [part2/ai_code.py](part2/ai_code.py).
Every wrong output below is real: run `python part2/demo.py` (or `py part2/demo.py` on
Windows) to see them all.

## Problems, worst first

| # | Problem | Why it matters to the firm | What I would do |
|---|---|---|---|
| 1 | **All invoices share one list of entries.** `entries = []` is on the class, not on each invoice, so every `Invoice()` sees every entry ever added to any invoice. | Every client is billed for every other client's work, and the descriptions of other clients' matters are sent to them. That is overbilling **and** a confidentiality breach. | Create the list in `__init__` (`self.entries = []`). Tie each invoice to one matter and reject entries from other matters. |
| 2 | **Nothing stops double billing.** The same entry can be added twice to one invoice, or to two invoices. There is no "one active invoice" rule and no invoice states. | The client pays twice for the same work. For a law firm, overbilling leads to a dispute and can lead to a bar complaint. | Track which active invoice holds each entry, and refuse a second one. In my module this is `InvoiceBook`, which raises `AlreadyBilledError`. |
| 3 | **Hours are rounded to the nearest tenth, not up.** `round(minutes / 60, 1)` gives 7 min → 0.1 h (spec: 0.2), 2 min → **0.0 h** (spec: at least 0.1), and 15 min → 0.2 h (spec: 0.3). Python's `round` also rounds an exact half to even, which is why 0.25 goes down. | Under-bills about 2 in 5 entries (42% of entry lengths from 1 to 480 minutes), and short calls and emails become free. It is silent: no client complains about a low bill, so the firm loses money on every invoice without noticing. | Round up in whole numbers: tenths = `-(-minutes // 6)`. This uses no floats. |
| 4 | **Flat-fee matters are not supported.** The matter is just a stored value, so a flat-fee matter is billed by the hour. | The whole invoice is wrong: the client gets an hourly bill for work agreed at a fixed price. | Add a `Matter` class with a billing type. A flat-fee invoice lists the time but bills the fee. |
| 5 | **Matter rate overrides are ignored.** Rates come only from the global `RATES` dict. | A client with a negotiated rate is billed the default rate, which breaks the engagement letter. | `Matter.rate_for(role)` checks the matter's overrides first, then the default. |
| 6 | **The discount is not checked.** A discount of 150% gives a total of **-200.0**; a discount of -20% gives **480.0** (a surcharge). | The firm sends a negative invoice or quietly overcharges, depending on the typo. | Reject a discount outside 0–100 when it is set, with a clear error. |
| 7 | **Time entries are not checked, and fields are missing.** Minutes of -60 give an amount of **-400.0**; 0 minutes and an empty description are accepted. An unknown role (`"Partner"` with a capital P) is accepted, then crashes later with `KeyError` when the invoice is totalled. There is no worker name and no date. | Negative entries quietly reduce invoices. A typo in a role is found only when the firm tries to bill, far from where it was made. Without who and when, an entry can't be checked if a client disputes it. | Validate in the constructor: whole minutes > 0, description required and at most 200 characters, role from an `Enum`. Add the worker (name and role) and the date. |
| 8 | **Money uses floats and Python's `round`.** $25.00 less 1.5% is exactly $24.625, which the spec rounds up to **$24.63**; the code returns **24.62**. Line amounts are never rounded, so 63 partner minutes gives **440.00000000000006**. | Usually off by one cent, but an invoice that doesn't match the client's own sum is the kind that gets disputed, and float noise can end up printed on an invoice. | Use `Decimal` for every amount, and round to the cent with `ROUND_HALF_UP` at each money step. Reject floats as input. |
| 9 | **No finalize, void or invoice number, and everything is changeable.** Entries can be added after an invoice is sent, and `entry.minutes = 600` changes a sent invoice. There is no `INV-YYYY-NNNN`. | The firm's record of what it billed can't be trusted, and invoices can't be referred to. | States DRAFT → FINALIZED → VOID; edits only in DRAFT; frozen entries; amounts copied into a snapshot on finalize; a per-year numberer. |
| 10 | **The invoice doesn't show its parts.** There is only `total()`: no subtotal, no discount amount, and no list of lines with hours, rate and amount. | The spec says an invoice lists its entries, a subtotal, the discount and a total. A client can't check a bare number. | Add `subtotal()`, `discount_amount()` and `lines()`, each rounded to the cent. |

## Runnable example

`python part2/demo.py` prints all of these. Here are three of them:

```
[BUG] 1. Jones's new invoice already contains Smith's work: total
      got 400.0, spec says 0
[BUG] 3a. 2 minutes (spec: at least 0.1 h): hours
      got 0.0, spec says 0.1
[BUG] 8a. $25.00 less 1.5% = $24.625, halves round up: total
      got 24.62, spec says 24.63
```

The smallest example of bug 1:

```python
a, b = Invoice(), Invoice()
a.add(TimeEntry("Smith divorce", "partner", 60, "Draft petition"))
print(b.total())   # 400.0: b has never had an entry added
```

## What went wrong when the AI wrote it, and what I would ask instead

**What went wrong.** I can't see what the AI was thinking, but I think it wrote the usual
shape of an invoice class, not the code for *this* spec. It used familiar defaults: `round()` for "rounding", floats for money, and a
dict for rates. It skipped every rule that didn't fit that shape: round **up**, half-up,
flat fees, overrides, the 0–100 discount range, finalize/void, numbering, and one active
invoice per entry. It also wrote no tests. Even one test from the spec, such as
"7 minutes bills 0.2 h", would have shown the rounding bug at once. The shared-list bug is a
classic Python mistake that looks correct in a demo with only one invoice.

**What I would have asked instead:**

1. Give it the **whole spec**, and ask it first to **list every rule as a numbered
   checklist** and to **point out anything unclear**, before writing any code.
2. State the risky rules directly: "money is `Decimal`, never float"; "hours round
   **up** to 0.1, with a minimum of 0.1"; "cents round **half-up**, not banker's rounding".
3. Ask for the **class design first, then stop**, so I can check it before any code.
4. Ask for **tests of each rule**, including invalid input and edge cases (1, 6, 7 minutes;
   an exact half cent; two invoices at once). Check a few expected values by hand, then
   **run them** and **break the code on purpose** to make sure they fail.

That is close to the process I used for Part 1: the AI wrote the tests, and I checked them
by running them and by breaking the code on purpose. My notes are in [AI_LOG.md](AI_LOG.md).
