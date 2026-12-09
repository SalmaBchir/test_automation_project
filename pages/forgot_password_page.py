from pages.base_page import BasePage
from utils.locators.forgot_password_page_locators import ForgotPasswordPageLocators
from utils.urls import Urls


class ForgotPasswordPage(BasePage):
    """Form that e-mails a password-reset link."""

    def open(self) -> None:
        self.open_url(Urls.FORGOT_PASSWORD)

    def request_password_reset(self, email: str) -> None:
        self.type_text(ForgotPasswordPageLocators.EMAIL_FIELD, email)
        self.click(ForgotPasswordPageLocators.SEND_BUTTON)

    def get_message(self) -> str:
        return self.text_of(ForgotPasswordPageLocators.MESSAGE)
