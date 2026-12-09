"""Coverage, metrics and exit criteria computed from the run log."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from tools.test_management.model import (
    BLOCKED,
    FAIL,
    KNOWN_DEFECT,
    NOT_RUN,
    PASS,
    REQUIREMENT_BLOCKED,
    REQUIREMENT_FAILED,
    REQUIREMENT_KNOWN_DEFECT,
    REQUIREMENT_NOT_RUN,
    REQUIREMENT_PASSED,
    Case,
    Requirement,
    Results,
    count_verdicts,
)

PRIORITIES = ("High", "Medium", "Low")


@dataclass(frozen=True)
class Coverage:
    """A requirement, its test cases and where it stands."""

    requirement: Requirement
    cases: tuple[Case, ...]
    counts: Mapping[str, int]
    status: str


def requirement_status(counts: Mapping[str, int]) -> str:
    """Worst result wins: failed, then blocked, then known defect; passed needs one pass."""
    if counts[FAIL]:
        return REQUIREMENT_FAILED
    if counts[BLOCKED]:
        return REQUIREMENT_BLOCKED
    if counts[KNOWN_DEFECT]:
        return REQUIREMENT_KNOWN_DEFECT
    if counts[PASS]:
        return REQUIREMENT_PASSED
    return REQUIREMENT_NOT_RUN


def coverage_of(results: Results) -> tuple[Coverage, ...]:
    """One entry per requirement of the catalogue, in catalogue order."""
    entries = []
    for requirement in results.requirements:
        cases = results.cases_of(requirement.id)
        counts = count_verdicts(cases)
        entries.append(Coverage(requirement, cases, counts, requirement_status(counts)))
    return tuple(entries)


def case_ids(results: Results) -> dict[str, str]:
    """Readable, positional test-case ids: ``TC-<requirement>-<nn>`` (primary requirement first).

    The node id stays the stable key: the number moves when a test is added before another one.
    """
    numbered: Counter[str] = Counter()
    ids: dict[str, str] = {}
    for case in results.system_cases:
        primary = sorted(case.requirements)[0].removeprefix("REQ-")
        numbered[primary] += 1
        ids[case.node_id] = f"TC-{primary}-{numbered[primary]:02d}"
    return ids


@dataclass(frozen=True)
class Criterion:
    """One exit criterion and whether the run satisfies it."""

    text: str
    met: bool
    evidence: str


@dataclass(frozen=True)
class Summary:
    """Figures for the execution and completion reports."""

    verdicts: Mapping[str, int]
    executed: int
    pass_rate: float
    framework_verdicts: Mapping[str, int]
    statuses: Mapping[str, int]
    by_priority: Mapping[str, Mapping[str, int]]
    reruns: int
    criteria: tuple[Criterion, ...]

    @property
    def exit_criteria_met(self) -> bool:
        """Every criterion is satisfied."""
        return all(criterion.met for criterion in self.criteria)


def _share(part: int, whole: int) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


def summarise(results: Results) -> Summary:
    """Compute the figures and evaluate the exit criteria of the test plan."""
    entries = coverage_of(results)
    verdicts = count_verdicts(results.system_cases)
    executed = sum(verdicts.values()) - verdicts[NOT_RUN]
    statuses = Counter(entry.status for entry in entries)
    by_priority = {
        priority: Counter(e.status for e in entries if e.requirement.priority == priority)
        for priority in PRIORITIES
    }
    framework = count_verdicts(results.framework_cases)
    problems = verdicts[FAIL] + verdicts[BLOCKED]
    exercised = len(entries) - statuses[REQUIREMENT_NOT_RUN]
    high = by_priority["High"]
    high_open = high[REQUIREMENT_FAILED] + high[REQUIREMENT_BLOCKED] + high[REQUIREMENT_NOT_RUN]
    reasonless = [
        case.node_id for case in results.system_cases if case.verdict == KNOWN_DEFECT
        and not case.reason
    ]  # fmt: skip
    criteria = (
        Criterion(
            "Every requirement is exercised by at least one executed test",
            exercised == len(entries),
            f"{exercised} of {len(entries)} requirements",
        ),
        Criterion(
            "No test of the system under test failed or is blocked",
            problems == 0,
            f"{verdicts[FAIL]} failed, {verdicts[BLOCKED]} blocked",
        ),
        Criterion(
            "No High-priority requirement is failed, blocked or not run",
            high_open == 0,
            f"{sum(high.values()) - high_open} of {sum(high.values())} High requirements",
        ),
        Criterion(
            "Every known defect is documented with a reason",
            not reasonless,
            f"{verdicts[KNOWN_DEFECT]} known defect(s), {len(reasonless)} without a reason",
        ),
        Criterion(
            "The unit tests of the framework all pass",
            framework[FAIL] + framework[BLOCKED] == 0 and framework[PASS] > 0,
            f"{framework[PASS]} passed, {framework[FAIL] + framework[BLOCKED]} not passing",
        ),
    )
    return Summary(
        verdicts=verdicts,
        executed=executed,
        pass_rate=_share(verdicts[PASS], executed),
        framework_verdicts=framework,
        statuses={status: statuses[status] for status in _STATUS_ORDER},
        by_priority={p: {s: by_priority[p][s] for s in _STATUS_ORDER} for p in PRIORITIES},
        reruns=sum(case.reruns for case in results.cases),
        criteria=criteria,
    )


_STATUS_ORDER = (
    REQUIREMENT_PASSED,
    REQUIREMENT_KNOWN_DEFECT,
    REQUIREMENT_FAILED,
    REQUIREMENT_BLOCKED,
    REQUIREMENT_NOT_RUN,
)
