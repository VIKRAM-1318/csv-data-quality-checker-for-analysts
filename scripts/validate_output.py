#!/usr/bin/env python3
"""Validate the output of scripts/main_pipeline.py (stdlib only).

Checks:
  1. JSON file exists and parses, with the required top-level schema.
  2. Every finding has row, column, severity, category, rule, pattern,
     evidence, and fix (all non-empty); severity is High/Medium/Low;
     row is a positive integer.
  3. Findings are ranked: High before Medium before Low, then by row,
     then by rule.
  4. Findings are non-empty and counts are internally consistent
     (total == len(findings); by_severity sums to total;
     rows_with_findings matches the distinct rows; by_rule sums to total).
  5. The quality score is recomputed from the findings (100 minus
     8 per High, 4 per Medium, 2 per Low, floored at 0) and matches.
  6. The Markdown report exists, contains the findings table and the
     quality score line, and mentions every finding's rule and row.

Usage:
    python3 scripts/validate_output.py --markdown /tmp/csv-out.md --json /tmp/csv-out.json
Exit 0 on success (prints PASS lines); exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED_FIELDS = ("row", "column", "severity", "category", "rule", "pattern", "evidence", "fix")
SEVERITY_RANK = {"High": 0, "Medium": 1, "Low": 2}
SCORE_DEDUCTION = {"High": 8, "Medium": 4, "Low": 2}


def fail(errors: list[str], msg: str) -> None:
    errors.append(msg)
    print(f"FAIL: {msg}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate CSV data-quality audit output.")
    parser.add_argument("--markdown", required=True, help="Markdown report from main_pipeline.py")
    parser.add_argument("--json", required=True, help="JSON report from main_pipeline.py")
    parser.add_argument(
        "--allow-clean",
        action="store_true",
        help="Allow an empty findings list when auditing a clean CSV (quality_score == 100).",
    )
    args = parser.parse_args(argv)

    errors: list[str] = []
    md_path, json_path = Path(args.markdown), Path(args.json)

    if not json_path.exists():
        fail(errors, f"JSON output not found: {json_path}")
        print(f"Validation failed: {len(errors)} error(s)")
        return 1
    if not md_path.exists():
        fail(errors, f"Markdown output not found: {md_path}")

    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        fail(errors, f"JSON output is not valid JSON: {exc}")
        print(f"Validation failed: {len(errors)} error(s)")
        return 1

    for key in ("rows_audited", "rows_with_findings", "total_findings",
                "by_severity", "by_rule", "quality_score", "findings"):
        if key not in payload:
            fail(errors, f"JSON missing top-level key: {key}")

    findings = payload.get("findings", [])
    if not isinstance(findings, list):
        fail(errors, "findings is not a list")
        findings = []

    if not findings and not args.allow_clean:
        fail(errors, "findings list is empty — expected at least one finding")

    if payload.get("total_findings") != len(findings):
        fail(errors, f"total_findings ({payload.get('total_findings')}) != len(findings) ({len(findings)})")

    by_sev = payload.get("by_severity", {})
    if isinstance(by_sev, dict) and sum(by_sev.values()) != len(findings):
        fail(errors, "by_severity does not sum to total findings")

    by_rule = payload.get("by_rule", {})
    if isinstance(by_rule, dict) and sum(by_rule.values()) != len(findings):
        fail(errors, "by_rule does not sum to total findings")

    distinct_rows = {f.get("row") for f in findings if isinstance(f, dict)}
    if payload.get("rows_with_findings") != len(distinct_rows):
        fail(errors, "rows_with_findings does not match distinct rows in findings")

    expected_score = max(
        0, 100 - sum(SCORE_DEDUCTION.get(f.get("severity"), 0) for f in findings
                     if isinstance(f, dict)))
    if payload.get("quality_score") != expected_score:
        fail(errors, f"quality_score ({payload.get('quality_score')}) != recomputed score ({expected_score})")
    if not isinstance(payload.get("quality_score"), int) or not 0 <= payload.get("quality_score", -1) <= 100:
        fail(errors, "quality_score is not an integer in 0-100")

    for i, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            fail(errors, f"finding {i} is not an object")
            continue
        for field in REQUIRED_FIELDS:
            if field == "row":
                if not isinstance(f.get("row"), int) or f.get("row", 0) < 1:
                    fail(errors, f"finding {i}: row must be a positive integer")
            elif not str(f.get(field) or "").strip():
                fail(errors, f"finding {i} (row {f.get('row', '?')}): empty field {field}")
        if f.get("severity") not in SEVERITY_RANK:
            fail(errors, f"finding {i}: invalid severity {f.get('severity')!r}")

    keys = [(SEVERITY_RANK.get(f.get("severity"), 99), f.get("row", 0), f.get("rule", ""))
            for f in findings if isinstance(f, dict)]
    if keys != sorted(keys):
        fail(errors, "findings are not in ranked order (severity, then row, then rule)")

    if md_path.exists():
        md = md_path.read_text(encoding="utf-8")
        if "| Rank | Severity | Row |" not in md:
            fail(errors, "Markdown report is missing the ranked findings table header")
        if f"Quality score: {payload.get('quality_score')}/100" not in md:
            fail(errors, "Markdown report does not contain the quality score line")
        for f in findings:
            if isinstance(f, dict):
                if f.get("rule") not in md:
                    fail(errors, f"Markdown report does not mention rule {f.get('rule')!r}")
                if f"Row {f.get('row')}" not in md:
                    fail(errors, f"Markdown report does not mention row {f.get('row')!r}")

    if errors:
        print(f"Validation failed: {len(errors)} error(s)")
        return 1

    print(f"PASS: schema OK ({len(findings)} findings, all required fields present)")
    print("PASS: findings are in ranked order (High, then Medium, then Low)")
    print("PASS: findings are non-empty and counts are internally consistent")
    print(f"PASS: quality score math verified ({payload.get('quality_score')}/100)")
    print("PASS: Markdown report contains the findings table, score, and every rule/row")
    print("Validation passed: 0 errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
