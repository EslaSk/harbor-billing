# AI Usage Log – Junior Product / Software Engineer Assessment

## Tools Used

- **AI tool:** Claude Code
- **Model:** Claude Opus 5.5
- **Environment:** VS Code
- **Programming language:** Python
- **Testing framework:** pytest

## How to read this log

- **Prompt:** what I actually asked, with spelling and grammar fixed. The meaning is unchanged.
- **Better prompt, in hindsight:** how I would phrase the same request now. I did **not** send these; they show what I learned about prompting.
- **What I did:** my own part, including where I did not check carefully enough. Where I found it hard to write, the AI asked me questions and wrote up my answers; I checked and corrected them.

---

## Entry 1: Understanding the Assessment

**Prompt:**

> Before I build this, tell me what it is about, and whether I should use TypeScript or Python. *(followed by the full assessment text)*

**AI response:**

Claude broke the assessment into three parts: build the time-and-billing module, review the AI-written code, and keep an AI log. It recommended **Python** because `decimal.Decimal` has built-in half-up rounding for money, Part 2's code is already Python, and pytest needs no setup.

**What I did:**

I chose Python because of `Decimal`: the spec has exact rounding rules for money, and `Decimal` handles half-up rounding to the cent without floating-point errors.

**Better prompt, in hindsight:**

> Review the assessment and explain its three parts and deliverables. Recommend Python or TypeScript, considering the financial calculations, testing and Part 2's Python code. Explain your reasoning. Do not start implementation yet.

---

## Entry 2: Understanding the AI Log

**Prompt:**

> I don't understand Part 3. Can you explain it?

**AI response:**

Claude explained that the log should show *how* I used AI: the prompts, at least one raw output, a kept/changed/dropped/added table, and at least two things the AI got wrong.

**What I did:**

I asked before starting, so I knew to keep the log as I worked instead of writing it at the end.

---

## Entry 3: Planning the Implementation

**Prompt:**

> Okay. If we want to build this, what prompt would you give?

**AI response:**

Claude suggested three steps: (1) decide the spec gaps myself first, (2) ask for the class design first and "stop and wait", (3) write the test cases myself, have the AI write them, then break the code on purpose to check the tests fail.

**What I did:**

I used this as my plan. Looking back, I skipped step 1: instead of deciding the gaps myself, I asked the AI to fill them in (Entry 4).

**Better prompt, in hindsight:**

> Help me create a step-by-step plan for building the billing module: spec gaps, class design, implementation, testing and review. For each stage, tell me what I should decide and verify myself. Do not write the implementation yet.

---

## Entry 4: Resolving Specification Gaps

**Prompts:**

> The brackets in step 2 are confusing.
>
> Can you fill in the brackets with what you think is best?

**AI response:**

Claude filled in 8 decisions on the spec gaps:

1. Round each time entry separately, then add them up.
2. A flat-fee invoice bills the fee; the discount applies to the fee.
3. Voided invoice numbers are never reused.
4. Invoice numbers are given at finalize, using the finalize date's year.
5. An entry on a draft invoice counts as taken.
6. Time entries cannot be changed; *"to fix a mistake, the user deletes it and creates a new one."*
7. Validation rules for minutes, description and money.
8. Amounts are frozen when an invoice is finalized.

It warned that these were now its decisions, not mine, and that I must review them.

**What I did:**

I read the decisions quickly. They seemed reasonable, but I did not check each one against the spec. That is how decision 6 got through: it invents a **delete** feature the spec does not have. The AI caught this later (Entry 5), not me.

**Better prompt, in hindsight:**

> List the unclear or conflicting requirements in the spec. For each, give the options and their trade-offs, and keep what the spec says separate from your assumptions. I will make the decisions myself.

---

## Entry 5: The Build Prompt (Key Step, RAW Output)

**Prompt:**

