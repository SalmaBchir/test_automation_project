"""Access control: the company registration page requires a signed-in user."""

import pytest

from crm.pages.register_company_page import RegisterCompanyPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.negative]


def test_direct_access_requires_login(register_company_page: RegisterCompanyPage) -> None:
    """Opening the company registration page without being signed in redirects to the login page."""
    register_company_page.navigate(Urls.REGISTER_COMPANY)

    assert register_company_page.is_login_page_opened(), (
        f"Anonymous access to the company registration page was not redirected to the login page "
        f"(on {register_company_page.current_url})"
    )
