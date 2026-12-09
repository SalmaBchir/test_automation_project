"""Pytest plugin: HTML report customisation and diagnostics for failed browser tests.

Loaded through ``-p utils.reporting`` (see ``pyproject.toml``). For every failed test it stores a
screenshot, the step log and the network log (secrets redacted) under ``reports/`` and links
them from the HTML report. It is safe to use with pytest-xdist: no shared mutable state.
"""

from __future__ import annotations

import base64
import html
import json
import logging
import re
from collections.abc import Generator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from selenium.webdriver.chromium.webdriver import ChromiumDriver
from selenium.webdriver.remote.webdriver import WebDriver

from utils.config import get_settings
from utils.redaction import redact_network_entry

logger = logging.getLogger(__name__)


def artifact_name(nodeid: str) -> str:
    """Filesystem-safe name derived from a test node ID (keeps parametrized cases apart)."""
    test_part = nodeid.split("::", 1)[-1]
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", test_part).strip("_")[:120]


def describe(docstring: str | None) -> str:
    """First paragraph of a test docstring, flattened and HTML-escaped for the report."""
    if not docstring:
        return "No description"
    first_paragraph = docstring.strip().split("\n\n")[0]
    return html.escape(" ".join(first_paragraph.split()))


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
    from pytest_html import extras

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
    if report.caplog:
        write("test_steps_logs", "log", report.caplog)
    return found


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, Any, None]:
    outcome = yield
    report: pytest.TestReport = outcome.get_result()
    report.description = describe(getattr(item, "function", None).__doc__)  # type: ignore[attr-defined]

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
    """Runs before pytest-html reads its options, so the report path can be defaulted here."""
    settings = get_settings()
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    if not config.getoption("htmlpath", default=None):
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        config.option.htmlpath = str(settings.reports_dir / f"report_{stamp}.html")
    config.option.self_contained_html = True


def pytest_metadata(metadata: dict[str, Any]) -> None:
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


def pytest_html_report_title(report: Any) -> None:
    report.title = get_settings().report_title


def pytest_html_results_table_header(cells: list[str]) -> None:
    cells.insert(2, "<th>Module</th>")
    cells.insert(3, "<th>Description</th>")


def pytest_html_results_table_row(report: pytest.TestReport, cells: list[str]) -> None:
    module = Path(report.nodeid.split("::", 1)[0]).parent.name
    cells.insert(2, f"<td>{html.escape(module)}</td>")
    cells.insert(3, f"<td>{getattr(report, 'description', '')}</td>")
