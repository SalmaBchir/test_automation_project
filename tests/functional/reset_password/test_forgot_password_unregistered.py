"""Password reset request for an address without an account."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.forgot_password_page_messages import ForgotPasswordPageMessages
from crm.pages.forgot_password_page import ForgotPasswordPage

pytestmark = [pytest.mark.regression, pytest.mark.negative]


def test_forgot_password_unregistered(forgot_password_page: ForgotPasswordPage) -> None:
    """A reset request for an unregistered e-mail address is refused."""
    forgot_password_page.open()

    forgot_password_page.request_password_reset(DataFactory.valid_email())

    assert_message(
        forgot_password_page.get_message(),
        ForgotPasswordPageMessages.UNREGISTERED_EMAIL,
        ForgotPasswordPageMessages,
    )
