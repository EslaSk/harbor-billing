# The AI-written code from Part 2 of the assessment, copied unchanged.
# Kept here so the examples in demo.py run against exactly what was reviewed.

RATES = {"partner": 400, "associate": 250, "paralegal": 120}


class TimeEntry:
    def __init__(self, matter, role, minutes, description):
        self.matter = matter
        self.role = role
        self.minutes = minutes
        self.description = description

    def billable_hours(self):
        return round(self.minutes / 60, 1)

    def amount(self):
        return self.billable_hours() * RATES[self.role]


class Invoice:
    entries = []

    def __init__(self, discount=0):
        self.discount = discount

    def add(self, entry):
        self.entries.append(entry)

    def total(self):
        subtotal = sum(e.amount() for e in self.entries)
        return round(subtotal - self.discount / 100 * subtotal, 2)
