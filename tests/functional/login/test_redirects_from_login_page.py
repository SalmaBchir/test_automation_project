"""Navigation from the login page to the forgot-password and registration pages."""

import pytest

from crm.pages.login_page import LoginPage

pytestmark = pytest.mark.regression


class TestRedirectsFromLoginPage:
    """Links of the login page."""

    def test_navigate_to_forgot_password_page(self, login_page: LoginPage) -> None:
        """The 'forgot password' link opens the forgot-password page."""
        login_page.open()
        login_page.click_forgot_password_link()
        assert login_page.is_forgot_password_page_opened(), f"Landed on {login_page.current_url}"

    def test_navigate_to_create_account_page(self, login_page: LoginPage) -> None:
        """The 'create account' link opens the user registration page."""
        login_page.open()
        login_page.click_create_account_link()
        assert login_page.is_register_page_opened(), f"Landed on {login_page.current_url}"