The full build prompt drafted by Claude in Entry 4: the spec, the 8 gap decisions, the technical requirements, and *"propose the class design first, then STOP and wait."* I sent it unchanged.

**AI response (RAW, class design proposal):**

| Class / module | Responsibility | Why it's separate |
|---|---|---|
| `errors.py`: `BillingError`, `ValidationError`, `InvoiceStateError`, `AlreadyBilledError` | Custom exceptions | Tests can check the exact *kind* of failure, not just "something raised" |
| `money.py`: `billable_hours(minutes)`, `to_cents(amount)` (functions) | The two rounding rules: CEILING to 0.1 h, HALF_UP to the cent | Rounding is the riskiest rule; keeping it in one place means one place to test and one place to fix |
| `Role` (Enum) + `DEFAULT_RATES` dict | The roles and their default rates | Adding a role = one Enum line + one dict line |
| `Worker` (frozen dataclass) | Name + role of who did the work | Spec says "a name and a role"; keeps TimeEntry focused |
| `BillingType` (Enum) HOURLY / FLAT_FEE | Kind of matter | Avoids a boolean flag and string typos |
| `Matter` | Name, billing type, flat fee, rate overrides; `rate_for(role)` | Rates belong to the matter because the matter can override them |
| `TimeEntry` (frozen dataclass) | One piece of recorded work; validates itself on creation; `hours` property | Frozen = cannot be changed after creation (decision 6) |
| `InvoiceLine` (frozen dataclass) | Snapshot of one entry on an invoice: hours, rate, amount | Lets a finalized invoice keep its amounts even if a rate changes (decision 8) |
| `InvoiceStatus` (Enum) DRAFT / FINALIZED / VOID | Invoice state | Makes the allowed state changes explicit |
| `Invoice` | One matter's entries, discount, subtotal/total; status changes; refuses edits unless DRAFT | Owns the rules that are about *one* invoice |
| `InvoiceNumberer` | Per-year counter, makes `INV-YYYY-NNNN` | Numbering is its own small rule; easy to test the New Year case |
| `InvoiceBook` | Creates invoices; enforces rules *across* invoices (entry on only one active invoice; one active invoice per flat-fee matter); finalizes with a date and assigns the number | A single invoice cannot see other invoices, so cross-invoice rules need an owner |

**Unresolved issues flagged by Claude:**

- **A – Deletion:** decision 6 says "user deletes it", but the spec has no delete feature.
- **B – Maximum minutes:** no upper limit on a time entry.
- **C – Future dates:** allowed or not?
- **D – Flat-fee overrides:** allow and ignore, or reject?
- **E – Billing type:** can a matter switch between hourly and flat fee?
- **F – Finalize date:** pass it in (testable) instead of reading the clock.
- **G – Rounding tests:** with whole-dollar rates, amounts are always exact cents, so half-up rounding can only be tested with discounts and rate overrides that have cents.

**What I did:**

I did not edit the prompt before sending it. Issue A shows the AI catching a problem in a decision it wrote itself.

---

## Entry 6: Making the Design Decisions

**Prompt:**

> Which option is best for each of A to F?

**AI response:**

| Issue | Recommendation |
|---|---|
| A – Deletion | Remove "deletes it"; entries simply cannot be changed. |
| B – Maximum minutes | Reject entries over 1,440 minutes (24 h). |
| C – Future dates | Allow, and note it in the README (the simpler option, not the stricter one). |
| D – Flat-fee overrides | Reject with an error, because silently ignoring input hides mistakes. |
| E – Billing type | Fixed when the matter is created. |
| F – Finalize date | Pass it in. |

**What I did:**

I accepted A, B, D, E and F. For C, I chose to allow future dates for now: rejecting them needs a "today" date passed in, so I kept it simple and listed it in the README under next steps.

I approved the class design straight away, without working through it in detail. I went through the design afterwards, when the AI explained it.

**Better prompt, in hindsight:**

