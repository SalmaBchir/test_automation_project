"""Registration with blank required fields (decision table: one field at a time)."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.register_page_messages import RegisterPageMessages
from crm.pages.register_page import RegisterPage
from crm.urls import Urls
from tests.params import BLANK_VALUES

pytestmark = [pytest.mark.regression, pytest.mark.negative]


class TestRegisterEmptyFields:
    """Blank fields on the registration form."""

    @pytest.mark.parametrize(
        ("field", "expected"),
        [
            pytest.param("lastname", RegisterPageMessages.EMPTY_LASTNAME, id="lastname"),
            pytest.param("firstname", RegisterPageMessages.EMPTY_FIRSTNAME, id="firstname"),
            pytest.param("email", RegisterPageMessages.EMPTY_EMAIL, id="email"),
        ],
    )
    @pytest.mark.parametrize("blank", BLANK_VALUES)
    def test_register_blank_required_field(
        self, field: str, expected: str, blank: str, register_page: RegisterPage
    ) -> None:
        """Registration is refused when a required text field is empty or whitespace only."""
        register_page.open()
        register_page.register_user(DataFactory.user(**{field: blank}))

        assert_message(
            register_page.get_message(),
            expected,
            RegisterPageMessages,
            context=f"{field}={blank!r}",
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)

    @pytest.mark.parametrize("blank", BLANK_VALUES)
    def test_register_blank_password(self, blank: str, register_page: RegisterPage) -> None:
        """Registration is refused when the password (and its confirmation) is blank."""
        register_page.open()
        register_page.register_user(DataFactory.user(password=blank))

        assert_message(
            register_page.get_message(),
            RegisterPageMessages.EMPTY_PASSWORD,
            RegisterPageMessages,
            context=f"password {blank!r}",
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)

    def test_register_empty_password_confirmation(self, register_page: RegisterPage) -> None:
        """Registration is refused when the password confirmation is left empty."""
        user = DataFactory.user()
        register_page.open()
        register_page.register(
            lastname=user.lastname,
            firstname=user.firstname,
            email=user.email,
            password=user.password,
            password_confirmation="",
        )

        assert_message(
            register_page.get_message(),
            RegisterPageMessages.INVALID_PASSWORD_CONFIRMATION,
            RegisterPageMessages,
        )
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)
