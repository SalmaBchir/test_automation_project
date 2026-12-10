"""Shared fixtures.

Tests ask for ready-made page objects and pre-registered accounts instead of inheriting
from a base class, so each test states exactly what it needs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from http import HTTPStatus

import pytest
import requests
from selenium.webdriver.remote.webdriver import WebDriver

from crm.api_client import ApiClient, ServerHooks
from crm.api_contract import API_PREFIX, Contract
from crm.client import AccountStage, AppClient, Onboarded
from crm.data import CompanyData, DataFactory, UserData
from crm.mailbox import Mailbox, build_mailbox
from crm.pages.dashboard_page import DashboardPage
from crm.pages.forgot_password_page import ForgotPasswordPage
from crm.pages.login_page import LoginPage
from crm.pages.register_company_page import RegisterCompanyPage
from crm.pages.register_page import RegisterPage
from crm.pages.reset_password_page import ResetPasswordPage
from crm.pages.subscription_page import SubscriptionPage
from framework.base_page import BasePage
from framework.browser import create_driver
from framework.config import Settings, get_settings
from framework.console import ConsoleRecorder, recorder_for
from framework.errors import ConfigError, SystemUnderTestUnavailableError
from framework.plugins.reporting import DRIVER_KEY


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Everything outside tests/unit drives a browser: tag it ``e2e`` automatically."""
    for item in items:
        if "unit" not in item.path.parts:
            item.add_marker(pytest.mark.e2e)
        if "acceptance" in item.path.parts:
            item.add_marker(pytest.mark.bdd)
        if "api" in item.path.parts:
            item.add_marker(pytest.mark.api)
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


@pytest.fixture(scope="session")
def settings() -> Settings:
    """The run configuration, read once from the environment."""
    return get_settings()


@pytest.fixture
def driver(settings: Settings, request: pytest.FixtureRequest) -> Iterator[WebDriver]:
    """A fresh browser per test. The reporting plugin reads it to capture failure evidence."""
    browser = create_driver(settings)
    request.node.stash[DRIVER_KEY] = browser
    yield browser
    browser.quit()


@pytest.fixture
def console(driver: WebDriver) -> ConsoleRecorder:
    """Console messages and JavaScript errors of the browser (skips without WebDriver BiDi)."""
    recorder = recorder_for(driver)
    if recorder is None:
        pytest.skip("WebDriver BiDi is not available on this browser or grid")
    return recorder


@pytest.fixture
def mailbox(settings: Settings) -> Mailbox:
    """The mailbox used to read reset e-mails (skips the test when it is not configured)."""
    try:
        return build_mailbox(settings)
    except ConfigError as error:
        pytest.skip(str(error))


# -- API set-up: create accounts without clicking through the UI --------------------------------
@pytest.fixture
def app_client(settings: Settings) -> AppClient:
    """A browser-less session on the application."""
    return AppClient(settings.base_url)


@pytest.fixture
def browser_session(app_client: AppClient, driver: WebDriver) -> Callable[..., Onboarded]:
    """Create an account through the API at a given stage and sign the browser in as it.

    Faster and less fragile than registering through the UI, so it is used by every test whose
    subject is *not* the onboarding itself.
    """

    def start(stage: AccountStage = AccountStage.SUBSCRIBED) -> Onboarded:
        account = app_client.advance_to(stage)
        BasePage(driver).adopt_session(app_client.cookies)
        return account

    return start


# -- JSON API: a client that checks every response against the OpenAPI contract ----------------
@pytest.fixture(scope="session")
def contract(settings: Settings) -> Contract:
    """The OpenAPI document served by the application under test."""
    try:
        response = requests.get(f"{settings.base_url}{API_PREFIX}/openapi.json", timeout=10)
    except requests.ConnectionError as error:
        raise SystemUnderTestUnavailableError(f"Cannot reach {settings.base_url}") from error
    if response.status_code == HTTPStatus.NOT_FOUND:
        pytest.skip("This deployment has no JSON API (/api/v1)")
    response.raise_for_status()
    return Contract(response.json())


