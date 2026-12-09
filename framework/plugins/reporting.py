"""Pytest plugin: HTML report customisation and diagnostics for failed browser tests.

Loaded through ``-p framework.plugins.reporting`` (see ``pyproject.toml``). For every failed
test it stores a screenshot, the step log and the network log (secrets redacted) under
``reports/`` and links them from the HTML report. It is safe to use with pytest-xdist: no shared
mutable state.
"""

from __future__ import annotations

import base64
import dataclasses
import html
import json
import logging
import os
import re
from collections.abc import Generator, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

import pytest
from pytest_html import extras
from selenium.webdriver.chromium.webdriver import ChromiumDriver
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import get_settings
from framework.console import recorder_for
from framework.redaction import redact_html, redact_network_entry

logger = logging.getLogger(__name__)


def artifact_name(nodeid: str) -> str:
    """Filesystem-safe name derived from a test node ID (keeps parametrized cases apart)."""
    test_part = nodeid.split("::", 1)[-1]
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", test_part).strip("_")[:120]


SUMMARY_OUTCOMES = ("passed", "failed", "error", "skipped", "xfailed", "xpassed", "rerun")


def build_summary(
    title: str, counts: Mapping[str, int], failures: Sequence[tuple[str, str]]
) -> str:
    """Markdown overview of a run, shown on the page of a GitHub Actions job."""
    lines = [f"### {title}", "", "| Outcome | Tests |", "|---|---:|"]
    lines += [f"| {outcome} | {counts.get(outcome, 0)} |" for outcome in SUMMARY_OUTCOMES]
    if failures:
        lines += ["", "**Failures**", "", "| Test | Reason |", "|---|---|"]
        lines += [f"| `{nodeid}` | {reason.replace('|', '/')} |" for nodeid, reason in failures]
    return "\n".join(lines) + "\n"


def describe(docstring: str | None) -> str:
    """First paragraph of a test docstring, flattened and HTML-escaped for the report."""
    if not docstring:
        return "No description"
    first_paragraph = docstring.strip().split("\n\n")[0]
    return html.escape(" ".join(first_paragraph.split()))


def describe_test(item: pytest.Item) -> str:
    """Report description of a collected test: its docstring, or a placeholder."""
    function = getattr(item, "function", None)
    # ``None.__doc__`` is NoneType's own docstring, so a missing function must be handled first.
    docstring = function.__doc__ if function is not None else None
    scenario = getattr(function, "__scenario__", None)  # set by pytest-bdd on Gherkin scenarios
    return describe(docstring or getattr(scenario, "name", None))


