"""Automated accessibility audit (axe-core, WCAG 2.x levels A and AA) of every page."""

from collections.abc import Callable

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from crm.client import AccountStage, Onboarded
from crm.urls import Urls
from framework.accessibility import find_violations
from framework.base_page import BasePage

pytestmark = [pytest.mark.regression, pytest.mark.a11y]

PUBLIC_PAGES = [
    pytest.param(Urls.LOGIN, id="login"),
    pytest.param(Urls.CREATE_ACCOUNT, id="register"),
    pytest.param(Urls.FORGOT_PASSWORD, id="forgot-password"),
]
PRIVATE_PAGES = [
    pytest.param(AccountStage.REGISTERED, Urls.REGISTER_COMPANY, id="company-registration"),
    pytest.param(AccountStage.COMPANY_CREATED, Urls.SUBSCRIPTION, id="subscription"),
    pytest.param(AccountStage.SUBSCRIBED, Urls.DASHBOARD, id="dashboard"),
    pytest.param(AccountStage.SUBSCRIBED, Urls.PROFILE, id="profile"),
    pytest.param(AccountStage.SUBSCRIBED, Urls.COMPANY_HISTORY, id="history"),
]


def _assert_accessible(driver: WebDriver) -> None:
    violations = find_violations(driver)
    assert not violations, "Accessibility violations:\n" + "\n".join(map(str, violations))


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_have_no_serious_accessibility_violation(url: str, driver: WebDriver) -> None:
    """Serious and critical WCAG violations (labels, contrast, language, titles...) are absent."""
    BasePage(driver).open_url(url)

    _assert_accessible(driver)


@pytest.mark.parametrize(("stage", "url"), PRIVATE_PAGES)
def test_private_pages_have_no_serious_accessibility_violation(
    stage: AccountStage,
    url: str,
    driver: WebDriver,
    browser_session: Callable[..., Onboarded],
) -> None:
    """The same audit for pages that need a signed-in user."""
    browser_session(stage)
    BasePage(driver).open_url(url)

    _assert_accessible(driver)


def test_the_audit_itself_detects_violations(driver: WebDriver) -> None:
    """Guard against a silent audit: a page that is known to be inaccessible must be flagged."""
    driver.get("data:text/html;charset=utf-8,<html><body><img src='x.png'><input></body></html>")

    rules = {violation.rule for violation in find_violations(driver)}

    assert {"image-alt", "label", "html-has-lang"} <= rules
