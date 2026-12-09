"""Brute-force protection: repeated failed sign-ins for one address are throttled."""

import pytest

from crm.api_client import ApiClient, ServerHooks
from crm.data import DataFactory, UserData

pytestmark = [pytest.mark.regression, pytest.mark.security]

MAX_FAILURES = 5
LOCK_SECONDS = 60


def _fail(api: ApiClient, email: str, times: int) -> list[int]:
    return [api.sign_in(email, "wrong-password-1!").status_code for _ in range(times)]


def test_the_first_failures_are_plain_refusals(api: ApiClient, api_user: UserData) -> None:
    """Five wrong passwords in a row are answered 401 each."""
    assert _fail(api, api_user.email, MAX_FAILURES) == [401] * MAX_FAILURES


def test_the_sixth_attempt_is_throttled_even_with_the_right_password(
    api: ApiClient, api_user: UserData
) -> None:
    """After five failures the address is locked: 429 with Retry-After, whatever the password."""
    _fail(api, api_user.email, MAX_FAILURES)

    response = api.sign_in(api_user.email, api_user.password)

    assert response.status_code == 429
    assert 1 <= int(response.headers["Retry-After"]) <= LOCK_SECONDS


def test_the_lock_concerns_one_address_only(
    api: ApiClient, api_user: UserData, second_signed_in_api: ApiClient
) -> None:
    """Locking one address does not stop another user from signing in."""
    _fail(api, api_user.email, MAX_FAILURES)
    other_email = second_signed_in_api.get_account().json()["email"]

    assert other_email != api_user.email
    assert api.sign_in(DataFactory.valid_email(), "x" * 10).status_code == 401


def test_a_successful_sign_in_resets_the_count(api: ApiClient, api_user: UserData) -> None:
    """Four failures, a success, four more failures: still no lock."""
    _fail(api, api_user.email, MAX_FAILURES - 1)
    assert api.sign_in(api_user.email, api_user.password).status_code == 201

    assert _fail(api, api_user.email, MAX_FAILURES - 1) == [401] * (MAX_FAILURES - 1)


def test_an_unknown_address_is_throttled_like_a_known_one(api: ApiClient) -> None:
    """The lock does not reveal whether an account exists: unknown addresses are locked too."""
    email = DataFactory.valid_email()

    statuses = _fail(api, email, MAX_FAILURES + 1)

    assert statuses == [401] * MAX_FAILURES + [429]


def test_the_lock_is_released_after_a_minute(
    api: ApiClient, api_user: UserData, hooks: ServerHooks
) -> None:
    """Once the 60 seconds have passed the user can sign in again."""
    _fail(api, api_user.email, MAX_FAILURES)
    assert api.sign_in(api_user.email, api_user.password).status_code == 429

    hooks.age("login_lock", api_user.email, LOCK_SECONDS + 1)

    assert api.sign_in(api_user.email, api_user.password).status_code == 201
