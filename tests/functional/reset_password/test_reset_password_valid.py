"""End-to-end: reset the password from the e-mailed link, then log in with it."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.login_page import LoginPage
from tests.functional.reset_password.conftest import ResetSession

pytestmark = [pytest.mark.regression, pytest.mark.mailbox]


def test_reset_password_valid(reset_password_session: ResetSession, login_page: LoginPage) -> None:
    """A user resets the password from the e-mailed link, then logs in with the new password."""
    new_password = DataFactory.password()

    reset_password_session.page.reset_password(new_password, new_password)

    assert reset_password_session.page.is_login_page_opened(), (
        f"Not redirected to the login page (on {login_page.current_url})"
    )
    assert_message(
        login_page.get_message(), LoginPageMessages.RESET_PASSWORD_SUCCESS, LoginPageMessages
    )
    login_page.login(reset_password_session.email, new_password)
    assert login_page.is_redirected_to_company_registration(), (
        f"Login with the new password failed (on {login_page.current_url})"
    )
