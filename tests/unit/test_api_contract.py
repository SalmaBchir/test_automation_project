"""The OpenAPI document of the demo API, and the checker that holds real responses to it."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, cast

import pytest
import requests
from openapi_spec_validator import validate

from crm.api_contract import Contract
from demo_app.openapi import build_spec
from framework.config import PROJECT_ROOT
from framework.traceability import load_requirements
from tools.export_openapi import TARGET

CATALOGUE = PROJECT_ROOT / "docs" / "test-management" / "requirements.toml"


def _contract() -> Contract:
    return Contract(build_spec())


def _response(
    status: int,
    body: object | None = None,
    *,
    method: str = "GET",
    path: str = "/api/v1/accounts/me",
    content_type: str = "application/json",
    headers: dict[str, str] | None = None,
) -> requests.Response:
    fake = SimpleNamespace(
        status_code=status,
        url=f"http://127.0.0.1:5000{path}",
        request=SimpleNamespace(method=method),
        headers={"Content-Type": content_type, **(headers or {})},
        json=lambda: body,
    )
    return cast(requests.Response, fake)


GOOD_ACCOUNT = {
    "id": "a" * 24,
    "email": "qa@example.com",
    "lastname": "Doe",
    "firstname": "Jane",
    "company": None,
    "subscribed": False,
    "stage": "registered",
}


# -- the document ---------------------------------------------------------------------------------
def test_the_committed_document_is_the_one_the_application_builds() -> None:
    assert json.loads(TARGET.read_text(encoding="utf-8")) == build_spec()


def test_the_document_is_valid_openapi() -> None:
    validate(build_spec())


def test_every_operation_serves_a_requirement_of_the_catalogue() -> None:
    known = {requirement.id for requirement in load_requirements(CATALOGUE)}

    for operation in _contract().operations():
        assert operation.requirements, f"{operation.label} lists no requirement"
        assert set(operation.requirements) <= known, operation.label


def test_every_operation_has_a_unique_id() -> None:
    ids = [operation.operation_id for operation in _contract().operations()]

    assert len(ids) == len(set(ids)) == 12


def test_secured_operations_are_those_that_need_an_account() -> None:
    secured = {op.label for op in _contract().operations() if op.secured}

    assert secured == {
        "GET /accounts/{account_id}",
        "DELETE /accounts/{account_id}",
        "POST /accounts/{account_id}/company",
        "PUT /accounts/{account_id}/subscription",
        "DELETE /sessions/current",
    }


# -- the checker: it must fail where the contract is broken --------------------------------------
def test_a_conforming_response_passes() -> None:
    _contract().check(_response(200, GOOD_ACCOUNT))


def test_a_status_the_contract_does_not_document_fails() -> None:
    with pytest.raises(AssertionError, match="does not document"):
        _contract().check(_response(500, {}))


def test_an_extra_field_fails() -> None:
    leaking = {**GOOD_ACCOUNT, "password_hash": "scrypt:..."}

    with pytest.raises(AssertionError, match="password_hash"):
        _contract().check(_response(200, leaking))


def test_a_missing_field_fails() -> None:
    incomplete = {key: value for key, value in GOOD_ACCOUNT.items() if key != "stage"}

    with pytest.raises(AssertionError, match="stage"):
        _contract().check(_response(200, incomplete))


def test_a_value_of_the_wrong_type_fails() -> None:
    with pytest.raises(AssertionError, match="subscribed"):
        _contract().check(_response(200, {**GOOD_ACCOUNT, "subscribed": "no"}))


def test_a_wrong_content_type_fails() -> None:
    with pytest.raises(AssertionError, match="Content-Type"):
        _contract().check(_response(200, GOOD_ACCOUNT, content_type="text/html"))


def test_a_documented_header_must_be_present() -> None:
    problem = {"type": "about:blank", "title": "Authentication required", "status": 401}

    with pytest.raises(AssertionError, match="WWW-Authenticate"):
        _contract().check(_response(401, problem, content_type="application/problem+json"))
    _contract().check(
        _response(
            401,
            problem,
            content_type="application/problem+json",
            headers={"WWW-Authenticate": "Bearer"},
        )
    )


def test_a_route_the_contract_does_not_describe_is_not_checked() -> None:
    _contract().check(_response(404, "<html>", path="/api/v1/nothing", content_type="text/html"))
    _contract().check(_response(405, "x", method="PATCH", content_type="text/html"))
    _contract().check(_response(200, "x", path="/login", content_type="text/html"))


def test_an_encoded_slash_is_not_taken_for_an_account_id() -> None:
    # the server decodes %2F, so the route does not exist: a 404 is not a contract violation
    _contract().check(_response(404, "x", path="/api/v1/accounts/%2F", content_type="text/html"))


def test_the_schema_check_names_each_error() -> None:
    schema_error = pytest.raises(AssertionError)
    with schema_error as caught:
        _contract().validate({"offers": [{"id": "x"}]}, "OfferList")

    message = str(cast(Any, caught.value))
    assert "offers/0" in message
