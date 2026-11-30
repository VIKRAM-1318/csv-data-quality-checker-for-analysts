# Changelog

## v1.0.0 — 2026-11-30

Initial release.

- CSV data-quality audit for missing values, duplicate rows, bad dates, invalid emails, out-of-range numbers, inconsistent text casing, and empty rows, with a ranked findings table, a fix per finding, and a 0–100 quality score.
- Script-first pipeline: `scripts/main_pipeline.py` (Markdown + JSON output, deterministic) and `scripts/validate_output.py` (schema, ranked order, count consistency, score math).
- Seven deterministic checks: `INVALID_EMAIL`, `BAD_DATE`, `OUT_OF_RANGE`, `DUPLICATE_ROW`, `MISSING_VALUE`, `EMPTY_ROW`, `INCONSISTENT_CASING`.
- Fictional sample data (12 rows) with a verified dry run: 12 audited, 8 findings (4 High, 2 Medium, 2 Low), quality score 56/100, validator 0 errors.
- References (`decision_matrix.md`, `failure_modes.md`), output template, listing sheet, LinkedIn draft, and GitHub showcase README.
