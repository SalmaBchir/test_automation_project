from pages.base_page import BasePage
from utils.locators.reset_password_page_locators import ResetPasswordPageLocators
from utils.urls import Urls


class ResetPasswordPage(BasePage):
    """Page opened from the link of the reset e-mail."""

    def open(self, reset_link: str) -> None:
        self.navigate(reset_link)

    def is_reset_password_page_opened(self) -> bool:
        return self.wait_for_url_containing(Urls.RESET_PASSWORD)

    def reset_password(self, password: str, password_confirmation: str) -> None:
        self.type_text(ResetPasswordPageLocators.PASSWORD_FIELD, password, sensitive=True)
        self.type_text(
            ResetPasswordPageLocators.PASSWORD_CONFIRMATION_FIELD,
            password_confirmation,
            sensitive=True,
        )
        self.click(ResetPasswordPageLocators.RESET_BUTTON)

    def get_message(self) -> str:
        return self.text_of(ResetPasswordPageLocators.MESSAGE)
