import pytest

from pages.login_page import LoginPage
from utils.assertions import assert_message
from utils.test_data import DataFactory, UserData
from utils.urls import Urls
from utils.validation_messages.login_page_messages import LoginPageMessages

pytestmark = [pytest.mark.regression, pytest.mark.negative]


class TestLoginInvalid:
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
