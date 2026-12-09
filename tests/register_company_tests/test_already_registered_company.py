import pytest

from pages.login_page import LoginPage
from pages.register_company_page import RegisterCompanyPage
from pages.register_page import RegisterPage
from pages.subscription_page import SubscriptionPage
from utils.assertions import assert_message
from utils.test_data import CompanyData, DataFactory, UserData
from utils.urls import Urls
from utils.validation_messages.register_company_page_messages import RegisterCompanyPageMessages

pytestmark = [pytest.mark.regression, pytest.mark.negative]


@pytest.mark.parametrize(
    "different_identity",
    [
        pytest.param(False, id="same-name-and-siret"),
        pytest.param(True, id="different-name-and-siret"),
    ],
)
def test_already_registered_company(
    registered_user_with_company: tuple[UserData, CompanyData],
    subscription_page: SubscriptionPage,
    login_page: LoginPage,
    register_page: RegisterPage,
    register_company_page: RegisterCompanyPage,
    *,
    different_identity: bool,
) -> None:
    """A company e-mail that is already registered cannot be used by a second account."""
    _, company = registered_user_with_company
    subscription_page.logout()
    assert subscription_page.is_logout_successful(), "Precondition failed: logout"
    login_page.click_create_account_link()
    assert login_page.is_register_page_opened(), "Precondition failed: open the registration page"
    register_page.register_user(DataFactory.user())
    assert register_page.is_registration_successful(), "Precondition failed: register a second user"

    duplicate = (
        DataFactory.company(email=company.email)
        if different_identity
        else DataFactory.company(email=company.email, name=company.name, siret=company.siret)
    )
    register_company_page.register_company_data(duplicate)

    assert_message(
        register_company_page.get_message(),
        RegisterCompanyPageMessages.ALREADY_REGISTERED,
        RegisterCompanyPageMessages,
    )
    assert register_company_page.is_on_page(Urls.REGISTER_COMPANY)
