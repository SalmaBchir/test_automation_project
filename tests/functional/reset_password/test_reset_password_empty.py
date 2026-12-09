"""Setting a new password with a blank password or confirmation (needs the e-mailed link)."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.reset_password_page_messages import ResetPasswordPageMessages
from tests.functional.reset_password.conftest import ResetSession
from tests.params import BLANK_VALUES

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
