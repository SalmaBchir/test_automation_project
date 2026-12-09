from crm.urls import Urls
from framework.locators import Locator
from framework.locators.strategies import by_testid


class RegisterCompanyPageLocators:
    """Locators of the company registration page."""

    NAME_FIELD: Locator = by_testid("nom", fallback="input[name='nom']")
    EMAIL_FIELD: Locator = by_testid("email", fallback="input[name='email']")
    SIRET_FIELD: Locator = by_testid("siret", fallback="input[name='siret']")
    CONNECTION_BUTTON: Locator = by_testid("submit", fallback=".btn")
    MESSAGE: Locator = by_testid("form-message", fallback=".alert")
    LOGIN_LINK: Locator = by_testid("login-link", fallback=f"a[href='{Urls.LOGIN}']")
