import pytest

from pages.forgot_password_page import ForgotPasswordPage
from utils.assertions import assert_message
from utils.test_data import DataFactory
from utils.validation_messages.forgot_password_page_messages import ForgotPasswordPageMessages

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
