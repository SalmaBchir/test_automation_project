"""Contract tests of the demo app (no browser): they pin the behaviour the UI suite relies on."""

import re

import pytest
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from demo_app import create_app
from utils.test_data import DataFactory
from utils.validation_messages.forgot_password_page_messages import ForgotPasswordPageMessages
from utils.validation_messages.login_page_messages import LoginPageMessages
from utils.validation_messages.register_page_messages import RegisterPageMessages


@pytest.fixture
def client() -> FlaskClient:
    return create_app(secret_key="unit-test").test_client()


def post(client: FlaskClient, path: str, **data: str) -> TestResponse:
    page = client.get("/login").get_data(as_text=True)
    token = re.search(r'name="_csrf" value="([^"]+)"', page)
    assert token
    return client.post(path, data={"_csrf": token.group(1), **data})


def register(client: FlaskClient, **overrides: str) -> TestResponse:
    user = DataFactory.user(**overrides)
    return post(
        client,
        "/register",
        nom=user.lastname,
        prenom=user.firstname,
        email=user.email,
        password=user.password,
        password_confirmation=user.password,
    )


def test_forms_without_a_csrf_token_are_rejected(client: FlaskClient) -> None:
    assert client.post("/login", data={"email": "a@b.com", "password": "x"}).status_code == 400


def test_registration_then_onboarding_reaches_the_dashboard(client: FlaskClient) -> None:
    response = register(client)
    assert response.headers["Location"].endswith("/register/company")

    company = DataFactory.company()
    response = post(
        client, "/register/company", nom=company.name, email=company.email, siret=company.siret
    )
    assert response.headers["Location"].endswith("/change-forfait")

    response = post(client, "/change-forfait", abonnement_id="1")
    assert response.headers["Location"].endswith("/dashboard")
    assert client.get("/dashboard").status_code == 200


def test_company_registration_requires_a_signed_in_user(client: FlaskClient) -> None:
    response = client.get("/register/company")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"email": "qa.user@d..c"}, RegisterPageMessages.INVALID_EMAIL),
        ({"email": "qa.user@com"}, RegisterPageMessages.INVALID_EMAIL),
        ({"email": ""}, RegisterPageMessages.EMPTY_EMAIL),
        ({"password": "Abc12?!"}, RegisterPageMessages.INVALID_PASSWORD),
        ({"lastname": "   "}, RegisterPageMessages.EMPTY_LASTNAME),
    ],
)
def test_registration_validation_messages(
    client: FlaskClient, overrides: dict[str, str], expected: str
) -> None:
    body = register(client, **overrides).get_data(as_text=True)
    assert 'class="invalid-feedback"' in body
    assert expected.replace("'", "&#39;") in body


def test_an_email_cannot_be_registered_twice(client: FlaskClient) -> None:
    user = DataFactory.user()
    assert register(client, email=user.email).status_code == 302
    body = register(client, email=user.email).get_data(as_text=True)
    assert RegisterPageMessages.ALREADY_REGISTERED.replace("'", "&#39;") in body


def test_wrong_credentials_are_rejected_without_revealing_which_part_was_wrong(
    client: FlaskClient,
) -> None:
    user = DataFactory.user()
    register(client, email=user.email)
    wrong_password = post(client, "/login", email=user.email, password="not-the-password")
    unknown_user = post(client, "/login", email=DataFactory.valid_email(), password=user.password)
    expected = LoginPageMessages.WRONG_CREDENTIALS.replace("'", "&#39;")
    assert expected in wrong_password.get_data(as_text=True)
    assert expected in unknown_user.get_data(as_text=True)


def test_password_reset_flow_sends_a_single_use_link(client: FlaskClient) -> None:
    user = DataFactory.user()
    register(client, email=user.email)
    body = post(client, "/forgot-password", email=user.email).get_data(as_text=True)
    assert ForgotPasswordPageMessages.SUCCESS_MESSAGE in body

    (mail,) = client.get(f"/_dev/mailbox?to={user.email}").get_json()
    link = re.search(r"https?://[^\s]+/reset-password/[^\s]+", mail["body"])
    assert link
    path = link.group(0).split("localhost", 1)[-1]

    new_password = DataFactory.password()
    response = post(client, path, password=new_password, password_confirmation=new_password)
    assert response.headers["Location"].endswith("/login")
    assert client.get(path).status_code == 404  # the link cannot be reused
    login = post(client, "/login", email=user.email, password=new_password)
    assert login.headers["Location"].endswith("/register/company")


def test_unregistered_email_is_refused_on_the_forgot_password_form(client: FlaskClient) -> None:
    body = post(client, "/forgot-password", email=DataFactory.valid_email()).get_data(as_text=True)
    assert ForgotPasswordPageMessages.UNREGISTERED_EMAIL in body


def test_mailbox_only_returns_mail_for_the_requested_recipient(client: FlaskClient) -> None:
    assert client.get("/_dev/mailbox?to=nobody@example.com").get_json() == []
