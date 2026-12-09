"""Password reset request with a malformed e-mail address."""

import pytest

from crm.assertions import assert_message
from crm.messages.forgot_password_page_messages import ForgotPasswordPageMessages
from crm.pages.forgot_password_page import ForgotPasswordPage
from tests.params import INVALID_EMAILS

pytestmark = [pytest.mark.regression, pytest.mark.negative]


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_forgot_password_invalid(email: str, forgot_password_page: ForgotPasswordPage) -> None:
    """A reset request with a malformed e-mail address is refused."""
    forgot_password_page.open()

    forgot_password_page.request_password_reset(email)

    assert_message(
        forgot_password_page.get_message(),
        ForgotPasswordPageMessages.INVALID_EMAIL,
        ForgotPasswordPageMessages,
        context=f"e-mail {email!r}",
    )
