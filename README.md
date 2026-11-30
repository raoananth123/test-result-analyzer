# Test Result Analyzer

A small Python tool for QA teams. It reads test-run results exported as CSV (for example from Azure DevOps Test Plans) and turns them into a clear HTML report.

## What it does

1. **Checks the input data.** Rows with empty fields, unknown outcomes or invalid durations are skipped and listed in the report, so bad data never changes the numbers silently.
2. **Calculates the pass rate per test suite.** Pass rate = passed ÷ (passed + failed). Blocked and not-executed tests are counted but don't affect the rate.
3. **Finds flaky tests.** These are tests that passed in one run and failed in another. A flaky test can't be trusted until someone investigates it.
4. **Lists the slowest test executions**, as candidates for optimisation.
5. **Writes an HTML report** that anyone can open in a browser.

The tool itself is tested with **pytest** (13 automated tests). **GitHub Actions** runs them on every push.

## Run it

```bash
pip install -r requirements.txt
python analyzer.py sample_data/test_runs.csv --out report.html
pytest -v
```

Example output:

```
Read 40 valid rows, skipped 2 invalid rows.
  Laptop Setup: 62.5 % pass rate (10/16)
  Login: 100.0 % pass rate (12/12)
  Ticket Portal: 90.9 % pass rate (10/11)
Flaky tests: 2. Report written to report.html
```

## Input format

| Column | Meaning |
| --- | --- |
| run_id | ID of the test run |
| date | Date of the run (YYYY-MM-DD) |
| suite | Test suite the test belongs to |
| test_id | Unique test case ID |
| test_name | Short description of the test |
| outcome | Passed, Failed, Blocked or NotExecuted |
| duration_s | Execution time in seconds |

The sample data in `sample_data/test_runs.csv` is invented. It describes IT workplace tests (login, laptop setup, ticket portal) over four weekly runs, and includes two deliberately broken rows to show the data checks.

## How I built it

I built this project with an AI coding assistant, which is how SAP describes everyday work for student positions. I reviewed, ran and tested the code, and I can explain every function.

## Ideas for next steps

- Read results directly from the Azure DevOps REST API instead of a CSV export
- Show pass-rate trends over time as a chart
- Send the report automatically with Power Automate after each test run
