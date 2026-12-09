from selenium.webdriver.common.by import By

from crm.urls import Urls
from framework.locators import Locator


class NavbarLocators:
    """Profile menu shown on every authenticated page."""

    PROFILE_TOGGLE: Locator = (By.CLASS_NAME, "btn-profil")
    PROFILE_ITEM: Locator = (By.XPATH, f"//*[@href='{Urls.PROFILE}']")
    HISTORY_ITEM: Locator = (By.XPATH, f"//*[@href='{Urls.COMPANY_HISTORY}']")
    LOGOUT_ITEM: Locator = (By.XPATH, f"//*[@href='{Urls.LOGOUT}']")
