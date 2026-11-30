"""Test Result Analyzer.

Reads test-run results exported as CSV (for example from Azure DevOps Test Plans),
checks the data for errors, calculates pass rates per test suite, finds flaky tests
and writes an HTML report.

Usage:
    python analyzer.py sample_data/test_runs.csv --out report.html
"""

import argparse
import csv
import html
from collections import defaultdict

REQUIRED_COLUMNS = ["run_id", "date", "suite", "test_id", "test_name", "outcome", "duration_s"]
VALID_OUTCOMES = {"Passed", "Failed", "Blocked", "NotExecuted"}


def load_results(path):
    """Read the CSV file and return (valid_rows, errors).

    Each row is checked: all required columns must be filled, the outcome must be
    one of VALID_OUTCOMES and the duration must be a number >= 0.
    Invalid rows are not used; they are reported in `errors` instead.
    """
    rows, errors = [], []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Missing columns: {', '.join(missing)}")

        for line_no, row in enumerate(reader, start=2):  # line 1 is the header
            problem = validate_row(row)
            if problem:
                errors.append(f"Line {line_no}: {problem}")
                continue
            row["duration_s"] = float(row["duration_s"])
            rows.append(row)
    return rows, errors


def validate_row(row):
    """Return a description of the first problem in a row, or None if the row is valid."""
    for col in REQUIRED_COLUMNS:
        if not (row.get(col) or "").strip():
            return f"empty value in '{col}'"
    if row["outcome"] not in VALID_OUTCOMES:
        return f"unknown outcome '{row['outcome']}'"
    try:
        if float(row["duration_s"]) < 0:
            return "negative duration"
    except ValueError:
        return f"duration is not a number: '{row['duration_s']}'"
    return None


def summarize_by_suite(rows):
    """Count outcomes per suite and calculate the pass rate.

    Pass rate = passed / executed, where executed = Passed + Failed.
    Blocked and NotExecuted tests are counted but do not affect the pass rate.
    """
    summary = defaultdict(lambda: {"Passed": 0, "Failed": 0, "Blocked": 0, "NotExecuted": 0})
    for row in rows:
        summary[row["suite"]][row["outcome"]] += 1

    result = {}
    for suite, counts in sorted(summary.items()):
        executed = counts["Passed"] + counts["Failed"]
        pass_rate = counts["Passed"] / executed * 100 if executed else 0.0
        result[suite] = {**counts, "executed": executed, "pass_rate": round(pass_rate, 1)}
    return result


def find_flaky_tests(rows):
    """Return tests that both passed and failed across different runs, sorted by test id.

    A flaky test gives different results without a code change, so it should be
    investigated before anyone trusts its result.
    """
    outcomes = defaultdict(set)
    names = {}
    for row in rows:
        outcomes[row["test_id"]].add(row["outcome"])
        names[row["test_id"]] = row["test_name"]
    return [
        (test_id, names[test_id])
        for test_id in sorted(outcomes)
        if {"Passed", "Failed"} <= outcomes[test_id]
    ]


def slowest_tests(rows, n=5):
    """Return the n slowest test executions as (test_id, test_name, duration_s)."""
    ordered = sorted(rows, key=lambda r: r["duration_s"], reverse=True)
    return [(r["test_id"], r["test_name"], r["duration_s"]) for r in ordered[:n]]


def build_html_report(summary, flaky, slowest, errors):
    """Build a simple, self-contained HTML report as a string."""
    e = html.escape
    suite_rows = "".join(
        f"<tr><td>{e(s)}</td><td>{c['Passed']}</td><td>{c['Failed']}</td>"
        f"<td>{c['Blocked']}</td><td>{c['NotExecuted']}</td><td>{c['pass_rate']} %</td></tr>"
        for s, c in summary.items()
    )
    flaky_rows = "".join(f"<li>{e(t)} &ndash; {e(n)}</li>" for t, n in flaky) or "<li>None</li>"
    slow_rows = "".join(f"<li>{e(t)} &ndash; {e(n)}: {d:.1f} s</li>" for t, n, d in slowest)
    error_rows = "".join(f"<li>{e(x)}</li>" for x in errors) or "<li>None</li>"

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Test Result Report</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 2rem; color: #222; }}
table {{ border-collapse: collapse; }}
th, td {{ border: 1px solid #bbb; padding: 6px 12px; text-align: left; }}
th {{ background: #e1e8f0; }}
</style></head><body>
<h1>Test Result Report</h1>
<h2>Pass rate per suite</h2>
<table><tr><th>Suite</th><th>Passed</th><th>Failed</th><th>Blocked</th><th>Not executed</th><th>Pass rate</th></tr>
{suite_rows}</table>
<h2>Flaky tests (passed and failed in different runs)</h2><ul>{flaky_rows}</ul>
<h2>Slowest test executions</h2><ul>{slow_rows}</ul>
<h2>Data problems found in the input file</h2><ul>{error_rows}</ul>
</body></html>
"""


def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyse test-run results from a CSV file.")
    parser.add_argument("csv_file", help="CSV file with test results")
    parser.add_argument("--out", default="report.html", help="where to write the HTML report")
    args = parser.parse_args(argv)

    rows, errors = load_results(args.csv_file)
    summary = summarize_by_suite(rows)
    flaky = find_flaky_tests(rows)
    report = build_html_report(summary, flaky, slowest_tests(rows), errors)

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"Read {len(rows)} valid rows, skipped {len(errors)} invalid rows.")
    for suite, c in summary.items():
        print(f"  {suite}: {c['pass_rate']} % pass rate ({c['Passed']}/{c['executed']})")
    print(f"Flaky tests: {len(flaky)}. Report written to {args.out}")


if __name__ == "__main__":
    main()
