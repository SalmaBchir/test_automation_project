"""The Excel documents: test cases and requirements traceability matrix."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.worksheet import Worksheet

from tools.test_management.analysis import case_ids, coverage_of
from tools.test_management.markdown import (
    PLAYWRIGHT_RESULTS_PATH,
    RESULTS_PATH,
    moment,
    regenerate_command,
)
from tools.test_management.model import (
    BLOCKED,
    FAIL,
    KNOWN_DEFECT,
    NOT_RUN,
    PASS,
    PLAYWRIGHT,
    REQUIREMENT_BLOCKED,
    REQUIREMENT_FAILED,
    REQUIREMENT_KNOWN_DEFECT,
    REQUIREMENT_NOT_RUN,
    REQUIREMENT_PASSED,
    SELENIUM,
    VERDICTS,
    Case,
    Results,
)

HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF")
FILLS = {
    PASS: "C6EFCE", FAIL: "FFC7CE", BLOCKED: "FFEB9C", KNOWN_DEFECT: "FCE4D6", NOT_RUN: "D9D9D9",
    REQUIREMENT_PASSED: "C6EFCE", REQUIREMENT_FAILED: "FFC7CE", REQUIREMENT_BLOCKED: "FFEB9C",
    REQUIREMENT_KNOWN_DEFECT: "FCE4D6", REQUIREMENT_NOT_RUN: "D9D9D9",
}  # fmt: skip
MAX_CELL = 32000  # Excel refuses more than 32 767 characters in a cell


def _printable(value: object) -> object:
    """Show control characters as visible escapes (backslash, x, two digits).

    A worksheet cannot hold them. Tests send hostile and random text on purpose, and the test data,
    expected and actual results quote it, so a raw control character would make the whole workbook
    impossible to write.
    """
    if isinstance(value, str):
        return ILLEGAL_CHARACTERS_RE.sub(lambda found: f"\\x{ord(found.group()):02x}", value)
    return value


def _append(sheet: Worksheet, values: Iterable[object]) -> None:
    sheet.append([_printable(value) for value in values])


def _sheet(
    workbook: Workbook, title: str, headers: Sequence[str], widths: Sequence[int]
) -> Worksheet:
    sheet: Worksheet = workbook.create_sheet(title)
    _append(sheet, list(headers))
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    for header in sheet[1]:
        header.fill, header.font = HEADER_FILL, HEADER_FONT
        header.alignment = Alignment(vertical="center", wrap_text=True)
    sheet.freeze_panes = "B2"
    _fit_to_page_width(sheet)
    return sheet


def _fit_to_page_width(sheet: Worksheet) -> None:
    """Print landscape, one page wide, so a printed or PDF copy stays readable."""
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    sheet.print_title_rows = "1:1"


def _finish(sheet: Worksheet, status_column: int | None = None) -> None:
    for row in sheet.iter_rows(min_row=2):
        for item in row:
            item.alignment = Alignment(vertical="top", wrap_text=True)
        if status_column is not None:
            status = row[status_column - 1]
            if color := FILLS.get(str(status.value)):
                status.fill = PatternFill("solid", fgColor=color)
                status.font = Font(bold=True)
    sheet.auto_filter.ref = sheet.dimensions


def _bullets(lines: Iterable[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)[:MAX_CELL]


def _playwright_rows(results: Results) -> list[tuple[str, str]]:
    if not results.playwright:
        return []
    return [(
        "Playwright",
        f"{PLAYWRIGHT_RESULTS_PATH}, browsers: {', '.join(results.playwright.browsers)}",
    )]  # fmt: skip


def _about(workbook: Workbook, results: Results, title: str, lines: Sequence[str]) -> None:
    sheet = workbook.active
    assert sheet is not None  # noqa: S101  (a new workbook always has an active sheet)
    sheet.title = "About"
    _fit_to_page_width(sheet)
    run = results.run
    rows = [
        (title, ""),
        ("", ""),
        ("Generated", f"do not edit: regenerate with `{regenerate_command(results)}`"),
        ("Source", f"{RESULTS_PATH}, run of {moment(run.started)}"),
        ("Commit", run.commit or "unknown"),
        ("System under test", f"{run.system_under_test} ({run.environment})"),
        *_playwright_rows(results),
        ("", ""),
        *((line, "") for line in lines),
    ]
    for row in rows:
        _append(sheet, list(row))
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.column_dimensions["A"].width = 24
    sheet.column_dimensions["B"].width = 90
    for cells in sheet.iter_rows(min_row=3, max_row=6 + len(_playwright_rows(results))):
        cells[0].font = Font(bold=True)
    legend_start = len(rows) - len(lines) + 1
    for cells in sheet.iter_rows(min_row=legend_start, max_row=sheet.max_row):
        cells[0].alignment = Alignment(wrap_text=True, vertical="top")
        sheet.merge_cells(f"A{cells[0].row}:B{cells[0].row}")


LEGEND = (
    "Pass: the test ran and every check held.",
    "Fail: a check did not hold; the application (or the test) is wrong.",
    "Blocked: the test could not be carried out (a precondition or the tear-down failed).",
    "Known defect: a strict expected failure documents a behaviour that is known to be wrong.",
    "Not run: skipped, with the reason given.",
)


def _by_tool(cases: Iterable[Case], tool: str) -> int:
    return sum(1 for case in cases if case.tool == tool)


def _case_row(case: Case, case_id: str, priorities: dict[str, str]) -> list[object]:
    priority = ", ".join(sorted({priorities[r] for r in case.requirements}))
    return [
        case_id, ", ".join(case.requirements), priority, case.title, case.area, case.type,
        _bullets(case.preconditions) or "None", case.parameters or "-", _bullets(case.steps)
        or "See the test (single action).", _bullets(case.expected), case.actual, case.verdict,
        case.duration_s, case.tool, case.node_id,
    ]  # fmt: skip


def write_test_cases(results: Results, path: Path) -> None:
    """One row per test case: requirement, preconditions, data, expected, actual and result."""
    workbook = Workbook()
    _about(workbook, results, "Test cases", ("Result values", *LEGEND))
    headers = [
        "Case ID", "Requirement", "Priority", "Title", "Area", "Type", "Preconditions",
        "Test data (parameters)", "Steps", "Expected result", "Actual result", "Result",
        "Duration (s)", "Framework", "Test (pytest node id, or Playwright spec:line [browser])",
    ]  # fmt: skip
    widths = [16, 14, 10, 42, 16, 14, 34, 22, 34, 44, 44, 13, 11, 18, 60]
    sheet = _sheet(workbook, "Test cases", headers, widths)
    priorities = {r.id: r.priority for r in results.requirements}
    ids = case_ids(results)
    for case in results.system_cases:
        _append(sheet, _case_row(case, ids[case.node_id], priorities))
    _finish(sheet, status_column=12)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def write_traceability(results: Results, path: Path) -> None:
    """Requirement coverage, and the requirement-to-test-case links in both directions."""
    workbook = Workbook()
    _about(
        workbook,
        results,
        "Requirements traceability matrix",
        (
            "Matrix: one row per requirement with its results and what is not verified.",
            "Requirement to tests / Test to requirement: the same links, sorted both ways.",
            "Priority comes from the risk rating (likelihood x impact, 1-9): 6 and above High, "
            "4-5 Medium, below 4 Low.",
            "Result values",
            *LEGEND,
        ),
    )
    entries = coverage_of(results)
    ids = case_ids(results)

    matrix = _sheet(
        workbook,
        "Matrix",
        [
            "Requirement", "Area", "Title", "Type", "Risk", "Priority", "Acceptance criterion",
            "Source", "Tests", "pytest", "Playwright (x browsers)", *VERDICTS, "Status",
            "Not verified (gap)",
        ],
        [14, 16, 44, 15, 6, 10, 50, 30, 7, 8, 12, 7, 7, 9, 14, 9, 14, 50],
    )  # fmt: skip
    for entry in entries:
        r = entry.requirement
        _append(matrix, [
            r.id, r.area, r.title, r.type, r.risk, r.priority, r.acceptance, r.source,
            len(entry.cases), _by_tool(entry.cases, SELENIUM), _by_tool(entry.cases, PLAYWRIGHT),
            *(entry.counts[v] for v in VERDICTS), entry.status, r.gap,
        ])  # fmt: skip
    _finish(matrix, status_column=17)

    by_requirement = _sheet(
        workbook,
        "Requirement to tests",
        ["Requirement", "Case ID", "Test case", "Result", "Framework", "Test (node id)"],
        [14, 16, 60, 13, 18, 70],
    )
    for entry in entries:
        for case in entry.cases:
            _append(by_requirement, [
                entry.requirement.id, ids[case.node_id], case.title, case.verdict, case.tool,
                case.node_id,
            ])  # fmt: skip
        if not entry.cases:
            _append(by_requirement, [entry.requirement.id, "-", "No test case", NOT_RUN, "-", "-"])
    _finish(by_requirement, status_column=4)

    by_case = _sheet(
        workbook,
        "Test to requirements",
        ["Case ID", "Test case", "Requirement(s)", "Result", "Framework", "Test (node id)"],
        [16, 60, 22, 13, 18, 70],
    )
    for case in results.system_cases:
        _append(by_case, [
            ids[case.node_id], case.title, ", ".join(case.requirements), case.verdict, case.tool,
            case.node_id,
        ])  # fmt: skip
    _finish(by_case, status_column=4)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
