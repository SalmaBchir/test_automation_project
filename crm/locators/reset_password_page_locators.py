from selenium.webdriver.common.by import By

from framework.locators import Locator


class ResetPasswordPageLocators:
    """Locators of the reset-password page."""

    PASSWORD_FIELD: Locator = (By.XPATH, "//input[@name='password']")
    PASSWORD_CONFIRMATION_FIELD: Locator = (By.XPATH, "//input[@name='password_confirmation']")
    RESET_BUTTON: Locator = (By.CLASS_NAME, "btn")
    MESSAGE: Locator = (By.CLASS_NAME, "alert")
