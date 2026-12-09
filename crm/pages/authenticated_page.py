from crm.locators.navbar_locators import NavbarLocators
from framework.base_page import BasePage


class AuthenticatedPage(BasePage):
    """Pages that show the profile menu once the user is signed in."""

    def logout(self) -> None:
        """Open the profile menu and sign out."""
        self.click(NavbarLocators.PROFILE_TOGGLE)
        self.click(NavbarLocators.LOGOUT_ITEM)

    def is_logout_successful(self) -> bool:
        """Whether signing out brought the browser back to the login page."""
        return self.is_login_page_opened()
