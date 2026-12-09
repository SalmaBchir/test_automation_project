"""Black-box injection checks: hostile input must be treated as data, never as code."""

import html

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver

from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from crm.messages.login_page_messages import LoginPageMessages
from crm.pages.register_page import RegisterPage

pytestmark = [pytest.mark.regression, pytest.mark.security, pytest.mark.negative]

# Classic payloads (OWASP XSS cheat sheet). Each one marks the page title if it ever runs.
XSS_PAYLOADS = [
    pytest.param("\"><script>document.title='pwned'</script>", id="script-tag"),
    pytest.param("<img src=x onerror=document.title='pwned'>", id="img-onerror"),
    pytest.param("'\"><svg onload=document.title='pwned'>", id="svg-onload"),
]
# Without spaces so that they pass the e-mail format check and reach the authentication code.
SQL_INJECTION_EMAILS = [
    pytest.param("'OR'1'='1@example.com", id="tautology"),
    pytest.param("admin'--@example.com", id="comment"),
]
SQL_INJECTION_PASSWORDS = [
    pytest.param("' OR '1'='1", id="tautology"),
    pytest.param("x'; DROP TABLE users;--", id="stacked-query"),
]
INJECTED_ELEMENTS = "script:not([src]), img[src='x'], svg"


@pytest.mark.parametrize("payload", XSS_PAYLOADS)
def test_reflected_values_are_escaped(
    payload: str, driver: WebDriver, register_page: RegisterPage
) -> None:
    """A value echoed back in the form after a validation error cannot inject markup."""
    register_page.open()
    title_before = register_page.title

    # A too-short password makes the server redisplay the form with the submitted values.
    register_page.register_user(DataFactory.user(lastname=payload, password="Abc12?!"))

    assert register_page.get_all_messages(), "Precondition: the form should have been redisplayed"
    assert driver.find_elements(By.CSS_SELECTOR, INJECTED_ELEMENTS) == [], (
        "The submitted value was interpreted as HTML"
    )
    assert register_page.title == title_before, "A script injected through the form was executed"


@pytest.mark.parametrize("email", SQL_INJECTION_EMAILS)
def test_sql_injection_in_the_email_does_not_authenticate(
    email: str, app_client: AppClient
) -> None:
    """Injection syntax in the e-mail field is just a wrong e-mail address."""
    response = app_client.login(email, DataFactory.password())

    assert response.status_code == 200, "Login should have been refused, not redirected"
    assert LoginPageMessages.WRONG_CREDENTIALS in html.unescape(response.text)


@pytest.mark.parametrize("password", SQL_INJECTION_PASSWORDS)
def test_sql_injection_in_the_password_does_not_authenticate(
    password: str, app_client: AppClient
) -> None:
    """Injection syntax in the password field does not bypass authentication of a real account."""
    account = app_client.advance_to(AccountStage.REGISTERED)
    app_client.logout()

    response = app_client.login(account.user.email, password)

    assert response.status_code == 200, "Login should have been refused, not redirected"
    assert LoginPageMessages.WRONG_CREDENTIALS in html.unescape(response.text)


def test_login_does_not_reveal_whether_an_email_is_registered(app_client: AppClient) -> None:
    """Unknown e-mail and wrong password get the same answer, so accounts cannot be enumerated."""
    account = app_client.advance_to(AccountStage.REGISTERED)
    app_client.logout()

    unknown = app_client.login(DataFactory.valid_email(), account.user.password)
    wrong_password = app_client.login(account.user.email, DataFactory.password())

    assert unknown.status_code == wrong_password.status_code == 200
    assert LoginPageMessages.WRONG_CREDENTIALS in html.unescape(unknown.text)
    assert LoginPageMessages.WRONG_CREDENTIALS in html.unescape(wrong_password.text)
