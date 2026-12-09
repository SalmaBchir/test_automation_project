"""The Markdown documents: execution report and completion (summary) report."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from tools.test_management.analysis import (
    PRIORITIES,
    Coverage,
    Summary,
    case_ids,
    coverage_of,
    summarise,
)
from tools.test_management.model import (
    BLOCKED,
    FAIL,
    KNOWN_DEFECT,
    NOT_RUN,
    PASS,
    REQUIREMENT_STATUSES,
    VERDICTS,
    Case,
    Results,
    count_verdicts,
)

PLAYWRIGHT_RESULTS_PATH = "playwright/test-results/results.json"
RESULTS_PATH = "reports/results.json"
REGENERATE = "python -m tools.test_management"


def cell(text: object) -> str:
    """Make text safe inside a table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def table(headers: Sequence[str], rows: Iterable[Sequence[object]], align: str = "") -> str:
    """A GitHub-flavoured Markdown table; ``align`` is one of l/c/r per column (default left)."""
    marks = {"c": ":-:", "r": "--:"}
    rule = [marks.get(align[i] if i < len(align) else "l", "---") for i in range(len(headers))]
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(rule) + "|",
        *("| " + " | ".join(cell(value) for value in row) + " |" for row in rows),
    ]
    return "\n".join(lines)


def duration(seconds: float) -> str:
    """``95.4`` -> ``1 min 35 s``."""
    if seconds < 60:  # noqa: PLR2004
        return f"{seconds:.1f} s"
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s"


def moment(iso: str) -> str:
    """``2026-12-09T19:55:29+00:00`` -> ``2026-12-09 19:55 UTC``."""
    return iso[:16].replace("T", " ") + " UTC" if iso.endswith("+00:00") else iso


def regenerate_command(results: Results) -> str:
    """The command that rebuilds the documents from these results."""
    return f"{REGENERATE} --playwright" if results.playwright else REGENERATE


def banner(results: Results) -> str:
    """The notice at the top of every generated file."""
    run = results.run
    commit = f"`{run.commit[:7]}`" if run.commit else "unknown commit"
    origin = f" ([CI run]({run.ci_run_url}))" if run.ci_run_url else ""
    playwright = (
        f" and `{PLAYWRIGHT_RESULTS_PATH}` ({', '.join(results.playwright.browsers)})"
        if results.playwright
        else ""
    )
    return (
        f"> **Generated file, do not edit.** Source: `{RESULTS_PATH}`{playwright} of the run of "
        f"{moment(run.started)} on {commit}{origin}. Regenerate with "
        f"`{regenerate_command(results)}`."
    )


def _run_table(results: Results) -> str:
    run = results.run
    rows = [
        ("System under test", f"{run.system_under_test} ({run.base_url})"),
        ("Environment", run.environment),
        ("Commit", f"`{run.commit}`" if run.commit else "unknown"),
        ("Started", moment(run.started)),
        ("Duration", duration(run.duration_s)),
        ("Command", f"`pytest {run.command}`"),
        ("Deselected tests", run.deselected),
        ("Tools", f"Python {run.python}, Selenium {run.selenium}, pytest {run.pytest}"),
        ("Platform", run.platform),
    ]
    if results.playwright:
        rows.append((
            "Playwright run",
            f"{moment(results.playwright.started)}, {duration(results.playwright.duration_s)}, "
            f"browsers: {', '.join(results.playwright.browsers)}",
        ))  # fmt: skip
    return table(["Item", "Value"], rows)


def _tool_table(cases: Sequence[Case]) -> str:
    """Results per framework (and per browser for Playwright)."""
    groups: dict[str, list[Case]] = {}
    for case in cases:
        label = f"{case.tool} ({case.browser})" if case.browser else case.tool
        groups.setdefault(label, []).append(case)
    rows = [
        [label, len(group), *(count_verdicts(tuple(group))[verdict] for verdict in VERDICTS)]
        for label, group in sorted(groups.items())
    ]
    return table(["Framework", "Tests", *VERDICTS], rows, "lrrrrrr")


def _verdict_table(counts: Mapping[str, int], total: int) -> str:
    rows = [
        (verdict, counts[verdict], f"{100 * counts[verdict] / total:.1f} %" if total else "-")
        for verdict in VERDICTS
    ]
    return table(["Result", "Tests", "Share"], rows, "lrr")


def _link(case: Case, ids: dict[str, str]) -> str:
    return f"`{ids.get(case.node_id, '')}` `{case.node_id}`"


def _requirement_rows(entries: tuple[Coverage, ...]) -> list[list[object]]:
    return [
        [
            e.requirement.id, e.requirement.title, e.requirement.priority, len(e.cases),
            e.counts[PASS], e.counts[FAIL], e.counts[BLOCKED], e.counts[KNOWN_DEFECT],
            e.counts[NOT_RUN], f"**{e.status}**" if e.status != "Passed" else e.status,
        ]
        for e in entries
    ]  # fmt: skip


REQUIREMENT_HEADERS = [
    "Requirement", "Title", "Priority", "Tests", "Pass", "Fail", "Blocked", "Known defect",
    "Not run", "Status",
]  # fmt: skip


def _problem_section(cases: Sequence[Case], ids: dict[str, str], verdict: str, title: str) -> str:
    chosen = [case for case in cases if case.verdict == verdict]
    if not chosen:
        return f"### {title}\n\nNone."
    rows = [(_link(case, ids), ", ".join(case.requirements), case.actual) for case in chosen]
    return f"### {title}\n\n" + table(["Test", "Requirement", "Actual result"], rows)


