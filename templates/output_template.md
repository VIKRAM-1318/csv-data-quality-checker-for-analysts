# CSV Data Quality — Findings

> Source file: [fill in — CSV filename and source]
> Audited by: csv-data-quality-checker-for-analysts v1.0.0
> Date: [YYYY-MM-DD]

## Summary

- Rows audited: [N]
- Rows with findings: [N]
- Total findings: [N]
- High: [N] | Medium: [N] | Low: [N]
- Quality score: [N]/100

## Ranked findings

| Rank | Severity | Row | Column | Category | Rule | Pattern |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [High/Medium/Low] | [N] | [Column] | [Category] | [RULE_NAME] | [Pattern in one line] |

## Fixes

### 1. Row [N] ([Column]) — [RULE_NAME] ([Severity])

- **Pattern:** [What the pattern is]
- **Evidence:** `[Cell value / row]`
- **Fix:** [Concrete fix]

## Clean rows

[List rows with no findings, or "None — every row had a finding."]

## Notes & limits

- Heuristic checks only — findings are candidates, not verdicts. Confirm out-of-range and duplicate findings against the source system before deleting production rows.
- The amount range (0–10,000) is a default for small sales/order files — confirm it fits your data.
- The input file is never modified. No data leaves the machine.
- [ASSUMPTION] [Any unverified input, e.g. amount range not confirmed against the source data.]
