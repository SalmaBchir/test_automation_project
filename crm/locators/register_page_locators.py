from selenium.webdriver.common.by import By

from crm.urls import Urls
from framework.locators import Locator


class RegisterPageLocators:
    """Locators of the account creation page."""

    LASTNAME_FIELD: Locator = (By.XPATH, "//input[@name='nom']")
    FIRSTNAME_FIELD: Locator = (By.XPATH, "//input[@name='prenom']")
    EMAIL_FIELD: Locator = (By.XPATH, "//input[@name='email']")
    PASSWORD_FIELD: Locator = (By.XPATH, "//input[@name='password']")
    PASSWORD_CONFIRMATION_FIELD: Locator = (By.XPATH, "//input[@name='password_confirmation']")
    CONTINUE_BUTTON: Locator = (By.CLASS_NAME, "btn")
    MESSAGE: Locator = (By.CLASS_NAME, "invalid-feedback")
    LOGIN_LINK: Locator = (By.XPATH, f"//*[@href='{Urls.LOGIN}']")