> For questions A–F, explain the options and their implications, and recommend one. Do not implement anything until I have approved each decision.

---

## Entry 7: Implementing the Billing Module

**Prompt:**

> Okay, go with C (allow future dates). Create the folders and files needed.

**AI response:**

Claude took this as approval of the design and of A–F, and created `billing/` (errors, money, models, invoice, invoice_book), `requirements.txt`, `pytest.ini` and `.gitignore`. **It could not run anything: Python was not installed on my machine**, so the code was untested when written.

Claude pointed out these details in its own code:

- `TimeEntry` uses `eq=False`. Without it, two separate entries with identical details would count as equal, and the second would be wrongly refused as "already billed".
- Hours use whole-number maths, `-(-minutes // 6)` tenths, instead of `minutes / 60`.
- `type(minutes) is int` instead of `isinstance`, because Python treats `True` as the integer 1.
- `finalize` checks the invoice first, so a failed finalize does not use up a number.
- Two things it left open: a flat fee like `1000.005` was silently rounded to `1000.01`, and a `datetime` was accepted as a work date.

**What I did:**

I could not check the code by running it, because Python was not installed yet.

**Better prompt, in hindsight:**

> Implement the approved design and decisions, with future dates allowed. List anything still unresolved before calling it complete. Do not commit or push anything.

---

## Entry 8: Validation, Tests and Documentation

**Prompt:**

> Go ahead. Explain everything to me after you build it.

**AI response:**

- Settled the two open points the strict way: money amounts must be whole cents (`1000.005` is rejected, not rounded), and a `datetime` is rejected as a work date.
- Wrote 4 test files (`test_money`, `test_models`, `test_invoice`, `test_numbering`) and a draft README with the design and 13 gap decisions.
- Half-up rounding is tested with cases that land on exactly half a cent (0.5 h × $333.33 = $166.665, and 0.1% of $25.00 = $0.025), because the default rates never produce half cents.
- `test_each_entry_is_rounded_separately`: two 1-minute entries must bill $80, not $40.
- **The tests were not run when written: Python was still not installed.**

**What I did:**

Looking back, I should have checked first. I let the AI write the tests and README before I understood the code, and checked them afterwards instead of before.

**Better prompt, in hindsight:**

> Fix the two open validation points strictly. Then write pytest tests for calculations, validation, the invoice lifecycle, numbering and edge cases, including half-cent and per-entry rounding. Explain each test group to me before moving on. Do not claim tests pass unless they were run.

---

## Entry 9: Running Tests and Breaking the Code on Purpose

**Prompt:**

> I have installed Python.

**AI response:**

Claude ran the tests: **109 passed on the first run.** Because "all green" alone proves little, it then broke the code on purpose, one bug at a time in a scratch copy, and checked that the tests failed:

| Bug planted | Tests that failed |
|---|---|
| Banker's rounding (`ROUND_HALF_EVEN`) instead of half-up | 4 |
| Hours rounded down (`minutes // 6`) instead of up | 8+ |
| `eq=False` removed from `TimeEntry` | 4 |
| Hours not rounded to 0.1 | 7 |
| Floats accepted as money | 8+ |
| Cross-invoice "already billed" check removed | 2 |
| Finalized amounts not frozen | 1 |

Every planted bug was caught. With default rates, banker's rounding would **not** be caught; only the half-cent tests catch it.

**What I did:**

I installed Python. Later I did the banker's-rounding check myself in `billing/money.py`. My first edit lost its indentation and Python stopped with a `SyntaxError`. The AI fixed the indentation and ran the check: 4 tests failed with the bug, and all 109 passed after it was undone. Later I ran the full suite myself (`py -m pytest -v`): **109 passed** on my machine.

**Better prompt, in hindsight:**

> Run the full test suite and report the results. Then plant each of these bugs one at a time in a scratch copy and report which tests fail, separating real test failures from syntax or import errors. Restore the code and confirm everything passes again.

