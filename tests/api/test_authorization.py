"""Who may call what: no token, a bad token, a browser cookie, someone else's account (BOLA)."""

import pytest

from crm.api_client import ApiClient
from crm.api_contract import Contract, Operation
from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from framework.config import PROJECT_ROOT

pytestmark = [pytest.mark.regression, pytest.mark.security]

SECURED = [
    operation
    for operation in Contract.from_file(PROJECT_ROOT / "docs" / "api" / "openapi.json").operations()
    if operation.secured
]
BAD_AUTHORIZATION_HEADERS = [
    "Bearer",
    "Bearer ",
    "bearer",
    "Basic dXNlcjpwYXNz",
    "Token abc123",
    "Bearer not-a-real-token",
    "Bearer " + "a" * 5000,
]


@pytest.mark.parametrize("operation", SECURED, ids=[operation.label for operation in SECURED])
def test_a_protected_operation_refuses_a_call_without_token(
    api: ApiClient, operation: Operation
) -> None:
    """Every operation marked as secured gives 401 and the Bearer challenge without a token."""
    path = operation.template.replace("{account_id}", "me")

    response = api.send(operation.method.upper(), path, authenticated=False, body={})

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "header", BAD_AUTHORIZATION_HEADERS, ids=range(len(BAD_AUTHORIZATION_HEADERS))
)
def test_a_malformed_or_unknown_credential_is_refused(api: ApiClient, header: str) -> None:
    """A header that is not a valid Bearer token gives 401, never a server error."""
    response = api.send(
        "GET", "/accounts/me", authenticated=False, headers={"Authorization": header}
    )

    assert response.status_code == 401


def test_the_session_cookie_of_the_website_does_not_open_the_api(
    api: ApiClient, app_client: AppClient
) -> None:
    """A signed-in browser session is not an API credential: a forged page cannot ride on it."""
    app_client.advance_to(AccountStage.SUBSCRIBED)
    cookies = {cookie.name: cookie.value or "" for cookie in app_client.session.cookies}

    response = api.send("GET", "/accounts/me", authenticated=False, cookies=cookies)

    assert response.status_code == 401


def test_me_designates_the_account_of_the_caller(signed_in_api: ApiClient) -> None:
    """``me`` and the account's own id give the same account."""
    by_alias = signed_in_api.get_account("me").json()
    by_id = signed_in_api.get_account(by_alias["id"]).json()

    assert by_alias == by_id


def test_a_user_cannot_read_another_users_account(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """Knowing another account's id is not enough: reading it gives 403 and no data (BOLA)."""
    victim = second_signed_in_api.get_account().json()

    response = signed_in_api.get_account(victim["id"])

    assert response.status_code == 403
    assert victim["email"] not in response.text


def test_a_user_cannot_delete_another_users_account(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """Deleting another account gives 403 and leaves it in place."""
    victim = second_signed_in_api.get_account().json()

    assert signed_in_api.delete_account(victim["id"]).status_code == 403

    assert second_signed_in_api.get_account().status_code == 200


def test_a_user_cannot_register_a_company_for_another_account(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """Writing to another account's company gives 403 and changes nothing."""
    victim = second_signed_in_api.get_account().json()

    response = signed_in_api.create_company(DataFactory.company(), victim["id"])

    assert response.status_code == 403
    assert second_signed_in_api.get_account().json()["company"] is None


def test_a_user_cannot_choose_an_offer_for_another_account(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """Changing another account's subscription gives 403."""
    victim = second_signed_in_api.get_account().json()

    assert signed_in_api.choose_offer(1, victim["id"]).status_code == 403


def test_another_users_id_and_an_unknown_id_cannot_be_told_apart(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """The refusal is the same for an existing id and an invented one: no way to probe ids."""
    victim_id = second_signed_in_api.get_account().json()["id"]

    existing = signed_in_api.get_account(victim_id)
    invented = signed_in_api.get_account("0" * 24)

    assert existing.status_code == invented.status_code == 403
    assert existing.json() == invented.json()
