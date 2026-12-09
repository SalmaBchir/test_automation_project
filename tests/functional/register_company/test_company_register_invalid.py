"""Company registration with a malformed company e-mail (equivalence partitioning)."""

import pytest

from crm.assertions import assert_message
from crm.data import DataFactory
from crm.messages.register_company_page_messages import RegisterCompanyPageMessages
from crm.pages.register_company_page import RegisterCompanyPage
from crm.urls import Urls
from tests.params import INVALID_EMAILS

pytestmark = [
    pytest.mark.regression,
    pytest.mark.negative,
    pytest.mark.usefixtures("registered_user"),
]


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_company_register_invalid_email(
    email: str, register_company_page: RegisterCompanyPage
) -> None:
    """Company registration is refused when the company e-mail is malformed."""
    register_company_page.register_company_data(DataFactory.company(email=email))

    assert_message(
        register_company_page.get_message(),
        RegisterCompanyPageMessages.INVALID_EMAIL,
        RegisterCompanyPageMessages,
        context=f"e-mail {email!r}",
    )
    assert register_company_page.is_on_page(Urls.REGISTER_COMPANY)
