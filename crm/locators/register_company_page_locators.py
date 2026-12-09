from selenium.webdriver.common.by import By

from crm.urls import Urls
from framework.locators import Locator


class RegisterCompanyPageLocators:
    """Locators of the company registration page."""

    NAME_FIELD: Locator = (By.XPATH, "//input[@name='nom']")
    EMAIL_FIELD: Locator = (By.XPATH, "//input[@name='email']")
    SIRET_FIELD: Locator = (By.XPATH, "//input[@name='siret']")
    CONNECTION_BUTTON: Locator = (By.CLASS_NAME, "btn")
    MESSAGE: Locator = (By.CLASS_NAME, "alert")
    LOGIN_LINK: Locator = (By.XPATH, f"//*[@href='{Urls.LOGIN}']")
