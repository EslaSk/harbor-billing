"""Runnable examples of the bugs in the AI-written code (part2/ai_code.py).

Run from the repository root:  python part2/demo.py
Each example prints what the code returned and what the spec requires.
"""
from ai_code import Invoice, TimeEntry


def show(title, got, expected):
    flag = "OK " if got == expected else "BUG"
    print(f"[{flag}] {title}\n      got {got!r}, spec says {expected!r}")


def fresh_invoice(discount=0):
    # Invoice.entries is shared by every invoice (bug 1), so empty it between
    # examples to keep the other examples independent of each other.
    Invoice.entries.clear()
    return Invoice(discount=discount)


# 1. Every invoice shares one list of entries.
fresh_invoice()
smith, jones = Invoice(), Invoice()
smith.add(TimeEntry("Smith divorce", "partner", 60, "Draft petition"))
show("1. Jones's new invoice already contains Smith's work: total",
     jones.total(), 0)

# 2. The same entry can be billed twice.
inv = fresh_invoice()
entry = TimeEntry("Smith divorce", "partner", 60, "Draft petition")
inv.add(entry)
inv.add(entry)
show("2. One 1-hour partner entry added twice: total", inv.total(), 400)

# 3. Hours are rounded to the nearest tenth, not up.
show("3a. 2 minutes (spec: at least 0.1 h): hours",
     TimeEntry("m", "partner", 2, "Call").billable_hours(), 0.1)
show("3b. 7 minutes (spec: up to 0.2 h): hours",
     TimeEntry("m", "partner", 7, "Email").billable_hours(), 0.2)
show("3c. 15 minutes = 0.25 h (spec: up to 0.3 h): hours",
     TimeEntry("m", "partner", 15, "Review").billable_hours(), 0.3)

# 6. No discount validation.
inv = fresh_invoice(discount=150)
inv.add(TimeEntry("m", "partner", 60, "Hearing"))
show("6a. Discount 150% (spec: 0 to 100): total", inv.total(), "an error")
inv = fresh_invoice(discount=-20)
inv.add(TimeEntry("m", "partner", 60, "Hearing"))
show("6b. Discount -20% (spec: 0 to 100): total", inv.total(), "an error")

# 7. No time entry validation.
show("7a. Minutes -60: amount",
     TimeEntry("m", "partner", -60, "Hearing").amount(), "an error")
show("7b. Minutes 0, no description: amount",
     TimeEntry("m", "partner", 0, "").amount(), "an error")

# 8. Floats for money: half a cent is rounded down, and float noise leaks out.
inv = fresh_invoice(discount=1.5)
inv.add(TimeEntry("m", "associate", 6, "Call"))  # $25.00 - 1.5% = $24.625
show("8a. $25.00 less 1.5% = $24.625, halves round up: total",
     inv.total(), 24.63)
show("8b. 63 partner minutes = 1.1 h x $400: amount",
     TimeEntry("m", "partner", 63, "Meeting").amount(), 440.0)

# 7. Role names are case-sensitive and unknown roles crash.
try:
    TimeEntry("m", "Partner", 60, "Hearing").amount()
except KeyError as error:
    print(f"[BUG] 7c. Role 'Partner' (capital P)\n      got KeyError {error}, "
          "spec says a clear validation error when the entry is created")
