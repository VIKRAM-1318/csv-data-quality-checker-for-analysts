# CSV Data Quality Checker for Analysts

Local, zero-dependency Python CLI for auditing CSV files before database imports, BI dashboards, or downstream pipelines—catching missing values, duplicate rows, invalid emails, bad dates, non-finite/out-of-range numbers, inconsistent casing, and empty rows, then emitting a ranked findings report and a 0–100 quality score.

- **Creator:** Vikram R · [GitHub](https://github.com/VIKRAM-1318) · [LinkedIn](https://www.linkedin.com/in/vikram1318)
- **License:** MIT — see [LICENSE.md](LICENSE.md)

---

## Project Overview

Dirty CSV exports cause silent downstream failures: duplicate order rows double-count revenue, malformed dates (`2026-13-01`) drop out of monthly aggregations, missing email domains bounce campaigns, and mixed casing (`texas` vs `Texas`) splits single categories into multiple dashboard groups.

This toolkit runs **100% locally** using Python's standard library:

- **`scripts/main_pipeline.py`** parses CSVs (including UTF-8 BOM files), runs deterministic row- and column-level checks, ranks findings by severity (`High` → `Medium` → `Low`), computes a 0–100 quality score, and writes both Markdown and JSON reports.
- **`scripts/validate_output.py`** verifies output schema integrity, severity ranking, count consistency, quality score math, and Markdown table completeness.

---

## Key Features

- **7 Deterministic Defect Rules:**
  - `DUPLICATE_ROW` (High, -8 pts)
  - `INVALID_EMAIL` (High, -8 pts)
  - `BAD_DATE` (High, -8 pts)
  - `OUT_OF_RANGE` including `NaN`/`inf` non-finite values (High, -8 pts)
  - `MISSING_VALUE` (Medium, -4 pts)
  - `EMPTY_ROW` (Medium, -4 pts)
  - `INCONSISTENT_CASING` (Low, -2 pts)
- **UTF-8 BOM & Pipe-Safe Rendering:** Handles `utf-8-sig` exports cleanly and escapes `|` characters inside Markdown table cells.
- **Zero-Modification Guarantee:** Reads the input CSV in read-only mode; never modifies source files or sends data over the network.
- **Built-In Output Validator:** Recomputes score math and verifies Markdown/JSON parity (`--allow-clean` supported for 100/100 clean files).

---

## Architecture & Pipeline Flow

```mermaid
flowchart LR
    A["Input CSV (UTF-8 / BOM)"] --> B["load_rows()"]
    B --> C["audit_rows(): 7 Rule Checks"]
    C --> D["Rank by Severity -> Row -> Rule"]
    D --> E["quality_score(): 100 - Deductions"]
    E --> F["Markdown Report (.md)"]
    E --> G["Structured JSON (.json)"]
    F --> H["validate_output.py"]
    G --> H
    H --> I["PASS / FAIL Exit Code"]
```

---

## Report Layout Preview

```text
+----------------------------------------------------------------------------------+
| CSV DATA QUALITY — FINDINGS                       Quality Score: [ 56 / 100 ]    |
| Rows Audited: 12  |  Rows w/ Findings: 8  |  High: 4  |  Medium: 2  |  Low: 2    |
+----------------------------------------------------------------------------------+
| Rank | Sev    | Row | Column     | Rule                | Pattern                 |
|------+--------+-----+------------+---------------------+-------------------------|
|    1 | High   |   3 | email      | INVALID_EMAIL       | carol.nguyen@example    |
|    2 | High   |   4 | order_date | BAD_DATE            | 2026-13-01              |
|    3 | High   |   7 | amount     | OUT_OF_RANGE        | amount = -45.0          |
|    4 | High   |   9 | (all)      | DUPLICATE_ROW       | Exact duplicate of row 2|
|    5 | Medium |   5 | email      | MISSING_VALUE       | Empty value             |
|    6 | Medium |  11 | (all)      | EMPTY_ROW           | Row is completely empty |
|    7 | Low    |   6 | state      | INCONSISTENT_CASING | 'texas' != Title Case   |
|    8 | Low    |  12 | state      | INCONSISTENT_CASING | 'CALIFORNIA' != Title   |
+----------------------------------------------------------------------------------+
| Clean Rows: 1, 2, 8, 10                           Validator: 0 errors            |
+----------------------------------------------------------------------------------+
```

---

## Repository Structure

```text
csv-data-quality-checker-for-analysts/
├── SKILL.md                   # Workflow specification and gating rules
├── scripts/
│   ├── main_pipeline.py       # CSV audit CLI (stdlib only)
│   └── validate_output.py     # Report schema & score validator CLI
├── tests/
│   └── test_csv_quality.py    # Unit & integration tests (pytest)
├── references/
│   ├── decision_matrix.md     # Severity & trade-off rules
│   └── failure_modes.md       # Common CSV traps and recovery steps
├── templates/
│   └── output_template.md     # Findings report scaffold
├── sample_data/
│   ├── sample_input.csv       # Fictional 12-row CSV with planted defects
│   └── expected_output.md     # Reference dry-run report
├── requirements.txt           # Stdlib-only note
├── CHANGELOG.md
├── LICENSE.md
└── README.md
```

---

## Setup & Installation

Requires **Python 3.9+** (standard library only for the CLI; `pytest` for running tests).

```powershell
git clone https://github.com/VIKRAM-1318/csv-data-quality-checker-for-analysts.git
cd csv-data-quality-checker-for-analysts
python --version
```

---

## Usage

### Run the Audit & Validator (Windows PowerShell)

```powershell
python scripts/main_pipeline.py --input sample_data/sample_input.csv --output out/csv-out.md
python scripts/validate_output.py --markdown out/csv-out.md --json out/csv-out.json
```

### Run the Audit & Validator (macOS / Linux)

```bash
python3 scripts/main_pipeline.py --input sample_data/sample_input.csv --output /tmp/csv-out.md
python3 scripts/validate_output.py --markdown /tmp/csv-out.md --json /tmp/csv-out.json
```

For clean CSVs with zero findings, pass `--allow-clean` to `validate_output.py`:

```powershell
python scripts/validate_output.py --markdown out/clean.md --json out/clean.json --allow-clean
```

---

## Testing & Verification

```powershell
python -m py_compile scripts/main_pipeline.py scripts/validate_output.py tests/test_csv_quality.py
python -m pytest -v
```

---

## Limits & Security

- Heuristic column checks (`email`, `order_date`, `amount`, `state`, etc.) catch common defects; domain-specific business rules still require analyst review.
- Default numeric bounds (`0–10,000`) target standard small order files; adjust `AMOUNT_MIN` / `AMOUNT_MAX` in `scripts/main_pipeline.py` if your dataset legitimately exceeds those bounds.
- Every cell is treated strictly as data—no `eval`, `exec`, or external network calls occur.

---

## License

MIT — see [LICENSE.md](LICENSE.md).
