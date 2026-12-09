"""Robustness: whatever is typed into a form, the application must answer, never crash.

Black-box property: the response status is never a server error (5xx) and no stack trace leaks.
Inputs are random (hypothesis) or at the extremes of size.
"""

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from crm.client import AccountStage, AppClient
from crm.data import DataFactory

pytestmark = [pytest.mark.regression, pytest.mark.robustness, pytest.mark.negative]

PROFILE = settings(
    max_examples=40,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
# Any unicode text, including control characters, quotes and markup.
any_text = st.text(max_size=300)
LARGE_SIZES = [pytest.param(size, id=f"{size}-chars") for size in (255, 256, 10_000, 100_000)]


def _assert_handled(status_code: int, body: str) -> None:
    assert status_code < 500, f"Server error {status_code}"
    assert "Traceback" not in body, "A stack trace was sent to the client"


@PROFILE
@given(lastname=any_text, firstname=any_text, email=any_text, password=any_text)
def test_registration_form_handles_any_input(
    app_client: AppClient, lastname: str, firstname: str, email: str, password: str
) -> None:
    """Random values in the registration form never cause a server error."""
    response = app_client.post(
        "/register",
        {
            "nom": lastname,
            "prenom": firstname,
            "email": email,
            "password": password,
            "password_confirmation": password,
        },
    )

    _assert_handled(response.status_code, response.text)


@PROFILE
@given(email=any_text, password=any_text)
def test_login_form_handles_any_input(app_client: AppClient, email: str, password: str) -> None:
    """Random credentials never cause a server error."""
    response = app_client.login(email, password)

    _assert_handled(response.status_code, response.text)


@PROFILE
@given(email=any_text)
def test_forgot_password_form_handles_any_input(app_client: AppClient, email: str) -> None:
    """Random e-mail addresses never cause a server error."""
    response = app_client.post("/forgot-password", {"email": email})

    _assert_handled(response.status_code, response.text)


@PROFILE
@given(name=any_text, email=any_text, siret=any_text)
def test_company_form_handles_any_input(
    app_client: AppClient, name: str, email: str, siret: str
) -> None:
    """Random company data never causes a server error."""
    app_client.advance_to(AccountStage.REGISTERED)

    response = app_client.post("/register/company", {"nom": name, "email": email, "siret": siret})

    _assert_handled(response.status_code, response.text)


@pytest.mark.parametrize("size", LARGE_SIZES)
def test_very_long_values_are_handled(size: int, app_client: AppClient) -> None:
    """Boundary on size: 255 / 256 characters (a classic column limit) and much larger inputs."""
    long_value = "a" * size

    response = app_client.register(
        DataFactory.user(lastname=long_value, firstname=long_value, email=f"{long_value}@x.com")
    )

    _assert_handled(response.status_code, response.text)
