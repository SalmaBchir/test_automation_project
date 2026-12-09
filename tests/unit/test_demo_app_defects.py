"""Every deliberate defect of the demo app really changes its behaviour, and only when enabled.

This is what makes the defect-detection check meaningful: a defect that changed nothing would
be "detected" by no test and "missed" by all of them for the wrong reason.
"""

import html
import re
from collections.abc import Callable

import pytest

from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from demo_app import DEFECTS, create_app
from tests.unit.conftest import StartApp

Probe = Callable[[AppClient], bool]


def _accepts_seven_character_password(client: AppClient) -> bool:
    return client.register(DataFactory.user(password="Abc12?!")).status_code == 302


def _accepts_duplicate_email(client: AppClient) -> bool:
    user = DataFactory.user()
    client.register(user)
    client.logout()
    return client.register(user).status_code == 302


def _session_survives_logout(client: AppClient) -> bool:
    client.advance_to(AccountStage.SUBSCRIBED)
    cookies = {c.name: c.value or "" for c in client.session.cookies}
    client.logout()
    client.session.cookies.clear()
    client.session.cookies.update(cookies)
    return client.get("/dashboard").status_code == 200


def _reset_link_reusable(client: AppClient) -> bool:
    user = DataFactory.user()
    client.register(user)
    client.logout()
    client.post("/forgot-password", {"email": user.email})
    mail = client.session.get(client.url(f"/_dev/mailbox?to={user.email}"), timeout=5).json()
    path = re.search(r"/reset-password/\S+", mail[0]["body"]).group(0)  # type: ignore[union-attr]
    form = {"password": "Zz9!Zz9!Zz", "password_confirmation": "Zz9!Zz9!Zz"}
    token = client.csrf_token(path)
    client.post(path, {**form, "_csrf": token}, csrf=False)
    return client.post(path, {**form, "_csrf": token}, csrf=False).status_code != 404


def _accepts_form_without_csrf(client: AppClient) -> bool:
    return (
        client.post("/login", {"email": "a@b.co", "password": "x"}, csrf=False).status_code != 400
    )


def _echoes_markup(client: AppClient) -> bool:
    payload = "<b id=probe>"
    response = client.register(DataFactory.user(lastname=payload, password="Abc12?!"))
    return payload in response.text


def _tells_unknown_email_from_wrong_password(client: AppClient) -> bool:
    user = client.advance_to(AccountStage.REGISTERED).user
    client.logout()
    wrong_password = html.unescape(client.login(user.email, "Wrong-password1!").text)
    unknown = html.unescape(client.login(DataFactory.valid_email(), "Wrong-password1!").text)
    return ("Mot de passe incorrect" in wrong_password) and (
        "Mot de passe incorrect" not in unknown
    )


def _private_pages_cacheable(client: AppClient) -> bool:
    client.advance_to(AccountStage.SUBSCRIBED)
    return "no-store" not in client.get("/dashboard").headers.get("Cache-Control", "")


def _dashboard_open_to_visitors(client: AppClient) -> bool:
    return client.get("/dashboard").status_code == 200


PROBES: dict[str, Probe] = {
    "password-min-7": _accepts_seven_character_password,
    "duplicate-email": _accepts_duplicate_email,
    "session-survives-logout": _session_survives_logout,
    "reset-link-reusable": _reset_link_reusable,
    "no-csrf-check": _accepts_form_without_csrf,
    "xss-reflected-name": _echoes_markup,
    "login-user-enumeration": _tells_unknown_email_from_wrong_password,
    "no-cache-control": _private_pages_cacheable,
    "open-dashboard": _dashboard_open_to_visitors,
}


def test_every_defect_has_a_probe() -> None:
    assert PROBES.keys() == DEFECTS.keys()


@pytest.mark.parametrize("defect", sorted(DEFECTS))
def test_defect_is_present_only_when_enabled(defect: str, start_app: StartApp) -> None:
    probe = PROBES[defect]

    assert probe(start_app()) is False, "the correct application already shows the defect"
    assert probe(start_app(frozenset({defect}))) is True, "the defect has no visible effect"


def test_unknown_defects_are_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown defects"):
        create_app(defects=frozenset({"does-not-exist"}))
