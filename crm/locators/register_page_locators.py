from crm.urls import Urls
from framework.locators import Locator
from framework.locators.strategies import by_testid


class RegisterPageLocators:
    """Locators of the account creation page."""

    LASTNAME_FIELD: Locator = by_testid("nom", fallback="input[name='nom']")
    FIRSTNAME_FIELD: Locator = by_testid("prenom", fallback="input[name='prenom']")
    EMAIL_FIELD: Locator = by_testid("email", fallback="input[name='email']")
    PASSWORD_FIELD: Locator = by_testid("password", fallback="input[name='password']")
    PASSWORD_CONFIRMATION_FIELD: Locator = by_testid(
        "password_confirmation", fallback="input[name='password_confirmation']"
    )
    CONTINUE_BUTTON: Locator = by_testid("submit", fallback=".btn")
    MESSAGE: Locator = by_testid("field-error", fallback=".invalid-feedback")
    LOGIN_LINK: Locator = by_testid("login-link", fallback=f"a[href='{Urls.LOGIN}']")
