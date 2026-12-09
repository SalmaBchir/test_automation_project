import pytest

from pages.register_company_page import RegisterCompanyPage
from tests.params import INVALID_EMAILS
from utils.assertions import assert_message
from utils.test_data import DataFactory
from utils.urls import Urls
from utils.validation_messages.register_company_page_messages import RegisterCompanyPageMessages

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
