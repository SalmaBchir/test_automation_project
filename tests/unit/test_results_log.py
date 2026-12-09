"""The structured run log: how phase reports merge into one record per test."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from framework.plugins import results_log, traceability
from framework.plugins.results_log import (
    GHERKIN_KEY,
    PRECONDITIONS_KEY,
    RunLog,
    build_document,
    build_meta,
    pytest_sessionfinish,
)
from framework.traceability import Requirement

NODE = "tests/functional/login/test_login.py::test_login"


def _report(
    when: str,
    outcome: str = "passed",
    *,
    duration: float = 1.0,
    **extra: Any,  # noqa: ANN401
) -> pytest.TestReport:
    fields: dict[str, Any] = {
        "nodeid": NODE,
        "when": when,
        "outcome": outcome,
        "duration": duration,
        "failed": outcome == "failed",
        "skipped": outcome == "skipped",
        "passed": outcome == "passed",
        "longrepr": None,
        "longreprtext": "",
        **extra,
    }
    return cast(pytest.TestReport, SimpleNamespace(**fields))


def _run(*reports: pytest.TestReport) -> dict[str, Any]:
    log = RunLog()
    for report in reports:
        log.pytest_runtest_logreport(report)
    return log.records[NODE].to_dict()


def test_a_passing_test_accumulates_the_duration_of_its_three_phases() -> None:
    record = _run(
        _report("setup", duration=0.5),
        _report("call", duration=2.0),
        _report("teardown", duration=0.25),
    )

    assert (record["outcome"], record["duration_s"]) == ("passed", 2.75)


def test_a_failed_assertion_keeps_the_last_line_of_the_failure() -> None:
    record = _run(
        _report("setup"),
        _report("call", "failed", longreprtext="trace\nAssertionError: expected 400, got 200\n"),
        _report("teardown"),
    )

    assert record["outcome"] == "failed"
    assert record["message"] == "AssertionError: expected 400, got 200"


def test_a_failing_precondition_is_an_error_not_a_failure() -> None:
    record = _run(_report("setup", "failed", longreprtext="SetupError: no account"))

    assert (record["outcome"], record["message"]) == ("error", "SetupError: no account")


def test_a_failing_teardown_turns_a_passing_test_into_an_error() -> None:
    record = _run(
        _report("setup"), _report("call"), _report("teardown", "failed", longreprtext="boom")
    )

    assert (record["outcome"], record["message"]) == ("error", "boom")


def test_a_skipped_test_keeps_its_reason() -> None:
    skipped = _report("call", "skipped", longrepr=("f.py", 3, "Skipped: needs HTTPS"))

    assert _run(_report("setup"), skipped)["reason"] == "needs HTTPS"


def test_expected_failures_are_told_apart_from_skips_and_passes() -> None:
    xfailed = _report("call", "skipped", wasxfail="known issue")
    xpassed = _report("call", "passed", wasxfail="known issue")

    assert _run(xfailed)["outcome"] == "xfailed"
    assert _run(xfailed)["reason"] == "known issue"
    assert _run(xpassed)["outcome"] == "xpassed"


def test_only_the_last_attempt_of_a_rerun_test_counts() -> None:
    record = _run(
        _report("call", "rerun", longreprtext="WebDriverException", duration=3.0),
        _report("call", duration=1.0),
    )

    assert record["outcome"] == "passed"
    assert record["reruns"] == 1
    assert record["message"] == ""
    assert record["duration_s"] == 1.0


def test_item_details_sent_by_the_worker_are_kept() -> None:
    record = _run(_report("call", result_meta={"title": "Login", "requirements": ["REQ-AUTH-01"]}))

    assert (record["title"], record["requirements"]) == ("Login", ["REQ-AUTH-01"])


def test_deselected_tests_are_counted() -> None:
    log = RunLog()
    log.pytest_deselected([_item(), _item()])
    log.pytest_deselected([_item()])

    assert log.deselected == 3


# -- describing a test item ----------------------------------------------------------------------


def _item(**attributes: Any) -> pytest.Item:  # noqa: ANN401
    def test_something() -> None:
        """Login is refused when the password is wrong. More text."""

    marks = [SimpleNamespace(name=name) for name in ("e2e", "negative", "parametrize")]
    fields: dict[str, Any] = {
        "nodeid": "tests/functional/login/test_login.py::test_login[bad-pw]",
        "name": "test_login[bad-pw]",
        "function": test_something,
        "stash": pytest.Stash(),
        "callspec": SimpleNamespace(id="bad-pw"),
        "get_closest_marker": lambda _name: SimpleNamespace(args=("REQ-AUTH-02",)),
        "iter_markers": lambda: iter(marks),
        **attributes,
    }
    return cast(pytest.Item, SimpleNamespace(**fields))


def test_a_code_test_is_described_by_its_docstring_and_its_fixtures() -> None:
    item = _item()
    item.stash[PRECONDITIONS_KEY] = ["A user who has just registered."]

    meta = build_meta(item)

    assert meta["title"] == "Login is refused when the password is wrong"
    assert meta["expected"] == ["Login is refused when the password is wrong. More text."]
    assert meta["preconditions"] == ["A user who has just registered."]
    assert meta["steps"] == []
    assert meta["requirements"] == ["REQ-AUTH-02"]
    assert meta["markers"] == ["e2e", "negative"]  # internal markers are left out
    assert (meta["type"], meta["area"], meta["parameters"]) == ("Functional", "login", "bad-pw")
    assert meta["gherkin"] is False


def test_a_gherkin_test_is_described_by_its_steps() -> None:
    item = _item()
    item.stash[GHERKIN_KEY] = [
        ("given", "Soit un utilisateur inscrit"),
        ("when", "Quand je me connecte"),
        ("then", "Alors je suis redirigé"),
        ("then", "Et le tableau de bord est affiché"),
    ]

    meta = build_meta(item)

    assert meta["preconditions"] == ["Soit un utilisateur inscrit"]
    assert meta["steps"] == ["Quand je me connecte"]
    assert meta["expected"] == ["Alors je suis redirigé", "Et le tableau de bord est affiché"]
    assert meta["gherkin"] is True


# -- the document --------------------------------------------------------------------------------


def _config(requirements: list[Requirement]) -> pytest.Config:
    stash = pytest.Stash()
    stash[traceability.REQUIREMENTS_KEY] = requirements
    invocation = SimpleNamespace(args=("--demo-app", "-m", "smoke"))
    return cast(
        pytest.Config, SimpleNamespace(stash=stash, invocation_params=invocation, option=None)
    )


def test_the_document_holds_the_run_context_the_catalogue_and_the_tests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_SHA", "abc123")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/repo")
    monkeypatch.setenv("GITHUB_RUN_ID", "42")
    requirement = Requirement("REQ-AUTH-01", "Auth", "Login", "functional", 6, "s", "a.", ("t",))
    log = RunLog()
    log.deselected = 7
    log.pytest_runtest_logreport(_report("call"))

    document = build_document(_config([requirement]), log, exit_status=0)

    assert document["schema_version"] == 1
    assert document["run"]["commit"] == "abc123"
    assert document["run"]["command"] == "--demo-app -m smoke"
    assert document["run"]["deselected"] == 7
    assert document["run"]["ci_run_url"] == "https://github.com/me/repo/actions/runs/42"
    assert document["requirements"][0]["id"] == "REQ-AUTH-01"
    assert document["requirements"][0]["priority"] == "High"
    assert [test["id"] for test in document["tests"]] == [NODE]
    json.dumps(document)  # must be serialisable


def _session(*, collect_only: bool, records: bool) -> pytest.Session:
    log = RunLog()
    if records:
        log.pytest_runtest_logreport(_report("call"))
    config = _config([])
    config.stash[results_log._RUN_KEY] = log
    cast(Any, config).option = SimpleNamespace(collectonly=collect_only)
    return cast(pytest.Session, SimpleNamespace(config=config))


def test_the_log_is_written_to_the_reports_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(results_log, "get_settings", lambda: SimpleNamespace(
        reports_dir=tmp_path / "out", sut_name="S", base_url="http://x", environment="LOCAL"
    ))  # fmt: skip

    pytest_sessionfinish(_session(collect_only=False, records=True), 0)

    written = json.loads((tmp_path / "out" / "results.json").read_text(encoding="utf-8"))
    assert written["tests"][0]["id"] == NODE


@pytest.mark.parametrize(("collect_only", "records"), [(True, True), (False, False)])
def test_nothing_is_written_for_a_collect_only_run_or_an_empty_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, collect_only: bool, records: bool
) -> None:
    monkeypatch.setattr(results_log, "get_settings", lambda: SimpleNamespace(reports_dir=tmp_path))

    pytest_sessionfinish(_session(collect_only=collect_only, records=records), 0)

    assert not (tmp_path / "results.json").exists()


def test_the_collector_can_be_registered_as_a_plugin_next_to_other_conftest_files() -> None:
    # pytest keeps registered plugins in sets once two conftest files are loaded (a serial run of
    # the whole suite): an unhashable collector crashed such a run before the first test.
    assert len({RunLog(), RunLog()}) == 2
