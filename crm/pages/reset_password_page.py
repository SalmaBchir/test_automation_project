from crm.locators.reset_password_page_locators import ResetPasswordPageLocators
from crm.urls import Urls
from framework.base_page import BasePage


class ResetPasswordPage(BasePage):
    """Page opened from the link of the reset e-mail."""

    def open(self, reset_link: str) -> None:
        """Open the reset link received by e-mail."""
        self.navigate(reset_link)

    def is_reset_password_page_opened(self) -> bool:
        """Whether the reset-password form is displayed."""
        return self.wait_for_url_containing(Urls.RESET_PASSWORD)

    def reset_password(self, password: str, password_confirmation: str) -> None:
        """Enter the new password and its confirmation, then submit."""
        self.type_text(ResetPasswordPageLocators.PASSWORD_FIELD, password, sensitive=True)
        self.type_text(
            ResetPasswordPageLocators.PASSWORD_CONFIRMATION_FIELD,
            password_confirmation,
            sensitive=True,
        )
        self.click(ResetPasswordPageLocators.RESET_BUTTON)

    def get_message(self) -> str:
        """Return the message displayed after submitting the form."""
        return self.text_of(ResetPasswordPageLocators.MESSAGE)
