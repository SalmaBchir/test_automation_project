"""Login with a malformed e-mail or a wrong password (negative tests)."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory, UserData
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.login_page import LoginPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.negative]


class TestLoginInvalid:
    """Malformed e-mail and wrong password on the login form."""

    def test_login_invalid_email(
        self, registered_user: UserData, opened_login_page: LoginPage
    ) -> None:
        """Login is refused when the e-mail address is malformed."""
        malformed = registered_user.email[:-3]

        opened_login_page.login(malformed, registered_user.password)

        assert_message(
            opened_login_page.get_message(),
            LoginPageMessages.INVALID_EMAIL,
            LoginPageMessages,
            context=f"e-mail {malformed!r}",
        )
        assert opened_login_page.is_on_page(Urls.LOGIN)

    def test_login_wrong_password(
        self, registered_user: UserData, opened_login_page: LoginPage
    ) -> None:
        """Login is refused when the password does not match the account."""
        opened_login_page.login(
            registered_user.email, DataFactory.mismatching(registered_user.password)
        )

        assert_message(
            opened_login_page.get_message(),
            LoginPageMessages.WRONG_CREDENTIALS,
            LoginPageMessages,
        )
        assert opened_login_page.is_on_page(Urls.LOGIN)
