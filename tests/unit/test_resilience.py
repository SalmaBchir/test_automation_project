"""Unit tests of the stability helpers: timing retries, remote WebDriver, page snapshots."""

from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.support.ui import WebDriverWait

from framework import browser as driver_factory
from framework.base_page import MAX_ATTEMPTS, BasePage
from framework.config import load_settings
from framework.errors import ConfigError
from framework.redaction import MASK, redact_html


def _page() -> BasePage:
    return BasePage(MagicMock())


def _flaky(failures: int, error: Exception) -> tuple[MagicMock, MagicMock]:
    action = MagicMock(side_effect=[*([error] * failures), "done"])
    return action, action


def test_a_stale_element_is_retried_until_it_works() -> None:
    action, _ = _flaky(2, StaleElementReferenceException())

    assert _page().retrying(action) == "done"
    assert action.call_count == 3


def test_a_covered_element_is_retried_too() -> None:
    action, _ = _flaky(1, ElementClickInterceptedException())

    assert _page().retrying(action) == "done"


def test_retries_are_bounded() -> None:
    action, _ = _flaky(MAX_ATTEMPTS, StaleElementReferenceException())

    with pytest.raises(StaleElementReferenceException):
        _page().retrying(action)
    assert action.call_count == MAX_ATTEMPTS


def test_real_failures_are_never_retried() -> None:
    """A missing element is a defect or a wrong locator: retrying would only hide it."""
    action, _ = _flaky(1, NoSuchElementException())

    with pytest.raises(NoSuchElementException):
        _page().retrying(action)
    assert action.call_count == 1


def _driver_showing(*texts: str) -> MagicMock:
    elements = [
        MagicMock(text=f"  {text} ", **{"is_displayed.return_value": True}) for text in texts
    ]
    driver = MagicMock()
    driver.find_elements.return_value = elements
    return driver


def test_texts_are_read_once_they_are_displayed() -> None:
    page = BasePage(_driver_showing("first error", "second error"))

    assert page.wait_for_texts_of(("css selector", ".error")) == ["first error", "second error"]


def test_no_text_is_an_empty_list_instead_of_an_error() -> None:
    page = BasePage(_driver_showing())
    page.wait = WebDriverWait(page.driver, 0.2, poll_frequency=0.05)

    assert page.wait_for_texts_of(("css selector", ".error")) == []


def test_a_remote_url_selects_the_remote_webdriver(monkeypatch: pytest.MonkeyPatch) -> None:
    remote, local = MagicMock(), MagicMock()
    monkeypatch.setattr("framework.browser.webdriver.Remote", remote)
    monkeypatch.setattr("framework.browser.webdriver.Chrome", local)

    driver_factory.create_driver(load_settings({"SELENIUM_REMOTE_URL": "http://grid:4444"}))

    assert remote.call_args.kwargs["command_executor"] == "http://grid:4444"
    local.assert_not_called()


def test_without_a_remote_url_a_local_chrome_is_started(monkeypatch: pytest.MonkeyPatch) -> None:
    remote, local = MagicMock(), MagicMock()
    monkeypatch.setattr("framework.browser.webdriver.Remote", remote)
    monkeypatch.setattr("framework.browser.webdriver.Chrome", local)

    driver_factory.create_driver(load_settings({}))

    local.assert_called_once()
    remote.assert_not_called()


@pytest.mark.parametrize("value", ["grid:4444", "ftp://grid", "http://"])
def test_an_invalid_remote_url_is_rejected(value: str) -> None:
    with pytest.raises(ConfigError, match="SELENIUM_REMOTE_URL"):
        load_settings({"SELENIUM_REMOTE_URL": value})


def test_page_snapshots_never_contain_form_secrets() -> None:
    page = (
        '<form><input type="hidden" name="_csrf" value="0123abcd">'
        "<input name='password' type='password' value='Sup3r-secret!'>"
        '<input name="email" value="qa@example.com"></form>'
    )

    redacted = redact_html(page)

    assert "0123abcd" not in redacted
    assert "Sup3r-secret!" not in redacted
    assert "qa@example.com" in redacted  # not a secret: keeps the snapshot useful
    assert redacted.count(MASK) == 2


def test_page_snapshots_hide_password_reset_tokens() -> None:
    redacted = redact_html(
        '<a href="http://app/reset-password/Tk3n_value-1">link</a> reset-password/'
    )

    assert "Tk3n_value-1" not in redacted
    assert f"/reset-password/{MASK}" in redacted
