"""Requests that are wrong in form must be refused cleanly: the API never crashes or leaks."""

from __future__ import annotations

from urllib.parse import quote

import pytest
import requests
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from crm.api_client import ApiClient, account_payload
from crm.api_contract import Contract
from crm.data import DataFactory
from framework.config import PROJECT_ROOT

pytestmark = [pytest.mark.regression, pytest.mark.robustness, pytest.mark.negative]

PROFILE = settings(
    max_examples=40,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
BODY_LIMIT = 16 * 1024
# Any JSON value, nested a little.
json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False) | st.text(max_size=40),
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(st.text(max_size=12), children, max_size=4)
    ),
    max_leaves=12,
)
json_objects = st.dictionaries(st.text(max_size=12), json_values, max_size=6)
# Every operation of the contract that reads a body, with the path to call it on (the reset
# operation has a token in its path and is tested with its own, known-token tests).
BODY_ENDPOINTS = [
    (operation.method.upper(), operation.template.replace("{account_id}", "me"))
    for operation in Contract.from_file(PROJECT_ROOT / "docs" / "api" / "openapi.json").operations()
    if "requestBody" in operation.spec and "{token}" not in operation.template
]
ENDPOINT_IDS = [f"{method} {path}" for method, path in BODY_ENDPOINTS]
ascii_tokens = st.text(alphabet=st.characters(min_codepoint=33, max_codepoint=126), max_size=80)


def _assert_handled(response: requests.Response) -> None:
    assert response.status_code < 500, f"Server error {response.status_code}: {response.text[:200]}"
    assert "Traceback" not in response.text, "A stack trace was sent to the client"


@pytest.mark.parametrize(("method", "path"), BODY_ENDPOINTS, ids=ENDPOINT_IDS)
@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "application/x-www-form-urlencoded", "application/xml", None],
    ids=["text", "form", "xml", "none"],
)
def test_a_body_that_is_not_json_is_refused_with_415(
    signed_in_api: ApiClient, method: str, path: str, content_type: str | None
) -> None:
    """Every operation that reads a body demands application/json (415 otherwise)."""
    response = signed_in_api.send(
        method, path, raw=b'{"email": "qa@example.com"}', content_type=content_type
    )

    assert response.status_code == 415


@pytest.mark.parametrize("raw", [b"", b"{", b"not json", b'{"a": }', b"\xff\xfe\x00", b"{'a': 1}"])
def test_invalid_json_is_refused_with_400(api: ApiClient, raw: bytes) -> None:
    """Text that is not JSON gives 400 (not 500, not 422)."""
    response = api.send("POST", "/accounts", raw=raw, authenticated=False)

    assert response.status_code == 400


@pytest.mark.parametrize("raw", [b"[]", b'"text"', b"42", b"null", b"true"], ids=str)
def test_json_that_is_not_an_object_is_refused_with_400(api: ApiClient, raw: bytes) -> None:
    """A body must be a JSON object; an array, a string, a number or null gives 400."""
    response = api.send("POST", "/sessions", raw=raw, authenticated=False)

    assert response.status_code == 400


def test_a_deeply_nested_body_is_refused_not_a_crash(api: ApiClient) -> None:
    """A body nested thousands of levels deep gives a client error, never a server error."""
    response = api.send("POST", "/accounts", raw=b"[" * 5000 + b"]" * 5000, authenticated=False)

    _assert_handled(response)
    assert response.status_code == 400


@pytest.mark.parametrize(("extra", "status"), [(0, 422), (1, 413)], ids=["at-limit", "one-over"])
def test_the_body_size_limit(api: ApiClient, extra: int, status: int) -> None:
    """A body of exactly 16 KiB is read (and judged on its content); one byte more gives 413."""
    prefix, suffix = b'{"email": "', b'"}'
    padding = BODY_LIMIT - len(prefix) - len(suffix) + extra

    response = api.send(
        "POST", "/sessions", raw=prefix + b"a" * padding + suffix, authenticated=False
    )

    assert response.status_code == status


def test_an_unknown_route_gives_a_problem_document(api: ApiClient) -> None:
    """A path the API does not have gives 404 as a problem document."""
    response = api.send("GET", "/nothing-here", authenticated=False)

    assert response.status_code == 404
    assert response.headers["Content-Type"].startswith("application/problem+json")


def test_a_wrong_method_gives_405_and_lists_the_allowed_ones(api: ApiClient) -> None:
    """Using a method a route does not support gives 405 with an Allow header."""
    response = api.send("PATCH", "/accounts/me", authenticated=False)

    assert response.status_code == 405
    assert "GET" in response.headers["Allow"]
    assert response.headers["Content-Type"].startswith("application/problem+json")


def test_the_website_keeps_its_own_error_pages(api: ApiClient) -> None:
    """Problem documents are for /api/v1 only: a missing web page is still an HTML page."""
    response = requests.get(f"{api.base_url}/nothing-here", timeout=10)

    assert response.status_code == 404
    assert response.headers["Content-Type"].startswith("text/html")


@PROFILE
@given(body=json_objects, endpoint=st.sampled_from(BODY_ENDPOINTS))
def test_random_json_objects_never_cause_a_server_error(
    signed_in_api: ApiClient, body: dict[str, object], endpoint: tuple[str, str]
) -> None:
    """Whatever JSON object is sent to an operation, the answer is never a server error."""
    method, path = endpoint

    _assert_handled(signed_in_api.send(method, path, body=body))


@PROFILE
@given(account_id=st.text(max_size=60), token=ascii_tokens)
def test_random_ids_and_tokens_never_cause_a_server_error(
    api: ApiClient, account_id: str, token: str
) -> None:
    """Random path segments and Authorization values give client errors, never server errors."""
    read = api.send(
        "GET",
        f"/accounts/{quote(account_id, safe='')}",
        headers={"Authorization": f"Bearer {token}"},
    )
    reset = api.send(
        "PUT",
        f"/password-resets/{quote(token, safe='')}",
        body={"password": "x", "password_confirmation": "x"},
        authenticated=False,
    )

    _assert_handled(read)
    _assert_handled(reset)


@pytest.mark.security
@pytest.mark.parametrize(
    "payload",
    [
        "<script>alert(1)</script>",
        "'; DROP TABLE users; --",
        "{{7*7}}",
        "../../etc/passwd",
        "\u202e",
    ],
    ids=["xss", "sql", "template", "path", "bidi"],
)
def test_hostile_text_is_kept_as_data_and_never_executed(api: ApiClient, payload: str) -> None:
    """Markup, SQL and template syntax in a name is stored and returned verbatim as JSON data."""
    response = api.create_account(account_payload(DataFactory.user(lastname=payload)))

    assert response.status_code == 201
    assert response.json()["lastname"] == payload.strip()
    assert response.headers["Content-Type"].startswith("application/json")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
