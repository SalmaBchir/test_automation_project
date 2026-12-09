"""Pytest plugin: link every test to the requirements it verifies.

Loaded through ``-p framework.plugins.traceability``. It reads the catalogue named by the
``requirements_file`` ini option and then:

* marks each test with ``@pytest.mark.requirement(<ids>)``, so ``pytest -m`` and ``-k`` can select
  by requirement and the run log can report on it;
* shows the requirement, its area and its severity in the Allure report (Behaviors tab);
* with ``strict_traceability = true``, refuses to run a test that verifies no requirement, so a
  new test cannot be added without saying what it is for.

Node-id prefixes listed in ``traceability_exclude`` (the framework's own unit tests) are skipped.
"""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from framework.traceability import Requirement, load_requirements, requirements_for

REQUIREMENTS_KEY = pytest.StashKey[list[Requirement]]()
_SEVERITIES = {
    "critical": allure.severity_level.CRITICAL,
    "normal": allure.severity_level.NORMAL,
    "minor": allure.severity_level.MINOR,
}


def pytest_addoption(parser: pytest.Parser) -> None:
    """Declare the ini options of the plugin."""
    parser.addini("requirements_file", "TOML catalogue of requirements", default="")
    parser.addini(
        "traceability_exclude", "node id prefixes that need no requirement", type="args", default=[]
    )
    parser.addini(
        "strict_traceability",
        "fail when a test verifies no requirement",
        type="bool",
        default=False,
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register the marker and load the catalogue (no catalogue configured: plugin is idle)."""
    config.addinivalue_line("markers", "requirement(*ids): requirements verified by the test")
    configured = str(config.getini("requirements_file"))
    if configured:
        config.stash[REQUIREMENTS_KEY] = load_requirements(config.rootpath / configured)


def _requirements(config: pytest.Config) -> list[Requirement]:
    return config.stash.get(REQUIREMENTS_KEY, [])


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Add the ``requirement`` marker to each test and enforce the "no orphan test" rule."""
    requirements = _requirements(config)
    if not requirements:
        return
    excluded = tuple(config.getini("traceability_exclude"))
    orphans: list[str] = []
    for item in items:
        if item.nodeid.startswith(excluded):
            continue
        linked = requirements_for(item.nodeid, requirements)
        if linked:
            item.add_marker(pytest.mark.requirement(*(one.id for one in linked)))
        else:
            orphans.append(item.nodeid)
    if orphans and config.getini("strict_traceability"):
        shown = "\n  ".join(sorted({nodeid.split("[", 1)[0] for nodeid in orphans}))
        raise pytest.UsageError(
            f"{len(orphans)} test(s) verify no requirement. Add them to "
            f"{config.getini('requirements_file')}:\n  {shown}"
        )


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Show the requirements of the test in the Allure report."""
    by_id = {one.id: one for one in _requirements(item.config)}
    marker = item.get_closest_marker("requirement")
    linked = [by_id[one] for one in marker.args if one in by_id] if marker else []
    for requirement in linked:
        allure.dynamic.feature(requirement.area)  # type: ignore[no-untyped-call]
        allure.dynamic.story(f"{requirement.id}: {requirement.title}")  # type: ignore[no-untyped-call]
        allure.dynamic.label("requirement", requirement.id)  # type: ignore[no-untyped-call]
    if linked:
        top = max(linked, key=lambda one: one.risk)
        allure.dynamic.severity(_SEVERITIES[top.severity])  # type: ignore[no-untyped-call]


def catalogue_path(config: pytest.Config) -> Path | None:
    """Where the catalogue is, or ``None`` when none is configured."""
    configured = str(config.getini("requirements_file"))
    return config.rootpath / configured if configured else None
