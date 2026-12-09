"""Pytest plugin: write ``reports/results.json``, the structured log of a run.

Loaded through ``-p framework.plugins.results_log``. The log holds, for every test, its outcome,
duration, requirements, preconditions, Gherkin steps and failure message, plus the requirements
catalogue and the run context (commit, environment, selection). It is the single input of
``python -m tools.test_management``, which turns it into the test cases sheet, the traceability
matrix, the execution report and the completion report: those documents therefore state what
really ran, never what was hoped.

Under pytest-xdist the item-level details are gathered in the worker (only it has the test item)
and travel to the controller on the report; the controller merges them and writes the file.
"""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess  # nosec B404
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from selenium import __version__ as selenium_version

from framework.config import get_settings
from framework.plugins.reporting import (
    ci_run_url,
    describe_test,
    epic_of,
    readable_id,
    summarise_docstring,
)
from framework.plugins.traceability import REQUIREMENTS_KEY

SCHEMA_VERSION = 1
RESULTS_FILENAME = "results.json"
FAILURE_MESSAGE_LIMIT = 300

#: Gherkin steps run by the test, as ``(type, text)`` pairs (type: given, when or then).
GHERKIN_KEY = pytest.StashKey[list[tuple[str, str]]]()
#: Docstrings of the precondition fixtures that were set up for the test.
PRECONDITIONS_KEY = pytest.StashKey[list[str]]()
_RUN_KEY = pytest.StashKey["RunLog"]()


@dataclass
class TestRecord:
    """What is known about one test while its phases (setup, call, teardown) report in."""

    __test__ = False  # not a test class, whatever pytest thinks of the name

    nodeid: str
    meta: dict[str, Any] = field(default_factory=dict)
    outcome: str = "passed"
    duration: float = 0.0
    reruns: int = 0
    reason: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        """The JSON object written for this test."""
        return {
            "id": self.nodeid,
            **self.meta,
            "outcome": self.outcome,
            "duration_s": round(self.duration, 3),
            "reruns": self.reruns,
            "reason": self.reason,
            "message": self.message,
        }


@dataclass(eq=False)
class RunLog:
    """The records of a run, merged on the controller process (registered as a plugin).

    ``eq=False`` keeps the object hashable (by identity): pytest puts every registered plugin in a
    set as soon as two directory-level conftest files are loaded, which a serial run of the whole
    suite does.
    """

    started: datetime = field(default_factory=lambda: datetime.now(UTC))
    deselected: int = 0
    records: dict[str, TestRecord] = field(default_factory=dict)

    def pytest_deselected(self, items: list[pytest.Item]) -> None:
        """Count the tests a ``-m`` or ``-k`` selection left out (the run is then a subset)."""
        self.deselected += len(items)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """Merge a phase report (the controller receives the workers' reports under xdist)."""
        self.add(report)

    def record_for(self, nodeid: str) -> TestRecord:
        """The record of a test, created when its first phase reports."""
        return self.records.setdefault(nodeid, TestRecord(nodeid))

    def add(self, report: pytest.TestReport) -> None:
        """Merge one phase report (``setup``, ``call`` or ``teardown``) into its test record."""
        record = self.record_for(report.nodeid)
        meta = getattr(report, "result_meta", None)
        if meta:
            record.meta = meta
        record.duration += report.duration
        reported: str = report.outcome  # pytest-rerunfailures adds "rerun" to pytest's outcomes
        if reported == "rerun":  # only the last attempt counts
            record.reruns += 1
            record.outcome, record.reason, record.message = "passed", "", ""
            record.duration = 0.0
            return
        outcome = _outcome_of(report)
        if report.when == "teardown":
            if report.failed and record.outcome in {"passed", "xpassed"}:
                record.outcome, record.message = "error", _message_of(report)
            return
        if outcome != "passed" or report.when == "call":
            record.outcome = outcome
            record.reason = _reason_of(report)
            record.message = _message_of(report) if outcome in {"failed", "error"} else ""


def _outcome_of(report: pytest.TestReport) -> str:
    """Pytest's own vocabulary: passed, failed, error, skipped, xfailed, xpassed."""
    xfail = hasattr(report, "wasxfail")
    if report.failed:
        return "error" if report.when != "call" else "failed"
    if report.skipped:
        return "xfailed" if xfail else "skipped"
    return "xpassed" if xfail else "passed"


def _reason_of(report: pytest.TestReport) -> str:
    if hasattr(report, "wasxfail"):
        return str(report.wasxfail)
    if report.skipped and isinstance(report.longrepr, tuple):
        return re.sub(r"^Skipped: ", "", str(report.longrepr[2]))
    return ""


def _message_of(report: pytest.TestReport) -> str:
    lines = report.longreprtext.strip().splitlines()
    return (lines[-1] if lines else "")[:FAILURE_MESSAGE_LIMIT]