def execution_report(results: Results) -> str:
    """Per-requirement results of one run, with every failure, blocked and skipped test."""
    summary = summarise(results)
    entries = coverage_of(results)
    ids = case_ids(results)
    cases = results.system_cases
    total = len(cases)
    by_priority = [
        [priority, *(summary.by_priority[priority][status] for status in REQUIREMENT_STATUSES)]
        for priority in PRIORITIES
    ]
    slowest = sorted(cases, key=lambda case: case.duration_s, reverse=True)[:5]
    parts = [
        "# Test execution report",
        banner(results),
        "## 1. Run\n\n" + _run_table(results),
        f"## 2. Results\n\n{total} test cases linked to {len(entries)} requirements, "
        f"{summary.executed} executed, pass rate **{summary.pass_rate} %** of the executed "
        f"tests.\n\n"
        + _verdict_table(summary.verdicts, total)
        + "\n\nBy framework (a Playwright test counts once per browser):\n\n"
        + _tool_table(cases),
        "## 3. Results by requirement\n\n"
        + table(REQUIREMENT_HEADERS, _requirement_rows(entries), "lllrrrrrrl"),
        "## 4. Results by priority\n\nNumber of requirements per status "
        "(priority comes from the risk rating, see the [test plan](test-plan.md)).\n\n"
        + table(["Priority", *REQUIREMENT_STATUSES], by_priority, "lrrrrr"),
        "## 5. Anomalies\n\n"
        + _problem_section(cases, ids, FAIL, "Failed tests")
        + "\n\n"
        + _problem_section(cases, ids, BLOCKED, "Blocked tests (precondition or tear-down error)")
        + "\n\n"
        + _problem_section(cases, ids, KNOWN_DEFECT, "Known defects (strict expected failures)")
        + "\n\n"
        + _problem_section(cases, ids, NOT_RUN, "Tests not run"),
        "## 6. Stability and speed\n\n"
        f"Tests re-run after a driver-level error: **{summary.reruns}**. "
        f"Framework unit tests: {summary.framework_verdicts[PASS]} passed, "
        f"{summary.framework_verdicts[FAIL] + summary.framework_verdicts[BLOCKED]} not passing.\n\n"
        "Slowest test cases:\n\n"
        + table(
            ["Test", "Duration"],
            [(_link(case, ids), duration(case.duration_s)) for case in slowest],
            "lr",
        ),
    ]
    return "\n\n".join(parts) + "\n"


def _criteria_table(summary: Summary) -> str:
    rows = [
        (criterion.text, "met" if criterion.met else "**NOT MET**", criterion.evidence)
        for criterion in summary.criteria
    ]
    return table(["Exit criterion", "Result", "Evidence"], rows)


def _deviations(results: Results) -> str:
    run = results.run
    skipped = [case for case in results.cases if case.verdict == NOT_RUN]
    lines = []
    if run.deselected:
        lines.append(f"- {run.deselected} tests were deselected by the command line.")
    lines.extend(
        f"- `{case.node_id}` was skipped: {case.reason or 'no reason recorded'}."
        for case in skipped
    )
    if run.exit_status not in {0, 1}:
        lines.append(f"- pytest ended abnormally (exit status {run.exit_status}).")
    return "\n".join(lines) or "None: every collected test was run."


def summary_report(results: Results) -> str:
    """Test completion report: outcome, exit criteria, known defects and residual risks."""
    summary = summarise(results)
    entries = coverage_of(results)
    ids = case_ids(results)
    total = len(results.system_cases)
    verdict = "met" if summary.exit_criteria_met else "**not met**"
    defects = [case for case in results.system_cases if case.verdict == KNOWN_DEFECT]
    gaps = [(e.requirement, e.status) for e in entries if e.requirement.gap]
    known = (
        table(
            ["Test", "Requirement", "Known defect"],
            [(_link(c, ids), ", ".join(c.requirements), c.reason) for c in defects],
        )
        if defects
        else "None."
    )
    risks = (
        table(
            ["Requirement", "Priority", "Not verified, or verified only in part"],
            [(r.id, r.priority, r.gap) for r, _ in gaps],
        )
        if gaps
        else "None recorded."
    )
    matrix = [
        [e.requirement.id, e.requirement.title, e.requirement.priority, len(e.cases), e.status]
        for e in entries
    ]
    parts = [
        "# Test summary (completion report)",
        banner(results),
        "## 1. Summary\n\n"
        f"{total} test cases verify {len(entries)} requirements: **{summary.verdicts[PASS]} "
        f"passed**, {summary.verdicts[FAIL]} failed, {summary.verdicts[BLOCKED]} blocked, "
        f"{summary.verdicts[KNOWN_DEFECT]} known defect, {summary.verdicts[NOT_RUN]} not run. "
        f"The exit criteria of the [test plan](test-plan.md) are {verdict}.\n\n"
        + _run_table(results),
        "## 2. Exit criteria\n\n" + _criteria_table(summary),
        "## 3. Results\n\n"
        + _verdict_table(summary.verdicts, total)
        + "\n\nDetails per requirement, failures and timings: "
        "[test-execution-report.md](test-execution-report.md).",
        "## 4. Traceability: requirement to test cases\n\n"
        + table(["Requirement", "Title", "Priority", "Tests", "Status"], matrix, "lllrl")
        + "\n\nThe full matrix, with every test case, is in "
        "[requirements-traceability.xlsx](requirements-traceability.xlsx).",
        "## 5. Deviations from the test plan\n\n" + _deviations(results),
        "## 6. Known defects\n\n" + known,
        "## 7. Residual risks\n\n" + risks,
    ]
    return "\n\n".join(parts) + "\n"
