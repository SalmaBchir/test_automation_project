from framework.locators import Locator
from framework.locators.strategies import by_testid


class ForgotPasswordPageLocators:
    """Locators of the forgot-password page."""

    EMAIL_FIELD: Locator = by_testid("email", fallback="input[name='email']")
    SEND_BUTTON: Locator = by_testid("submit", fallback=".btn")
    MESSAGE: Locator = by_testid("form-message", fallback=".alert")
