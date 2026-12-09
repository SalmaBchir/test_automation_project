"""What the API sends back: protective headers, no caching of private data, no secrets, no leaks."""

import pytest

from crm.api_client import ApiClient
from crm.data import UserData

pytestmark = [pytest.mark.regression, pytest.mark.security]

PUBLIC_ENDPOINTS = ["/health", "/offers", "/openapi.json"]
SECRET_MARKERS = ("scrypt", "pbkdf2", "password_hash", "$argon", "secret")


@pytest.mark.parametrize("path", PUBLIC_ENDPOINTS)
def test_responses_forbid_sniffing_and_framing(api: ApiClient, path: str) -> None:
    """API responses carry the same protective headers as the pages."""
    headers = api.send("GET", path, authenticated=False).headers

    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert "default-src" in headers.get("Content-Security-Policy", "")


def test_private_responses_are_never_cached(signed_in_api: ApiClient, api_user: UserData) -> None:
    """The token and the account data are sent with Cache-Control: no-store."""
    token_response = signed_in_api.sign_in(api_user.email, api_user.password)
    account_response = signed_in_api.get_account()

    assert token_response.headers["Cache-Control"] == "no-store"
    assert account_response.headers["Cache-Control"] == "no-store"


def test_the_account_resource_exposes_no_secret(
    signed_in_api: ApiClient, api_user: UserData
) -> None:
    """The account holds no password, hash or secret, and says nothing a browser could misuse."""
    response = signed_in_api.get_account()

    text = response.text.lower()
    assert api_user.password not in response.text
    assert not [marker for marker in SECRET_MARKERS if marker in text]


def test_the_api_does_not_open_itself_to_other_sites(api: ApiClient) -> None:
    """No CORS header is sent, not even to a preflight from a foreign origin."""
    origin = {"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"}

    simple = api.send("GET", "/offers", authenticated=False, headers=origin)
    preflight = api.send(
        "OPTIONS", "/accounts/me", authenticated=False, headers=origin, check=False
    )

    assert "Access-Control-Allow-Origin" not in simple.headers
    assert "Access-Control-Allow-Origin" not in preflight.headers


def test_the_token_is_never_echoed_back(signed_in_api: ApiClient) -> None:
    """The access token appears in the sign-in answer only, not in the answers that use it."""
    assert signed_in_api.token is not None

    response = signed_in_api.get_account()

    assert signed_in_api.token not in response.text
    assert signed_in_api.token not in str(response.headers)


@pytest.mark.parametrize(
    ("method", "path", "kwargs"),
    [
        ("POST", "/accounts", {"raw": b"{"}),
        ("GET", "/no-such-route", {}),
        ("PATCH", "/accounts/me", {}),
        ("GET", "/accounts/me", {"headers": {"Authorization": "Bearer x"}}),
    ],
    ids=["malformed-json", "unknown-route", "wrong-method", "bad-token"],
)
def test_errors_reveal_nothing_about_the_server(
    api: ApiClient, method: str, path: str, kwargs: dict[str, object]
) -> None:
    """Error answers carry no stack trace, file path or framework name."""
    response = api.send(method, path, authenticated=False, **kwargs)  # type: ignore[arg-type]

    assert response.status_code >= 400
    text = response.text.lower()
    assert not [
        leak
        for leak in ("traceback", "/home/", "site-packages", "werkzeug", "flask")
        if leak in text
    ]
