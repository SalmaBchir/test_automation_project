"""Login with an empty or blank e-mail or password (equivalence partitioning: blank values)."""

import pytest

from crm.assertions import assert_message
from crm.data import UserData
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.login_page import LoginPage
from crm.urls import Urls
from tests.params import BLANK_VALUES

pytestmark = [pytest.mark.regression, pytest.mark.negative]


class TestLoginEmptyFields:
    """Blank e-mail or password on the login form."""

    @pytest.mark.parametrize("password", BLANK_VALUES)
    def test_login_empty_password(
        self, password: str, registered_user: UserData, opened_login_page: LoginPage
    ) -> None:
        """Login is refused when the password is empty or whitespace only."""
        opened_login_page.login(registered_user.email, password)

        assert_message(
            opened_login_page.get_message(),
            LoginPageMessages.EMPTY_PASSWORD,
            LoginPageMessages,
            context=f"password {password!r}",
        )
        assert opened_login_page.is_on_page(Urls.LOGIN)

    @pytest.mark.parametrize("email", BLANK_VALUES)
    def test_login_empty_email(
        self, email: str, registered_user: UserData, opened_login_page: LoginPage
    ) -> None:
        """Login is refused when the e-mail is empty or whitespace only."""
        opened_login_page.login(email, registered_user.password)

        assert_message(
            opened_login_page.get_message(),
            LoginPageMessages.EMPTY_EMAIL,
            LoginPageMessages,
            context=f"e-mail {email!r}",
        )
        assert opened_login_page.is_on_page(Urls.LOGIN)
