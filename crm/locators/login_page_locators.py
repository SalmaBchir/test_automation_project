from selenium.webdriver.common.by import By

from crm.urls import Urls
from framework.locators import Locator


class LoginPageLocators:
    """Locators of the login page."""

    EMAIL_FIELD: Locator = (By.XPATH, "//input[@name='email']")
    PASSWORD_FIELD: Locator = (By.XPATH, "//input[@name='password']")
    LOGIN_BUTTON: Locator = (By.XPATH, "//button[@type='submit']")
    MESSAGE: Locator = (By.CLASS_NAME, "alert")
    FORGOT_PASSWORD_LINK: Locator = (By.XPATH, f"//*[@href='{Urls.FORGOT_PASSWORD}']")
    CREATE_ACCOUNT_LINK: Locator = (By.XPATH, f"//*[@href='{Urls.CREATE_ACCOUNT}']")
