import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analyzer  # noqa: E402

HEADER = "run_id,date,suite,test_id,test_name,outcome,duration_s\n"


def write_csv(tmp_path, body):
    path = tmp_path / "results.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def row(run, suite, test_id, outcome, duration="1.0"):
    return {"run_id": run, "date": "2026-11-01", "suite": suite, "test_id": test_id,
            "test_name": f"Test {test_id}", "outcome": outcome, "duration_s": float(duration)}


# ---------- validation ----------

def test_valid_row_has_no_problem():
    r = {"run_id": "R1", "date": "2026-11-01", "suite": "Login", "test_id": "T1",
         "test_name": "Login works", "outcome": "Passed", "duration_s": "2.5"}
    assert analyzer.validate_row(r) is None


@pytest.mark.parametrize("field, value, expected", [
    ("outcome", "Maybe", "unknown outcome"),
    ("duration_s", "abc", "not a number"),
    ("duration_s", "-1", "negative duration"),
    ("suite", "", "empty value"),
])
def test_invalid_rows_are_detected(field, value, expected):
    r = {"run_id": "R1", "date": "2026-11-01", "suite": "Login", "test_id": "T1",
         "test_name": "Login works", "outcome": "Passed", "duration_s": "2.5"}
    r[field] = value
    assert expected in analyzer.validate_row(r)


def test_load_results_skips_invalid_rows(tmp_path):
    path = write_csv(tmp_path,
                     "R1,2026-11-01,Login,T1,Login works,Passed,2.0\n"
                     "R1,2026-11-01,Login,T2,Logout works,Unknown,1.0\n")
    rows, errors = analyzer.load_results(path)
    assert len(rows) == 1
    assert len(errors) == 1
    assert errors[0].startswith("Line 3")


def test_missing_column_raises_error(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("run_id,suite\nR1,Login\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing columns"):
        analyzer.load_results(path)


# ---------- analysis ----------

def test_pass_rate_ignores_blocked_and_not_executed():
    rows = [row("R1", "Login", "T1", "Passed"), row("R1", "Login", "T2", "Failed"),
            row("R1", "Login", "T3", "Blocked"), row("R1", "Login", "T4", "NotExecuted")]
    summary = analyzer.summarize_by_suite(rows)
    assert summary["Login"]["executed"] == 2
    assert summary["Login"]["pass_rate"] == 50.0


def test_pass_rate_is_zero_when_nothing_executed():
    summary = analyzer.summarize_by_suite([row("R1", "Login", "T1", "Blocked")])
    assert summary["Login"]["pass_rate"] == 0.0


def test_flaky_test_is_found():
    rows = [row("R1", "Login", "T1", "Passed"), row("R2", "Login", "T1", "Failed"),
            row("R1", "Login", "T2", "Passed"), row("R2", "Login", "T2", "Passed")]
    assert analyzer.find_flaky_tests(rows) == [("T1", "Test T1")]


def test_slowest_tests_are_sorted():
    rows = [row("R1", "A", "T1", "Passed", "1"), row("R1", "A", "T2", "Passed", "9"),
            row("R1", "A", "T3", "Passed", "5")]
    assert [t for t, _, _ in analyzer.slowest_tests(rows, n=2)] == ["T2", "T3"]


# ---------- end to end ----------

def test_report_is_written(tmp_path):
    path = write_csv(tmp_path,
                     "R1,2026-11-01,Login,T1,Login works,Passed,2.0\n"
                     "R2,2026-11-02,Login,T1,Login works,Failed,2.2\n")
    out = tmp_path / "report.html"
    analyzer.main([str(path), "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert "Test Result Report" in text
    assert "T1" in text


def test_report_escapes_html():
    report = analyzer.build_html_report({}, [("T1", "<script>")], [], [])
    assert "<script>" not in report
    assert "&lt;script&gt;" in report
