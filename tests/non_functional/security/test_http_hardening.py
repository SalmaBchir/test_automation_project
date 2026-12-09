"""Black-box checks of what the server sends: headers, cookies and CSRF protection."""

import re

import pytest

from crm.client import AccountStage, AppClient
from framework.config import Settings

pytestmark = [pytest.mark.regression, pytest.mark.security]

PUBLIC_PAGES = ["/login", "/register", "/forgot-password"]


@pytest.mark.parametrize("path", PUBLIC_PAGES)
def test_pages_forbid_mime_sniffing_and_framing(app_client: AppClient, path: str) -> None:
    """Responses carry the headers that block content sniffing and clickjacking."""
    headers = app_client.get(path).headers

    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") in {"DENY", "SAMEORIGIN"} or "frame-ancestors" in (
        headers.get("Content-Security-Policy", "")
    )


@pytest.mark.parametrize("path", PUBLIC_PAGES)
def test_pages_declare_a_content_security_policy(app_client: AppClient, path: str) -> None:
    """A Content-Security-Policy limits what an injected script could do."""
    assert "default-src" in app_client.get(path).headers.get("Content-Security-Policy", "")


def test_server_does_not_disclose_its_software_version(app_client: AppClient) -> None:
    """The ``Server`` header gives an attacker nothing to look up in vulnerability databases."""
    banner = app_client.get("/login").headers.get("Server", "")

    assert not re.search(r"\d+\.\d+", banner), f"Server header discloses a version: {banner!r}"


def test_session_cookie_cannot_be_read_by_scripts(app_client: AppClient) -> None:
    """The session cookie is HttpOnly and restricted to same-site requests."""
    cookie = app_client.get("/login").headers.get("Set-Cookie", "")

    assert "HttpOnly" in cookie, f"Session cookie is readable by scripts: {cookie!r}"
    assert re.search(r"SameSite=(Lax|Strict)", cookie), f"No SameSite restriction: {cookie!r}"


def test_session_cookie_is_secure_over_https(app_client: AppClient, settings: Settings) -> None:
    """Over HTTPS the session cookie must never travel over plain HTTP."""
    if not settings.base_url.startswith("https://"):
        pytest.skip("The system under test is served over plain HTTP")

    assert "Secure" in app_client.get("/login").headers.get("Set-Cookie", "")


@pytest.mark.parametrize("path", ["/login", "/register", "/forgot-password"])
def test_form_without_csrf_token_is_rejected(app_client: AppClient, path: str) -> None:
    """A form posted without a CSRF token is refused (cross-site request forgery)."""
    response = app_client.post(path, {"email": "qa@example.com", "password": "x"}, csrf=False)

    assert response.status_code == 400


def test_form_with_a_forged_csrf_token_is_rejected(app_client: AppClient) -> None:
    """A guessed token is not accepted either."""
    app_client.get("/login")  # starts the session, like a real visitor

    response = app_client.session.post(
        app_client.url("/login"),
        data={"email": "qa@example.com", "password": "x", "_csrf": "0" * 32},
        allow_redirects=False,
        timeout=app_client.timeout,
    )

    assert response.status_code == 400


def test_private_pages_are_never_cached(app_client: AppClient) -> None:
    """Pages shown to a signed-in user forbid caching, so the Back button cannot reveal them."""
    app_client.advance_to(AccountStage.SUBSCRIBED)

    cache_control = app_client.get("/dashboard").headers.get("Cache-Control", "")

    assert "no-store" in cache_control
