"""Fixtures of the API tests: a client that checks every response against the OpenAPI contract."""

from __future__ import annotations

from http import HTTPStatus

import pytest
import requests

from crm.api_client import ApiClient, ServerHooks
from crm.api_contract import API_PREFIX, Contract
from crm.data import DataFactory, UserData
from framework.config import Settings
from framework.errors import SystemUnderTestUnavailableError


@pytest.fixture(scope="session")
def contract(settings: Settings) -> Contract:
    """The OpenAPI document served by the application under test."""
    try:
        response = requests.get(f"{settings.base_url}{API_PREFIX}/openapi.json", timeout=10)
    except requests.ConnectionError as error:
        raise SystemUnderTestUnavailableError(f"Cannot reach {settings.base_url}") from error
    if response.status_code == HTTPStatus.NOT_FOUND:
        pytest.skip("This deployment has no JSON API (/api/v1)")
    response.raise_for_status()
    return Contract(response.json())


@pytest.fixture
def api(settings: Settings, contract: Contract) -> ApiClient:
    """A client of the JSON API that fails on any response breaking the contract."""
    return ApiClient(settings.base_url, contract=contract)


@pytest.fixture
def hooks(settings: Settings) -> ServerHooks:
    """The application's development helpers (they age tokens, links and locks)."""
    helpers = ServerHooks(settings.base_url)
    if not helpers.available():
        pytest.skip("This deployment has no /_dev/age helper, so expiry cannot be tested")
    return helpers


@pytest.fixture
def api_user(api: ApiClient) -> UserData:
    """An account registered through the API."""
    user = DataFactory.user()
    response = api.register(user)
    assert response.status_code == HTTPStatus.CREATED, (
        f"Precondition failed: registration of {user.email} answered {response.status_code}"
    )
    return user


@pytest.fixture
def signed_in_api(api: ApiClient, api_user: UserData) -> ApiClient:
    """The same account, signed in with an access token."""
    api.authenticate(api_user)
    return api


@pytest.fixture
def second_signed_in_api(settings: Settings, contract: Contract) -> ApiClient:
    """A second account, registered and signed in through the API (another user's data)."""
    client = ApiClient(settings.base_url, contract=contract)
    user = DataFactory.user()
    assert client.register(user).status_code == HTTPStatus.CREATED
    client.authenticate(user)
    return client
