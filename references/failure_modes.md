# Failure Modes — Common Traps & Recovery

## 1. The CSV loaded fine and the numbers are still wrong
- **Trap:** A duplicate row or a negative amount loads without any error, so the dashboard looks normal while revenue is double-counted or understated.
- **Recovery:** Audit before every load. Sort by the ID column and look for repeats; check that the row count after load matches the row count in the file.

## 2. An empty row in the middle of the file
- **Trap:** A blank line mid-file usually means an export dropped a record — but it is also easy to dismiss as harmless whitespace.
- **Recovery:** Treat `EMPTY_ROW` as a real finding. Check the source export for a missing record; if the row is genuinely empty, delete it so it does not shift row numbering downstream.

## 3. The same state appears as three different groups
- **Trap:** `texas`, `Texas`, and `TEXAS` group separately in a dashboard or a `GROUP BY`, so one state looks like three.
- **Recovery:** Normalise casing at the source. Check `INCONSISTENT_CASING` findings before any grouping or filtering — the fix is one normalisation rule, not three filter values.

## 4. A date that parses in one tool and fails in another
- **Trap:** `2026-13-01` is rejected by a strict parser but silently coerced (or dropped) by a lenient one, so the same file gives different row counts in different tools.
- **Recovery:** Fix `BAD_DATE` findings at the source to strict YYYY-MM-DD. Never rely on a loader's coercion — if a date is invalid, the record is incomplete.

## 5. The audit flags an amount that is actually legitimate
- **Trap:** A genuine large order (or a refund recorded as a negative amount by design) trips `OUT_OF_RANGE` because the default range is 0–10,000.
- **Recovery:** Confirm the range fits the data. If the amount is legitimate, note it as a reviewed false positive — do not silently delete the finding from the report, and do not delete the row.

## 6. A duplicate that is not a duplicate
- **Trap:** Two rows look identical but are two legitimate identical orders (same customer, same product, same day) — and the file has no ID column to tell them apart.
- **Recovery:** If there is no unique key, treat `DUPLICATE_ROW` as a candidate and confirm against the source system before deleting. Add a unique key column at the source so the next audit can be certain.

## 7. Fixing the file instead of the source
- **Trap:** Hand-editing the CSV fixes today's file, and the next export from the same source brings every defect back.
- **Recovery:** Use the report's fixes as a punch list for the source system or the export job. Re-run the audit on the next export and confirm the score moves.
