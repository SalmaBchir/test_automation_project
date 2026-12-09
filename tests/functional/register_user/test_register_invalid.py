"""Registration with a malformed e-mail, a too short password or a mismatching confirmation."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.register_page_messages import RegisterPageMessages
from crm.pages.register_page import RegisterPage
from crm.urls import Urls
from tests.params import INVALID_EMAILS, SHORT_PASSWORDS

pytestmark = [pytest.mark.regression, pytest.mark.negative]


class TestRegisterInvalidFields:
    """Invalid values on the registration form."""

    @pytest.mark.parametrize("email", INVALID_EMAILS)
    def test_register_invalid_email(self, email: str, register_page: RegisterPage) -> None:
        """Registration is refused when the e-mail address is malformed."""
        register_page.open()
        register_page.register_user(DataFactory.user(email=email))

        assert_message(
            register_page.get_message(),
            RegisterPageMessages.INVALID_EMAIL,
            RegisterPageMessages,
            context=f"e-mail {email!r}",
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)

    @pytest.mark.parametrize("password", SHORT_PASSWORDS)
    def test_register_password_below_minimum_length(
        self, password: str, register_page: RegisterPage
    ) -> None:
        """Registration is refused when the password is shorter than 8 characters."""
        register_page.open()
        register_page.register_user(DataFactory.user(password=password))

        assert_message(
            register_page.get_message(),
            RegisterPageMessages.INVALID_PASSWORD,
            RegisterPageMessages,
            context=f"a {len(password)}-character password",
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)

    def test_register_password_confirmation_mismatch(self, register_page: RegisterPage) -> None:
        """Registration is refused when the confirmation differs from the password."""
        user = DataFactory.user()
        register_page.open()
        register_page.register(
            lastname=user.lastname,
            firstname=user.firstname,
            email=user.email,
            password=user.password,
            password_confirmation=DataFactory.mismatching(user.password),
        )

        assert_message(
            register_page.get_message(),
            RegisterPageMessages.INVALID_PASSWORD_CONFIRMATION,
            RegisterPageMessages,
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)
