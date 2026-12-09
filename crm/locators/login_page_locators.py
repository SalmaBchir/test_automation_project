from crm.urls import Urls
from framework.locators import Locator
from framework.locators.strategies import by_testid


class LoginPageLocators:
    """Locators of the login page."""

    EMAIL_FIELD: Locator = by_testid("email", fallback="input[name='email']")
    PASSWORD_FIELD: Locator = by_testid("password", fallback="input[name='password']")
    LOGIN_BUTTON: Locator = by_testid("submit", fallback="button[type='submit']")
    MESSAGE: Locator = by_testid("form-message", fallback=".alert")
    FORGOT_PASSWORD_LINK: Locator = by_testid(
        "forgot-password-link", fallback=f"a[href='{Urls.FORGOT_PASSWORD}']"
    )
    CREATE_ACCOUNT_LINK: Locator = by_testid(
        "create-account-link", fallback=f"a[href='{Urls.CREATE_ACCOUNT}']"
    )
