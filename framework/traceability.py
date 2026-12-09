"""Requirements catalogue and the rules that link automated tests to requirements.

The catalogue is a TOML file (``docs/test-management/requirements.toml``): one ``[[requirement]]``
table per requirement, each listing the tests that verify it as *selectors*. Keeping the links in
one reviewable file, rather than on every test, shows at a glance what a requirement is verified
by and makes a missing link a failing check instead of a forgotten marker.

A requirement can also be verified by the Playwright suite (``playwright/``). Its specs are listed
under ``playwright`` as paths relative to the repository root (a spec file or a folder); the test
itself names the requirement with ``trace('REQ-...')``, and a unit test keeps both sides equal.

A selector is a path or a path with a test name, in pytest node-id syntax:

* ``tests/functional/login``                      a folder: every test below it;
* ``tests/functional/login/test_login_valid.py``  a file: every test in it;
* ``tests/a/test_b.py::test_c``                   one test function, whatever its parameters;
* ``tests/a/test_b.py::TestD``                    one class.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from framework.errors import ConfigError

ID_PATTERN = re.compile(r"^REQ-[A-Z0-9]+-\d{2}$")
TYPES = ("functional", "non-functional")
MIN_RISK, MAX_RISK = 1, 9
_REQUIRED = ("id", "area", "title", "type", "risk", "source", "acceptance")
_OPTIONAL = ("gap", "tests", "playwright")


@dataclass(frozen=True)
class Requirement:
    """One thing the system must do, with the tests that verify it."""

    id: str
    area: str
    title: str
    type: str
    risk: int
    source: str
    acceptance: str
    tests: tuple[str, ...] = ()
    gap: str = ""
    playwright: tuple[str, ...] = ()

    @property
    def priority(self) -> str:
        """Test priority derived from the product risk (likelihood x impact, 1 to 9)."""
        if self.risk >= 6:  # noqa: PLR2004 - thresholds of docs/risk-assessment.md
            return "High"
        return "Medium" if self.risk >= 4 else "Low"  # noqa: PLR2004

    @property
    def severity(self) -> str:
        """Allure severity matching the priority."""
        return {"High": "critical", "Medium": "normal", "Low": "minor"}[self.priority]


def selector_matches(selector: str, nodeid: str) -> bool:
    """Whether a test (by node id) is selected by a catalogue selector."""
    base = nodeid.split("[", 1)[0]  # parameters never matter: all cases of a test are selected
    path, _, name = selector.partition("::")
    file_part, *parts = base.split("::")
    if not name:
        return file_part == path or file_part.startswith(path.rstrip("/") + "/")
    if file_part != path:
        return False
    wanted = name.split("::")
    return parts[: len(wanted)] == wanted or parts[-len(wanted) :] == wanted


def requirements_for(nodeid: str, requirements: Iterable[Requirement]) -> tuple[Requirement, ...]:
    """The requirements a test verifies (possibly none)."""
    return tuple(
        requirement
        for requirement in requirements
        if any(selector_matches(selector, nodeid) for selector in requirement.tests)
    )


def unmatched_selectors(
    requirements: Iterable[Requirement], nodeids: Iterable[str]
) -> list[tuple[str, str]]:
    """``(requirement id, selector)`` pairs that select no test: a typo or a deleted test."""
    known = list(nodeids)
    return [
        (requirement.id, selector)
        for requirement in requirements
        for selector in requirement.tests
        if not any(selector_matches(selector, nodeid) for nodeid in known)
    ]


def _build(entry: dict[str, Any], position: int) -> Requirement:
    label = entry.get("id", f"entry #{position}")
    missing = [key for key in _REQUIRED if key not in entry]
    unknown = sorted(set(entry) - {*_REQUIRED, *_OPTIONAL})
    if missing or unknown:
        raise ConfigError(f"Requirement {label}: missing {missing or 'nothing'}, unknown {unknown}")
    if not ID_PATTERN.fullmatch(entry["id"]):
        raise ConfigError(f"Requirement id {entry['id']!r} must look like REQ-AUTH-01")
    if entry["type"] not in TYPES:
        raise ConfigError(f"Requirement {label}: type must be one of {TYPES}")
    risk = entry["risk"]
    if not isinstance(risk, int) or not MIN_RISK <= risk <= MAX_RISK:
        raise ConfigError(f"Requirement {label}: risk must be a whole number {MIN_RISK}-{MAX_RISK}")
    if not entry.get("tests") and not entry.get("playwright"):
        raise ConfigError(f"Requirement {label}: lists no test, so it cannot be verified")
    return Requirement(
        **{
            **entry,
            "tests": tuple(entry.get("tests", ())),
            "playwright": tuple(entry.get("playwright", ())),
        }
    )


def load_requirements(path: Path) -> list[Requirement]:
    """Read and validate the catalogue; raise ``ConfigError`` on the first problem found."""
    try:
        with path.open("rb") as handle:
            entries = tomllib.load(handle).get("requirement", [])
    except OSError as error:
        raise ConfigError(f"Cannot read the requirements catalogue {path}: {error}") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"The requirements catalogue {path} is invalid TOML: {error}") from error
    requirements = [_build(entry, position) for position, entry in enumerate(entries, start=1)]
    ids = [requirement.id for requirement in requirements]
    duplicates = sorted({one for one in ids if ids.count(one) > 1})
    if duplicates:
        raise ConfigError(f"Duplicate requirement ids: {duplicates}")
    return requirements
