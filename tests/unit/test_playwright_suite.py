"""The Playwright suite (playwright/) shares its catalogue and its demo app with the Python suites.

These checks keep the two worlds consistent without running a browser: a TypeScript test cannot
cite a requirement that does not exist, and the defect-detection map covers every defect that
the demo app can inject.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from demo_app import ALL_DEFECTS, DEFECTS
from framework.traceability import load_requirements

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PLAYWRIGHT = PROJECT_ROOT / "playwright"
SPECS = sorted((PLAYWRIGHT / "tests").rglob("*.spec.ts"))
CATALOGUE = PROJECT_ROOT / "docs" / "test-management" / "requirements.toml"
REQUIREMENT_IDS = re.compile(r"REQ-[A-Z0-9]+-\d{2}")
TRACE_CALL = re.compile(r"\btrace\(\s*(\[[^\]]*\]|'[^']*')")


def _specs_citing_each_requirement() -> dict[str, set[str]]:
    """What the specs declare: requirement id -> spec files (relative to the repository root)."""
    cited: dict[str, set[str]] = {}
    for spec in SPECS:
        for call in TRACE_CALL.findall(spec.read_text(encoding="utf-8")):
            for requirement_id in REQUIREMENT_IDS.findall(call):
                cited.setdefault(requirement_id, set()).add(
                    spec.relative_to(PROJECT_ROOT).as_posix()
                )
    return cited


def _specs_listed_by_the_catalogue() -> dict[str, set[str]]:
    """What the catalogue declares: requirement id -> spec files, folders expanded."""
    listed: dict[str, set[str]] = {}
    for requirement in load_requirements(CATALOGUE):
        for selector in requirement.playwright:
            target = PROJECT_ROOT / selector
            files = sorted(target.rglob("*.spec.ts")) if target.is_dir() else [target]
            listed.setdefault(requirement.id, set()).update(
                file.relative_to(PROJECT_ROOT).as_posix() for file in files if file.is_file()
            )
    return listed


def test_the_playwright_suite_has_specs() -> None:
    assert len(SPECS) >= 5


def test_every_requirement_cited_by_a_spec_exists_in_the_catalogue() -> None:
    known = {requirement.id for requirement in load_requirements(CATALOGUE)}
    cited = {
        requirement_id
        for spec in SPECS
        for requirement_id in REQUIREMENT_IDS.findall(spec.read_text(encoding="utf-8"))
    }

    assert cited, "no spec cites a requirement"
    assert cited <= known, f"unknown requirements: {sorted(cited - known)}"


def test_the_catalogue_lists_exactly_the_specs_that_cite_each_requirement() -> None:
    """Both sides of the link are written by hand; this keeps them equal."""
    assert _specs_listed_by_the_catalogue() == _specs_citing_each_requirement()


def test_every_playwright_selector_of_the_catalogue_selects_a_spec() -> None:
    for requirement in load_requirements(CATALOGUE):
        for selector in requirement.playwright:
            target = PROJECT_ROOT / selector
            assert target.is_dir() or target.is_file(), f"{requirement.id}: {selector} not found"


def test_every_test_declares_its_requirement() -> None:
    # Cheap source check of what the `requirementDeclared` fixture enforces at run time.
    for spec in SPECS:
        source = spec.read_text(encoding="utf-8")
        tests = len(re.findall(r"^\s+test\(", source, flags=re.MULTILINE))
        traced = len(re.findall(r"\btrace\(", source))
        assert traced >= tests, f"{spec.name}: {tests} tests but only {traced} trace() calls"


def test_the_defect_map_covers_every_defect_of_the_screens_and_only_real_defects() -> None:
    """Every defect of the screens must be mapped; API and cross-channel ones may be.

    The Playwright suite does not repeat what the Python suites already prove: the two defects that
    only appear when the website and the API are driven by a real browser stay with the Selenium
    tests of ``tests/integration``.
    """
    mapping = json.loads((PLAYWRIGHT / "defect-map.json").read_text(encoding="utf-8"))

    assert set(DEFECTS) <= set(mapping) <= set(ALL_DEFECTS)
    for defect, specs in mapping.items():
        assert specs, f"{defect}: no spec is expected to catch it"
        for spec in specs:
            assert (PLAYWRIGHT / spec).is_file(), f"{defect}: {spec} does not exist"
