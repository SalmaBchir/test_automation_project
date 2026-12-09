import pytest

from pages.forgot_password_page import ForgotPasswordPage
from tests.params import BLANK_VALUES
from utils.assertions import assert_message
from utils.validation_messages.forgot_password_page_messages import ForgotPasswordPageMessages

pytestmark = [pytest.mark.regression, pytest.mark.negative]


@pytest.mark.parametrize("email", BLANK_VALUES)
def test_forgot_password_empty(email: str, forgot_password_page: ForgotPasswordPage) -> None:
    """A reset request without an e-mail address (empty or whitespace) is refused."""
    forgot_password_page.open()

    forgot_password_page.request_password_reset(email)

    assert_message(
        forgot_password_page.get_message(),
        ForgotPasswordPageMessages.EMPTY_EMAIL,
        ForgotPasswordPageMessages,
        context=f"e-mail {email!r}",
    )
