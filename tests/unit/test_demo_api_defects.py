"""Every deliberate defect of the API and between the channels really changes the behaviour.

Each one is present only when enabled."""

from collections.abc import Callable

import pytest

from crm.api_client import ApiClient, ServerHooks, account_payload
from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from crm.mailbox import HttpMailbox
from demo_app import API_DEFECTS, CROSS_CHANNEL_DEFECTS
from tests.unit.conftest import StartApp

Probe = Callable[[str], bool]


def _api(base_url: str) -> ApiClient:
    return ApiClient(base_url)


def _grants_a_subscription_at_registration(base_url: str) -> bool:
    api, user = _api(base_url), DataFactory.user()
    api.create_account({**account_payload(user), "subscribed": True})
    api.authenticate(user)
    return bool(api.get_account().json()["subscribed"])


def _exposes_the_hash(base_url: str) -> bool:
    api = _api(base_url)
    api.advance_to(AccountStage.REGISTERED)
    return "password_hash" in api.get_account().json()


def _never_throttles(base_url: str) -> bool:
    api, user = _api(base_url), DataFactory.user()
    api.register(user)
    statuses = [api.sign_in(user.email, "wrong-password-1!").status_code for _ in range(7)]
    return 429 not in statuses


def _tells_unknown_addresses(base_url: str) -> bool:
    return _api(base_url).request_password_reset(DataFactory.valid_email()).status_code == 404


def _reads_any_content_type(base_url: str) -> bool:
    response = _api(base_url).send(
        "POST",
        "/accounts",
        body=account_payload(DataFactory.user()),
        content_type="text/plain",
        authenticated=False,
    )
    return response.status_code != 415


def _accepts_the_session_cookie(base_url: str) -> bool:
    website = AppClient(base_url)
    website.advance_to(AccountStage.SUBSCRIBED)
    cookies = {c.name: c.value or "" for c in website.session.cookies}
    response = _api(base_url).send("GET", "/accounts/me", authenticated=False, cookies=cookies)
    return response.status_code == 200


def _lets_users_read_other_accounts(base_url: str) -> bool:
    victim, attacker = _api(base_url), _api(base_url)
    victim.advance_to(AccountStage.REGISTERED)
    attacker.advance_to(AccountStage.REGISTERED)
    return attacker.get_account(victim.get_account().json()["id"]).status_code == 200


def _tokens_never_expire(base_url: str) -> bool:
    api = _api(base_url)
    api.advance_to(AccountStage.REGISTERED)
    assert api.token is not None
    ServerHooks(base_url).age("access_token", api.token, 10_000)
    return api.get_account().status_code == 200


def _a_reset_on_the_website_keeps_api_tokens(base_url: str) -> bool:
    api, user = _api(base_url), DataFactory.user()
    api.register(user)
    api.authenticate(user)
    website = AppClient(base_url)
    website.post("/forgot-password", {"email": user.email})
    link = HttpMailbox(base_url).wait_for_reset_link(user.email, "", timeout=5)
    new_password = DataFactory.user().password
    form = {"password": new_password, "password_confirmation": new_password}
    website.post(f"/reset-password/{link.rsplit('/', 1)[1]}", form)
    return api.get_account().status_code == 200


def _a_deleted_account_keeps_its_website_session(base_url: str) -> bool:
    website = AppClient(base_url)
    user = website.advance_to(AccountStage.REGISTERED).user
    api = _api(base_url)
    api.authenticate(user)
    api.delete_account()
    api.register(user)  # the same address belongs to a new account
    return website.get("/register/company").status_code == 200


PROBES: dict[str, Probe] = {
    "api-mass-assignment": _grants_a_subscription_at_registration,
    "api-password-hash-exposed": _exposes_the_hash,
    "api-no-login-throttle": _never_throttles,
    "api-reset-user-enumeration": _tells_unknown_addresses,
    "api-accepts-any-content-type": _reads_any_content_type,
    "api-cookie-authentication": _accepts_the_session_cookie,
    "api-bola": _lets_users_read_other_accounts,
    "api-tokens-never-expire": _tokens_never_expire,
    "web-reset-keeps-api-tokens": _a_reset_on_the_website_keeps_api_tokens,
    "api-delete-keeps-web-session": _a_deleted_account_keeps_its_website_session,
}


def test_every_api_and_cross_channel_defect_has_a_probe() -> None:
    assert PROBES.keys() == API_DEFECTS.keys() | CROSS_CHANNEL_DEFECTS.keys()


@pytest.mark.parametrize("defect", sorted(PROBES))
def test_defect_is_present_only_when_enabled(defect: str, start_app: StartApp) -> None:
    probe = PROBES[defect]

    assert probe(start_app().base_url) is False, "the correct application already shows it"
    assert probe(start_app(frozenset({defect})).base_url) is True, (
        "the defect has no visible effect"
    )
