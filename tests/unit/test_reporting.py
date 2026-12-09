import json
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from framework.plugins import reporting
from framework.plugins.reporting import (
    DRIVER_KEY,
    FAILURE_CATEGORIES,
    build_summary,
    describe_test,
    environment_properties,
    epic_of,
    executor_info,
    parse_network_log,
    pytest_configure,
    pytest_runtest_makereport,
    pytest_terminal_summary,
    readable_id,
    summarise_docstring,
    title_for,
    write_run_context,
)
from framework.redaction import MASK


def test_summarise_docstring_keeps_the_first_paragraph_on_one_line() -> None:
    doc = "Checks login\n  on two lines.\n\nSecond paragraph ignored."
    assert summarise_docstring(doc) == "Checks login on two lines."
    assert summarise_docstring(None) == ""
    assert summarise_docstring("") == ""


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


def test_description_of_an_item_without_a_function_is_empty() -> None:
    # Regression: ``None.__doc__`` is not empty, so this used to leak NoneType's docstring.
    assert describe_test(_item()) == ""


@pytest.mark.parametrize(
    ("nodeid", "epic"),
    [
        ("tests/functional/login/test_login_valid.py::TestLogin::test_a", "Functional"),
        ("tests/non_functional/security/test_headers.py::test_b", "Non-functional"),
        ("tests/acceptance/test_connexion.py::test_c", "Acceptance (BDD)"),
        ("tests/other/test_d.py::test_d", "Other"),
    ],
)
def test_epic_follows_the_test_family(nodeid: str, epic: str) -> None:
    assert epic_of(nodeid) == epic


def test_summary_lists_counts_and_failures_and_keeps_the_table_intact() -> None:
    summary = build_summary("e2e", {"passed": 67, "failed": 1}, [("t.py::test_a", "a | b")])
    assert "| passed | 67 |" in summary
    assert "| failed | 1 |" in summary
    assert "| skipped | 0 |" in summary
    assert "| `t.py::test_a` | a / b |" in summary  # the pipe would have broken the table


def test_summary_without_failures_has_no_failure_table() -> None:
    assert "Failures" not in build_summary("unit", {"passed": 3}, [])


def _reporter(**stats: list[object]) -> pytest.TerminalReporter:
    config = SimpleNamespace(getoption=lambda *_a, **_k: None)
    return cast(pytest.TerminalReporter, SimpleNamespace(stats=stats, config=config))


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


def test_executor_is_only_described_inside_github_actions() -> None:
    assert executor_info({}) is None
    info = executor_info(
        {
            "GITHUB_ACTIONS": "true",
            "GITHUB_REPOSITORY": "me/repo",
            "GITHUB_RUN_ID": "42",
            "GITHUB_RUN_NUMBER": "7",
            "GITHUB_WORKFLOW": "CI",
        }
    )
    assert info is not None
    assert info["buildUrl"] == "https://github.com/me/repo/actions/runs/42"
    assert info["buildName"] == "CI #7"


def test_run_context_files_are_written_for_allure(tmp_path: Path) -> None:
    write_run_context(tmp_path / "results", {})

    results = tmp_path / "results"
    properties = (results / "environment.properties").read_text(encoding="utf-8")
    assert "System_under_test=" in properties
    assert "Selenium=" in properties
    categories = json.loads((results / "categories.json").read_text(encoding="utf-8"))
    assert [category["name"] for category in categories] == [c["name"] for c in FAILURE_CATEGORIES]
    assert not (results / "executor.json").exists()  # not running in CI


def test_environment_properties_never_contain_secrets() -> None:
    joined = " ".join(f"{k}={v}" for k, v in environment_properties().items()).lower()
    assert "password" not in joined
    assert "token" not in joined


