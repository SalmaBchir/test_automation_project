"""Registration with an e-mail address that already has an account (error guessing: duplicates)."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory, UserData
from crm.messages.register_page_messages import RegisterPageMessages
from crm.pages.register_page import RegisterPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.negative]


@pytest.mark.parametrize(
    "different_names",
    [pytest.param(False, id="same-names"), pytest.param(True, id="different-names")],
)
def test_already_registered(
    registered_user: UserData, register_page: RegisterPage, *, different_names: bool
) -> None:
    """An e-mail address that is already registered cannot be used again."""
    register_page.navigate_back()
    duplicate = (
        DataFactory.user(
            email=registered_user.email,
            password=registered_user.password,
            lastname="Other",
            firstname="Person",
        )
        if different_names
        else registered_user
    )

    register_page.register_user(duplicate)

    assert_message(
        register_page.get_message(), RegisterPageMessages.ALREADY_REGISTERED, RegisterPageMessages
    )
    assert register_page.is_on_page(Urls.CREATE_ACCOUNT)
