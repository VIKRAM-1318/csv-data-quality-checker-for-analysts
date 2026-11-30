# Expected Output — Verified Dry Run

Generated from the real run of `scripts/main_pipeline.py` on the fictional `sample_data/sample_input.csv` (2026-11-30). Do not edit by hand — re-run the pipeline and replace this file.

```
$ python3 scripts/main_pipeline.py --input sample_data/sample_input.csv --output /tmp/csv-out.md
Rows audited: 12
Rows with findings: 8
Total findings: 8
High: 4 | Medium: 2 | Low: 2
Quality score: 56/100
```

---

# CSV Data Quality — Findings

Fictional sample data — no real customer or production data. Local audit only; the input file was not modified and no data left the machine.

- Rows audited: 12
- Rows with findings: 8
- Total findings: 8
- High: 4 | Medium: 2 | Low: 2
- Quality score: 56/100

| Rank | Severity | Row | Column | Category | Rule | Pattern |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | High | 3 | email | Invalid emails | INVALID_EMAIL | 'carol.nguyen@example' is not a valid email address |
| 2 | High | 4 | order_date | Bad dates | BAD_DATE | '2026-13-01' is not a valid YYYY-MM-DD date |
| 3 | High | 7 | amount | Out-of-range numbers | OUT_OF_RANGE | amount = -45.0 is outside the allowed range 0–10,000 |
| 4 | High | 9 | (all) | Duplicate rows | DUPLICATE_ROW | Exact duplicate of row 2 |
| 5 | Medium | 5 | email | Missing values | MISSING_VALUE | Empty value in required column 'email' |
| 6 | Medium | 11 | (all) | Empty rows | EMPTY_ROW | Row is completely empty |
| 7 | Low | 6 | state | Inconsistent casing | INCONSISTENT_CASING | 'texas' is not Title Case like the other state values |
| 8 | Low | 12 | state | Inconsistent casing | INCONSISTENT_CASING | 'CALIFORNIA' is not Title Case like the other state values |

## Fixes

### 1. Row 3 (email) — INVALID_EMAIL (High)

- **Pattern:** 'carol.nguyen@example' is not a valid email address
- **Evidence:** `Row 3: email = carol.nguyen@example`
- **Fix:** Correct the email at the source (usually a missing top-level domain or a typo). If the address cannot be verified, mark the row for re-contact instead of mailing a bad address.

### 2. Row 4 (order_date) — BAD_DATE (High)

- **Pattern:** '2026-13-01' is not a valid YYYY-MM-DD date
- **Evidence:** `Row 4: order_date = 2026-13-01`
- **Fix:** Fix the date at the source to YYYY-MM-DD. Check whether the export swapped month and day, or wrote a month number above 12.

### 3. Row 7 (amount) — OUT_OF_RANGE (High)

- **Pattern:** amount = -45.0 is outside the allowed range 0–10,000
- **Evidence:** `Row 7: amount = -45.00`
- **Fix:** Check the source record — a negative amount is usually a sign error or a refund recorded as a sale. Correct the value at the source; do not just clamp it into range.

### 4. Row 9 ((all)) — DUPLICATE_ROW (High)

- **Pattern:** Exact duplicate of row 2
- **Evidence:** `1002, Bob Martinez, bob.martinez@example.com, Texas, 2026-11-03, 129.50, Keyboard`
- **Fix:** Delete this duplicate row (keep the first occurrence, row 2). If duplicates are expected, add a unique key column so each row can be told apart.

### 5. Row 5 (email) — MISSING_VALUE (Medium)

- **Pattern:** Empty value in required column 'email'
- **Evidence:** `Row 5: email is empty`
- **Fix:** Fill in 'email' from the source system, or drop the row if 'email' is required and unrecoverable. Do not silently fill it with a placeholder value.

### 6. Row 11 ((all)) — EMPTY_ROW (Medium)

- **Pattern:** Row is completely empty
- **Evidence:** `(blank line)`
- **Fix:** Delete the empty row, or check whether the export dropped a record — an empty line in the middle of a file usually means a failed export row, not a real record.

### 7. Row 6 (state) — INCONSISTENT_CASING (Low)

- **Pattern:** 'texas' is not Title Case like the other state values
- **Evidence:** `Row 6: state = texas`
- **Fix:** Normalise 'state' to Title Case ('Texas') and fix the source so new rows arrive in the same casing — mixed casing breaks grouping and filters downstream.

### 8. Row 12 (state) — INCONSISTENT_CASING (Low)

- **Pattern:** 'CALIFORNIA' is not Title Case like the other state values
- **Evidence:** `Row 12: state = CALIFORNIA`
- **Fix:** Normalise 'state' to Title Case ('California') and fix the source so new rows arrive in the same casing — mixed casing breaks grouping and filters downstream.

## Clean rows

1, 2, 8, 10
