from crm.locators.forgot_password_page_locators import ForgotPasswordPageLocators
from crm.urls import Urls
from framework.base_page import BasePage


class ForgotPasswordPage(BasePage):
    """Form that e-mails a password-reset link."""

    def open(self) -> None:
        """Open the forgot-password page."""
        self.open_url(Urls.FORGOT_PASSWORD)

    def request_password_reset(self, email: str) -> None:
        """Enter ``email`` and submit the form."""
        self.type_text(ForgotPasswordPageLocators.EMAIL_FIELD, email)
        self.click(ForgotPasswordPageLocators.SEND_BUTTON)

    def get_message(self) -> str:
        """Return the message displayed after submitting the form (error or confirmation)."""
        return self.text_of(ForgotPasswordPageLocators.MESSAGE)
