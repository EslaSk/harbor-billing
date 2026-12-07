# Short notes

**Harder than expected: understanding the code well enough to explain it.**
The AI wrote the first draft quickly, but being able to explain every line myself took much longer than building it. Some lines look simple but hide a decision: `-(-minutes // 6)` rounds hours *up* using whole numbers; `ROUND_HALF_UP` is needed because Python's `round()` sends halves to the even digit; and `eq=False` stops two identical-looking time entries from being treated as the same entry. What helped most was going through the code file by file with questions to check myself, and breaking it on purpose to see which tests failed.

**Not sure about: allowing only one active invoice per flat-fee matter.**
I chose this so the flat fee can't be billed twice. But a real firm might bill a flat fee in instalments, or monthly, and this rule would block that. The spec doesn't say, so I picked the safer option and wrote it down. With more time, I'd ask the firm how they bill flat fees, and if needed tie each flat-fee invoice to a billing period instead.
