"""Static content of the registration page: title, button and link texts."""

import pytest

from crm.locators.register_page_locators import RegisterPageLocators
from crm.pages.register_page import RegisterPage
from crm.ui_texts.register_page_ui import RegisterPageUI

pytestmark = [pytest.mark.regression, pytest.mark.ui]


class TestRegisterPageUI:
    """Titles and texts displayed on the registration page."""

    def test_register_page_title(self, register_page: RegisterPage) -> None:
        """The registration page has the expected title."""
        register_page.open()
        assert register_page.title == RegisterPageUI.REGISTER_PAGE_TITLE

    def test_continue_button_text(self, register_page: RegisterPage) -> None:
        """The 'continue' button has the expected text."""
        register_page.open()
        assert (
            register_page.text_of(RegisterPageLocators.CONTINUE_BUTTON)
            == RegisterPageUI.CONTINUE_BUTTON
        )

    def test_login_link_text(self, register_page: RegisterPage) -> None:
        """The login link has the expected text."""
        register_page.open()
        assert register_page.text_of(RegisterPageLocators.LOGIN_LINK) == RegisterPageUI.LOGIN_LINK
