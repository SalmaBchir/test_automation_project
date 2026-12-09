"""Keyboard use, small screens, form semantics and browser-console health."""

from collections.abc import Callable

import pytest
from pytest_check import check
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

from crm.client import AccountStage, AppClient, Onboarded
from crm.locators.register_page_locators import RegisterPageLocators
from crm.pages.login_page import LoginPage
from crm.pages.register_page import RegisterPage
from crm.urls import Urls
from framework.base_page import BasePage
from framework.console import ConsoleRecorder

pytestmark = [pytest.mark.regression, pytest.mark.usability]

PUBLIC_PAGES = [
    pytest.param(Urls.LOGIN, id="login"),
    pytest.param(Urls.CREATE_ACCOUNT, id="register"),
    pytest.param(Urls.FORGOT_PASSWORD, id="forgot-password"),
]
PHONE_SIZE = (375, 667)  # iPhone SE, one of the smallest screens still in use


def test_tab_key_moves_through_the_login_form_in_reading_order(login_page: LoginPage) -> None:
    """Keyboard users reach the fields in a logical order: e-mail, password, then the button."""
    login_page.open()
    login_page.focus_email_field()
    visited = [login_page.focused_field_name()]

    for _ in range(2):
        login_page.press(Keys.TAB)
        visited.append(login_page.focused_field_name())

    assert visited == ["email", "password", "button"]


def test_enter_key_submits_the_login_form(login_page: LoginPage, app_client: AppClient) -> None:
    """The form can be submitted without the mouse."""
    account = app_client.advance_to(AccountStage.REGISTERED)
    login_page.open()

    login_page.type_credentials(account.user.email, account.user.password)
    login_page.press(Keys.ENTER)

    assert login_page.is_redirected_to_company_registration()


def test_password_is_masked_while_typing(login_page: LoginPage) -> None:
    """The password field hides what is typed."""
    login_page.open()

    assert login_page.password_field_type() == "password"


def test_registration_fields_have_the_expected_input_types(register_page: RegisterPage) -> None:
    """Soft assertions: every field is checked, and all the wrong ones are reported together."""
    register_page.open()
    expected = {
        RegisterPageLocators.LASTNAME_FIELD: "text",
        RegisterPageLocators.FIRSTNAME_FIELD: "text",
        RegisterPageLocators.PASSWORD_FIELD: "password",
        RegisterPageLocators.PASSWORD_CONFIRMATION_FIELD: "password",
    }

    for locator, input_type in expected.items():
        with check:
            assert register_page.attribute_of(locator, "type") == input_type, locator


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_fit_a_phone_screen(url: str, driver: WebDriver) -> None:
    """No horizontal scrolling on a narrow screen."""
    page = BasePage(driver)
    page.resize(*PHONE_SIZE)

    page.open_url(url)

    assert not page.has_horizontal_scroll()


def test_private_page_fits_a_phone_screen(
    driver: WebDriver, browser_session: Callable[..., Onboarded]
) -> None:
    """The same for a page of the authenticated area."""
    page = BasePage(driver)
    page.resize(*PHONE_SIZE)
    browser_session(AccountStage.SUBSCRIBED)

    page.open_url(Urls.DASHBOARD)

    assert not page.has_horizontal_scroll()


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_write_no_error_to_the_browser_console(url: str, driver: WebDriver) -> None:
    """JavaScript errors, blocked resources and failed requests show up as console errors."""
    page = BasePage(driver)

    page.open_url(url)

    assert page.browser_errors() == []


@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_throw_no_uncaught_javascript_error(
    url: str, driver: WebDriver, console: ConsoleRecorder
) -> None:
    """No uncaught exception or ``console.error`` is raised while a public page loads (BiDi)."""
    page = BasePage(driver)

    page.open_url(url)
    driver.execute_script("return document.readyState")  # round trip: pending events arrive first

    assert console.errors() == []


def test_the_console_recorder_catches_an_uncaught_javascript_error(
    driver: WebDriver, console: ConsoleRecorder
) -> None:
    """Self-check: a page that throws must be reported, or the test above would be blind."""
    driver.get("data:text/html,<script>throw new Error('kaput')</script>")

    WebDriverWait(driver, 5).until(lambda _: console.errors())

    assert any("kaput" in entry.text for entry in console.errors())
