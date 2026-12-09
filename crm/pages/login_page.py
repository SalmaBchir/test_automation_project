from crm.locators.login_page_locators import LoginPageLocators
from crm.pages.crm_page import CrmPage
from crm.urls import Urls


class LoginPage(CrmPage):
    """Login page."""

    def open(self) -> None:
        """Open the login page."""
        self.open_url(Urls.LOGIN)

    def login(self, email: str, password: str) -> None:
        """Sign in with ``email`` and ``password`` (the password is masked in logs)."""
        self.type_text(LoginPageLocators.EMAIL_FIELD, email)
        self.type_text(LoginPageLocators.PASSWORD_FIELD, password, sensitive=True)
        self.click(LoginPageLocators.LOGIN_BUTTON)

    def click_forgot_password_link(self) -> None:
        """Follow the 'forgot password' link."""
        self.click(LoginPageLocators.FORGOT_PASSWORD_LINK)

    def click_create_account_link(self) -> None:
        """Follow the 'create account' link."""
        self.click(LoginPageLocators.CREATE_ACCOUNT_LINK)

    def type_credentials(self, email: str, password: str) -> None:
        """Fill the form without submitting it (to test keyboard submission)."""
        self.type_text(LoginPageLocators.EMAIL_FIELD, email)
        self.type_text(LoginPageLocators.PASSWORD_FIELD, password, sensitive=True)

    def focus_email_field(self) -> None:
        """Put the keyboard focus in the e-mail field."""
        self.click(LoginPageLocators.EMAIL_FIELD)

    def password_field_type(self) -> str | None:
        """``type`` attribute of the password input (``password`` keeps the value masked)."""
        return self.attribute_of(LoginPageLocators.PASSWORD_FIELD, "type")

    def get_message(self) -> str:
        """Return the validation error or confirmation banner shown above the form."""
        return self.text_of(LoginPageLocators.MESSAGE)

    # Where a successful login lands depends on how far the account is set up.
    def is_redirected_to_company_registration(self) -> bool:
        """Whether the browser reached the company registration page."""
        return self.wait_for_url(Urls.REGISTER_COMPANY)

    def is_redirected_to_subscription(self) -> bool:
        """Whether the browser reached the subscription page."""
        return self.wait_for_url(Urls.SUBSCRIPTION)

    def is_redirected_to_dashboard(self) -> bool:
        """Whether the browser reached the dashboard."""
        return self.wait_for_url(Urls.DASHBOARD)

    def is_forgot_password_page_opened(self) -> bool:
        """Whether the forgot-password page is displayed."""
        return self.wait_for_url(Urls.FORGOT_PASSWORD)

    def is_register_page_opened(self) -> bool:
        """Whether the account creation page is displayed."""
        return self.wait_for_url(Urls.CREATE_ACCOUNT)
