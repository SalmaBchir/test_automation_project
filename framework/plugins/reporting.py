"""Pytest plugin: Allure reporting and failure diagnostics for browser tests.

Loaded through ``-p framework.plugins.reporting`` (see ``pyproject.toml``). It makes Allure the
single human-readable report and the JUnit XML file the single machine-readable one:

* ``reports/allure-results`` is filled by ``allure-pytest``; this plugin adds the run context
  (environment, executor, failure categories), a readable title and description per test, and, for
  every failed browser test, a screenshot, the browser console, the network log, a redacted DOM
  snapshot and the step log;
* ``reports/junit.xml`` is what CI dashboards and other tools read.

It is safe to use with pytest-xdist: workers only attach evidence to their own tests, and the
run-level files are written by the controller process only.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import os
import platform
import re
from collections.abc import Generator, Mapping, Sequence
from pathlib import Path
from typing import Any

import allure
import pytest
from selenium import __version__ as selenium_version
from selenium.webdriver.chromium.webdriver import ChromiumDriver
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import get_settings
from framework.console import recorder_for
from framework.redaction import redact_html, redact_network_entry

logger = logging.getLogger(__name__)

#: A test's browser. The ``driver`` fixture stores it on the test item so that evidence can be
#: captured even when the browser was requested lazily (as Gherkin steps do).
DRIVER_KEY = pytest.StashKey[WebDriver]()
ALLURE_RESULTS_DIRNAME = "allure-results"
JUNIT_FILENAME = "junit.xml"

#: Allure "categories": how failures are grouped on the report's Categories tab. ``failed`` means
#: an assertion did not hold (a product defect); ``broken`` means something else raised.
FAILURE_CATEGORIES: tuple[dict[str, Any], ...] = (
    {
        "name": "Infrastructure problems (browser, network, set-up)",
        "matchedStatuses": ["broken"],
        "messageRegex": ".*(SetupError|SystemUnderTestUnavailableError|ConnectionError"
        "|SessionNotCreatedException|InvalidSessionIdException|NoSuchWindowException).*",
    },
    {
        "name": "Timeouts: an expected page change never came (product defect or slow SUT)",
        "matchedStatuses": ["broken"],
        "messageRegex": ".*TimeoutException.*",
    },
    {"name": "Product defects (assertion failed)", "matchedStatuses": ["failed"]},
    {"name": "Test defects (test raised an unexpected error)", "matchedStatuses": ["broken"]},
    {"name": "Skipped tests", "matchedStatuses": ["skipped"]},
)

SUMMARY_OUTCOMES = ("passed", "failed", "error", "skipped", "xfailed", "xpassed", "rerun")
_EPICS = {
    "functional": "Functional",
    "non_functional": "Non-functional",
    "acceptance": "Acceptance (BDD)",
    "api": "API",
    "integration": "API + UI",
}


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


def summarise_docstring(docstring: str | None) -> str:
    """First paragraph of a docstring, flattened onto one line ("" when there is none)."""
    if not docstring:
        return ""
    return " ".join(docstring.strip().split("\n\n")[0].split())


GHERKIN_DOCSTRING = re.compile(r"^.*\.feature: ")


def describe_test(item: pytest.Item) -> str:
    """Description of a collected test: its docstring.

    pytest-bdd gives every Gherkin scenario the docstring ``<feature file>: <scenario name>``;
    only the scenario name is kept.
    """
    function = getattr(item, "function", None)
    # ``None.__doc__`` is NoneType's own docstring, so a missing function must be handled first.
    docstring = function.__doc__ if function is not None else None
    return summarise_docstring(GHERKIN_DOCSTRING.sub("", docstring or ""))


def epic_of(nodeid: str) -> str:
    """Allure epic of a test: its family (functional, non-functional, acceptance)."""
    for part in Path(nodeid.split("::", 1)[0]).parts:
        if part in _EPICS:
            return _EPICS[part]
    return "Other"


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


def _as_json(data: object) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)


def attach_evidence(driver: WebDriver, step_log: str) -> None:
    """Attach what is needed to diagnose a failed browser test to the Allure result.

    Every source is optional and isolated: one that cannot be read is logged and skipped, so
    gathering evidence never hides the failure itself.
    """
    try:
        allure.attach(driver.get_screenshot_as_png(), "Screenshot", allure.attachment_type.PNG)
    except Exception:
        logger.exception("Could not capture a screenshot")
    recorder = recorder_for(driver)
    if recorder is not None and recorder.entries:
        console = [dataclasses.asdict(entry) for entry in recorder.entries]
        allure.attach(_as_json(console), "Browser console", allure.attachment_type.JSON)
    if isinstance(driver, ChromiumDriver):
        try:
            requests = parse_network_log(driver.get_log("performance"))  # type: ignore[no-untyped-call]
            allure.attach(_as_json(requests), "Network log", allure.attachment_type.JSON)
        except Exception:
            logger.exception("Could not capture network logs")
    try:
        allure.attach(redact_html(driver.page_source), "DOM snapshot", allure.attachment_type.HTML)
    except Exception:
        logger.exception("Could not capture the page source")
    if step_log:
        allure.attach(step_log, "Step log", allure.attachment_type.TEXT)


def environment_properties() -> dict[str, str]:
    """What the report's Environment widget shows about the run."""
    settings = get_settings()
    return {
        "System under test": settings.sut_name,
        "Base URL": settings.base_url,
        "Environment": settings.environment,
        "Headless": str(settings.headless),
        "Remote WebDriver": settings.remote_url or "no (local browser)",
        "Python": platform.python_version(),
        "Selenium": selenium_version,
        "pytest": pytest.__version__,
        "Platform": platform.platform(),
    }


