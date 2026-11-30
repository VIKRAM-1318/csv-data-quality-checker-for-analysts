# Decision Matrix — CSV Data Quality Heuristics

Opinionated senior heuristics for judging CSV defects. Use these to add context to a finding, not to override the pipeline's severity.

## Missing values

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Empty email / phone | Fill from the source system, or mark the row for re-contact | Silently filling with a placeholder like `unknown@example.com` | A placeholder looks like real data downstream and poisons every report that counts it |
| Empty amount / date | Drop the row if the field is required and unrecoverable | Loading it as 0 or 1900-01-01 | Zero is a number — it changes totals and averages; a missing value is honest |
| A few empties in an optional column | Leave empty and note it in the report | Deleting the whole column | The column may be sparsely populated by design |

## Duplicate rows

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Exact duplicate, same ID | Delete the later occurrence, keep the first | Deleting both | One copy is real; deleting both loses a genuine order |
| Same ID, different values | Flag for manual review — the source changed the record | Picking one at random | The two copies disagree; only the source system knows which is current |
| Duplicates in a file with no ID column | Add a unique key before de-duplicating | De-duplicating on all columns and hoping | Without a key you cannot tell a true duplicate from two identical legitimate rows |

## Bad dates and invalid emails

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Month > 12 | Check whether month and day were swapped at export | Guessing the intended date | A swapped date is still a wrong date — fix it at the source |
| Email missing a TLD (`user@example`) | Correct at the source; verify by re-contact | Mailing it anyway | It will bounce, and repeated bounces hurt sender reputation |
| Date in a different format (`11/02/2026`) | Normalise to YYYY-MM-DD at the source | Parsing it as if it were YYYY-MM-DD | `11/02` is November 2 in the US and February 11 elsewhere — format ambiguity is a silent error |

## Out-of-range numbers

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Negative amount | Check the source — sign error or a refund recorded as a sale | Clamping it to 0 or taking the absolute value | Clamping hides the real problem; the source record is wrong |
| Amount above the range | Confirm the range fits the data before calling it a defect | Deleting the row | A legitimate large order looks exactly like a typo until you check |

## Inconsistent casing

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| `texas` / `Texas` / `TEXAS` in the same column | Normalise to Title Case and fix the source | Fixing only the report | The next export brings the same defect back |
| Casing in free-text names | Leave names alone — `McDonald` is correct | Title-casing every text column | Names and brands break naive casing rules; only normalise columns with a known vocabulary (state, city, country) |

## Trade-off rules

1. **Fix at the source, not in the file.** A CSV you patch by hand will be dirty again on the next export. The report's fix tells you what to change; the source system is where it changes.
2. **Never delete a row you cannot explain.** A duplicate you can prove is safe to delete; an out-of-range amount you cannot explain is a question for the source, not a delete.
3. **Score is triage, not a grade.** 56/100 on a 12-row sample means eight concrete fixes, most of them one-line. Rank by severity, fix High first, and re-run — the score should move.
4. **Confirm the amount range before trusting it.** The 0–10,000 default fits small sales/order files. If the user's data legitimately exceeds it, the range is wrong, not the data — tag those findings `[ASSUMPTION]`.
