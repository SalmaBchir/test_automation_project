"""The test-management generator: from a run log to the documents a test manager reads."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from openpyxl import load_workbook

from demo_app import ALL_DEFECTS
from framework.plugins.results_log import RunLog, build_document
from framework.traceability import Requirement as CatalogueRequirement
from framework.traceability import load_requirements
from tools.test_management.__main__ import main
from tools.test_management.analysis import case_ids, coverage_of, requirement_status, summarise
from tools.test_management.defects import (
    DEFECTS_PATH,
    Detection,
    defect_report,
    load_defects,
    load_detection,
)
from tools.test_management.markdown import (
    cell,
    duration,
    execution_report,
    moment,
    summary_report,
    table,
)
from tools.test_management.model import (
    BLOCKED,
    FAIL,
    KNOWN_DEFECT,
    NOT_RUN,
    PASS,
    Results,
    ResultsError,
    count_verdicts,
    load_results,
)
from tools.test_management.workbook import write_test_cases, write_traceability

ROOT = Path(__file__).resolve().parents[2]
LOGIN = "tests/functional/login/test_login.py"


def _requirement(identifier: str, risk: int = 6, gap: str = "") -> dict[str, Any]:
    return {
        "id": identifier, "area": "Authentication", "title": f"Title of {identifier}",
        "type": "functional", "risk": risk, "priority": "High" if risk >= 6 else "Low",
        "source": "spec", "acceptance": "It works.", "tests": [LOGIN], "gap": gap,
    }  # fmt: skip


def _test(
    name: str, outcome: str, *requirements: str, reason: str = "", message: str = ""
) -> dict[str, Any]:
    return {
        "id": f"{LOGIN}::{name}", "title": f"Title of {name}", "description": "",
        "type": "Functional", "area": "login", "markers": ["e2e"],
        "requirements": list(requirements), "parameters": "",
        "preconditions": ["A registered user."], "steps": ["Log in."], "expected": ["Dashboard."],
        "gherkin": False, "outcome": outcome, "duration_s": 1.5, "reruns": 0, "reason": reason,
        "message": message,
    }  # fmt: skip


def _document(
    *tests: dict[str, Any], requirements: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "run": {
            "started": "2026-12-09T10:00:00+00:00", "finished": "2026-12-09T10:05:00+00:00",
            "duration_s": 300.0, "command": "--demo-app", "deselected": 0, "exit_status": 0,
            "commit": "abcdef1234567", "branch": "main", "ci_run_url": "",
            "system_under_test": "App", "base_url": "http://127.0.0.1:5000",
            "environment": "LOCAL", "python": "3.12",
            "selenium": "4", "pytest": "9", "platform": "Linux",
        },
        "requirements": requirements if requirements is not None else [_requirement("REQ-AUTH-01")],
        "tests": list(tests),
    }  # fmt: skip


def _load(tmp_path: Path, document: dict[str, Any]) -> Results:
    path = tmp_path / "results.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return load_results(path)


ALL_PASS = (
    _test("test_a", "passed", "REQ-AUTH-01"),
    _test("test_b", "passed", "REQ-AUTH-01"),
    _test("test_unit", "passed"),
)


# -- reading the log -----------------------------------------------------------------------------


def test_the_log_written_by_the_plugin_can_be_read_by_the_tool(tmp_path: Path) -> None:
    """Contract between framework.plugins.results_log (writer) and tools.test_management."""
    requirement = CatalogueRequirement(
        "REQ-AUTH-01", "Auth", "Login", "functional", 6, "s", "a.", ("t",)
    )
    stash = pytest.Stash()
    from framework.plugins import traceability  # noqa: PLC0415

    stash[traceability.REQUIREMENTS_KEY] = [requirement]
    config = cast(
        pytest.Config, SimpleNamespace(stash=stash, invocation_params=SimpleNamespace(args=()))
    )
    report = SimpleNamespace(
        nodeid=f"{LOGIN}::test_a", when="call", outcome="passed", duration=1.0, failed=False,
        skipped=False, passed=True, longrepr=None, longreprtext="",
        result_meta={"title": "A", "requirements": ["REQ-AUTH-01"], "markers": [], "steps": [],
                     "preconditions": [], "expected": [], "description": "", "type": "Functional",
                     "area": "login", "parameters": "", "gherkin": False},
    )  # fmt: skip
    log = RunLog()
    log.pytest_runtest_logreport(cast(pytest.TestReport, report))
    path = tmp_path / "results.json"
    path.write_text(json.dumps(build_document(config, log, exit_status=0)), encoding="utf-8")

    results = load_results(path)

    assert [case.node_id for case in results.cases] == [f"{LOGIN}::test_a"]
    assert results.requirements[0].priority == "High"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (None, "Cannot read"),
        ("{not json", "not valid JSON"),
        ('{"schema_version": 2}', "schema_version 2"),
        ('{"schema_version": 1, "run": {}}', "does not follow schema"),
    ],
)
def test_an_unusable_log_is_reported_with_the_reason(
    tmp_path: Path, content: str | None, message: str
) -> None:
    path = tmp_path / "results.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(ResultsError, match=message):
        load_results(path)


@pytest.mark.parametrize(
    ("outcome", "verdict"),
    [
        ("passed", PASS), ("xpassed", PASS), ("failed", FAIL), ("error", BLOCKED),
        ("xfailed", KNOWN_DEFECT), ("skipped", NOT_RUN),
    ],
)  # fmt: skip
def test_pytest_outcomes_become_test_management_verdicts(
    tmp_path: Path, outcome: str, verdict: str
) -> None:
    results = _load(tmp_path, _document(_test("test_a", outcome, "REQ-AUTH-01")))

    assert results.cases[0].verdict == verdict


def test_the_actual_result_says_what_happened(tmp_path: Path) -> None:
    results = _load(
        tmp_path,
        _document(
            _test("test_a", "passed", "REQ-AUTH-01"),
            _test("test_b", "failed", "REQ-AUTH-01", message="AssertionError: 400 != 200"),
            _test("test_c", "xfailed", "REQ-AUTH-01", reason="known issue"),
            _test("test_d", "skipped", "REQ-AUTH-01", reason="needs HTTPS"),
            _test("test_e", "error", "REQ-AUTH-01"),
        ),
    )

    assert [case.actual for case in results.cases] == [
        "As expected.",
        "AssertionError: 400 != 200",
        "Fails as documented: known issue",
        "Not run: needs HTTPS",
        "No message recorded.",
    ]


def test_tests_without_a_requirement_are_the_frameworks_own(tmp_path: Path) -> None:
    results = _load(tmp_path, _document(*ALL_PASS))

    assert len(results.system_cases) == 2
    assert [case.node_id for case in results.framework_cases] == [f"{LOGIN}::test_unit"]


# -- analysis ------------------------------------------------------------------------------------


def test_the_worst_result_decides_the_status_of_a_requirement() -> None:
    def counts(**given: int) -> dict[str, int]:
        return {PASS: 0, FAIL: 0, BLOCKED: 0, KNOWN_DEFECT: 0, NOT_RUN: 0, **given}

    assert requirement_status(counts(**{PASS: 3, FAIL: 1})) == "Failed"
    assert requirement_status(counts(**{PASS: 3, BLOCKED: 1})) == "Blocked"
    assert requirement_status(counts(**{PASS: 3, KNOWN_DEFECT: 1})) == "Known defect"
    assert requirement_status(counts(**{PASS: 3, NOT_RUN: 1})) == "Passed"
    assert requirement_status(counts(**{NOT_RUN: 2})) == "Not run"
    assert requirement_status(counts()) == "Not run"


def test_case_ids_are_numbered_per_primary_requirement(tmp_path: Path) -> None:
    results = _load(
        tmp_path,
        _document(
            _test("test_b", "passed", "REQ-SEC-01", "REQ-AUTH-01"),
            _test("test_a", "passed", "REQ-AUTH-01"),
            _test("test_c", "passed", "REQ-SEC-01"),
            requirements=[_requirement("REQ-AUTH-01"), _requirement("REQ-SEC-01")],
        ),
    )

    ids = case_ids(results)

    assert ids[f"{LOGIN}::test_a"] == "TC-AUTH-01-01"
    assert ids[f"{LOGIN}::test_b"] == "TC-AUTH-01-02"  # primary: first requirement alphabetically
    assert ids[f"{LOGIN}::test_c"] == "TC-SEC-01-01"


def test_a_clean_run_satisfies_every_exit_criterion(tmp_path: Path) -> None:
    summary = summarise(_load(tmp_path, _document(*ALL_PASS)))

    assert summary.exit_criteria_met
    assert (summary.executed, summary.pass_rate) == (2, 100.0)
    assert summary.by_priority["High"]["Passed"] == 1


@pytest.mark.parametrize(
    ("tests", "criterion"),
    [
        ((_test("test_a", "failed", "REQ-AUTH-01"), _test("test_u", "passed")), "No test"),
        ((_test("test_a", "passed", "REQ-AUTH-01"), _test("test_u", "failed")), "unit tests"),
        ((_test("test_a", "skipped", "REQ-AUTH-01"), _test("test_u", "passed")), "exercised"),
        (
            (_test("test_a", "xfailed", "REQ-AUTH-01"), _test("test_u", "passed")),
            "documented with a reason",
        ),
    ],
)
def test_a_problem_breaks_the_matching_exit_criterion(
    tmp_path: Path, tests: tuple[dict[str, Any], ...], criterion: str
) -> None:
    summary = summarise(_load(tmp_path, _document(*tests)))

    broken = [c.text for c in summary.criteria if not c.met]
    assert any(criterion in text for text in broken), broken
    assert not summary.exit_criteria_met


def test_a_known_defect_with_a_reason_does_not_break_the_criteria(tmp_path: Path) -> None:
    tests = (
        _test("test_a", "passed", "REQ-AUTH-01"),
        _test("test_b", "xfailed", "REQ-AUTH-01", reason="inherited"),
        _test("test_u", "passed"),
    )

    results = _load(tmp_path, _document(*tests))

    assert summarise(results).exit_criteria_met
    assert coverage_of(results)[0].status == "Known defect"
    assert count_verdicts(results.system_cases)[KNOWN_DEFECT] == 1


# -- Markdown ------------------------------------------------------------------------------------


def test_table_cells_cannot_break_the_table() -> None:
    assert cell("a|b\nc") == "a\\|b c"
    assert table(["A", "B"], [("1", "x|y")], "rl").splitlines() == [
        "| A | B |", "|--:|---|", "| 1 | x\\|y |",
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("seconds", "text"), [(0.04, "0.0 s"), (12.34, "12.3 s"), (95.4, "1 min 35 s")]
)
def test_durations_are_readable(seconds: float, text: str) -> None:
    assert duration(seconds) == text


def test_moments_are_shown_in_utc() -> None:
    assert moment("2026-12-09T19:55:29+00:00") == "2026-12-09 19:55 UTC"
    assert moment("2026-12-09T19:55:29+01:00") == "2026-12-09T19:55:29+01:00"


def test_the_execution_report_lists_every_anomaly(tmp_path: Path) -> None:
    tests = (
        _test("test_ok", "passed", "REQ-AUTH-01"),
        _test("test_bad", "failed", "REQ-AUTH-01", message="AssertionError: wrong page"),
        _test("test_known", "xfailed", "REQ-AUTH-01", reason="inherited issue"),
        _test("test_skip", "skipped", "REQ-AUTH-01", reason="needs HTTPS"),
        _test("test_u", "passed"),
    )

    report = execution_report(_load(tmp_path, _document(*tests)))

    assert report.startswith("# Test execution report")
    assert "Generated file, do not edit" in report
    assert "`abcdef1`" in report
    for expected in ("AssertionError: wrong page", "inherited issue", "needs HTTPS", "REQ-AUTH-01"):
        assert expected in report
    assert "pass rate **33.3 %**" in report


def test_the_documents_name_the_demo_app_when_the_run_started_it(tmp_path: Path) -> None:
    demo = _document(*ALL_PASS)
    real = _document(*ALL_PASS)
    real["run"]["command"] = "pytest -n 4"

    assert "| System under test | App demo app (http://127.0.0.1:5000) |" in summary_report(
        _load(tmp_path, demo)
    )
    assert "| System under test | App (http://127.0.0.1:5000) |" in summary_report(
        _load(tmp_path, real)
    )


def test_the_summary_states_whether_the_exit_criteria_are_met(tmp_path: Path) -> None:
    clean = summary_report(_load(tmp_path, _document(*ALL_PASS)))
    broken = summary_report(
        _load(tmp_path, _document(_test("t", "failed", "REQ-AUTH-01"), _test("u", "passed")))
    )

    assert "are met" in clean
    assert "Deviations from the test plan\n\nNone" in clean
    assert "**not met**" in broken
    assert "**NOT MET**" in broken


def test_the_summary_reports_gaps_as_residual_risks(tmp_path: Path) -> None:
    document = _document(
        *ALL_PASS, requirements=[_requirement("REQ-AUTH-01", gap="Roles are not modelled.")]
    )

    assert "Roles are not modelled." in summary_report(_load(tmp_path, document))


def test_a_partial_run_is_declared_as_a_deviation(tmp_path: Path) -> None:
    document = _document(*ALL_PASS)
    document["run"]["deselected"] = 12

    assert "12 tests were deselected" in summary_report(_load(tmp_path, document))


# -- Excel ---------------------------------------------------------------------------------------


def test_the_test_case_sheet_has_one_row_per_case_with_its_result(tmp_path: Path) -> None:
    results = _load(
        tmp_path, _document(*ALL_PASS, _test("test_f", "failed", "REQ-AUTH-01", message="boom"))
    )
    target = tmp_path / "test-cases.xlsx"

    write_test_cases(results, target)

    sheet = load_workbook(target)["Test cases"]
    rows = list(sheet.iter_rows(values_only=True))
    header = rows[0]
    assert header[0] == "Case ID"
    assert len(rows) == 1 + 3  # the framework's own test is not a test case of the system
    failing = next(row for row in rows if row[header.index("Result")] == FAIL)
    assert failing[header.index("Actual result")] == "boom"
    assert failing[header.index("Preconditions")] == "- A registered user."
    assert load_workbook(target).sheetnames == ["About", "Test cases"]


def test_control_characters_sent_by_a_test_do_not_break_the_workbooks(tmp_path: Path) -> None:
    results = _load(
        tmp_path,
        _document(
            *ALL_PASS, _test("test_f", "failed", "REQ-AUTH-01", message="got \x00\x1f\ufeff")
        ),
    )
    cases, matrix = tmp_path / "test-cases.xlsx", tmp_path / "matrix.xlsx"

    write_test_cases(results, cases)
    write_traceability(results, matrix)

    rows = list(load_workbook(cases)["Test cases"].iter_rows(values_only=True))
    actual = rows[0].index("Actual result")
    assert any(row[actual] == "got \\x00\\x1f\ufeff" for row in rows[1:])


def test_the_matrix_links_requirements_and_cases_both_ways(tmp_path: Path) -> None:
    results = _load(
        tmp_path,
        _document(
            *ALL_PASS, requirements=[_requirement("REQ-AUTH-01"), _requirement("REQ-SEC-01")]
        ),
    )
    target = tmp_path / "requirements-traceability.xlsx"

    write_traceability(results, target)

    book = load_workbook(target)
    assert book.sheetnames == ["About", "Matrix", "Requirement to tests", "Test to requirements"]
    matrix = list(book["Matrix"].iter_rows(values_only=True))
    status = matrix[0].index("Status")
    assert [row[0] for row in matrix[1:]] == ["REQ-AUTH-01", "REQ-SEC-01"]
    assert [row[status] for row in matrix[1:]] == ["Passed", "Not run"]
    forward = list(book["Requirement to tests"].iter_rows(values_only=True))
    assert (
        "REQ-SEC-01",
        "-",
        "No test case",
        NOT_RUN,
        "-",
        "-",
    ) in forward  # a requirement without a test is visible
    assert len(list(book["Test to requirements"].iter_rows())) == 1 + 2


# -- defect reports ------------------------------------------------------------------------------


def test_every_injected_defect_has_a_description_and_a_known_requirement() -> None:
    defects = load_defects(ROOT / DEFECTS_PATH)
    catalogue = {r.id for r in load_requirements(ROOT / "docs/test-management/requirements.toml")}

    injected = {d.key for d in defects if d.kind == "injected"}

    assert injected == set(ALL_DEFECTS)
    assert {d.requirement for d in defects} <= catalogue
    assert all(d.steps and d.expected and d.actual and d.impact for d in defects)


def test_the_defect_report_quotes_the_evidence_of_the_injection_run(tmp_path: Path) -> None:
    results = _load(tmp_path, _document(*ALL_PASS))
    defects = load_defects(ROOT / DEFECTS_PATH)
    detection = {
        key: Detection(
            detected=True, first_failure=f"tests/x.py::{key}", message="AssertionError: nope"
        )
        for key in ALL_DEFECTS
    }
    detection["open-dashboard"] = Detection(detected=False, first_failure="", message="")
    detection["no-csrf-check"] = Detection(
        detected=True, first_failure="tests/y.py::csrf", message="assert `a` in " + "<html> " * 60
    )

    report = defect_report(results, defects, detection)

    assert f"{len(ALL_DEFECTS) - 1} of {len(ALL_DEFECTS)}" in report
    assert "tests/x.py::duplicate-email` with: `AssertionError: nope`" in report
    assert "did not detect this defect" in report
    csrf_line = next(line for line in report.splitlines() if "tests/y.py::csrf" in line)
    assert "`a`" not in csrf_line  # a backtick would break the inline code
    assert csrf_line.endswith(" ...`")  # a long message is shortened
    assert "## DEF-010" in report
    assert "not run in the run used" in report  # the observed defect's test is not in this run


def test_the_detection_file_is_read_back(tmp_path: Path) -> None:
    path = tmp_path / "defect-detection.json"
    path.write_text(
        json.dumps(
            [{"defect": "no-csrf-check", "detected": True, "first_failure": "t", "message": "m"}]
        ),
        encoding="utf-8",
    )

    assert load_detection(path)["no-csrf-check"] == Detection(
        detected=True, first_failure="t", message="m"
    )
    with pytest.raises(ResultsError):
        load_detection(tmp_path / "missing.json")


# -- command line --------------------------------------------------------------------------------


def test_the_command_line_writes_every_document(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "results.json"
    source.write_text(json.dumps(_document(*ALL_PASS)), encoding="utf-8")
    output = tmp_path / "out"

    code = main(["--results", str(source), "--output", str(output)])

    assert code == 0
    assert sorted(path.name for path in output.iterdir()) == [
        "requirements-traceability.xlsx",
        "test-cases.xlsx",
        "test-execution-report.md",
        "test-summary.md",
    ]
    assert "Wrote" in capsys.readouterr().out


def test_the_command_line_fails_clearly_without_a_run_log(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["--results", str(tmp_path / "missing.json"), "--output", str(tmp_path / "out")])

    assert code == 2
    assert "run the tests first" in capsys.readouterr().err
