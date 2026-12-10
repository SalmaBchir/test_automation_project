"""Password reset through the API: no account enumeration, one-time and expiring links."""

import pytest

from crm.api_client import ApiClient, ServerHooks
from crm.data import DataFactory, UserData
from crm.mailbox import Mailbox

pytestmark = [pytest.mark.regression, pytest.mark.mailbox]

NEW_PASSWORD = "N3w!" + "pass" * 3
RESET_SUBJECT = "Réinitialisation"


def _token_sent_to(mailbox: Mailbox, address: str) -> str:
    link = mailbox.wait_for_reset_link(address, RESET_SUBJECT)
    return link.rstrip("/").rsplit("/", maxsplit=1)[-1]


@pytest.fixture
def reset_token(api: ApiClient, api_user: UserData, mailbox: Mailbox) -> str:
    """A reset link requested through the API for the registered account (its token)."""
    assert api.request_password_reset(api_user.email).status_code == 202
    return _token_sent_to(mailbox, api_user.email)


def test_a_known_address_receives_a_reset_link(
    api: ApiClient, api_user: UserData, mailbox: Mailbox
) -> None:
    """The request is accepted (202) and the e-mail with the link arrives."""
    response = api.request_password_reset(api_user.email)

    assert response.status_code == 202
    assert _token_sent_to(mailbox, api_user.email)


@pytest.mark.security
def test_a_known_and_an_unknown_address_get_the_same_answer(
    api: ApiClient, api_user: UserData
) -> None:
    """The answer does not tell whether an account exists: no account enumeration."""
    known = api.request_password_reset(api_user.email)
    unknown = api.request_password_reset(DataFactory.valid_email())

    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()


@pytest.mark.negative
@pytest.mark.parametrize("payload", [{}, {"email": ""}, {"email": "not-an-address"}])
def test_a_missing_or_malformed_address_is_refused(api: ApiClient, payload: dict[str, str]) -> None:
    """No address, or one that is not an address, gives 422."""
    response = api.send("POST", "/password-resets", body=payload, authenticated=False)

    assert response.status_code == 422
    assert "email" in response.json()["errors"]


@pytest.mark.smoke
def test_the_new_password_replaces_the_old_one(
    api: ApiClient, api_user: UserData, reset_token: str
) -> None:
    """With the link's token the user chooses a new password and signs in with it, not the old."""
    response = api.reset_password(reset_token, NEW_PASSWORD, NEW_PASSWORD)

    assert response.status_code == 204
    assert api.sign_in(api_user.email, NEW_PASSWORD).status_code == 201
    assert api.sign_in(api_user.email, api_user.password).status_code == 401


@pytest.mark.security
def test_a_reset_link_works_only_once(api: ApiClient, reset_token: str) -> None:
    """Using the token a second time gives 404."""
    api.reset_password(reset_token, NEW_PASSWORD, NEW_PASSWORD)

    assert (
        api.reset_password(reset_token, NEW_PASSWORD + "2", NEW_PASSWORD + "2").status_code == 404
    )


@pytest.mark.security
def test_an_invented_token_is_refused(api: ApiClient) -> None:
    """A token nobody was given gives 404."""
    response = api.reset_password("0" * 32, NEW_PASSWORD, NEW_PASSWORD)

    assert response.status_code == 404


@pytest.mark.security
@pytest.mark.parametrize(("age", "status"), [(3599, 204), (3601, 404)], ids=["59-min", "61-min"])
def test_a_reset_link_expires_after_one_hour(
    api: ApiClient, hooks: ServerHooks, reset_token: str, age: int, status: int
) -> None:
    """A link 3599 seconds old still works; at 3601 seconds it is refused."""
    hooks.age("reset_link", reset_token, age)

    assert api.reset_password(reset_token, NEW_PASSWORD, NEW_PASSWORD).status_code == status


@pytest.mark.negative
def test_a_typing_mistake_does_not_use_up_the_link(api: ApiClient, reset_token: str) -> None:
    """A refused new password (422) leaves the link usable for a correct attempt."""
    refused = api.reset_password(reset_token, NEW_PASSWORD, DataFactory.mismatching(NEW_PASSWORD))

    assert refused.status_code == 422
    assert api.reset_password(reset_token, NEW_PASSWORD, NEW_PASSWORD).status_code == 204


@pytest.mark.negative
@pytest.mark.parametrize(
    ("password", "confirmation", "field"),
    [
        ("", "", "password"),
        ("Abc12?!", "Abc12?!", "password"),
        (NEW_PASSWORD, "", "password_confirmation"),
        (NEW_PASSWORD, NEW_PASSWORD + "x", "password_confirmation"),
    ],
    ids=["empty", "7-characters", "no-confirmation", "mismatch"],
)
def test_an_invalid_new_password_is_refused(
    api: ApiClient, reset_token: str, password: str, confirmation: str, field: str
) -> None:
    """A missing, too short or unconfirmed password gives 422 on the right field."""
    response = api.reset_password(reset_token, password, confirmation)

    assert response.status_code == 422
    assert field in response.json()["errors"]


@pytest.mark.security
def test_resetting_the_password_signs_out_the_sessions_in_progress(
    api: ApiClient, signed_in_api: ApiClient, reset_token: str
) -> None:
    """A token obtained before the reset stops working after it (a stolen session is cut off)."""
    api.reset_password(reset_token, NEW_PASSWORD, NEW_PASSWORD)

    assert signed_in_api.get_account().status_code == 401
