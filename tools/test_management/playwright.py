"""Playwright results as test cases, in the same vocabulary as the pytest run log.

The Playwright suite (``playwright/``) writes ``test-results/results.json`` with its JSON
reporter. Each test of each browser project becomes one case: the requirement comes from the
``requirement`` annotation that ``trace('REQ-...')`` puts on every test, so the traceability
matrix shows both frameworks without a second list to maintain.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

from tools.test_management.model import (
    Case,
    PlaywrightRun,
    Requirement,
    Results,
    ResultsError,
)

SPEC_ROOT = "playwright/tests/system"
_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_MESSAGE_LIMIT = 400

# Playwright's verdict of a test -> the outcome names of the pytest run log.
_OUTCOME = {"expected": "passed", "flaky": "passed", "unexpected": "failed", "skipped": "skipped"}


def _walk(
    suites: list[dict[str, Any]], titles: tuple[str, ...] = (), *, top: bool = True
) -> list[tuple[tuple[str, ...], dict[str, Any]]]:
    """Every spec of the report with the titles of the ``describe`` blocks around it."""
    found: list[tuple[tuple[str, ...], dict[str, Any]]] = []
    for suite in suites:
        # The first level is the file; only describe blocks are part of a test's title.
        inner = titles if top else (*titles, suite.get("title", ""))
        found.extend((inner, spec) for spec in suite.get("specs", []))
        found.extend(_walk(suite.get("suites", []), inner, top=False))
    return found


def _message(results: list[dict[str, Any]]) -> str:
    for result in results:
        error = result.get("error") or {}
        if message := error.get("message"):
            return " ".join(_ANSI.sub("", message).split())[:_MESSAGE_LIMIT]
    return ""


def _case(
    titles: tuple[str, ...],
    spec: dict[str, Any],
    test: dict[str, Any],
    catalogue: dict[str, Requirement],
) -> Case:
    requirements = tuple(
        sorted(
            {
                note["description"]
                for note in test.get("annotations", [])
                if note.get("type") == "requirement"
            }
        )
    )
    unknown = [one for one in requirements if one not in catalogue]
    if unknown:
        raise ResultsError(
            f"Playwright test {spec['title']!r} cites unknown requirements {unknown}"
        )
    first = catalogue[requirements[0]] if requirements else None
    attempts = test.get("results", [])
    title = " / ".join(part for part in (*titles, spec["title"]) if part)
    project = test["projectName"]
    return Case(
        node_id=f"{SPEC_ROOT}/{spec['file']}:{spec['line']} [{project}]",
        title=title,
        description=title,
        type=first.type if first else "",
        area=first.area if first else "",
        markers=tuple(spec.get("tags", [])),
        requirements=requirements,
        parameters=f"browser: {project}",
        preconditions=(),
        steps=(),
        expected=(title,),
        gherkin=False,
        outcome=_OUTCOME[test["status"]],
        duration_s=round(attempts[-1].get("duration", 0) / 1000, 2) if attempts else 0.0,
        reruns=max(len(attempts) - 1, 0),
        reason="",
        message=_message(attempts),
        browser=project,
    )


def load_playwright_cases(
    path: Path, requirements: tuple[Requirement, ...]
) -> tuple[tuple[Case, ...], PlaywrightRun]:
    """Read the JSON report of the Playwright suite; raise ``ResultsError`` if unusable."""
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        catalogue = {one.id: one for one in requirements}
        cases = tuple(
            _case(titles, spec, test, catalogue)
            for titles, spec in _walk(report["suites"])
            for test in spec["tests"]
        )
        stats = report.get("stats", {})
    except OSError as error:
        raise ResultsError(
            f"Cannot read {path}: run the Playwright tests first ({error})"
        ) from error
    except (ValueError, KeyError, TypeError) as error:
        raise ResultsError(f"{path} is not a Playwright JSON report: {error!r}") from error
    browsers = tuple(sorted({case.browser for case in cases}))
    return cases, PlaywrightRun(
        started=str(stats.get("startTime", "")),
        duration_s=round(float(stats.get("duration", 0)) / 1000, 1),
        browsers=browsers,
    )


def with_playwright(results: Results, path: Path) -> Results:
    """The results with the cases of the Playwright run added."""
    cases, run = load_playwright_cases(path, results.requirements)
    merged = tuple(sorted((*results.cases, *cases), key=lambda case: case.node_id))
    return replace(results, cases=merged, playwright=run)