@pytest.fixture
def api(settings: Settings, contract: Contract) -> ApiClient:
    """A client of the JSON API that fails on any response breaking the contract."""
    return ApiClient(settings.base_url, contract=contract)


@pytest.fixture
def hooks(settings: Settings) -> ServerHooks:
    """The application's development helpers (they age tokens, links and locks)."""
    helpers = ServerHooks(settings.base_url)
    if not helpers.available():
        pytest.skip("This deployment has no /_dev/age helper, so expiry cannot be tested")
    return helpers


@pytest.fixture
def api_user(api: ApiClient) -> UserData:
    """An account registered through the API."""
    user = DataFactory.user()
    response = api.register(user)
    assert response.status_code == HTTPStatus.CREATED, (
        f"Precondition failed: registration of {user.email} answered {response.status_code}"
    )
    return user


@pytest.fixture
def signed_in_api(api: ApiClient, api_user: UserData) -> ApiClient:
    """The same account, signed in with an access token."""
    api.authenticate(api_user)
    return api


@pytest.fixture
def second_signed_in_api(settings: Settings, contract: Contract) -> ApiClient:
    """A second account, registered and signed in through the API (another user's data)."""
    client = ApiClient(settings.base_url, contract=contract)
    user = DataFactory.user()
    assert client.register(user).status_code == HTTPStatus.CREATED
    client.authenticate(user)
    return client


# -- page objects ---------------------------------------------------------------------------
@pytest.fixture
def login_page(driver: WebDriver) -> LoginPage:
    """Page object of the login page."""
    return LoginPage(driver)


@pytest.fixture
def register_page(driver: WebDriver) -> RegisterPage:
    """Page object of the account creation page."""
    return RegisterPage(driver)


@pytest.fixture
def register_company_page(driver: WebDriver) -> RegisterCompanyPage:
    """Page object of the company registration page."""
    return RegisterCompanyPage(driver)


@pytest.fixture
def subscription_page(driver: WebDriver) -> SubscriptionPage:
    """Page object of the subscription offers page."""
    return SubscriptionPage(driver)


@pytest.fixture
def dashboard_page(driver: WebDriver) -> DashboardPage:
    """Page object of the dashboard."""
    return DashboardPage(driver)


@pytest.fixture
def forgot_password_page(driver: WebDriver) -> ForgotPasswordPage:
    """Page object of the forgot-password page."""
    return ForgotPasswordPage(driver)


@pytest.fixture
def reset_password_page(driver: WebDriver) -> ResetPasswordPage:
    """Page object of the reset-password page."""
    return ResetPasswordPage(driver)


# -- preconditions (a failure here is reported as an error, not as a test failure) -----------
@pytest.fixture
def registered_user(register_page: RegisterPage) -> UserData:
    """A user who has just registered; the browser is left on the company registration page."""
    user = DataFactory.user()
    register_page.open()
    register_page.register_user(user)
    assert register_page.is_registration_successful(), (
        f"Precondition failed: registration of {user.email} did not reach "
        f"the company page (on {register_page.current_url})"
    )
    return user


@pytest.fixture
def registered_user_with_company(
    registered_user: UserData, register_company_page: RegisterCompanyPage
) -> tuple[UserData, CompanyData]:
    """A registered user whose company is registered; the browser is on the subscription page."""
    company = DataFactory.company()
    register_company_page.register_company_data(company)
    assert register_company_page.is_company_registration_successful(), (
        f"Precondition failed: registration of company {company.email} did not reach "
        f"the subscription page (on {register_company_page.current_url})"
    )
    return registered_user, company


@pytest.fixture
def opened_login_page(
    registered_user: UserData,  # noqa: ARG001 - requested for its side effect
    register_company_page: RegisterCompanyPage,
    login_page: LoginPage,
) -> LoginPage:
    """The login page, reached from the company page the way a real user would."""
    register_company_page.click_login_link()
    assert login_page.is_login_page_opened(), (
        f"Precondition failed: the login link did not open the login page "
        f"(on {login_page.current_url})"
    )
    return login_page