---

## Entry 10: Part 2 Code Review and Git Setup

**Prompt:**

> Okay, start with your tasks: do 1 (draft the Part 2 review) and 2 (set up git). We will push when I say so.

**AI response:**

Claude copied the Part 2 code unchanged into `part2/ai_code.py`, ran it, and wrote `part2/demo.py`, which prints 12 wrong outputs. It drafted `PART2_REVIEW.md` with 10 problems ordered by damage, runnable examples, what went wrong and a better prompt. It set up git, but did not commit, because git had no name or email set, and did not push.

**What I did:**

- I ran `py part2/demo.py` on my own machine; all 12 wrong outputs matched the review.
- The easiest problem to understand was #2 (double billing: the same entry added twice bills 800 instead of 400). The hardest was #8 (floats and money), so I asked the AI to explain why $24.625 becomes $24.62 and where `440.00000000000006` comes from.
- I agree with the problems and their order.
- The AI pointed out that its "What went wrong" section stated a guess as fact, and that its better-prompt section overstated what I did. I agreed to both fixes: "I think…", and a description of what really happened.

**Better prompt, in hindsight:**

> Review the Part 2 code against the spec. Rank at least six defects by damage, explain the impact and fix for each, and give runnable examples with real outputs. Run the code to check every number before writing it down. Set up git but do not commit or push.

---

## Entry 11: Final Checks Before Committing

**Prompt:**

> Commit.

**AI response:**

Before committing, Claude ran the full test suite. It did **not** pass: Python stopped with an `IndentationError` in `billing/money.py`. The broken copy from my break-the-code check (`ROUND_HALF_EVEN`, with the wrong indentation) was still open, unsaved, in my editor, and had later been saved over the fixed file. Claude stopped, restored `ROUND_HALF_UP` and the indentation, and re-ran everything: **109 tests passed** and the Part 2 demo still showed all 12 bugs. It also checked that the other files had their latest changes, and only then made the commit.

**What I did:**

I learned two things. An unsaved editor tab can quietly undo a fix, so after breaking code on purpose I now close the file without saving. And tests should run right before every commit: without that check, the first version on GitHub would have had broken rounding and tests that do not even start.

**Better prompt, in hindsight:**

> Run all the tests and the demo. If anything fails, stop and tell me why. Only commit if everything passes.

---

## Kept / Changed / Dropped / Added

| AI suggestion | Decision | Why |
|---|---|---|
| Python instead of TypeScript (Entry 1) | **Kept** | `Decimal` has half-up rounding built in, and the Part 2 code is Python. |
| Class design: `InvoiceBook` for rules across invoices, `Invoice` for one invoice, frozen `TimeEntry`, `InvoiceLine` snapshot (Entry 5) | **Kept** | Each class has one job. An invoice can't see other invoices, so "one active invoice per entry" needs an owner. |
| Hours as whole-number maths, `-(-minutes // 6)` (Entry 7) | **Kept** | Rounds up exactly, with no float division: 1 → 0.1, 6 → 0.1, 7 → 0.2. |
| Invoice number given at finalize, using the finalize date's year (Entry 4) | **Kept** | Clear answer for New Year, and thrown-away drafts leave no gaps. |
| Decision 6: "the user deletes the entry" (Entry 4) | **Dropped** | The spec has no delete feature, and deleting a billed entry would break the record. |
| A flat fee like `1000.005` silently rounded (Entry 7) | **Changed** → rejected | Silently changing a money amount someone typed hides mistakes. |
| A `datetime` accepted as a work date (Entry 7) | **Changed** → rejected | A work date is a day, not a moment. |
| Future work dates (question C) | **Changed** → allowed for now | My choice: checking needs a "today" date; listed under next steps. |
| Max 1,440 minutes per entry (answer B) | **Added** | The spec gives no limit; a cap catches typos like 6000 minutes. |
| Part 2: "rounding under-bills about a third of entries" | **Changed** → 42% | Measured by running every length from 1 to 480 minutes through the code. |
| Part 2: "What went wrong" written as fact | **Changed** → "I think…" | Nobody can see what the AI was thinking, so it is my opinion. |
| Part 2: "tests with expected values I worked out by hand" | **Changed** | Not true: the AI wrote the tests. Reworded to what really happened. |
| Break-the-code instruction: change only the rounding line | **Changed** → change both lines | As given, Python would crash and every test would fail for the wrong reason. |
| The AI's write-up of my Entry 1 answer: "I know Python better" | **Changed** (my correction) | Not true; I chose Python because of `Decimal`. I caught it reading the log. |

