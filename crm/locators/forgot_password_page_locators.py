from selenium.webdriver.common.by import By

from framework.locators import Locator


class ForgotPasswordPageLocators:
    """Locators of the forgot-password page."""

    EMAIL_FIELD: Locator = (By.XPATH, "//input[@name='email']")
    SEND_BUTTON: Locator = (By.CLASS_NAME, "btn")
    MESSAGE: Locator = (By.CLASS_NAME, "alert")
