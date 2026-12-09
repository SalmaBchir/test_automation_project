from selenium.webdriver.common.by import By

from utils.locators import Locator
from utils.urls import Urls


class RegisterCompanyPageLocators:
    """Locators of the company registration page."""

    NAME_FIELD: Locator = (By.XPATH, "//input[@name='nom']")
    EMAIL_FIELD: Locator = (By.XPATH, "//input[@name='email']")
    SIRET_FIELD: Locator = (By.XPATH, "//input[@name='siret']")
    CONNECTION_BUTTON: Locator = (By.CLASS_NAME, "btn")
    MESSAGE: Locator = (By.CLASS_NAME, "alert")
    LOGIN_LINK: Locator = (By.XPATH, f"//*[@href='{Urls.LOGIN}']")
