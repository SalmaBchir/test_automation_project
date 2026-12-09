"""Defect report examples: hand-written descriptions plus the evidence of a real run."""

from __future__ import annotations

import json
import textwrap
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.test_management.markdown import REGENERATE, cell, moment, table
from tools.test_management.model import KNOWN_DEFECT, Results, ResultsError

DEFECTS_PATH = "docs/test-management/defects.toml"
DETECTION_PATH = "reports/defect-detection.json"
MESSAGE_WIDTH = 140


@dataclass(frozen=True)
class Defect:
    """A defect description from the catalogue."""

    key: str
    kind: str
    title: str
    requirement: str
    severity: str
    priority: str
    steps: tuple[str, ...]
    expected: str
    actual: str
    impact: str
    evidence_test: str


@dataclass(frozen=True)
class Detection:
    """What the defect-injection run observed for one injected defect."""

    detected: bool
    first_failure: str
    message: str


def load_defects(path: Path) -> tuple[Defect, ...]:
    """Read the catalogue of defect descriptions."""
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ResultsError(f"Cannot read {path}: {error}") from error
    try:
        return tuple(
            Defect(
                key=raw["key"], kind=raw.get("kind", "injected"), title=raw["title"],
                requirement=raw["requirement"], severity=raw["severity"],
                priority=raw["priority"], steps=tuple(raw["steps"]), expected=raw["expected"],
                actual=raw["actual"], impact=raw["impact"],
                evidence_test=raw.get("evidence_test", ""),
            )
            for raw in document["defect"]
        )  # fmt: skip
    except KeyError as error:
        raise ResultsError(f"{path}: a defect lacks the field {error}") from error


def load_detection(path: Path) -> dict[str, Detection]:
    """Read the JSON written by ``python -m tools.defect_detection --json``."""
    try:
        entries: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
        return {
            entry["defect"]: Detection(
                entry["detected"], entry["first_failure"], entry.get("message", "")
            )
            for entry in entries
        }
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ResultsError(f"Cannot use {path}: {error!r}") from error


def _evidence(defect: Defect, detection: dict[str, Detection], results: Results) -> str:
    if defect.kind == "injected":
        found = detection.get(defect.key)
        if found is None:
            return "No defect-injection run was available when this file was generated."
        if not found.detected:
            return "**The suite did not detect this defect.**"
        shortened = textwrap.shorten(
            found.message.replace("`", "'"), MESSAGE_WIDTH, placeholder=" ..."
        )
        message = f" with: `{shortened}`" if shortened else ""
        return f"Caught by `{found.first_failure}`{message}"
    case = next((c for c in results.cases if c.node_id == defect.evidence_test), None)
    if case is None or case.verdict != KNOWN_DEFECT:
        return "The documenting test was not run in the run used for this file."
    return f"Documented by `{case.node_id}` (strict expected failure): {case.reason}"


def defect_report(
    results: Results, defects: tuple[Defect, ...], detection: dict[str, Detection]
) -> str:
    """Defect reports in the usual layout: identification, steps, expected/actual, evidence."""
    run = results.run
    commit = f"`{run.commit[:7]}`" if run.commit else "unknown commit"
    injected = [d for d in defects if d.kind == "injected"]
    caught = sum(1 for d in injected if d.key in detection and detection[d.key].detected)
    banner = (
        "> **Generated file, do not edit.** Descriptions: "
        f"`{DEFECTS_PATH}`; evidence: `{DETECTION_PATH}` and `reports/results.json` "
        f"(run of {moment(run.started)}, {commit}). Regenerate with `{REGENERATE} --defects`."
    )
    introduction = (
        "These reports show how a defect is written up. DEF-001 to "
        f"DEF-{len(injected):03d} are **injected defects**: the demo application can be started "
        "with one deliberate defect at a time (`DEMO_APP_DEFECTS`), and "
        "`python -m tools.defect_detection` checks that the suite catches each one. They are "
        "not defects of a real product. The last report is a real observation inherited from "
        "the original system."
    )
    vocabulary = (
        "**Severity** is the impact of the defect on the user or the business; **priority** is "
        "how soon it should be fixed. They are decided separately."
    )
    parts = [
        "# Defect report examples",
        banner,
        introduction,
        vocabulary,
        f"Detection result: **{caught} of {len(injected)}** injected defects caught.",
    ]
    for number, defect in enumerate(defects, start=1):
        rows = [
            ("Type", "Injected defect" if defect.kind == "injected" else "Observation"),
            ("Requirement", defect.requirement),
            ("Severity / priority", f"{defect.severity} / {defect.priority}"),
            ("Environment", f"{run.system_under_test} demo app, {run.environment}"),
            ("Found by", "Automated suite"),
        ]
        steps = "\n".join(f"{i}. {cell(step)}" for i, step in enumerate(defect.steps, start=1))
        parts.append(
            f"## DEF-{number:03d}: {defect.title}\n\n"
            + table(["Field", "Value"], rows)
            + f"\n\n**Steps to reproduce**\n\n{steps}\n\n"
            f"**Expected result:** {defect.expected}\n\n"
            f"**Actual result:** {defect.actual}\n\n"
            f"**Impact:** {defect.impact}\n\n"
            f"**Evidence:** {_evidence(defect, detection, results)}"
        )
    return "\n\n".join(parts) + "\n"
