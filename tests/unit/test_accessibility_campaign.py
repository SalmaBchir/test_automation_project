"""The manual accessibility campaign (docs/accessibility) keeps its documents consistent.

A campaign is only worth reading if its numbers agree with its grid and its grid with its
evidence. These checks read the Markdown documents (no browser): every test case has a result
and a folder of evidence, every failure has a defect, every defect comes from a failure, the totals
of the report are the totals of the grid, and a result obtained with a screen reader cannot be
written without a screen reader's evidence.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest

CAMPAIGN = Path(__file__).resolve().parents[2] / "docs" / "accessibility"
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT APPLICABLE", "NOT TESTED"}
SEVERITIES = ("Critical", "Major", "Minor")


def _rows(document: str, first_cell: re.Pattern[str]) -> list[list[str]]:
    """The cells of every table row whose first cell matches."""
    rows = []
    for line in (CAMPAIGN / document).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if first_cell.fullmatch(cells[0]):
            rows.append(cells)
    return rows


ACCESS_ID = re.compile(r"ACCESS-\d{3}")
DEFECT_ID = re.compile(r"A11Y-\d{3}")
OBSERVATION_ID = re.compile(r"OBS-\d{3}")
SUMMARY_LINE = re.compile(r"PASS|FAIL|BLOCKED|NOT APPLICABLE|NOT TESTED|\*\*Total\*\*")
REPORT_LINE = re.compile(r"Total|Executed|Passed|Failed|Blocked|Not tested|Critical|Major|Minor")


@pytest.fixture(scope="module")
def cases() -> dict[str, list[str]]:
    return {row[0]: row for row in _rows("test-cases.md", ACCESS_ID)}


@pytest.fixture(scope="module")
def results() -> dict[str, list[str]]:
    return {row[0]: row for row in _rows("execution-results.md", ACCESS_ID)}


@pytest.fixture(scope="module")
def defects() -> dict[str, list[str]]:
    return {row[0]: row for row in _rows("defects.md", DEFECT_ID)}


def test_every_test_case_has_one_result_and_no_result_is_orphaned(
    cases: dict[str, list[str]], results: dict[str, list[str]]
) -> None:
    assert list(cases) == [f"ACCESS-{number:03d}" for number in range(1, len(cases) + 1)]
    assert set(results) == set(cases)


def test_results_use_the_documented_statuses(results: dict[str, list[str]]) -> None:
    assert {row[4] for row in results.values()} <= STATUSES


def test_a_screen_reader_result_comes_with_the_screen_reader_evidence(
    cases: dict[str, list[str]], results: dict[str, list[str]]
) -> None:
    """Mode H cases stay NOT TESTED until a person adds evidence under evidence/<id>/human/."""
    for case_id, case in cases.items():
        if case[-1] != "H":
            continue
        has_evidence = any((CAMPAIGN / "evidence" / case_id / "human").glob("*"))
        decided = results[case_id][4] != "NOT TESTED"
        assert decided == has_evidence, (
            f"{case_id}: result {results[case_id][4]} but "
            f"{'with' if has_evidence else 'without'} human evidence"
        )


def test_every_test_case_has_a_folder_of_evidence(cases: dict[str, list[str]]) -> None:
    for case_id in cases:
        folder = CAMPAIGN / "evidence" / case_id
        assert folder.is_dir(), f"no folder of evidence for {case_id}"
        assert any(folder.iterdir()), f"empty folder of evidence for {case_id}"


def test_every_failure_cites_a_defect_and_every_defect_comes_from_a_failure(
    results: dict[str, list[str]], defects: dict[str, list[str]]
) -> None:
    cited: set[str] = set()
    for case_id, row in results.items():
        found = set(DEFECT_ID.findall(row[5]))
        cited |= found
        if row[4] == "FAIL":
            assert found, f"{case_id} fails without a defect"
        else:
            assert not found, f"{case_id} is {row[4]} but cites {sorted(found)}"
    assert cited == set(defects)
    # The defect table says which test case it comes from; it must be a failing one.
    for defect_id, row in defects.items():
        assert results[row[2]][4] == "FAIL", f"{defect_id} points to {row[2]}"
        assert defect_id in results[row[2]][5]


def test_observations_cited_by_the_grid_exist() -> None:
    listed = {row[0] for row in _rows("defects.md", OBSERVATION_ID)}
    cited = set(OBSERVATION_ID.findall((CAMPAIGN / "execution-results.md").read_text("utf-8")))
    assert cited == listed


def test_the_totals_of_the_grid_are_the_totals_of_the_reports(
    results: dict[str, list[str]], defects: dict[str, list[str]]
) -> None:
    by_status = Counter(row[4] for row in results.values())
    summary = {
        row[0].strip("*"): int(row[1].strip("*"))
        for row in _rows("execution-results.md", SUMMARY_LINE)
    }
    for status in STATUSES:
        assert summary[status] == by_status[status], f"execution-results.md: {status}"
    assert summary["Total"] == len(results)

    report = {
        row[0]: int(row[1]) for row in _rows("final-report.md", REPORT_LINE) if row[1].isdigit()
    }
    assert report["Total"] == len(results)
    assert report["Passed"] == by_status["PASS"]
    assert report["Failed"] == by_status["FAIL"]
    assert report["Blocked"] == by_status["BLOCKED"]
    assert report["Not tested"] == by_status["NOT TESTED"]
    assert report["Executed"] == by_status["PASS"] + by_status["FAIL"]
    by_severity = Counter(row[4] for row in defects.values())
    for severity in SEVERITIES:
        assert report[severity] == by_severity[severity], f"final-report.md: {severity}"