def parse_network_log(performance_log: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Condense Chrome performance-log entries into one record per request."""
    requests: dict[str, dict[str, Any]] = {}
    for entry in performance_log:
        try:
            message = json.loads(entry["message"]).get("message", {})
        except (KeyError, ValueError):
            continue
        params = message.get("params", {})
        request_id = params.get("requestId")
        if message.get("method") == "Network.requestWillBeSent":
            request = params.get("request", {})
            requests[request_id] = {
                "url": request.get("url"),
                "method": request.get("method"),
                "request_headers": request.get("headers"),
                "postData": request.get("postData", ""),
            }
        elif message.get("method") == "Network.responseReceived" and request_id in requests:
            response = params.get("response", {})
            requests[request_id].update(
                status=response.get("status"),
                response_headers=response.get("headers"),
                mimeType=response.get("mimeType"),
            )
    return [redact_network_entry(entry) for entry in requests.values()]


def _save_artifacts(
    driver: WebDriver, report: pytest.TestReport, directory: Path, name: str
) -> list[dict[str, Any]]:
    """Write diagnostics next to the report and return pytest-html extras linking to them."""
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    stem = f"{name}_{stamp}"
    found: list[dict[str, Any]] = []

    def write(kind: str, suffix: str, content: bytes | str) -> Path:
        target = directory / kind / f"{stem}.{suffix}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
        found.append(extras.url(f"{kind}/{target.name}", name=kind.replace("_", " ")))
        return target

    try:
        png = driver.get_screenshot_as_png()
        write("screenshots", "png", png)
        found.append(extras.image(base64.b64encode(png).decode("ascii"), mime_type="image/png"))
    except Exception:
        logger.exception("Could not capture a screenshot")
    if isinstance(driver, ChromiumDriver):
        try:
            entries = parse_network_log(driver.get_log("performance"))  # type: ignore[no-untyped-call]
            write("network_logs", "json", json.dumps(entries, indent=2, ensure_ascii=False))
        except Exception:
            logger.exception("Could not capture network logs")
    recorder = recorder_for(driver)
    if recorder is not None and recorder.entries:
        console = [dataclasses.asdict(entry) for entry in recorder.entries]
        write("console_logs", "json", json.dumps(console, indent=2, ensure_ascii=False))
    try:
        write("dom_snapshots", "html", redact_html(driver.page_source))
    except Exception:
        logger.exception("Could not capture the page source")
    if report.caplog:
        write("test_steps_logs", "log", report.caplog)
    return found


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item,
    call: pytest.CallInfo[None],  # noqa: ARG001 - part of the hook signature
) -> Generator[None, Any, None]:
    """Attach a description to every test report and, on failure, the diagnostics."""
    outcome = yield
    report: pytest.TestReport = outcome.get_result()
    report.description = describe_test(item)  # type: ignore[attr-defined]

    driver = getattr(item, "funcargs", {}).get("driver")
    if report.failed and report.when in {"setup", "call"} and driver is not None:
        report.extras = [  # type: ignore[attr-defined]
            *getattr(report, "extras", []),
            *_save_artifacts(
                driver, report, get_settings().reports_dir, artifact_name(item.nodeid)
            ),
        ]


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Run before pytest-html reads its options, so the report path can be defaulted here."""
    settings = get_settings()
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    if not config.getoption("htmlpath", default=None):
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        config.option.htmlpath = str(settings.reports_dir / f"report_{stamp}.html")
    config.option.self_contained_html = True


def pytest_metadata(metadata: dict[str, Any]) -> None:
    """Show the system under test and the environment in the report's metadata."""
    settings = get_settings()
    metadata.pop("Packages", None)
    metadata.update(
        {
            "System under test": settings.sut_name,
            "Base URL": settings.base_url,
            "Environment": settings.environment,
            "Headless": settings.headless,
        }
    )


class _HasTitle(Protocol):
    title: str


def pytest_html_report_title(report: _HasTitle) -> None:
    """Give the HTML report a title naming the system under test and the environment."""
    report.title = get_settings().report_title


def pytest_html_results_table_header(cells: list[str]) -> None:
    """Add the Module and Description columns to the results table."""
    cells.insert(2, "<th>Module</th>")
    cells.insert(3, "<th>Description</th>")


def pytest_html_results_table_row(report: pytest.TestReport, cells: list[str]) -> None:
    """Fill the Module and Description cells of a result row."""
    module = Path(report.nodeid.split("::", 1)[0]).parent.name
    cells.insert(2, f"<td>{html.escape(module)}</td>")
    cells.insert(3, f"<td>{getattr(report, 'description', '')}</td>")


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    """Write a Markdown summary to ``$GITHUB_STEP_SUMMARY`` when running in GitHub Actions."""
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return
    stats = terminalreporter.stats
    counts = {outcome: len(stats.get(outcome, [])) for outcome in SUMMARY_OUTCOMES}
    failures = [
        (report.nodeid, (report.longreprtext.strip().splitlines() or [""])[-1][:200])
        for report in (*stats.get("failed", []), *stats.get("error", []))
    ]
    title = os.environ.get("GITHUB_JOB", "tests")
    with Path(target).open("a", encoding="utf-8") as summary:
        summary.write(build_summary(title, counts, failures))
