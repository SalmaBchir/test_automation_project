import pytest

from tests.params import BLANK_VALUES
from tests.reset_password_tests.conftest import ResetSession
from utils.assertions import assert_message
from utils.test_data import DataFactory
from utils.validation_messages.reset_password_page_messages import ResetPasswordPageMessages

pytestmark = [pytest.mark.regression, pytest.mark.negative, pytest.mark.mailbox]


@pytest.mark.parametrize("blank", BLANK_VALUES)
def test_reset_password_blank_new_password(
    blank: str, reset_password_session: ResetSession
) -> None:
    """The reset is refused when the new password is empty or whitespace only."""
    page = reset_password_session.page

    page.reset_password(blank, DataFactory.password())

    assert_message(
        page.get_message(),
        ResetPasswordPageMessages.EMPTY_PASSWORD,
        ResetPasswordPageMessages,
        context=f"password {blank!r}",
    )
    assert page.is_reset_password_page_opened()


@pytest.mark.parametrize("blank", BLANK_VALUES)
def test_reset_password_blank_confirmation(
    blank: str, reset_password_session: ResetSession
) -> None:
    """The reset is refused when the confirmation is empty or whitespace only."""
    page = reset_password_session.page

    page.reset_password(DataFactory.password(), blank)

    assert_message(
        page.get_message(),
        ResetPasswordPageMessages.EMPTY_PASSWORD_CONFIRMATION,
        ResetPasswordPageMessages,
        context=f"confirmation {blank!r}",
    )
    assert page.is_reset_password_page_opened()
