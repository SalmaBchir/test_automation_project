"""The defect-detection tool must cover every injected defect and point at existing tests."""

from __future__ import annotations

import json
from pathlib import Path

from demo_app import ALL_DEFECTS
from tools.defect_detection import (
    DETECTORS,
    FAILED_LINE,
    PROJECT_ROOT,
    Outcome,
    markdown,
    to_json,
)


def test_every_defect_has_detectors() -> None:
    assert set(DETECTORS) == set(ALL_DEFECTS)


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


def test_the_failure_message_is_kept_with_the_failing_test() -> None:
    line = "FAILED tests/a.py::test_b[x] - AssertionError: expected 400, got 200"

    match = FAILED_LINE.search(line)

    assert match is not None
    assert match.groups() == ("tests/a.py::test_b[x]", "AssertionError: expected 400, got 200")


def test_a_failure_line_without_a_message_is_still_found() -> None:
    match = FAILED_LINE.search("FAILED tests/a.py::test_b")

    assert match is not None
    assert match.groups() == ("tests/a.py::test_b", None)


def test_a_test_id_with_spaces_is_found_whole() -> None:
    line = "FAILED tests/a.py::test_b[text-POST /accounts] - assert 422 == 415"

    match = FAILED_LINE.search(line)

    assert match is not None
    assert match.groups() == ("tests/a.py::test_b[text-POST /accounts]", "assert 422 == 415")


def test_an_error_while_a_fixture_prepares_the_data_counts_as_a_detection() -> None:
    match = FAILED_LINE.search("ERROR tests/a.py::test_b - AssertionError: schema mismatch")

    assert match is not None
    assert match.groups() == ("tests/a.py::test_b", "AssertionError: schema mismatch")


def test_the_outcomes_are_written_as_evidence_for_the_defect_reports() -> None:
    written = json.loads(
        to_json(
            [Outcome("no-csrf-check", detected=True, first_failure="tests/a.py::t", message="boom")]
        )
    )

    assert written == [
        {
            "defect": "no-csrf-check",
            "description": ALL_DEFECTS["no-csrf-check"],
            "detected": True,
            "first_failure": "tests/a.py::t",
            "message": "boom",
        }
    ]
