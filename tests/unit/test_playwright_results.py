"""Playwright results merged into the test-management documents."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook

from tests.unit.test_test_management import _document, _load
from tests.unit.test_test_management import _test as _pytest_test
from tools.test_management.analysis import coverage_of
from tools.test_management.markdown import execution_report
from tools.test_management.model import (
    PLAYWRIGHT,
    SELENIUM,
    Requirement,
    Results,
    ResultsError,
)
from tools.test_management.playwright import load_playwright_cases, with_playwright
from tools.test_management.workbook import write_test_cases, write_traceability

REQUIREMENTS = (
    Requirement(
        id="REQ-AUTH-01", area="Authentication", title="Login", type="functional", risk=6,
        priority="High", source="s", acceptance="a", tests=("tests/login",), gap="",
        playwright=("playwright/tests/system/authentication/login.spec.ts",),
    ),
    Requirement(
        id="REQ-CMP-01", area="Compatibility", title="Browsers", type="non-functional", risk=4,
        priority="Medium", source="s", acceptance="a", tests=(), gap="",
        playwright=("playwright/tests/system/non-functional/compatibility.spec.ts",),
    ),
)  # fmt: skip


def _test(project: str, status: str, *requirements: str, error: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {"duration": 1500, "status": "passed", "retry": 0}
    if error:
        result = {**result, "status": "failed", "error": {"message": error}}
    return {
        "projectName": project,
        "status": status,
        "annotations": [{"type": "requirement", "description": r} for r in requirements],
        "results": [result],
    }


def _report(*tests: dict[str, Any]) -> dict[str, Any]:
    spec = {
        "title": "a user logs in", "file": "authentication/login.spec.ts", "line": 10,
        "tags": ["system", "smoke"], "tests": list(tests),
    }  # fmt: skip
    return {
        "stats": {"startTime": "2026-12-09T10:00:00.000Z", "duration": 12345},
        "suites": [
            {
                "title": "authentication/login.spec.ts",
                "file": "authentication/login.spec.ts",
                "suites": [
                    {"title": "Login", "file": "authentication/login.spec.ts", "specs": [spec]}
                ],
            }
        ],
    }  # fmt: skip


def _write(tmp_path: Path, report: dict[str, Any]) -> Path:
    path = tmp_path / "playwright.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def test_each_browser_of_each_test_becomes_a_case_with_its_requirement(tmp_path: Path) -> None:
    report = _report(
        _test("chromium", "expected", "REQ-AUTH-01"), _test("firefox", "expected", "REQ-AUTH-01")
    )

    cases, run = load_playwright_cases(_write(tmp_path, report), REQUIREMENTS)

    assert [case.browser for case in cases] == ["chromium", "firefox"]
    first = cases[0]
    assert first.node_id == ("playwright/tests/system/authentication/login.spec.ts:10 [chromium]")
    assert first.title == "Login / a user logs in"
    assert first.requirements == ("REQ-AUTH-01",)
    assert (first.verdict, first.tool, first.area, first.type) == (
        "Pass", PLAYWRIGHT, "Authentication", "functional",
    )  # fmt: skip
    assert first.markers == ("system", "smoke")
    assert run.browsers == ("chromium", "firefox")
    assert run.duration_s == 12.3


@pytest.mark.parametrize(
    ("status", "verdict"),
    [("expected", "Pass"), ("flaky", "Pass"), ("unexpected", "Fail"), ("skipped", "Not run")],
)
def test_playwright_verdicts_use_the_same_vocabulary(
    tmp_path: Path, status: str, verdict: str
) -> None:
    report = _report(_test("webkit", status, "REQ-AUTH-01"))

    (case,), _ = load_playwright_cases(_write(tmp_path, report), REQUIREMENTS)

    assert case.verdict == verdict


def test_a_failure_keeps_its_message_without_terminal_colours(tmp_path: Path) -> None:
    error = "\x1b[31mExpected\x1b[39m: 'a'\n  Received: 'b'"
    report = _report(_test("chromium", "unexpected", "REQ-AUTH-01", error=error))

    (case,), _ = load_playwright_cases(_write(tmp_path, report), REQUIREMENTS)

    assert case.message == "Expected: 'a' Received: 'b'"


def test_a_test_that_cites_an_unknown_requirement_is_refused(tmp_path: Path) -> None:
    report = _report(_test("chromium", "expected", "REQ-NOPE-01"))

    with pytest.raises(ResultsError, match="unknown requirements"):
        load_playwright_cases(_write(tmp_path, report), REQUIREMENTS)


@pytest.mark.parametrize("content", ["not json", "{}", '{"suites": [{"specs": [{}]}]}'])
def test_an_unusable_report_is_explained(tmp_path: Path, content: str) -> None:
    path = tmp_path / "playwright.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ResultsError, match="Playwright JSON report"):
        load_playwright_cases(path, REQUIREMENTS)


def test_a_missing_report_says_to_run_the_tests_first(tmp_path: Path) -> None:
    with pytest.raises(ResultsError, match="run the Playwright tests first"):
        load_playwright_cases(tmp_path / "absent.json", REQUIREMENTS)


# -- merged with the pytest run log ---------------------------------------------------------------


def _merged(tmp_path: Path) -> Results:

    results = _load(tmp_path, _document(_pytest_test("test_a", "passed", "REQ-AUTH-01")))
    report = _report(
        _test("chromium", "expected", "REQ-AUTH-01"), _test("firefox", "unexpected", "REQ-AUTH-01")
    )
    return with_playwright(results, _write(tmp_path, report))


def test_both_frameworks_count_towards_a_requirement(tmp_path: Path) -> None:
    results = _merged(tmp_path)

    (entry,) = coverage_of(results)

    assert len(entry.cases) == 3
    assert entry.status == "Failed"  # the worst result wins, whichever tool produced it
    assert {case.tool for case in entry.cases} == {SELENIUM, PLAYWRIGHT}


def test_the_execution_report_shows_results_per_framework_and_browser(tmp_path: Path) -> None:
    report = execution_report(_merged(tmp_path))

    assert "Selenium + pytest" in report
    assert "Playwright (chromium)" in report
    assert "Playwright (firefox)" in report
    assert "python -m tools.test_management --playwright" in report


def test_the_workbooks_tell_the_frameworks_apart(tmp_path: Path) -> None:
    results = _merged(tmp_path)

    write_traceability(results, tmp_path / "matrix.xlsx")
    write_test_cases(results, tmp_path / "cases.xlsx")

    matrix = list(load_workbook(tmp_path / "matrix.xlsx")["Matrix"].iter_rows(values_only=True))
    header, row = matrix[0], matrix[1]
    assert (row[header.index("pytest")], row[header.index("Playwright (x browsers)")]) == (1, 2)
    cases = list(load_workbook(tmp_path / "cases.xlsx")["Test cases"].iter_rows(values_only=True))
    assert {row[cases[0].index("Framework")] for row in cases[1:]} == {SELENIUM, PLAYWRIGHT}
