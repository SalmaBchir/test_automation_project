from pages.base_page import BasePage
from utils.locators.register_company_page_locators import RegisterCompanyPageLocators
from utils.test_data import CompanyData
from utils.urls import Urls


class RegisterCompanyPage(BasePage):
    """Company registration page (step 2 of onboarding, needs a signed-in user)."""

    def open(self) -> None:
        self.open_url(Urls.REGISTER_COMPANY)

    def register_company(self, *, name: str, email: str, siret: str) -> None:
        self.type_text(RegisterCompanyPageLocators.NAME_FIELD, name)
        self.type_text(RegisterCompanyPageLocators.EMAIL_FIELD, email)
        self.type_text(RegisterCompanyPageLocators.SIRET_FIELD, siret)
        self.click(RegisterCompanyPageLocators.CONNECTION_BUTTON)

    def register_company_data(self, company: CompanyData) -> None:
        self.register_company(name=company.name, email=company.email, siret=company.siret)

    def click_login_link(self) -> None:
        self.click(RegisterCompanyPageLocators.LOGIN_LINK)

    def get_message(self) -> str:
        return self.text_of(RegisterCompanyPageLocators.MESSAGE)

    def is_company_registration_successful(self) -> bool:
        """A new company lands on the subscription page to pick an offer."""
        return self.wait_for_url(Urls.SUBSCRIPTION)
