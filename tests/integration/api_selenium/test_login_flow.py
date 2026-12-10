"""Sign-in, password reset and deletion seen from both channels: the website and the API.

The API creates the accounts and reads back what the screens did to them; Selenium does what only
a browser can (sign in, reset, hold a session). The two channels share one set of accounts, so a
credential granted or revoked through one must hold through the other.
"""

from __future__ import annotations

from collections.abc import Callable
from http import HTTPStatus

import pytest
from selenium.webdriver.remote.webdriver import WebDriver

from crm.assertions import assert_message
from crm.client import AccountStage
from crm.data import DataFactory
from crm.mailbox import Mailbox
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.dashboard_page import DashboardPage
from crm.pages.forgot_password_page import ForgotPasswordPage
from crm.pages.login_page import LoginPage
from crm.pages.reset_password_page import ResetPasswordPage
from crm.urls import Urls
from framework.config import Settings
from tests.integration.api_selenium.conftest import Accounts, ManagedAccount

pytestmark = [pytest.mark.regression]

NewAccount = Callable[..., ManagedAccount]


def test_an_account_created_through_the_api_signs_in_on_the_website(
    new_account: NewAccount, login_page: LoginPage
) -> None:
    """The website accepts the credentials of an account it never saw being created."""
    account = new_account(AccountStage.SUBSCRIBED)

    login_page.open()
    login_page.login(account.user.email, account.user.password)

    assert login_page.is_redirected_to_dashboard(), (
        f"The API-created account did not reach the dashboard (on {login_page.current_url})"
    )
    # Signing in on the website neither changes the account nor the API's view of it.
    assert account.api.sign_in(account.user.email, account.user.password).status_code == 201
    assert account.api.get_account().json()["stage"] == "subscribed"


def test_an_account_deleted_through_the_api_cannot_sign_in_on_the_website(
    new_account: NewAccount, login_page: LoginPage
) -> None:
    """Once the API has deleted an account, its credentials are refused by the website too."""
    account = new_account(AccountStage.REGISTERED)
    assert account.api.delete_account().status_code == HTTPStatus.NO_CONTENT

    login_page.open()
    login_page.login(account.user.email, account.user.password)

    assert_message(login_page.get_message(), LoginPageMessages.WRONG_CREDENTIALS, LoginPageMessages)
    assert login_page.is_on_page(Urls.LOGIN)
    assert account.api.sign_in(account.user.email, account.user.password).status_code == 401


def test_the_cookie_of_a_browser_session_does_not_open_the_api(
    new_account: NewAccount, login_page: LoginPage, driver: WebDriver
) -> None:
    """What a real browser holds after signing in is not a credential of the API."""
    account = new_account(AccountStage.SUBSCRIBED)
    login_page.open()
    login_page.login(account.user.email, account.user.password)
    assert login_page.is_redirected_to_dashboard(), "Precondition failed: sign-in on the website"
    cookies = {cookie["name"]: cookie["value"] for cookie in driver.get_cookies()}
    assert cookies, "Precondition failed: the browser holds no cookie after signing in"

    response = account.api.send("GET", "/accounts/me", authenticated=False, cookies=cookies)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_a_password_reset_on_the_website_signs_the_api_out(
    new_account: NewAccount,
    accounts: Accounts,
    settings: Settings,
    mailbox: Mailbox,
    forgot_password_page: ForgotPasswordPage,
    reset_password_page: ResetPasswordPage,
) -> None:
    """Whoever held an access token before the reset must not keep it: the password changed."""
    account = new_account(AccountStage.REGISTERED)
    new_password = DataFactory.password()
    accounts.adopt(account.user, new_password)  # the token used by the clean-up will be revoked
    assert account.api.get_account().status_code == HTTPStatus.OK, "Precondition: token works"

    forgot_password_page.open()
    forgot_password_page.request_password_reset(account.user.email)
    link = mailbox.wait_for_reset_link(account.user.email, settings.reset_mail_subject)
    reset_password_page.open(link)
    reset_password_page.reset_password(new_password, new_password)
    assert reset_password_page.is_login_page_opened(), "Precondition: the reset was not accepted"

    assert account.api.get_account().status_code == HTTPStatus.UNAUTHORIZED, (
        "The access token issued before the reset still works"
    )
    assert account.api.sign_in(account.user.email, account.user.password).status_code == 401
    assert account.api.sign_in(account.user.email, new_password).status_code == 201


def test_a_new_account_does_not_inherit_the_browser_session_of_a_deleted_one(
    new_account: NewAccount,
    accounts: Accounts,
    login_page: LoginPage,
    dashboard_page: DashboardPage,
) -> None:
    """The session of a deleted account dies with it, even if the address registers again."""
    account = new_account(AccountStage.SUBSCRIBED)
    login_page.open()
    login_page.login(account.user.email, account.user.password)
    assert login_page.is_redirected_to_dashboard(), "Precondition failed: sign-in on the website"
    assert account.api.delete_account().status_code == HTTPStatus.NO_CONTENT
    accounts.adopt(account.user)
    assert accounts.client().register(account.user).status_code == HTTPStatus.CREATED

    dashboard_page.navigate(Urls.DASHBOARD)  # the page may send the browser elsewhere

    assert dashboard_page.is_login_page_opened(), (
        "The browser session of the deleted account opened the new account "
        f"(on {dashboard_page.current_url})"
    )
