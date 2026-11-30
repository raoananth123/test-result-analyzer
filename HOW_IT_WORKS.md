# How the code works (study notes for the interview)

Read this alongside `analyzer.py`. Be ready to explain each part in your own words.

## The flow

`main()` → `load_results()` → `summarize_by_suite()` + `find_flaky_tests()` + `slowest_tests()` → `build_html_report()` → write the file.

## Each function

| Function | What it does | Python ideas it uses |
| --- | --- | --- |
| `load_results(path)` | Opens the CSV, checks that the columns exist, and validates every row. Good rows go into `rows`; problems go into `errors` with their line number. | `csv.DictReader`, `with open(...)`, `enumerate(start=2)`, raising `ValueError` |
| `validate_row(row)` | Returns a text describing the first problem in a row, or `None` if the row is fine. | `for` loop, `try/except ValueError`, sets |
| `summarize_by_suite(rows)` | Counts Passed / Failed / Blocked / NotExecuted per suite and calculates the pass rate. It avoids dividing by zero when nothing was executed. | `defaultdict`, dictionary unpacking `{**counts}` |
| `find_flaky_tests(rows)` | Collects all outcomes per test. If the set contains both "Passed" and "Failed", the test is flaky. | sets, subset check `<=`, list comprehension |
| `slowest_tests(rows, n)` | Sorts executions by duration and returns the top n. | `sorted(..., key=lambda ...)` |
| `build_html_report(...)` | Builds the HTML page as one string. All values are escaped with `html.escape`, so a test name like `<script>` can't break the page. | f-strings, `html.escape` |
| `main()` | Reads the command-line arguments, runs everything and prints a summary. | `argparse` |

## The tests (`tests/test_analyzer.py`)

- **Validation tests:** a correct row passes; wrong outcomes, non-numbers, negative durations and empty fields are caught. `@pytest.mark.parametrize` runs one test with 4 different inputs.
- **Analysis tests:** the pass rate ignores Blocked tests, there's no crash when nothing ran, flaky tests are detected, and the slowest tests come out in the right order.
- **End-to-end test:** a small CSV goes in and a report file comes out.
- **Security test:** HTML in test names is escaped.

`tmp_path` is a pytest feature that gives each test its own temporary folder.

## Interview questions to prepare

1. *Why don't Blocked tests count in the pass rate?* Because they never ran, so they say nothing about quality. Counting them as failures would make the product look worse than it is.
2. *What is a flaky test and why does it matter?* A test that gives different results without a code change. It destroys trust in the test suite, so it must be fixed or quarantined.
3. *Why validate the input?* A broken row could silently change the pass rate. QA tools have to be reliable themselves.
4. *How would you connect this to Azure DevOps?* Use its REST API to download test results instead of a CSV, or trigger the script from a pipeline after each run.
5. *How could Power Automate fit in?* A flow could run after each test run and email the report to the team, or post it in Teams.
6. *How did you use AI?* Be honest: you used an AI assistant to write the first version, then ran it, read every line, tested it and made sure you understood it.
