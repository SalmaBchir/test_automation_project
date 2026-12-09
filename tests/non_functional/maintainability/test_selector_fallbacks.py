"""Selectors keep working when the page carries no ``data-testid`` (e.g. an older environment).

Every locator is a selector list: the test id first, then a semantic fallback. This checks the
fallbacks for real, in a browser, instead of trusting that they were written correctly.
"""

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from crm.locators.forgot_password_page_locators import ForgotPasswordPageLocators
from crm.locators.login_page_locators import LoginPageLocators
from crm.locators.register_page_locators import RegisterPageLocators
from crm.urls import Urls
from framework.base_page import BasePage
from framework.locators import Locator

pytestmark = [pytest.mark.regression, pytest.mark.maintainability]

STRIP_TEST_IDS = (
    "document.querySelectorAll('[data-testid]').forEach(e => e.removeAttribute('data-testid'))"
)

PAGES = [
    pytest.param(
        Urls.LOGIN,
        [
            LoginPageLocators.EMAIL_FIELD,
            LoginPageLocators.PASSWORD_FIELD,
            LoginPageLocators.LOGIN_BUTTON,
            LoginPageLocators.FORGOT_PASSWORD_LINK,
            LoginPageLocators.CREATE_ACCOUNT_LINK,
        ],
        id="login",
    ),
    pytest.param(
        Urls.CREATE_ACCOUNT,
        [
            RegisterPageLocators.LASTNAME_FIELD,
            RegisterPageLocators.FIRSTNAME_FIELD,
            RegisterPageLocators.EMAIL_FIELD,
            RegisterPageLocators.PASSWORD_FIELD,
            RegisterPageLocators.PASSWORD_CONFIRMATION_FIELD,
            RegisterPageLocators.CONTINUE_BUTTON,
            RegisterPageLocators.LOGIN_LINK,
        ],
        id="register",
    ),
    pytest.param(
        Urls.FORGOT_PASSWORD,
        [ForgotPasswordPageLocators.EMAIL_FIELD, ForgotPasswordPageLocators.SEND_BUTTON],
        id="forgot-password",
    ),
]


@pytest.mark.parametrize(("url", "locators"), PAGES)
def test_elements_are_found_without_any_test_id(
    url: str, locators: list[Locator], driver: WebDriver
) -> None:
    """Remove every ``data-testid`` from the page, then look each element up again."""
    page = BasePage(driver)
    page.open_url(url)
    assert driver.execute_script("return document.querySelectorAll('[data-testid]').length") > 0, (
        "Precondition failed: the page exposes no test id at all"
    )

    driver.execute_script(STRIP_TEST_IDS)

    missing = [locator[1] for locator in locators if not driver.find_elements(*locator)]
    assert not missing, f"No fallback matches for: {missing}"
