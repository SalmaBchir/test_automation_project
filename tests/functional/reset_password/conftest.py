"""Fixture that walks through the e-mail part of the password-reset flow."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.mailbox import Mailbox
from crm.messages.forgot_password_page_messages import ForgotPasswordPageMessages
from crm.pages.forgot_password_page import ForgotPasswordPage
from crm.pages.login_page import LoginPage
from crm.pages.register_page import RegisterPage
from crm.pages.reset_password_page import ResetPasswordPage
from framework.config import Settings


@dataclass(frozen=True)
class ResetSession:
    """A registered user and the reset-password page opened from the e-mailed link."""

    email: str
    page: ResetPasswordPage


@pytest.fixture
def reset_password_session(
    settings: Settings,
    mailbox: Mailbox,
    register_page: RegisterPage,
    login_page: LoginPage,
    forgot_password_page: ForgotPasswordPage,
    reset_password_page: ResetPasswordPage,
) -> ResetSession:
    """A registered user who requested a reset and opened the link received by e-mail."""
    email = mailbox.new_address()
    register_page.open()
    register_page.register_user(DataFactory.user(email=email))
    assert register_page.is_registration_successful(), "Precondition failed: user registration"
    register_page.click_login_link()
    assert login_page.is_login_page_opened(), "Precondition failed: open the login page"
    login_page.click_forgot_password_link()
    assert login_page.is_forgot_password_page_opened(), "Precondition failed: open forgot password"

    forgot_password_page.request_password_reset(email)
    assert_message(
        forgot_password_page.get_message(),
        ForgotPasswordPageMessages.SUCCESS_MESSAGE,
        ForgotPasswordPageMessages,
    )

    link = mailbox.wait_for_reset_link(email, settings.reset_mail_subject)
    reset_password_page.open(link)
    assert reset_password_page.is_reset_password_page_opened(), (
        f"Precondition failed: the e-mail link did not open the reset page "
        f"(on {reset_password_page.current_url})"
    )
    return ResetSession(email=email, page=reset_password_page)
