# CSV Data Quality Checker for Analysts

**Free skill** · by Vikram R · [Agensi creator profile](https://www.agensi.io/creators/agensi-io-creators-vikram-r) · [LinkedIn](https://www.linkedin.com/in/vikram1318) · [GitHub](https://github.com/VIKRAM-1318)

Audit a CSV for the defects that break imports, dashboards, and models — missing values, duplicate rows, bad dates, invalid emails, out-of-range numbers, inconsistent casing, empty rows — and get a ranked findings report with a 0–100 quality score and a concrete fix for every finding.

**Your CSV loaded fine — and your numbers are still wrong.** A duplicate order row double-counts revenue, an email missing its `.com` bounces, a date of `2026-13-01` silently drops out of every monthly report, and `texas` vs `Texas` splits one state into two groups in your dashboard. That's the kind of silent damage this audit catches before the file goes anywhere near a database.

## Before / after — the sample run

**Before — a few actual bad rows from the included fictional sample:**

```csv
1003,Carol Nguyen,carol.nguyen@example,New York,2026-11-04,59.99,USB Hub
1004,David Kim,david.kim@example.com,Florida,2026-13-01,349.00,Monitor
1007,Grace Lee,grace.lee@example.com,Illinois,2026-11-08,-45.00,Webcam
1002,Bob Martinez,bob.martinez@example.com,Texas,2026-11-03,129.50,Keyboard   ← duplicate of row 2
```

**After — the actual dry-run output on the 12-row sample:**

```text
Rows audited: 12
Rows with findings: 8
Total findings: 8
High: 4 | Medium: 2 | Low: 2
Quality score: 56/100
1. [High] Row 3 (email) — INVALID_EMAIL
2. [High] Row 4 (order_date) — BAD_DATE
3. [High] Row 7 (amount) — OUT_OF_RANGE (amount = -45.00)
4. [High] Row 9 — DUPLICATE_ROW (exact duplicate of row 2)
5. [Medium] Row 5 (email) — MISSING_VALUE
6. [Medium] Row 11 — EMPTY_ROW
7. [Low] Row 6 (state) — INCONSISTENT_CASING ('texas')
8. [Low] Row 12 (state) — INCONSISTENT_CASING ('CALIFORNIA')
```

Validator result: `Validation passed: 0 errors`. Clean rows: 1, 2, 8, 10. Every finding ships with a fix — the full report is in `sample_data/expected_output.md`.

## The 30-second check

Open your CSV and sort by your ID column. If the same ID appears twice, your file has a duplicate — and every total downstream is already wrong. This skill automates that instinct across every row and every column.

## The problem

CSV files arrive dirty, and the damage is silent:

1. **Missing values** — an empty email means a bounced campaign or a failed import.
2. **Duplicate rows** — the same order exported twice double-counts revenue.
3. **Bad dates** — `2026-13-01` is not a date; it either errors the load or vanishes from reports.
4. **Invalid emails** — `carol.nguyen@example` has no top-level domain; it will never deliver.
5. **Out-of-range numbers** — a negative amount is usually a sign error or a refund recorded as a sale.
6. **Inconsistent casing** — `texas`, `Texas`, and `TEXAS` become three different groups in a dashboard.
7. **Empty rows** — a blank line mid-file usually means a failed export row, not a real record.

Each one is cheap to fix once found and expensive to debug after the file is loaded. This skill finds them before the load.

## How it works

Script-first, stdlib-only, no external service:

1. You supply any CSV. The checks understand common column names (`email`, `order_date`, `amount`, `state`, etc.) and still check every column for missing values.
2. `scripts/main_pipeline.py` runs deterministic checks and emits a ranked findings report as Markdown and JSON (High first, then Medium, then Low), plus a 0–100 quality score.
3. `scripts/validate_output.py` checks the output: schema, ranked order, non-empty findings, internally consistent counts, and recomputed score math.
4. You get the table, a fix per finding, and the clean rows listed separately.

No data leaves your machine. No credentials. The input file is never modified.

## File tree

```text
csv-data-quality-checker-for-analysts/
├── SKILL.md                        # Skill definition (frontmatter + gated workflow)
├── README.md                       # This file
├── CHANGELOG.md
├── LICENSE                         # MIT
├── requirements.txt                # Stdlib only — no third-party deps
├── listing-sheet.md                # Marketplace listing copy
├── linkedin-post-draft.md          # LinkedIn draft for this skill
├── scripts/
│   ├── main_pipeline.py            # The audit (CLI, argparse)
│   └── validate_output.py          # Output validator (CLI, argparse)
├── references/
│   ├── decision_matrix.md          # Senior heuristics / trade-off rules
│   └── failure_modes.md            # Common traps & recovery
├── templates/
│   └── output_template.md          # Findings report scaffold
├── sample_data/
│   ├── sample_input.csv            # Fictional sample rows (12, with planted defects)
│   └── expected_output.md          # Verified dry-run output
├── github-showcase/
│   └── README.md                   # Public showcase README
└── csv-data-quality-checker-for-analysts.zip    # Clean package
```

## Quick start

```bash
python3 scripts/main_pipeline.py --input sample_data/sample_input.csv --output /tmp/csv-out.md
python3 scripts/validate_output.py --markdown /tmp/csv-out.md --json /tmp/csv-out.json
```

## Verified sample output

Real dry run on the fictional sample (12 rows), 2026-11-30:

```text
Rows audited: 12
Rows with findings: 8
Total findings: 8
High: 4 | Medium: 2 | Low: 2
Quality score: 56/100
1. [High] Row 3 (email) — INVALID_EMAIL
2. [High] Row 4 (order_date) — BAD_DATE
3. [High] Row 7 (amount) — OUT_OF_RANGE
4. [High] Row 9 — DUPLICATE_ROW
5. [Medium] Row 5 (email) — MISSING_VALUE
6. [Medium] Row 11 — EMPTY_ROW
7. [Low] Row 6 (state) — INCONSISTENT_CASING
8. [Low] Row 12 (state) — INCONSISTENT_CASING
```

Validator result: `Validation passed: 0 errors`. Clean rows: 1, 2, 8, 10. Full report: `sample_data/expected_output.md`.

## Limits

- Heuristic checks only — they catch the common defects, not every data-quality problem. They cannot see business rules or join against a source system.
- The amount range (0–10,000) is a default for small sales/order files; if your data legitimately exceeds it, treat those findings as unverified until the range is confirmed.
- No live database, API, or service connection. The input file is never modified. Sample data is fictional.
