"""The defect-detection tool must cover every injected defect and point at existing tests."""

from __future__ import annotations

from pathlib import Path

from demo_app import DEFECTS
from tools.defect_detection import DETECTORS, PROJECT_ROOT, Outcome, markdown


def test_every_defect_has_detectors() -> None:
    assert set(DETECTORS) == set(DEFECTS)


def test_detectors_point_at_existing_tests() -> None:
    for selections in DETECTORS.values():
        for selection in selections:
            path, _, test_name = selection.partition("::")
            target = PROJECT_ROOT / path
            assert target.exists(), selection
            if test_name:
                assert f"def {test_name}(" in target.read_text(encoding="utf-8"), selection


def test_detectors_are_inside_the_project() -> None:
    root = Path(PROJECT_ROOT)
    assert (root / "tools" / "defect_detection.py").is_file()


def test_markdown_flags_a_missed_defect() -> None:
    table = markdown([Outcome("no-csrf-check", detected=False, first_failure="")])
    assert "**NO**" in table
    assert "no-csrf-check" in table
