"""Login with credentials of an account that does not exist."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.login_page import LoginPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.negative]


def test_login_unregistered(login_page: LoginPage) -> None:
    """Credentials of an account that does not exist are rejected."""
    login_page.open()

    login_page.login(DataFactory.valid_email(), DataFactory.password())

    assert_message(login_page.get_message(), LoginPageMessages.WRONG_CREDENTIALS, LoginPageMessages)
    assert login_page.is_on_page(Urls.LOGIN), "An unregistered user must stay on the login page"
