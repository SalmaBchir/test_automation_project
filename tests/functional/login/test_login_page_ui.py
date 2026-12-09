"""Static content of the login page: title and link texts."""

import pytest

from crm.locators.login_page_locators import LoginPageLocators
from crm.pages.login_page import LoginPage
from crm.ui_texts.login_page_ui import LoginPageUI

pytestmark = [pytest.mark.regression, pytest.mark.ui]


class TestLoginPageUI:
    """Titles and texts displayed on the login page."""

    def test_login_page_title(self, login_page: LoginPage) -> None:
        """The login page has the expected title."""
        login_page.open()
        assert login_page.title == LoginPageUI.LOGIN_PAGE_TITLE

    def test_forgot_password_link_text(self, login_page: LoginPage) -> None:
        """The 'forgot password' link has the expected text."""
        login_page.open()
        assert (
            login_page.text_of(LoginPageLocators.FORGOT_PASSWORD_LINK)
            == LoginPageUI.FORGOT_PASSWORD_LINK
        )

    def test_create_account_link_text(self, login_page: LoginPage) -> None:
        """The 'create account' link has the expected text."""
        login_page.open()
        assert (
            login_page.text_of(LoginPageLocators.CREATE_ACCOUNT_LINK)
            == LoginPageUI.CREATE_ACCOUNT_LINK
        )
