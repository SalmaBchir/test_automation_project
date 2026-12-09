from crm.urls import Urls
from framework.locators import Locator
from framework.locators.strategies import by_testid


class NavbarLocators:
    """Profile menu shown on every authenticated page."""

    PROFILE_TOGGLE: Locator = by_testid("profile-menu", fallback=".btn-profil")
    PROFILE_ITEM: Locator = by_testid("profile-link", fallback=f"a[href='{Urls.PROFILE}']")
    HISTORY_ITEM: Locator = by_testid("history-link", fallback=f"a[href='{Urls.COMPANY_HISTORY}']")
    LOGOUT_ITEM: Locator = by_testid("logout-link", fallback=f"a[href='{Urls.LOGOUT}']")