---

## AI Mistakes, Misses and Inventions

In total the AI made about 10 mistakes during this project. The three most serious are below. The others, all found and fixed:

- **It wrote things about me that were not true**, in my own log and review: that I noticed the demo numbering (it did), that I worked out test values by hand (it wrote the tests), "checked by hand" in the table (nobody had), and that I wrote every "What I did" myself (it wrote several up from my answers). It also stated a guess about what the Part 2 AI was "thinking" as fact.
- Its Part 2 demo numbered the bugs differently from the review.

### 1. Invented a delete feature

In Entry 4 the AI wrote decision 6: *"to fix a mistake, the user deletes it and creates a new one."*

**Why it mattered:** The spec has no delete feature, and deleting an entry on a finalized invoice would break the firm's record of what it billed.

**How it was caught:** The AI flagged it itself when proposing the class design (Entry 5, issue A). I did not notice it: I had sent its decisions unchanged.

**Lesson:** Decisions the AI writes for me need to be checked against the spec line by line, the same as its code.

### 2. Wrong instruction for the break-the-code check

To check the tests catch a rounding bug, the AI told me to change `ROUND_HALF_UP` to `ROUND_HALF_EVEN` "on line 28" of `billing/money.py` and to **leave the import line alone**.

**Why it mattered:** `ROUND_HALF_EVEN` was not imported, so Python would have crashed with `NameError`. Every test would have failed, but because of the crash, not because the tests caught the bug. The check would have looked like it worked when it proved nothing. The line was also 27, not 28.

**How it was caught:** When I selected the file in the editor, the AI read the real file, saw that line 7 only imported `ROUND_HALF_UP`, and corrected itself. My edit then lost its indentation (`SyntaxError`), and fixing that showed the line number was wrong too. With both lines changed, 4 half-cent tests failed (`to_cents(0.025)` gave `0.02` instead of `0.03`); after undoing it, all 109 passed.

**Lesson:** A failing test only proves something if it fails for the right reason, so read *why* it failed.

### 3. A number it had not checked

In the Part 2 review, the AI first wrote that the rounding bug "under-bills nearly half of all entries", then "corrected" it to "about a third" by reasoning, without running anything.

**Why it mattered:** An unchecked number in a code review is a guess presented as a fact.

**How it was caught:** When I asked what to write about the review's questions, the AI ran every entry length from 1 to 480 minutes through the code. The real figure was **42%**, so its "correction" was worse than its first guess. The review now says "about 2 in 5 entries (42%)".

**Lesson:** A confident number from the AI is a guess until it has been run or worked out.

---

## Final Reflection

AI was fast at the parts that are a lot of typing: the class structure, the tests, the documents, and finding runnable examples. It was weakest where care matters most: it invented a feature, gave a check that would have passed for the wrong reason, stated numbers it had not measured, and wrote claims about me that were not true.

Looking back, my biggest mistake was moving too fast early on. I let the AI fill in the spec decisions and build the tests before I understood them, and only checked afterwards. What worked was running things: the demo, the break-the-code check, and the 42% measurement each turned a confident claim into something I could verify. Next time I would make the spec decisions myself first, and use the "better prompts" above from the start.
