"""Navigation from the company registration page."""

import pytest

from crm.pages.register_company_page import RegisterCompanyPage

pytestmark = pytest.mark.regression


@pytest.mark.usefixtures("registered_user")
def test_navigate_to_login_page(register_company_page: RegisterCompanyPage) -> None:
    """The login link on the company registration page opens the login page."""
    register_company_page.click_login_link()
    assert register_company_page.is_login_page_opened(), (
        f"Landed on {register_company_page.current_url}"
    )
