"""Static content of the company registration page: title, button and link texts."""

import pytest

from crm.locators.register_company_page_locators import RegisterCompanyPageLocators
from crm.pages.register_company_page import RegisterCompanyPage
from crm.ui_texts.register_company_page_ui import RegisterCompanyPageUI

pytestmark = [
    pytest.mark.regression,
    pytest.mark.ui,
    pytest.mark.usefixtures("registered_user"),
]


class TestCompanyRegisterPageUI:
    """Titles and texts displayed on the company registration page."""

    def test_company_register_page_title(self, register_company_page: RegisterCompanyPage) -> None:
        """The company registration page has the expected title."""
        register_company_page.open()
        assert register_company_page.title == RegisterCompanyPageUI.REGISTER_COMPANY_PAGE_TITLE

    def test_connection_button_text(self, register_company_page: RegisterCompanyPage) -> None:
        """The submit button has the expected text."""
        register_company_page.open()
        actual = register_company_page.text_of(RegisterCompanyPageLocators.CONNECTION_BUTTON)
        assert actual == RegisterCompanyPageUI.CONNECTION_BUTTON

    def test_login_link_text(self, register_company_page: RegisterCompanyPage) -> None:
        """The login link has the expected text."""
        register_company_page.open()
        assert (
            register_company_page.text_of(RegisterCompanyPageLocators.LOGIN_LINK)
            == RegisterCompanyPageUI.LOGIN_LINK
        )
