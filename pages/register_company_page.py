from pages.base_page import BasePage
from utils.locators.register_company_page_locators import RegisterCompanyPageLocators
from utils.test_data import CompanyData
from utils.urls import Urls


class RegisterCompanyPage(BasePage):
    """Company registration page (step 2 of onboarding, needs a signed-in user)."""

    def open(self) -> None:
        """Open the company registration page."""
        self.open_url(Urls.REGISTER_COMPANY)

    def register_company(self, *, name: str, email: str, siret: str) -> None:
        """Fill and submit the company form with arbitrary values."""
        self.type_text(RegisterCompanyPageLocators.NAME_FIELD, name)
        self.type_text(RegisterCompanyPageLocators.EMAIL_FIELD, email)
        self.type_text(RegisterCompanyPageLocators.SIRET_FIELD, siret)
        self.click(RegisterCompanyPageLocators.CONNECTION_BUTTON)

    def register_company_data(self, company: CompanyData) -> None:
        """Fill and submit the company form from a :class:`CompanyData`."""
        self.register_company(name=company.name, email=company.email, siret=company.siret)

    def click_login_link(self) -> None:
        """Follow the link back to the login page."""
        self.click(RegisterCompanyPageLocators.LOGIN_LINK)

    def get_message(self) -> str:
        """Return the first validation error displayed on the form."""
        return self.text_of(RegisterCompanyPageLocators.MESSAGE)

    def is_company_registration_successful(self) -> bool:
        """Whether a new company landed on the subscription page, where an offer is picked."""
        return self.wait_for_url(Urls.SUBSCRIPTION)
