"""The Playwright suite (playwright/) shares its catalogue and its demo app with the Python suites.

These checks keep the two worlds consistent without running a browser: a TypeScript test cannot
cite a requirement that does not exist, and the defect-detection map covers every defect that
the demo app can inject.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from demo_app import DEFECTS
from framework.traceability import load_requirements

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PLAYWRIGHT = PROJECT_ROOT / "playwright"
SPECS = sorted((PLAYWRIGHT / "tests" / "system").rglob("*.spec.ts"))
CATALOGUE = PROJECT_ROOT / "docs" / "test-management" / "requirements.toml"
REQUIREMENT_IDS = re.compile(r"REQ-[A-Z0-9]+-\d{2}")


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


def test_every_test_declares_its_requirement() -> None:
    # Cheap source check of what the `requirementDeclared` fixture enforces at run time.
    for spec in SPECS:
        source = spec.read_text(encoding="utf-8")
        tests = len(re.findall(r"^\s+test\(", source, flags=re.MULTILINE))
        traced = len(re.findall(r"\btrace\(", source))
        assert traced >= tests, f"{spec.name}: {tests} tests but only {traced} trace() calls"


def test_the_defect_map_covers_every_defect_of_the_demo_app() -> None:
    mapping = json.loads((PLAYWRIGHT / "defect-map.json").read_text(encoding="utf-8"))

    assert set(mapping) == set(DEFECTS)
    for defect, specs in mapping.items():
        assert specs, f"{defect}: no spec is expected to catch it"
        for spec in specs:
            assert (PLAYWRIGHT / spec).is_file(), f"{defect}: {spec} does not exist"
