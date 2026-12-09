"""Happy path: a signed-in user registers a company."""

import pytest

from crm.data import DataFactory
from crm.pages.register_company_page import RegisterCompanyPage

pytestmark = [pytest.mark.smoke, pytest.mark.regression]


@pytest.mark.usefixtures("registered_user")
def test_company_register_valid(register_company_page: RegisterCompanyPage) -> None:
    """A signed-in user registers a valid company and moves on to the subscription page."""
    company = DataFactory.company()

    register_company_page.register_company_data(company)

    assert register_company_page.is_company_registration_successful(), (
        f"Registration of company {company.email} did not reach the subscription page "
        f"(on {register_company_page.current_url})"
    )
