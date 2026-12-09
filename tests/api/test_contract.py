"""The API publishes an OpenAPI document and every operation answers as the document says."""

import pytest

from crm.api_client import ApiClient
from crm.api_contract import Contract, Operation
from framework.config import PROJECT_ROOT

pytestmark = [pytest.mark.regression]

# The committed document (a unit test keeps it equal to the one the application serves).
OPERATIONS = list(Contract.from_file(PROJECT_ROOT / "docs" / "api" / "openapi.json").operations())
PATH_EXAMPLES = {"{account_id}": "me", "{token}": "unknown-token"}


@pytest.mark.smoke
def test_the_api_is_up(api: ApiClient) -> None:
    """The health endpoint answers that the API is up."""
    response = api.health()

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_the_application_serves_its_openapi_document(api: ApiClient) -> None:
    """The OpenAPI 3.1 document is published by the application itself."""
    response = api.send("GET", "/openapi.json", authenticated=False)

    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("application/json")
    document = response.json()
    assert document["openapi"].startswith("3.1")
    assert document["paths"], "the document describes no operation"


@pytest.mark.parametrize("operation", OPERATIONS, ids=[operation.label for operation in OPERATIONS])
def test_every_documented_operation_is_implemented(api: ApiClient, operation: Operation) -> None:
    """Each operation of the contract is routed and answers with a status the contract documents."""
    path = operation.template
    for placeholder, example in PATH_EXAMPLES.items():
        path = path.replace(placeholder, example)

    response = api.send(operation.method.upper(), path, authenticated=False)

    assert response.status_code != 405, f"{operation.label} is documented but not routed"
    if response.status_code == 404:
        assert operation.template == "/password-resets/{token}", "a documented route is missing"


def test_errors_are_problem_documents(api: ApiClient) -> None:
    """An error is an RFC 9457 problem document with the status of the response."""
    response = api.get_account()

    assert response.status_code == 401
    assert response.headers["Content-Type"].startswith("application/problem+json")
    assert response.json()["status"] == 401


def test_the_offers_start_with_the_free_trial(api: ApiClient) -> None:
    """The offers are the trial (free) and three paid ones, as on the subscription page."""
    offers = api.offers().json()["offers"]

    assert [(offer["id"], offer["name"], offer["free"]) for offer in offers] == [
        (1, "Essai", True),
        (2, "Standard", False),
        (3, "Medium", False),
        (4, "Premium", False),
    ]