def ci_run_url(env: Mapping[str, str]) -> str:
    """URL of the running GitHub Actions workflow run, or "" outside CI."""
    if env.get("GITHUB_ACTIONS") != "true":
        return ""
    server = env.get("GITHUB_SERVER_URL", "https://github.com")
    repository, run_id = env.get("GITHUB_REPOSITORY", ""), env.get("GITHUB_RUN_ID", "")
    return f"{server}/{repository}/actions/runs/{run_id}"


def executor_info(env: Mapping[str, str]) -> dict[str, str] | None:
    """Allure "executor" block describing the GitHub Actions run, or ``None`` outside CI."""
    run_url = ci_run_url(env)
    if not run_url:
        return None
    return {
        "name": "GitHub Actions",
        "type": "github",
        "buildName": f"{env.get('GITHUB_WORKFLOW', 'CI')} #{env.get('GITHUB_RUN_NUMBER', '?')}",
        "buildOrder": env.get("GITHUB_RUN_NUMBER", "0"),
        "buildUrl": run_url,
        "reportName": get_settings().report_title,
    }


def write_run_context(results_dir: Path, env: Mapping[str, str]) -> None:
    """Write the files Allure reads next to the results: environment, categories, executor."""
    results_dir.mkdir(parents=True, exist_ok=True)
    properties = "\n".join(
        f"{key.replace(' ', '_')}={value}" for key, value in environment_properties().items()
    )
    (results_dir / "environment.properties").write_text(properties + "\n", encoding="utf-8")
    (results_dir / "categories.json").write_text(_as_json(FAILURE_CATEGORIES), encoding="utf-8")
    executor = executor_info(env)
    if executor is not None:
        (results_dir / "executor.json").write_text(_as_json(executor), encoding="utf-8")


def _is_worker(config: pytest.Config) -> bool:
    """True inside a pytest-xdist worker process (the controller has no ``workerinput``)."""
    return hasattr(config, "workerinput")


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Default the Allure and JUnit outputs into the reports directory (run before they read it)."""
    reports_dir = get_settings().reports_dir
    reports_dir.mkdir(parents=True, exist_ok=True)
    if not config.getoption("allure_report_dir", default=None):
        config.option.allure_report_dir = str(reports_dir / ALLURE_RESULTS_DIRNAME)
        config.option.clean_alluredir = True
    if not config.getoption("xmlpath", default=None):
        config.option.xmlpath = str(reports_dir / JUNIT_FILENAME)
    if _is_worker(config):
        # allure-pytest would empty the directory again in every pytest-xdist worker, wiping the
        # results the other workers have already written: only the controller may clean it.
        config.option.clean_alluredir = False


def readable_id(param_id: str) -> str:
    """Undo pytest's ASCII escaping of the non-ASCII characters of a parameter id."""
    try:
        return param_id.encode("latin-1", "backslashreplace").decode("unicode-escape")
    except (UnicodeError, ValueError):
        return param_id


def title_for(item: pytest.Item) -> str:
    """Readable Allure title: the first sentence of the description, plus the parameter id."""
    sentence = describe_test(item).split(". ")[0].rstrip(".")
    if not sentence:
        return item.name
    callspec = getattr(item, "callspec", None)
    return f"{sentence} [{readable_id(callspec.id)}]" if callspec is not None else sentence


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Group the test under its family (epic) in the Allure report."""
    allure.dynamic.epic(epic_of(item.nodeid))  # type: ignore[no-untyped-call]


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_call(item: pytest.Item) -> None:
    """Replace the function name by a readable title.

    Not done in setup: allure-pytest sets the name again once the setup phase is over. The
    description needs no help, it is the test's docstring.
    """
    allure.dynamic.title(title_for(item))  # type: ignore[no-untyped-call]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item,
    call: pytest.CallInfo[None],  # noqa: ARG001 - part of the hook signature
) -> Generator[None, Any, None]:
    """Attach the diagnostics of a failed browser test to its Allure result."""
    outcome = yield
    report: pytest.TestReport = outcome.get_result()
    driver = item.stash.get(DRIVER_KEY, None)
    if report.failed and report.when in {"setup", "call"} and driver is not None:
        attach_evidence(driver, report.caplog)


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Write the run context next to the Allure results (controller process only)."""
    config = session.config
    results_dir = config.getoption("allure_report_dir", default=None)
    if results_dir and not _is_worker(config) and not config.option.collectonly:
        write_run_context(Path(results_dir), os.environ)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    """Point to the reports, and write a Markdown summary when running in GitHub Actions."""
    config = terminalreporter.config
    results_dir = config.getoption("allure_report_dir", default=None)
    if results_dir:
        terminalreporter.write_line(f"Allure results: {results_dir} (see README: Reports)")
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