def _first_sentence(text: str) -> str:
    return text.split(". ", maxsplit=1)[0].rstrip(".")


def build_meta(item: pytest.Item) -> dict[str, Any]:
    """Describe a test from its item (worker side): everything the documents need to know."""
    description = describe_test(item)
    stash = item.stash
    steps = stash.get(GHERKIN_KEY, [])
    callspec = getattr(item, "callspec", None)
    requirements = item.get_closest_marker("requirement")
    markers = sorted(
        {mark.name for mark in item.iter_markers()}
        - {"requirement", "parametrize", "usefixtures", "filterwarnings", "skip", "skipif", "xfail"}
    )
    return {
        "title": _first_sentence(description) or item.name,
        "description": description,
        "type": epic_of(item.nodeid),
        "area": Path(item.nodeid.split("::", 1)[0]).parent.name,
        "markers": markers,
        "requirements": list(requirements.args) if requirements else [],
        "parameters": readable_id(callspec.id) if callspec is not None else "",
        "preconditions": [text for kind, text in steps if kind == "given"]
        or stash.get(PRECONDITIONS_KEY, []),
        "steps": [text for kind, text in steps if kind == "when"],
        "expected": [text for kind, text in steps if kind == "then"]
        or ([description] if description else []),
        "gherkin": bool(steps),
    }


def pytest_addoption(parser: pytest.Parser) -> None:
    """Declare the ini option naming the fixtures that set up a test's preconditions."""
    parser.addini(
        "precondition_fixtures",
        "fixtures whose docstring describes a precondition of the test",
        type="args",
        default=[],
    )


@pytest.hookimpl(wrapper=True)
def pytest_fixture_setup(fixturedef: Any, request: pytest.FixtureRequest) -> Any:  # noqa: ANN401
    """Remember which precondition fixtures ran for a test, with their docstring."""
    result = yield
    if fixturedef.argname in request.config.getini("precondition_fixtures"):
        doc = summarise_docstring(fixturedef.func.__doc__) or fixturedef.argname
        request.node.stash.setdefault(PRECONDITIONS_KEY, []).append(doc)
    return result


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Any:  # noqa: ANN401
    """Attach the item-level details to the report, so they reach the controller."""
    outcome = yield
    report: pytest.TestReport = outcome.get_result()
    if report.when == "call" or (report.when == "setup" and not report.passed):
        report.result_meta = build_meta(item)  # type: ignore[attr-defined]


def _is_worker(config: pytest.Config) -> bool:
    return hasattr(config, "workerinput")


def pytest_configure(config: pytest.Config) -> None:
    """Start the run log on the controller process (workers only describe their tests)."""
    if not _is_worker(config):
        run = RunLog()
        config.stash[_RUN_KEY] = run
        config.pluginmanager.register(run, "results-log-collector")


def _git_commit() -> str:
    if commit := os.environ.get("GITHUB_SHA"):
        return commit
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            capture_output=True, text=True, check=True, timeout=5,
        ).stdout.strip()  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def build_document(config: pytest.Config, run: RunLog, exit_status: int) -> dict[str, Any]:
    """The JSON document: run context, requirements catalogue and one entry per test."""
    settings = get_settings()
    finished = datetime.now(UTC)
    env = os.environ
    return {
        "schema_version": SCHEMA_VERSION,
        "run": {
            "started": run.started.isoformat(timespec="seconds"),
            "finished": finished.isoformat(timespec="seconds"),
            "duration_s": round((finished - run.started).total_seconds(), 1),
            "command": " ".join(config.invocation_params.args),
            "deselected": run.deselected,
            "exit_status": exit_status,
            "commit": _git_commit(),
            "branch": env.get("GITHUB_REF_NAME", ""),
            "ci_run_url": ci_run_url(env),
            "system_under_test": settings.sut_name,
            "base_url": settings.base_url,
            "environment": settings.environment,
            "python": platform.python_version(),
            "selenium": selenium_version,
            "pytest": pytest.__version__,
            "platform": platform.platform(),
        },
        "requirements": [
            {
                **vars(one),
                "tests": list(one.tests),
                "playwright": list(one.playwright),
                "priority": one.priority,
            }
            for one in config.stash.get(REQUIREMENTS_KEY, [])
        ],
        "tests": [record.to_dict() for _, record in sorted(run.records.items())],
    }


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Write ``results.json`` (controller process only, and never for a collect-only run)."""
    config = session.config
    run = config.stash.get(_RUN_KEY, None)
    if run is None or config.option.collectonly or not run.records:
        return
    target = get_settings().reports_dir / RESULTS_FILENAME
    target.parent.mkdir(parents=True, exist_ok=True)
    document = build_document(config, run, int(exitstatus))
    target.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
