from framework.locators import Locator
from framework.locators.strategies import by_testid


class ResetPasswordPageLocators:
    """Locators of the reset-password page."""

    PASSWORD_FIELD: Locator = by_testid("password", fallback="input[name='password']")
    PASSWORD_CONFIRMATION_FIELD: Locator = by_testid(
        "password_confirmation", fallback="input[name='password_confirmation']"
    )
    RESET_BUTTON: Locator = by_testid("submit", fallback=".btn")
    MESSAGE: Locator = by_testid("form-message", fallback=".alert")
