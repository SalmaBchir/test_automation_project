"""Step definitions shared by every feature. Steps only orchestrate page objects and fixtures."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import allure
import pytest
from pytest_bdd import given, parsers, then, when
from selenium.webdriver.remote.webdriver import WebDriver

from crm.client import AccountStage, AppClient, Onboarded
from crm.data import DataFactory, UserData
from crm.mailbox import Mailbox
from crm.messages.register_page_messages import RegisterPageMessages
from crm.pages.dashboard_page import DashboardPage
from crm.pages.forgot_password_page import ForgotPasswordPage
from crm.pages.login_page import LoginPage
from crm.pages.register_company_page import RegisterCompanyPage
from crm.pages.register_page import RegisterPage
from crm.pages.reset_password_page import ResetPasswordPage
from crm.pages.subscription_page import Offer, SubscriptionPage
from crm.urls import Urls
from framework.base_page import BasePage
from framework.config import Settings
from framework.plugins.results_log import GHERKIN_KEY

# The Allure step that is open while a Gherkin step runs (closed by the success or error hook).
_OPEN_STEP = pytest.StashKey[Any]()


def pytest_bdd_before_step(request: pytest.FixtureRequest, step: Any) -> None:  # noqa: ANN401
    """Show every Gherkin step (Soit / Quand / Alors) as a step of the Allure report."""
    context: Any = allure.step(f"{step.keyword} {step.name}")
    context.__enter__()
    request.node.stash[_OPEN_STEP] = context
    # The same steps feed the test cases sheet (preconditions, steps, expected result).
    request.node.stash.setdefault(GHERKIN_KEY, []).append(
        (step.type, f"{step.keyword} {step.name}")
    )


def _close_step(request: pytest.FixtureRequest, *error: Any) -> None:  # noqa: ANN401
    context = request.node.stash.get(_OPEN_STEP, None)
    if context is not None:
        del request.node.stash[_OPEN_STEP]
        context.__exit__(*(error or (None, None, None)))


def pytest_bdd_after_step(request: pytest.FixtureRequest) -> None:
    """Close the Allure step of a Gherkin step that passed."""
    _close_step(request)


def pytest_bdd_step_error(request: pytest.FixtureRequest, exception: BaseException) -> None:
    """Close the Allure step of a Gherkin step that failed, so it is marked as failed."""
    _close_step(request, type(exception), exception, exception.__traceback__)


STAGES = {
    "inscrit": AccountStage.REGISTERED,
    "inscrit avec son entreprise": AccountStage.COMPANY_CREATED,
    "abonné à l'offre d'essai": AccountStage.SUBSCRIBED,
}
DESTINATIONS = {
    "l'enregistrement de l'entreprise": Urls.REGISTER_COMPANY,
    "le choix de l'offre": Urls.SUBSCRIPTION,
    "le tableau de bord": Urls.DASHBOARD,
    "la page de connexion": Urls.LOGIN,
}
USER_FIELDS = {
    "nom": "lastname",
    "prénom": "firstname",
    "e-mail": "email",
    "mot de passe": "password",
}


@dataclass
class Journey:
    """What the steps of one scenario share with each other."""

    user: UserData | None = None
    new_password: str = ""
    read_messages: Callable[[], list[str]] = field(default=list)

    @property
    def account(self) -> UserData:
        """The user created by a ``Soit un utilisateur ...`` step."""
        assert self.user is not None, "The scenario needs a registered user first"
        return self.user


@pytest.fixture
def journey() -> Journey:
    return Journey()


# -- Soit (given) -------------------------------------------------------------------------------
@given("je suis sur la page d'inscription")
def open_register_page(register_page: RegisterPage, journey: Journey) -> None:
    register_page.open()
    journey.read_messages = register_page.get_all_messages


@given("je suis sur la page de connexion")
def open_login_page(login_page: LoginPage, journey: Journey) -> None:
    login_page.open()
    journey.read_messages = lambda: [login_page.get_message()]


@given("je suis sur la page du mot de passe oublié")
def open_forgot_password_page(forgot_password_page: ForgotPasswordPage, journey: Journey) -> None:
    forgot_password_page.open()
    journey.read_messages = lambda: [forgot_password_page.get_message()]


@given(
    parsers.re(
        r"^un utilisateur (?P<state>inscrit|inscrit avec son entreprise|abonné à l'offre d'essai)$"
    )
)
def existing_user(state: str, app_client: AppClient, journey: Journey) -> None:
    journey.user = app_client.advance_to(STAGES[state]).user
    app_client.logout()


@given("un utilisateur inscrit avec une adresse de test")
def existing_user_with_mailbox(app_client: AppClient, mailbox: Mailbox, journey: Journey) -> None:
    journey.user = DataFactory.user(email=mailbox.new_address())
    app_client.register(journey.user)
    app_client.logout()


@given("je suis connecté en tant qu'utilisateur abonné")
def signed_in_subscribed_user(
    browser_session: Callable[..., Onboarded], dashboard_page: DashboardPage
) -> None:
    browser_session(AccountStage.SUBSCRIBED)
    dashboard_page.open()


# -- Quand (when) -------------------------------------------------------------------------------
@when("je m'inscris avec des informations valides")
def register_valid_user(register_page: RegisterPage, journey: Journey) -> None:
    journey.user = DataFactory.user()
    register_page.register_user(journey.user)


@when(parsers.parse("je m'inscris avec un mot de passe de {length:d} caractères"))
def register_with_password_length(length: int, register_page: RegisterPage) -> None:
    password = ("Aa1!" + "x" * length)[:length]
    register_page.register_user(DataFactory.user(password=password))


@when(parsers.parse("je m'inscris sans renseigner le champ {name}"))
def register_without_field(name: str, register_page: RegisterPage) -> None:
    register_page.register_user(DataFactory.user(**{USER_FIELDS[name]: ""}))


@when(parsers.parse("je m'inscris avec l'adresse e-mail \"{address}\""))
def register_with_email(address: str, register_page: RegisterPage) -> None:
    register_page.register_user(DataFactory.user(email=address))


@when("je m'inscris avec une confirmation différente du mot de passe")
def register_with_different_confirmation(register_page: RegisterPage) -> None:
    user = DataFactory.user()
    register_page.register(
        lastname=user.lastname,
        firstname=user.firstname,
        email=user.email,
        password=user.password,
        password_confirmation=DataFactory.mismatching(user.password),
    )


@when("je m'inscris avec son adresse e-mail")
def register_with_existing_email(register_page: RegisterPage, journey: Journey) -> None:
    register_page.register_user(DataFactory.user(email=journey.account.email))


@when("j'enregistre mon entreprise")
def register_company(register_company_page: RegisterCompanyPage) -> None:
    register_company_page.register_company_data(DataFactory.company())


@when("je choisis l'offre d'essai")
def choose_trial_offer(subscription_page: SubscriptionPage) -> None:
    subscription_page.select_offer(Offer.ESSAI)


@when("je me connecte avec ses identifiants")
def log_in(login_page: LoginPage, journey: Journey) -> None:
    login_page.login(journey.account.email, journey.account.password)


@when("je me connecte avec un mot de passe erroné")
def log_in_with_wrong_password(login_page: LoginPage, journey: Journey) -> None:
    login_page.login(journey.account.email, DataFactory.mismatching(journey.account.password))


@when("je me connecte avec un compte inconnu")
def log_in_with_unknown_account(login_page: LoginPage) -> None:
    login_page.login(DataFactory.valid_email(), DataFactory.password())


@when(parsers.parse("je me connecte sans renseigner le champ {name}"))
def log_in_without_field(name: str, login_page: LoginPage) -> None:
    user = DataFactory.user(**{USER_FIELDS[name]: ""})
    login_page.login(user.email, user.password)


@when(parsers.parse("j'ouvre la page {path} sans être connecté"))
def open_private_page_anonymously(path: str, driver: WebDriver, settings: Settings) -> None:
    BasePage(driver).navigate(f"{settings.base_url}{path}")


@when("je me déconnecte")
def log_out(dashboard_page: DashboardPage) -> None:
    dashboard_page.logout()


@when("je reviens à la page précédente")
def go_back(driver: WebDriver) -> None:
    BasePage(driver).navigate_back()


@when("je demande un lien pour une adresse inconnue")
def request_link_for_unknown_address(forgot_password_page: ForgotPasswordPage) -> None:
    forgot_password_page.request_password_reset(DataFactory.valid_email())


@when("je demande un lien sans renseigner l'adresse")
def request_link_without_address(forgot_password_page: ForgotPasswordPage) -> None:
    forgot_password_page.request_password_reset("")


@when("je demande un lien pour son adresse")
def request_link(forgot_password_page: ForgotPasswordPage, journey: Journey) -> None:
    forgot_password_page.request_password_reset(journey.account.email)


@when("j'ouvre le lien reçu par e-mail")
def open_reset_link(
    mailbox: Mailbox,
    settings: Settings,
    reset_password_page: ResetPasswordPage,
    journey: Journey,
) -> None:
    link = mailbox.wait_for_reset_link(journey.account.email, settings.reset_mail_subject)
    reset_password_page.open(link)
    assert reset_password_page.is_reset_password_page_opened()


@when("je choisis un nouveau mot de passe")
def choose_new_password(reset_password_page: ResetPasswordPage, journey: Journey) -> None:
    journey.new_password = DataFactory.password()
    reset_password_page.reset_password(journey.new_password, journey.new_password)


# -- Alors (then) -------------------------------------------------------------------------------
@then("je suis invité à enregistrer mon entreprise")
def registration_succeeded(register_page: RegisterPage) -> None:
    assert register_page.is_registration_successful(), register_page.current_url


@then(parsers.parse("l'inscription est {verdict}"))
def registration_verdict(verdict: str, register_page: RegisterPage) -> None:
    if verdict == "acceptée":
        assert register_page.is_registration_successful(), register_page.get_all_messages()
    else:
        assert register_page.get_all_messages() == [RegisterPageMessages.INVALID_PASSWORD]


@then(parsers.parse('le message "{message}" est affiché'))
def message_is_displayed(message: str, journey: Journey) -> None:
    assert message in journey.read_messages()


@then(parsers.re(r"^je suis redirigé vers (?P<destination>.+)$"))
def redirected_to(destination: str, driver: WebDriver) -> None:
    expected = DESTINATIONS[destination]
    page = BasePage(driver)
    assert page.wait_for_url(expected), f"Expected {expected}, got {page.current_url}"


@then("je peux me connecter avec le nouveau mot de passe")
def can_log_in_with_new_password(login_page: LoginPage, journey: Journey) -> None:
    assert login_page.is_login_page_opened()
    login_page.login(journey.account.email, journey.new_password)
    assert login_page.is_redirected_to_company_registration()
