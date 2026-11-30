#!/usr/bin/env python3
"""CSV Data Quality Checker for Analysts — script-first pipeline (stdlib only).

Reads a CSV and audits it for data-quality issues — missing values,
duplicate rows, bad dates, invalid emails, out-of-range numbers,
inconsistent text casing, and empty rows — then emits a ranked
findings report as Markdown (--output) and JSON (--json, default:
<output stem>.json), plus a 0-100 quality score.

The checks are deterministic and run entirely locally. This tool does
not send data anywhere, does not modify the input file, and treats
every cell as data (no eval/exec on untrusted input).

Usage:
    python3 scripts/main_pipeline.py --input sample_data/sample_input.csv \
        --output /tmp/csv-out.md
    python3 scripts/main_pipeline.py --input sample_data/sample_input.csv \
        --output /tmp/csv-out.md --json /tmp/csv-out.json
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

SEVERITY_RANK = {"High": 0, "Medium": 1, "Low": 2}
SCORE_DEDUCTION = {"High": 8, "Medium": 4, "Low": 2}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

# Columns this audit understands. Unknown columns are still checked for
# missing values, but no column-specific rule fires on them.
EMAIL_COLUMNS = {"email", "email_address", "e-mail"}
DATE_COLUMNS = {"order_date", "date", "created_at", "updated_at", "signup_date"}
AMOUNT_COLUMNS = {"amount", "price", "total", "quantity"}
CASING_COLUMNS = {"state", "city", "country"}

AMOUNT_MIN = 0.0
AMOUNT_MAX = 10_000.0


def _parse_line(line: str) -> list[str]:
    """Parse one CSV line into fields (handles quoted values)."""
    return next(csv.reader(io.StringIO(line)))


def load_rows(path: Path) -> tuple[list[str], list[list[str]]]:
    """Return (header, data rows). Blank lines are kept as empty rows so
    EMPTY_ROW can be detected; comment lines starting with '#' are skipped."""
    raw_lines = path.read_text(encoding="utf-8-sig").splitlines()
    lines = [ln for ln in raw_lines if not ln.lstrip().startswith("#")]
    if not lines:
        raise ValueError("Input CSV is empty")
    header = [h.strip() for h in _parse_line(lines[0])]
    if not header or all(h == "" for h in header):
        raise ValueError("Input CSV has an empty header")
    rows: list[list[str]] = []
    for ln in lines[1:]:
        if ln.strip() == "":
            rows.append([""] * len(header))
        else:
            fields = _parse_line(ln)
            if len(fields) < len(header):
                fields += [""] * (len(header) - len(fields))
            rows.append(fields[: len(header)])
    return header, rows


def audit_rows(header: list[str], rows: list[list[str]]) -> list[dict]:
    """Return the ranked findings list for the parsed rows."""
    findings: list[dict] = []
    seen: dict[tuple[str, ...], int] = {}

    for idx, fields in enumerate(rows, 1):
        row = dict(zip(header, fields))
        values = tuple(v.strip() for v in fields)

        if all(v == "" for v in values):
            findings.append({
                "row": idx,
                "column": "(all)",
                "severity": "Medium",
                "category": "Empty rows",
                "rule": "EMPTY_ROW",
                "pattern": "Row is completely empty",
                "evidence": "(blank line)",
                "fix": "Delete the empty row, or check whether the export "
                       "dropped a record — an empty line in the middle of a "
                       "file usually means a failed export row, not a real record.",
            })
            continue

        key = values
        if key in seen:
            findings.append({
                "row": idx,
                "column": "(all)",
                "severity": "High",
                "category": "Duplicate rows",
                "rule": "DUPLICATE_ROW",
                "pattern": f"Exact duplicate of row {seen[key]}",
                "evidence": ", ".join(fields),
                "fix": "Delete this duplicate row (keep the first occurrence, "
                       f"row {seen[key]}). If duplicates are expected, add a "
                       "unique key column so each row can be told apart.",
            })
        else:
            seen[key] = idx

        for col in header:
            value = (row.get(col) or "")
            stripped = value.strip()
            lower = col.lower()

            if stripped == "":
                findings.append({
                    "row": idx,
                    "column": col,
                    "severity": "Medium",
                    "category": "Missing values",
                    "rule": "MISSING_VALUE",
                    "pattern": f"Empty value in required column '{col}'",
                    "evidence": f"Row {idx}: {col} is empty",
                    "fix": f"Fill in '{col}' from the source system, or drop "
                           f"the row if '{col}' is required and unrecoverable. "
                           "Do not silently fill it with a placeholder value.",
                })
                continue

            if lower in EMAIL_COLUMNS and not EMAIL_RE.match(stripped):
                findings.append({
                    "row": idx,
                    "column": col,
                    "severity": "High",
                    "category": "Invalid emails",
                    "rule": "INVALID_EMAIL",
                    "pattern": f"'{stripped}' is not a valid email address",
                    "evidence": f"Row {idx}: {col} = {stripped}",
                    "fix": "Correct the email at the source (usually a missing "
                           "top-level domain or a typo). If the address cannot "
                           "be verified, mark the row for re-contact instead of "
                           "mailing a bad address.",
                })

            if lower in DATE_COLUMNS:
                try:
                    datetime.strptime(stripped, "%Y-%m-%d")
                except ValueError:
                    findings.append({
                        "row": idx,
                        "column": col,
                        "severity": "High",
                        "category": "Bad dates",
                        "rule": "BAD_DATE",
                        "pattern": f"'{stripped}' is not a valid YYYY-MM-DD date",
                        "evidence": f"Row {idx}: {col} = {stripped}",
                        "fix": "Fix the date at the source to YYYY-MM-DD. Check "
                               "whether the export swapped month and day, or "
                               "wrote a month number above 12.",
                    })

            if lower in AMOUNT_COLUMNS:
                try:
                    amount = float(stripped)
                except ValueError:
                    amount = None
                if amount is None or not math.isfinite(amount):
                    findings.append({
                        "row": idx,
                        "column": col,
                        "severity": "High",
                        "category": "Out-of-range numbers",
                        "rule": "OUT_OF_RANGE",
                        "pattern": f"'{stripped}' is not a finite number",
                        "evidence": f"Row {idx}: {col} = {stripped}",
                        "fix": f"Replace '{stripped}' with the real numeric "
                               f"{col} from the source, or remove the row if the "
                               "value is unrecoverable.",
                    })
                elif amount < AMOUNT_MIN or amount > AMOUNT_MAX:
                    findings.append({
                        "row": idx,
                        "column": col,
                        "severity": "High",
                        "category": "Out-of-range numbers",
                        "rule": "OUT_OF_RANGE",
                        "pattern": f"{col} = {amount} is outside the allowed "
                                   f"range {AMOUNT_MIN:.0f}–{AMOUNT_MAX:,.0f}",
                        "evidence": f"Row {idx}: {col} = {stripped}",
                        "fix": "Check the source record — a negative amount is "
                               "usually a sign error or a refund recorded as a "
                               "sale. Correct the value at the source; do not "
                               "just clamp it into range.",
                    })

            if lower in CASING_COLUMNS and stripped != stripped.title():
                findings.append({
                    "row": idx,
                    "column": col,
                    "severity": "Low",
                    "category": "Inconsistent casing",
                    "rule": "INCONSISTENT_CASING",
                    "pattern": f"'{stripped}' is not Title Case like the other "
                               f"{col} values",
                    "evidence": f"Row {idx}: {col} = {stripped}",
                    "fix": f"Normalise '{col}' to Title Case "
                           f"('{stripped.title()}') and fix the source so new "
                           "rows arrive in the same casing — mixed casing "
                           "breaks grouping and filters downstream.",
                })

    findings.sort(key=lambda f: (SEVERITY_RANK[f["severity"]], f["row"], f["rule"]))
    return findings


def quality_score(findings: list[dict]) -> int:
    """0-100 score: start at 100, deduct per finding by severity, floor 0."""
    total = sum(SCORE_DEDUCTION[f["severity"]] for f in findings)
    return max(0, 100 - total)


def render_markdown(header: list[str], rows: list[list[str]],
                    findings: list[dict], score: int) -> str:
    by_sev = {s: sum(1 for x in findings if x["severity"] == s)
              for s in ("High", "Medium", "Low")}
    affected = sorted({x["row"] for x in findings})
    lines = [
        "# CSV Data Quality — Findings",
        "",
        "Local audit only; the input file was not modified and no data "
        "left the machine.",
        "",
        f"- Rows audited: {len(rows)}",
        f"- Rows with findings: {len(affected)}",
        f"- Total findings: {len(findings)}",
        f"- High: {by_sev['High']} | Medium: {by_sev['Medium']} | Low: {by_sev['Low']}",
        f"- Quality score: {score}/100",
        "",
        "| Rank | Severity | Row | Column | Category | Rule | Pattern |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for i, f in enumerate(findings, 1):
        safe_pattern = str(f["pattern"]).replace("|", "\\|")
        safe_col = str(f["column"]).replace("|", "\\|")
        lines.append(
            f"| {i} | {f['severity']} | {f['row']} | {safe_col} | "
            f"{f['category']} | {f['rule']} | {safe_pattern} |"
        )
    lines += ["", "## Fixes", ""]
    for i, f in enumerate(findings, 1):
        lines.append(
            f"### {i}. Row {f['row']} ({f['column']}) — {f['rule']} ({f['severity']})"
        )
        lines.append("")
        lines.append(f"- **Pattern:** {f['pattern']}")
        lines.append(f"- **Evidence:** `{f['evidence']}`")
        lines.append(f"- **Fix:** {f['fix']}")
        lines.append("")
    lines.append("## Clean rows")
    lines.append("")
    clean = [str(i) for i in range(1, len(rows) + 1) if i not in affected]
    lines.append(", ".join(clean) if clean else "None — every row had a finding.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit a CSV for data-quality issues and emit a ranked findings report.")
    parser.add_argument("--input", required=True, help="Input CSV file to audit")
    parser.add_argument("--output", required=True, help="Output Markdown report path")
    parser.add_argument("--json", default=None, help="Output JSON path (default: <output stem>.json)")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    out_path = Path(args.output)
    json_path = Path(args.json) if args.json else out_path.with_suffix(".json")
    if not in_path.exists():
        print(f"error: input not found: {in_path}", file=sys.stderr)
        return 2

    header, rows = load_rows(in_path)
    findings = audit_rows(header, rows)
    score = quality_score(findings)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_markdown(header, rows, findings, score), encoding="utf-8")
    payload = {
        "rows_audited": len(rows),
        "rows_with_findings": len({f["row"] for f in findings}),
        "total_findings": len(findings),
        "by_severity": {s: sum(1 for f in findings if f["severity"] == s)
                        for s in ("High", "Medium", "Low")},
        "by_rule": {r: sum(1 for f in findings if f["rule"] == r)
                    for r in sorted({f["rule"] for f in findings})},
        "quality_score": score,
        "findings": findings,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Rows audited: {len(rows)}")
    print(f"Rows with findings: {payload['rows_with_findings']}")
    print(f"Total findings: {len(findings)}")
    print(f"High: {payload['by_severity']['High']} | Medium: {payload['by_severity']['Medium']} | Low: {payload['by_severity']['Low']}")
    print(f"Quality score: {score}/100")
    for i, f in enumerate(findings, 1):
        print(f"{i}. [{f['severity']}] Row {f['row']} ({f['column']}) — {f['rule']} ({f['category']})")
    print(f"Markdown: {out_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
