"""Fixtures of the tests that use the API and the browser together.

The API prepares the data and checks the state the screens left behind; Selenium does what only a
browser can. Every account these tests create is removed through the API when the test ends.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from http import HTTPStatus

import pytest

from crm.api_client import ApiClient
from crm.api_contract import Contract
from crm.client import AccountStage
from crm.data import CompanyData, UserData
from framework.config import Settings
from framework.errors import SetupError

logger = logging.getLogger(__name__)

# What the clean-up accepts: the account is deleted, or the test already deleted it, or changed
# its password (so the old one no longer signs in).
_ALREADY_GONE = {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN, HTTPStatus.NOT_FOUND}


@dataclass(frozen=True)
class ManagedAccount:
    """An account created through the API, and the signed-in client that created it."""

    user: UserData
    company: CompanyData | None
    api: ApiClient


class Accounts:
    """Creates accounts through the API and deletes them, and the ones the browser created."""

    def __init__(self, settings: Settings, contract: Contract) -> None:
        self._settings = settings
        self._contract = contract
        self._managed: list[ManagedAccount] = []
        self._adopted: list[tuple[str, list[str]]] = []

    def client(self) -> ApiClient:
        """A new, unauthenticated client of the API (it checks every response)."""
        return ApiClient(self._settings.base_url, contract=self._contract)

    def create(self, stage: AccountStage = AccountStage.REGISTERED) -> ManagedAccount:
        """Register an account through the API and take it to ``stage``, signed in."""
        api = self.client()
        onboarded = api.advance_to(stage)
        account = ManagedAccount(onboarded.user, onboarded.company, api)
        self._managed.append(account)
        return account

    def adopt(self, user: UserData, *later_passwords: str) -> None:
        """Delete this account at the end of the test, though the browser created it.

        ``later_passwords`` are the passwords the test may have changed it to.
        """
        self._adopted.append((user.email, [user.password, *later_passwords]))

    def clean_up(self) -> None:
        """Delete every account of the test through the API; a missing one is not an error."""
        for account in self._managed:
            self._delete(account.api)
        for email, passwords in self._adopted:
            api = self.client()
            for password in passwords:
                response = api.sign_in(email, password)
                if response.status_code == HTTPStatus.CREATED:
                    api.token = response.json()["access_token"]
                    self._delete(api)
                    break
            else:
                logger.warning("Clean-up: no password signs %s in any more", email)

    @staticmethod
    def _delete(api: ApiClient) -> None:
        if api.token is None:
            return
        status = api.delete_account().status_code
        if status != HTTPStatus.NO_CONTENT and status not in _ALREADY_GONE:
            raise SetupError(f"Clean-up failed: DELETE /accounts/me answered {status}")


@pytest.fixture
def accounts(settings: Settings, contract: Contract) -> Iterator[Accounts]:
    """Accounts that exist for the duration of a test and are deleted through the API after it."""
    registry = Accounts(settings, contract)
    yield registry
    registry.clean_up()


@pytest.fixture
def new_account(accounts: Accounts) -> Callable[..., ManagedAccount]:
    """``new_account(stage)``: an account created through the API at that onboarding stage."""
    return accounts.create
