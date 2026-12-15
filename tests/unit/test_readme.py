"""The front page (README.md) tells the truth: its figures, links and badges match the repository.

A showcase README is read first and checked last. The figures it quotes come from committed files
(test summary, accessibility report, performance results); this test reads them again and fails
when the page and the files disagree, so the page cannot go stale unnoticed.
"""

from __future__ import annotations

import re
import statistics
from pathlib import Path

import pytest

from demo_app import ALL_DEFECTS
from tools import defect_detection
from tools.performance import profiles, report
from tools.performance.jtl import ALL_REQUESTS

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / "README.md").read_text(encoding="utf-8")
DOCS = ROOT / "docs"


def _results_table() -> dict[str, str]:
    """The rows of the Results table of the README, by area (bold markers removed)."""
    section = README.split("## Results", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and cells[0].startswith("**"):
            rows[cells[0].strip("*")] = cells[2]
    return rows


def _rows_without_markup() -> dict[str, str]:
    return {area: result.replace("**", "") for area, result in _results_table().items()}


def _slug(heading: str) -> str:
    """The anchor GitHub gives to a heading."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def _anchors(markdown: Path) -> set[str]:
    return {
        _slug(line.lstrip("#"))
        for line in markdown.read_text(encoding="utf-8").splitlines()
        if re.match(r"#{1,6} ", line)
    }


def test_the_page_has_the_four_results_of_the_campaigns() -> None:
    assert set(_results_table()) == {
        "Automated tests",
        "Do the tests catch bugs?",
        "Accessibility",
        "Performance",
    }


def test_the_page_says_the_results_come_from_the_demo_app_and_not_from_rapidocrm() -> None:
    top = README.split("## Results", 1)[0]
    assert "comes from the bundled **demo app**" in top
    assert "not RapidoCRM" in top


def test_the_automated_test_figures_are_those_of_the_test_summary() -> None:
    summary = (DOCS / "test-management" / "test-summary.md").read_text(encoding="utf-8")
    found = re.search(
        r"(\d+) test cases verify (\d+) requirements: \*\*(\d+) passed\*\*, (\d+) failed, "
        r"(\d+) blocked, (\d+) known defect, (\d+) not run",
        summary,
    )
    assert found, "the first sentence of the test summary changed"
    total, requirements, passed, failed, blocked, known, not_run = found.groups()
    row = _results_table()["Automated tests"]
    assert (
        f"**{total} test cases: {passed} passed**, {failed} failed, {blocked} blocked, "
        f"{known} known defect, {not_run} not run"
    ) in row
    assert f"one of {requirements} requirements" in README


def test_the_check_the_figures_table_adds_up_to_the_test_summary() -> None:
    """The counts of the "Check the figures" table are the frameworks of the execution report."""
    report = (DOCS / "test-management" / "test-execution-report.md").read_text(encoding="utf-8")
    frameworks = {
        cells[0]: int(cells[1])
        for line in report.split("By framework", 1)[1].splitlines()
        if line.startswith("| ")
        and (cells := [c.strip() for c in line.strip("|").split("|")])
        and cells[1].isdigit()
    }
    pytest_cases = frameworks["Selenium + pytest"]
    playwright_cases = frameworks["Playwright (api)"] + frameworks["Playwright (chromium)"]
    section = README.split("### Check the figures", 1)[1].split("\n## ", 1)[0]
    assert f"**{pytest_cases}** Selenium and API cases" in section
    assert f"`{pytest_cases} tests collected`" in section
    assert f"**{playwright_cases}** Playwright cases" in section
    assert f"`Total: {playwright_cases} tests`" in section
    assert f"The {pytest_cases + playwright_cases} test cases" in section


def test_the_defect_figure_is_the_number_of_defects_the_suite_can_detect() -> None:
    count = len(ALL_DEFECTS)
    assert len(defect_detection.DETECTORS) == count
    assert f"**{count} of {count} caught**" in _results_table()["Do the tests catch bugs?"]
    assert f"{count} defects switched on" in README


def test_the_accessibility_figures_are_those_of_its_report() -> None:
    report_text = (DOCS / "accessibility" / "final-report.md").read_text(encoding="utf-8")

    def cell(label: str) -> int:
        found = re.search(rf"^\| {re.escape(label)} \| (\d+) \|", report_text, re.MULTILINE)
        assert found, label
        return int(found.group(1))

    defects = cell("Major") + cell("Minor") + cell("Critical")
    axe = re.search(
        r"reported only (\d+) of them",
        (DOCS / "accessibility" / "README.md").read_text(encoding="utf-8"),
    )
    assert axe, "the accessibility README no longer says how many defects axe-core found"
    row = _rows_without_markup()["Accessibility"]
    assert f"{cell('Passed')} passed, {cell('Failed')} failed, {cell('Blocked')} blocked" in row
    assert f"{cell('Not tested')} not tested" in row
    assert f"{defects} defects ({cell('Major')} major, {cell('Minor')} minor)" in row
    assert f"{defects - int(axe.group(1))} of them not found by axe-core" in row
    assert f"{cell('Total')} manual test cases" in README


def test_the_performance_figures_are_those_of_the_campaign() -> None:
    figures = report.read_figures(DOCS / "performance" / "results")
    everything = [m for m in figures.measures if m["scope"] == "all"]
    requests = sum(int(m["samples"]) for m in everything)
    errors = sum(int(m["errors"]) for m in everything)
    row = _rows_without_markup()["Performance"]
    assert f"{report._ms(requests)} requests, {errors} errors" in row

    by_profile = {
        name: [m for m in everything if m["profile"] == name]
        for name in {m["profile"] for m in everything}
    }
    normal = [
        statistics.median(float(m["p95_ms"]) for m in by_profile[name])
        for name in by_profile
        if report._kind(figures, name) in {"baseline", "load"}
    ]
    assert f"{min(normal):.0f}-{max(normal):.0f} ms up to" in row
    assert f"limit {profiles.MAX_P95_MS:.0f} ms" in row
    saturation = statistics.median(
        float(m["throughput_per_s"]) for m in by_profile["stress-300"] if m["label"] == ALL_REQUESTS
    )
    assert f"about {round(saturation, -1):.0f} requests/s" in row
    final_report = (DOCS / "performance" / "final-report.md").read_text(encoding="utf-8")
    assert "between 150 and 200 virtual users" in final_report
    assert "between 150 and 200 users" in row


def test_every_badge_points_to_a_workflow_that_exists() -> None:
    badges = re.findall(r"actions/workflows/([\w.-]+\.yml)/badge\.svg", README)
    assert len(badges) >= 4
    for workflow in badges:
        assert (ROOT / ".github" / "workflows" / workflow).is_file(), workflow


def test_the_architecture_diagram_is_a_mermaid_block_with_the_main_parts() -> None:
    block = re.search(r"```mermaid\n(.*?)```", README, re.DOTALL)
    assert block, "no Mermaid diagram"
    diagram = block.group(1)
    assert diagram.startswith("flowchart")
    for part in ("Selenium", "Playwright", "API tests", "Demo app", "JMeter", "GitHub Actions"):
        assert part in diagram, part


def _relative_links() -> list[tuple[str, str]]:
    links = []
    for target in re.findall(r"\]\(([^)\s]+)\)", README):
        if re.match(r"[a-z]+://|mailto:", target):
            continue
        path, _, anchor = target.partition("#")
        links.append((path, anchor))
    return links


@pytest.mark.parametrize(("path", "anchor"), _relative_links())
def test_every_relative_link_of_the_page_leads_somewhere(path: str, anchor: str) -> None:
    target = ROOT / path if path else ROOT / "README.md"
    assert target.exists(), f"{path or 'README.md'} does not exist"
    if anchor and target.suffix == ".md":
        assert anchor in _anchors(target), f"{path}#{anchor}: no such heading"


def test_the_release_notes_repeat_the_results_of_the_page() -> None:
    notes = (DOCS / "release-notes" / "v1.0.0.md").read_text(encoding="utf-8").replace("**", "")
    for area, result in _rows_without_markup().items():
        assert result in notes, f"the release notes no longer give the result of: {area}"
    assert "not from RapidoCRM" in notes


BLOB = "https://github.com/SalmaBchir/test_automation_project/blob/master/"


def _notes() -> str:
    return (DOCS / "release-notes" / "v1.0.0.md").read_text(encoding="utf-8")


def _notes_links() -> list[tuple[str, str]]:
    found = re.findall(r"\]\(" + re.escape(BLOB) + r"([^)\s#]+)(?:#([^)\s]+))?\)", _notes())
    return sorted(set(found))


def test_the_release_notes_only_use_absolute_links() -> None:
    """The notes are pasted into the release page, where a relative link would not resolve."""
    assert not re.findall(r"\]\((?![a-z]+://|mailto:)", _notes())


@pytest.mark.parametrize(("target", "anchor"), _notes_links())
def test_the_links_of_the_release_notes_lead_somewhere(target: str, anchor: str) -> None:
    path = ROOT / target
    assert path.exists(), target
    if anchor:
        assert anchor in _anchors(path), f"{target}#{anchor}: no such heading"