def test_outputs_default_into_the_reports_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(reporting, "get_settings", lambda: SimpleNamespace(reports_dir=tmp_path))
    option = SimpleNamespace(allure_report_dir=None, clean_alluredir=False, xmlpath=None)
    config = SimpleNamespace(
        option=option, getoption=lambda name, default=None: getattr(option, name, default)
    )

    pytest_configure(cast(pytest.Config, config))

    assert option.allure_report_dir == str(tmp_path / "allure-results")
    assert option.clean_alluredir is True  # a stale result must never leak into a new report
    assert option.xmlpath == str(tmp_path / "junit.xml")


def test_explicit_output_options_are_respected() -> None:
    option = SimpleNamespace(
        allure_report_dir="custom-results", clean_alluredir=False, xmlpath="custom.xml"
    )
    config = SimpleNamespace(
        option=option, getoption=lambda name, default=None: getattr(option, name, default)
    )

    pytest_configure(cast(pytest.Config, config))

    assert (option.allure_report_dir, option.clean_alluredir, option.xmlpath) == (
        "custom-results",
        False,
        "custom.xml",
    )


def test_a_gherkin_scenario_is_described_by_its_name_not_by_its_file() -> None:
    # pytest-bdd sets the docstring of a scenario to "<feature file>: <scenario name>".
    def test_scenario() -> None:
        """/work/tests/acceptance/connexion.feature: Mot de passe erroné"""

    assert describe_test(_item(function=test_scenario)) == "Mot de passe erroné"


def test_parameter_ids_are_made_readable_again() -> None:
    assert readable_id("7-refus\\xe9e") == "7-refusée"
    assert readable_id("plain-id") == "plain-id"
    assert readable_id("C:\\path\\x") == "C:\\path\\x"  # an invalid escape is left alone


def test_title_is_the_first_sentence_plus_the_parameter_id() -> None:
    def test_login() -> None:
        """Login is refused. A second sentence is ignored."""

    plain = _item(function=test_login, name="test_login")
    parametrized = _item(
        function=test_login, name="test_login[a]", callspec=SimpleNamespace(id="a")
    )
    assert title_for(plain) == "Login is refused"
    assert title_for(parametrized) == "Login is refused [a]"
    assert title_for(_item(name="test_without_docstring")) == "test_without_docstring"


def _failed_report(when: str = "call") -> SimpleNamespace:
    return SimpleNamespace(failed=True, when=when, caplog="step log")


def _run_makereport(item: pytest.Item, report: SimpleNamespace) -> None:
    hook = pytest_runtest_makereport(item, cast(pytest.CallInfo[None], None))
    next(hook)  # up to the ``yield``: pluggy sends the outcome back in
    with pytest.raises(StopIteration):
        hook.send(SimpleNamespace(get_result=lambda: report))


def test_evidence_is_attached_for_the_driver_stored_on_the_item(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attached: list[tuple[object, str]] = []
    monkeypatch.setattr(reporting, "attach_evidence", lambda d, log: attached.append((d, log)))
    stash = pytest.Stash()
    stash[DRIVER_KEY] = cast(WebDriver, "the-browser")

    _run_makereport(_item(stash=stash), _failed_report())

    assert attached == [("the-browser", "step log")]


def test_no_evidence_without_a_browser_or_for_a_passing_test(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attached: list[object] = []
    monkeypatch.setattr(reporting, "attach_evidence", lambda *a: attached.append(a))
    stash = pytest.Stash()
    stash[DRIVER_KEY] = cast(WebDriver, "the-browser")

    _run_makereport(_item(stash=pytest.Stash()), _failed_report())  # HTTP-only test
    _run_makereport(_item(stash=stash), SimpleNamespace(failed=False, when="call", caplog=""))
    _run_makereport(_item(stash=stash), _failed_report(when="teardown"))

    assert attached == []


def test_an_xdist_worker_never_cleans_the_shared_results_directory() -> None:
    option = SimpleNamespace(allure_report_dir="results", clean_alluredir=True, xmlpath="j.xml")
    config = SimpleNamespace(
        option=option,
        workerinput={"workerid": "gw0"},  # only pytest-xdist workers have this attribute
        getoption=lambda name, default=None: getattr(option, name, default),
    )

    pytest_configure(cast(pytest.Config, config))

    assert option.clean_alluredir is False
