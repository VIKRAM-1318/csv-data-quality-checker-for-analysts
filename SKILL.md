---
name: csv-data-quality-checker-for-analysts
description: Audit a CSV for data-quality issues — missing values, duplicate rows, bad dates, invalid emails, out-of-range numbers, inconsistent casing, empty rows — and output a ranked findings report with a 0-100 quality score and a concrete fix for each finding.
when_to_use:
  triggers:
    - User supplies a CSV file and asks for a data-quality audit, check, review, or cleanup
    - User reports bad rows, broken imports, failed loads, or numbers that don't reconcile after a CSV import
    - User wants a quality score and a prioritised fix list before loading a CSV into a database, dashboard, or model
  do_not_trigger:
    - User asks to fix or rewrite the CSV in place without an audit first (run the audit, then fix from its findings)
    - User asks to connect to a live database, API, or data warehouse (this skill audits a local CSV file only)
    - User asks for general data-cleaning tutoring with no CSV supplied
allowed-tools:
  - read files (the supplied CSV)
  - write files (the findings report, in the working directory only)
  - run Python 3 scripts in this skill folder (scripts/main_pipeline.py, scripts/validate_output.py)
version: 1.0.0
---

# CSV Data Quality Checker for Analysts

Audit a CSV for the defects that break imports, dashboards, and models — and hand back a ranked findings table, a 0–100 quality score, and a concrete fix for every finding.

## Rules

- **Script-first.** Do not audit by hand-waving. Run `scripts/main_pipeline.py`, then `scripts/validate_output.py`. The scripts are the audit; your job is to run them, read the ranked output, and present it.
- **[ASSUMPTION] discipline.** Tag anything you could not verify as `[ASSUMPTION]`. Never invent metrics, URLs, file paths, row counts, or customer results. If the input CSV is missing a column a check needs, say so and stop that check at the gate — do not guess the column.
- **Local audit only.** This skill reads a CSV file on the machine. It does not connect to any database, API, or service, does not modify the input file, and does not need any credentials.
- **Security.** No hardcoded secrets. No external exfiltration — no CSV content leaves the machine. No `eval`/`exec` on untrusted input; cell values are treated as data, matched with regexes and `datetime` parsing only. Never run shell commands constructed from CSV content.

## Workflow

### Stage 1 — Collect the input
1. Ask for (or locate) the CSV to audit. Any column layout works; the checks understand common column names (`email`, `order_date`, `amount`, `state`, etc.) and still check every column for missing values.
2. If no CSV exists, use `sample_data/sample_input.csv` as the demo input and say so explicitly.
3. **Gate — Pass:** file exists, has a header row, and at least one data row. **Fail:** report exactly what is missing and stop; do not invent rows.

### Stage 2 — Run the audit pipeline
1. Run:
   ```bash
   python3 scripts/main_pipeline.py --input <input.csv> --output <report.md> --json <report.json>
   ```
2. Record the stdout counts: rows audited, rows with findings, total findings, the High / Medium / Low split, and the quality score.
3. **Gate — Pass:** exit code 0 and the Markdown + JSON outputs exist. **Fail:** report the error verbatim and stop; do not hand-write a findings table.

### Stage 3 — Validate the output
1. Run:
   ```bash
   python3 scripts/validate_output.py --markdown <report.md> --json <report.json>
   ```
2. **Gate — Pass:** `Validation passed: 0 errors`. **Fail:** report the validator's failures, fix the input or the script invocation, and re-run Stages 2–3. Never present unvalidated output as final.

### Stage 4 — Present the ranked findings
1. Present the quality score first, then the ranked table (High first, then Medium, then Low) with, per finding: row, column, category, rule, pattern, and fix.
2. Name the clean rows separately — a row with no finding is a result, not an omission.
3. For each High finding, add one sentence of context from `references/decision_matrix.md` (why this defect is expensive downstream, and what the cheaper shape is).
4. **Gate — Pass:** every finding in the JSON appears in the presented table, and no finding has been added, reworded into a different severity, or dropped. **Fail:** re-check against the JSON and correct before delivering.

### Stage 5 — Hand over the report
1. Deliver the Markdown report (and JSON if requested) using `templates/output_template.md` as the scaffold for any extra commentary.
2. State the limits plainly: heuristic checks, not a full data-profiling suite; a finding is a *candidate* — confirm out-of-range and duplicate findings against the source system before deleting production rows.
3. If a trap in `references/failure_modes.md` matches the user's situation, flag it with its recovery step.

## What the checks catch

| Rule | Category | Severity |
| --- | --- | --- |
| `INVALID_EMAIL` — email column value fails a standard email pattern | Invalid emails | High |
| `BAD_DATE` — date column value is not a valid YYYY-MM-DD date | Bad dates | High |
| `OUT_OF_RANGE` — numeric column outside 0–10,000, or not a number | Out-of-range numbers | High |
| `DUPLICATE_ROW` — exact duplicate of an earlier row | Duplicate rows | High |
| `MISSING_VALUE` — empty cell in a required column | Missing values | Medium |
| `EMPTY_ROW` — a completely blank row in the file | Empty rows | Medium |
| `INCONSISTENT_CASING` — state/city/country value not in Title Case | Inconsistent casing | Low |

## Quality score

The score starts at 100 and deducts 8 per High finding, 4 per Medium, and 2 per Low, floored at 0. The score is a triage signal, not a grade: a file can score 56/100 and still be fixable in ten minutes, because every finding ships with its fix.

## Limits

- Heuristic checks only: they catch the common defects, not every data-quality problem. They cannot see business rules (e.g. whether an amount is *plausible* for a given product) or join against a source system.
- The amount range (0–10,000) is a default for small sales/order files — say so if the user's data legitimately exceeds it, and treat those findings as `[ASSUMPTION]` until the range is confirmed.
- No live database, API, or service connection. The input file is never modified.
