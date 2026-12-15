"""Read the run log and describe it with the vocabulary of test management."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SUPPORTED_SCHEMA = 1

PASS = "Pass"  # noqa: S105  (a verdict, not a password)
FAIL = "Fail"
BLOCKED = "Blocked"
KNOWN_DEFECT = "Known defect"
NOT_RUN = "Not run"
VERDICTS = (PASS, FAIL, BLOCKED, KNOWN_DEFECT, NOT_RUN)

# pytest's outcome -> verdict. An error in a precondition (set-up) means the test could not be
# carried out: it is blocked, not failed. A strict expected failure documents a known defect.
VERDICT_OF = {
    "passed": PASS,
    "xpassed": PASS,
    "failed": FAIL,
    "error": BLOCKED,
    "xfailed": KNOWN_DEFECT,
    "skipped": NOT_RUN,
}

SELENIUM = "Selenium + pytest"
PLAYWRIGHT = "Playwright"

REQUIREMENT_FAILED = "Failed"
REQUIREMENT_BLOCKED = "Blocked"
REQUIREMENT_KNOWN_DEFECT = "Known defect"
REQUIREMENT_PASSED = "Passed"
REQUIREMENT_NOT_RUN = "Not run"
REQUIREMENT_STATUSES = (
    REQUIREMENT_PASSED,
    REQUIREMENT_KNOWN_DEFECT,
    REQUIREMENT_FAILED,
    REQUIREMENT_BLOCKED,
    REQUIREMENT_NOT_RUN,
)


class ResultsError(Exception):
    """The run log is missing, unreadable or written by an incompatible version."""


@dataclass(frozen=True)
class Requirement:
    """One requirement of the catalogue."""

    id: str
    area: str
    title: str
    type: str
    risk: int
    priority: str
    source: str
    acceptance: str
    tests: tuple[str, ...]
    gap: str
    playwright: tuple[str, ...] = ()


@dataclass(frozen=True)
class Case:
    """One executed (or skipped) test, described as a test case."""

    node_id: str
    title: str
    description: str
    type: str
    area: str
    markers: tuple[str, ...]
    requirements: tuple[str, ...]
    parameters: str
    preconditions: tuple[str, ...]
    steps: tuple[str, ...]
    expected: tuple[str, ...]
    gherkin: bool
    outcome: str
    duration_s: float
    reruns: int
    reason: str
    message: str
    browser: str = ""

    @property
    def tool(self) -> str:
        """The framework that ran the test: Playwright specs live under ``playwright/``."""
        return PLAYWRIGHT if self.node_id.startswith("playwright/") else SELENIUM

    @property
    def verdict(self) -> str:
        """Pass, Fail, Blocked, Known defect or Not run."""
        return VERDICT_OF[self.outcome]

    @property
    def actual(self) -> str:
        """What happened, in words: the assertion message when the test did not pass."""
        verdict = self.verdict
        if verdict == PASS:
            return "As expected."
        if verdict == KNOWN_DEFECT:
            return f"Fails as documented: {self.reason}" if self.reason else "Fails as documented."
        if verdict == NOT_RUN:
            return f"Not run: {self.reason}" if self.reason else "Not run."
        return self.message or "No message recorded."


@dataclass(frozen=True)
class Run:
    """Where, when and with what the tests were run."""

    started: str
    finished: str
    duration_s: float
    command: str
    deselected: int
    exit_status: int
    commit: str
    branch: str
    ci_run_url: str
    system_under_test: str
    base_url: str
    environment: str
    python: str
    selenium: str
    pytest: str
    platform: str

    @property
    def system_label(self) -> str:
        """The system under test as the documents name it: the demo app when the run started it."""
        if "--demo-app" in self.command:
            return f"{self.system_under_test} demo app"
        return self.system_under_test


@dataclass(frozen=True)
class PlaywrightRun:
    """Where and when the Playwright suite was run (the cases are merged into the results)."""

    started: str
    duration_s: float
    browsers: tuple[str, ...]


@dataclass(frozen=True)
class Results:
    """The whole run log, with the Playwright run when it was provided."""

    run: Run
    requirements: tuple[Requirement, ...]
    cases: tuple[Case, ...]
    playwright: PlaywrightRun | None = None

    def cases_of(self, requirement_id: str) -> tuple[Case, ...]:
        """Cases linked to a requirement, in a stable order."""
        return tuple(case for case in self.cases if requirement_id in case.requirements)

    @property
    def system_cases(self) -> tuple[Case, ...]:
        """Cases that verify the system under test (they are linked to a requirement)."""
        return tuple(case for case in self.cases if case.requirements)

    @property
    def framework_cases(self) -> tuple[Case, ...]:
        """Tests of the test framework itself: no requirement of the system under test."""
        return tuple(case for case in self.cases if not case.requirements)


def count_verdicts(cases: tuple[Case, ...]) -> Mapping[str, int]:
    """Number of cases per verdict, every verdict present."""
    counted = Counter(case.verdict for case in cases)
    return {verdict: counted.get(verdict, 0) for verdict in VERDICTS}


def _requirement(raw: dict[str, Any]) -> Requirement:
    return Requirement(
        id=raw["id"], area=raw["area"], title=raw["title"], type=raw["type"], risk=raw["risk"],
        priority=raw["priority"], source=raw["source"], acceptance=raw["acceptance"],
        tests=tuple(raw["tests"]), gap=raw.get("gap", ""),
        playwright=tuple(raw.get("playwright", ())),
    )  # fmt: skip


def _case(raw: dict[str, Any]) -> Case:
    return Case(
        node_id=raw["id"], title=raw["title"], description=raw["description"], type=raw["type"],
        area=raw["area"], markers=tuple(raw["markers"]), requirements=tuple(raw["requirements"]),
        parameters=raw["parameters"], preconditions=tuple(raw["preconditions"]),
        steps=tuple(raw["steps"]), expected=tuple(raw["expected"]), gherkin=raw["gherkin"],
        outcome=raw["outcome"], duration_s=raw["duration_s"], reruns=raw["reruns"],
        reason=raw["reason"], message=raw["message"],
    )  # fmt: skip


def load_results(path: Path) -> Results:
    """Read ``results.json``; raise :class:`ResultsError` with the reason if it cannot be used."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ResultsError(f"Cannot read {path}: run the tests first ({error})") from error
    except ValueError as error:
        raise ResultsError(f"{path} is not valid JSON: {error}") from error
    if document.get("schema_version") != SUPPORTED_SCHEMA:
        raise ResultsError(
            f"{path} has schema_version {document.get('schema_version')!r}, "
            f"this tool reads version {SUPPORTED_SCHEMA}"
        )
    try:
        run = Run(**document["run"])
        requirements = tuple(_requirement(raw) for raw in document["requirements"])
        cases = tuple(sorted((_case(raw) for raw in document["tests"]), key=lambda c: c.node_id))
    except (KeyError, TypeError) as error:
        raise ResultsError(f"{path} does not follow schema version 1: {error!r}") from error
    return Results(run, requirements, cases)
