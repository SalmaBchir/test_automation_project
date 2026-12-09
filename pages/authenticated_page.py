from pages.base_page import BasePage
from utils.locators.navbar_locators import NavbarLocators


class AuthenticatedPage(BasePage):
    """Pages that show the profile menu once the user is signed in."""

    def logout(self) -> None:
        self.click(NavbarLocators.PROFILE_TOGGLE)
        self.click(NavbarLocators.LOGOUT_ITEM)

    def is_logout_successful(self) -> bool:
        return self.is_login_page_opened()
