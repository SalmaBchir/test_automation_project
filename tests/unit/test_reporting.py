import json
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from framework.plugins.reporting import (
    artifact_name,
    build_summary,
    describe,
    describe_test,
    parse_network_log,
    pytest_terminal_summary,
)
from framework.redaction import MASK


def test_artifact_name_keeps_parametrized_cases_apart() -> None:
    first = artifact_name("tests/a/test_x.py::test_login[qa.user@d..c]")
    second = artifact_name("tests/a/test_x.py::test_login[qa.user@com]")
    assert first != second
    assert "/" not in first
    assert first.startswith("test_login")


def test_artifact_name_is_length_limited() -> None:
    assert len(artifact_name("t.py::" + "x" * 500)) <= 120


def test_describe_uses_first_paragraph_and_escapes_html() -> None:
    doc = "Checks <b>login</b>\n  on two lines.\n\nSecond paragraph ignored."
    assert describe(doc) == "Checks &lt;b&gt;login&lt;/b&gt; on two lines."
    assert describe(None) == "No description"


def _entry(method: str, params: dict[str, object]) -> dict[str, str]:
    return {"message": json.dumps({"message": {"method": method, "params": params}})}


def test_network_log_is_condensed_and_redacted() -> None:
    log = [
        _entry(
            "Network.requestWillBeSent",
            {
                "requestId": "1",
                "request": {
                    "url": "http://x/login",
                    "method": "POST",
                    "headers": {"Cookie": "s=1"},
                    "postData": "password=pw",
                },
            },
        ),
        _entry(
            "Network.responseReceived",
            {"requestId": "1", "response": {"status": 302, "headers": {}, "mimeType": "text/html"}},
        ),
        {"message": "not json"},
    ]
    (record,) = parse_network_log(log)
    assert record["status"] == 302
    assert record["request_headers"]["Cookie"] == MASK
    assert "pw" not in record["postData"]


def _item(**attributes: object) -> pytest.Item:
    return cast(pytest.Item, SimpleNamespace(**attributes))


def test_description_comes_from_the_test_docstring() -> None:
    def test_something() -> None:
        """A user can log in."""

    assert describe_test(_item(function=test_something)) == "A user can log in."


def test_description_of_an_item_without_a_function_is_a_placeholder() -> None:
    # Regression: ``None.__doc__`` is not empty, so this used to leak NoneType's docstring.
    assert describe_test(_item()) == "No description"


def test_summary_lists_counts_and_failures_and_keeps_the_table_intact() -> None:
    summary = build_summary("e2e", {"passed": 67, "failed": 1}, [("t.py::test_a", "a | b")])
    assert "| passed | 67 |" in summary
    assert "| failed | 1 |" in summary
    assert "| skipped | 0 |" in summary
    assert "| `t.py::test_a` | a / b |" in summary  # the pipe would have broken the table


def test_summary_without_failures_has_no_failure_table() -> None:
    assert "Failures" not in build_summary("unit", {"passed": 3}, [])


def _reporter(**stats: list[object]) -> pytest.TerminalReporter:
    return cast(pytest.TerminalReporter, SimpleNamespace(stats=stats))


def test_terminal_summary_is_written_only_inside_github_actions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "summary.md"
    failed = SimpleNamespace(nodeid="t.py::test_a", longreprtext="trace\nAssertionError: boom\n")
    reporter = _reporter(passed=[object(), object()], failed=[failed])

    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    pytest_terminal_summary(reporter)
    assert not target.exists()

    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(target))
    monkeypatch.setenv("GITHUB_JOB", "e2e")
    pytest_terminal_summary(reporter)
    text = target.read_text(encoding="utf-8")
    assert "### e2e" in text
    assert "| passed | 2 |" in text
    assert "AssertionError: boom" in text
