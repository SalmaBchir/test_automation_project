from crm.data import UserData
from crm.locators.register_page_locators import RegisterPageLocators
from crm.pages.crm_page import CrmPage
from crm.urls import Urls


class RegisterPage(CrmPage):
    """User registration page (step 1 of onboarding)."""

    def open(self) -> None:
        """Open the account creation page."""
        self.open_url(Urls.CREATE_ACCOUNT)

    def register(
        self,
        *,
        lastname: str,
        firstname: str,
        email: str,
        password: str,
        password_confirmation: str,
    ) -> None:
        """Fill and submit the form with arbitrary values (keyword-only to avoid mix-ups)."""
        self.type_text(RegisterPageLocators.LASTNAME_FIELD, lastname)
        self.type_text(RegisterPageLocators.FIRSTNAME_FIELD, firstname)
        self.type_text(RegisterPageLocators.EMAIL_FIELD, email)
        self.type_text(RegisterPageLocators.PASSWORD_FIELD, password, sensitive=True)
        self.type_text(
            RegisterPageLocators.PASSWORD_CONFIRMATION_FIELD, password_confirmation, sensitive=True
        )
        self.click(RegisterPageLocators.CONTINUE_BUTTON)

    def register_user(self, user: UserData) -> None:
        """Fill and submit the form from a :class:`UserData`."""
        self.register(
            lastname=user.lastname,
            firstname=user.firstname,
            email=user.email,
            password=user.password,
            password_confirmation=user.password_confirmation,
        )

    def click_login_link(self) -> None:
        """Follow the link to the login page."""
        self.click(RegisterPageLocators.LOGIN_LINK)

    def get_message(self) -> str:
        """First validation error displayed on the form."""
        return self.text_of(RegisterPageLocators.MESSAGE)

    def get_all_messages(self) -> list[str]:
        """Every validation error displayed on the form (one per invalid field).

        Waits for the form to be redisplayed with its errors, so call it after a submission.
        """
        return self.wait_for_texts_of(RegisterPageLocators.MESSAGE)

    def is_registration_successful(self) -> bool:
        """Whether registration led to the company registration page."""
        return self.wait_for_url(Urls.REGISTER_COMPANY)
