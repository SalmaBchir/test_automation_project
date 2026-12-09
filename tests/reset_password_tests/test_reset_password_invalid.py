import pytest

from tests.params import SHORT_PASSWORDS
from tests.reset_password_tests.conftest import ResetSession
from utils.assertions import assert_message
from utils.test_data import DataFactory
from utils.validation_messages.reset_password_page_messages import ResetPasswordPageMessages

pytestmark = [pytest.mark.regression, pytest.mark.negative, pytest.mark.mailbox]


@pytest.mark.parametrize("password", SHORT_PASSWORDS)
def test_reset_password_below_minimum_length(
    password: str, reset_password_session: ResetSession
) -> None:
    """The reset is refused when the new password is shorter than 8 characters."""
    page = reset_password_session.page

    page.reset_password(password, password)

    assert_message(
        page.get_message(),
        ResetPasswordPageMessages.INVALID_PASSWORD,
        ResetPasswordPageMessages,
        context=f"a {len(password)}-character password",
    )
    assert page.is_reset_password_page_opened()


def test_reset_password_confirmation_mismatch(reset_password_session: ResetSession) -> None:
    """The reset is refused when the confirmation differs from the new password."""
    page = reset_password_session.page
    password = DataFactory.password()

    page.reset_password(password, DataFactory.mismatching(password))

    assert_message(
        page.get_message(),
        ResetPasswordPageMessages.INVALID_PASSWORD_CONFIRMATION,
        ResetPasswordPageMessages,
    )
    assert page.is_reset_password_page_opened()
