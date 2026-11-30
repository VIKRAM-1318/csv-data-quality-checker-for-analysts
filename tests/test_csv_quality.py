"""Unit and integration tests for CSV Data Quality Checker."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import main_pipeline  # noqa: E402
import validate_output  # noqa: E402


def test_sample_csv_pipeline_and_validator(tmp_path: Path) -> None:
    md_out = tmp_path / "report.md"
    json_out = tmp_path / "report.json"

    rc = main_pipeline.main(
        [
            "--input",
            str(ROOT / "sample_data" / "sample_input.csv"),
            "--output",
            str(md_out),
            "--json",
            str(json_out),
        ]
    )
    assert rc == 0
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    assert payload["rows_audited"] == 12
    assert payload["total_findings"] == 8
    assert payload["quality_score"] == 56

    v_rc = validate_output.main(["--markdown", str(md_out), "--json", str(json_out)])
    assert v_rc == 0


def test_utf8_bom_and_nan_amount_detected(tmp_path: Path) -> None:
    csv_file = tmp_path / "bom_nan.csv"
    csv_file.write_bytes(
        b"\xef\xbb\xbforder_id,email,order_date,amount,state\n"
        b"1,alice@example.com,2026-11-01,NaN,Texas\n"
        b"2,bob@example.com,2026-11-02,inf,California\n"
    )
    header, rows = main_pipeline.load_rows(csv_file)
    assert header[0] == "order_id"
    findings = main_pipeline.audit_rows(header, rows)
    rules = [f["rule"] for f in findings]
    assert rules == ["OUT_OF_RANGE", "OUT_OF_RANGE"]


def test_pipe_characters_escaped_in_markdown_table(tmp_path: Path) -> None:
    csv_file = tmp_path / "pipe.csv"
    csv_file.write_text(
        "order_id,email,order_date,amount,state\n"
        "1,bad|email,2026-11-01,10.00,Texas\n",
        encoding="utf-8",
    )
    header, rows = main_pipeline.load_rows(csv_file)
    findings = main_pipeline.audit_rows(header, rows)
    md = main_pipeline.render_markdown(header, rows, findings, main_pipeline.quality_score(findings))
    assert "bad\\|email" in md


def test_clean_csv_scores_100_and_validates_with_allow_clean(tmp_path: Path) -> None:
    csv_file = tmp_path / "clean.csv"
    csv_file.write_text(
        "order_id,email,order_date,amount,state\n"
        "1,alice@example.com,2026-11-01,49.99,Texas\n",
        encoding="utf-8",
    )
    md_out = tmp_path / "clean.md"
    json_out = tmp_path / "clean.json"

    assert main_pipeline.main(["--input", str(csv_file), "--output", str(md_out)]) == 0
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    assert payload["quality_score"] == 100
    assert payload["total_findings"] == 0

    assert validate_output.main(["--markdown", str(md_out), "--json", str(json_out), "--allow-clean"]) == 0


def test_missing_input_returns_exit_code_2(tmp_path: Path) -> None:
    rc = main_pipeline.main(
        ["--input", str(tmp_path / "missing.csv"), "--output", str(tmp_path / "out.md")]
    )
    assert rc == 2
