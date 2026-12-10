"""Signing in with credentials, using the access token, signing out, token expiry."""

import pytest

from crm.api_client import ApiClient, ServerHooks
from crm.data import DataFactory, UserData

pytestmark = [pytest.mark.regression]

TOKEN_LIFETIME = 900  # seconds, as documented in the OpenAPI description


def test_valid_credentials_give_a_bearer_token(api: ApiClient, api_user: UserData) -> None:
    """Valid credentials answer 201 with a bearer token that lasts 15 minutes."""
    response = api.sign_in(api_user.email, api_user.password)

    assert response.status_code == 201
    token = response.json()
    assert token["token_type"] == "Bearer"
    assert token["expires_in"] == TOKEN_LIFETIME
    assert len(token["access_token"]) >= 32


def test_every_sign_in_gives_a_new_token(api: ApiClient, api_user: UserData) -> None:
    """Two sign-ins give two different tokens."""
    first = api.sign_in(api_user.email, api_user.password).json()["access_token"]
    second = api.sign_in(api_user.email, api_user.password).json()["access_token"]

    assert first != second


@pytest.mark.smoke
def test_the_token_opens_the_account_of_its_owner(
    signed_in_api: ApiClient, api_user: UserData
) -> None:
    """With its token, the user reads their own account."""
    response = signed_in_api.get_account()

    assert response.status_code == 200
    assert response.json()["email"] == api_user.email


@pytest.mark.negative
def test_a_wrong_password_is_refused(api: ApiClient, api_user: UserData) -> None:
    """A wrong password gives 401 with the Bearer challenge."""
    response = api.sign_in(api_user.email, DataFactory.mismatching(api_user.password))

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.security
def test_an_unknown_account_and_a_wrong_password_cannot_be_told_apart(
    api: ApiClient, api_user: UserData
) -> None:
    """The refusal is identical whether the address exists or not: no account enumeration."""
    wrong_password = api.sign_in(api_user.email, DataFactory.mismatching(api_user.password))
    unknown_account = api.sign_in(DataFactory.valid_email(), api_user.password)

    assert wrong_password.status_code == unknown_account.status_code == 401
    assert wrong_password.json() == unknown_account.json()


@pytest.mark.negative
@pytest.mark.parametrize(
    "payload",
    [{}, {"email": "qa@example.com"}, {"password": "Aa1!aaaaaaaa"}, {"email": "", "password": ""}],
    ids=["empty", "no-password", "no-email", "blank-values"],
)
def test_missing_credentials_are_reported(api: ApiClient, payload: dict[str, str]) -> None:
    """Missing or blank credentials give 422, not 401: the request itself is incomplete."""
    response = api.send("POST", "/sessions", body=payload, authenticated=False)

    assert response.status_code == 422
    assert response.json()["errors"]


@pytest.mark.negative
def test_a_malformed_email_is_reported(api: ApiClient) -> None:
    """An address that is not an address gives 422 on the e-mail field."""
    response = api.sign_in(DataFactory.invalid_emails()[0], "Aa1!aaaaaaaa")

    assert response.status_code == 422
    assert "email" in response.json()["errors"]


@pytest.mark.smoke
def test_signing_out_revokes_the_token(signed_in_api: ApiClient) -> None:
    """After sign-out (204) the same token is refused."""
    assert signed_in_api.sign_out().status_code == 204

    assert signed_in_api.get_account().status_code == 401


def test_signing_out_revokes_only_the_token_in_use(
    api: ApiClient, signed_in_api: ApiClient, api_user: UserData
) -> None:
    """Another session of the same user stays open when one token is revoked."""
    other = ApiClient(api.base_url, contract=api.contract)
    other.authenticate(api_user)

    signed_in_api.sign_out()

    assert other.get_account().status_code == 200


@pytest.mark.parametrize(("age", "status"), [(TOKEN_LIFETIME - 1, 200), (TOKEN_LIFETIME + 1, 401)])
def test_a_token_expires_after_fifteen_minutes(
    signed_in_api: ApiClient, hooks: ServerHooks, age: int, status: int
) -> None:
    """A token 899 seconds old still works; at 901 seconds it is refused."""
    assert signed_in_api.token is not None
    hooks.age("access_token", signed_in_api.token, age)

    assert signed_in_api.get_account().status_code == status
