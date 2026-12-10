"""Black-box access to the JSON API (``/api/v1``) of the application.

Used by the API tests, and by the tests that combine the API with the browser (the API prepares
or verifies data, Selenium checks the interface). Only the method, the path and the status are
logged, never a body or a token.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from http import HTTPStatus

import requests

from crm.api_contract import API_PREFIX, Contract
from crm.client import TRIAL_OFFER_ID, AccountStage, Onboarded
from crm.data import CompanyData, DataFactory, UserData
from framework.errors import SetupError, SystemUnderTestUnavailableError

logger = logging.getLogger(__name__)

JSON = "application/json"


def account_payload(user: UserData) -> dict[str, str]:
    """The body of ``POST /accounts`` for ``user``."""
    return {
        "lastname": user.lastname,
        "firstname": user.firstname,
        "email": user.email,
        "password": user.password,
        "password_confirmation": user.password_confirmation,
    }


def company_payload(company: CompanyData) -> dict[str, str]:
    """The body of ``POST /accounts/{id}/company`` for ``company``."""
    return {"name": company.name, "email": company.email, "siret": company.siret}


class ApiClient:
    """A session on the JSON API. Add ``contract`` to check every response against it."""

    def __init__(
        self, base_url: str, *, contract: Contract | None = None, timeout: float = 10.0
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.contract = contract
        self.timeout = timeout
        self.session = requests.Session()
        self.token: str | None = None
        self.account_id: str | None = None

    def url(self, path: str) -> str:
        """Absolute URL of an API ``path`` (``/accounts``)."""
        return f"{self.base_url}{API_PREFIX}{path}"

    def send(  # noqa: PLR0913
        self,
        method: str,
        path: str,
        *,
        body: object | None = None,
        raw: bytes | None = None,
        content_type: str | None = JSON,
        token: str | None = None,
        authenticated: bool = True,
        headers: Mapping[str, str] | None = None,
        cookies: Mapping[str, str] | None = None,
        check: bool = True,
    ) -> requests.Response:
        """Send one request.

        ``body`` is sent as JSON, ``raw`` as given (to send what is not valid JSON). The access
        token of the client is added unless ``authenticated=False``; ``token`` replaces it.
        """
        sent = dict(headers or {})
        bearer = token if token is not None else (self.token if authenticated else None)
        if bearer:
            sent["Authorization"] = f"Bearer {bearer}"
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        if data is not None and content_type:
            sent["Content-Type"] = content_type
        try:
            response = self.session.request(
                method,
                self.url(path),
                data=data,
                headers=sent,
                cookies=dict(cookies) if cookies else None,
                timeout=self.timeout,
                allow_redirects=False,
            )
        except requests.ConnectionError as error:
            raise SystemUnderTestUnavailableError(
                f"Cannot reach {self.base_url} ({method} {API_PREFIX}{path}): is it running?"
            ) from error
        logger.info("%s %s%s -> %d", method, API_PREFIX, path, response.status_code)
        if check and self.contract is not None:
            self.contract.check(response)
        return response

    # -- the operations ----------------------------------------------------------------------
    def health(self) -> requests.Response:
        """``GET /health``."""
        return self.send("GET", "/health", authenticated=False)

    def offers(self) -> requests.Response:
        """``GET /offers``."""
        return self.send("GET", "/offers", authenticated=False)

    def create_account(self, payload: Mapping[str, object]) -> requests.Response:
        """``POST /accounts`` with any body."""
        return self.send("POST", "/accounts", body=dict(payload), authenticated=False)

    def register(self, user: UserData) -> requests.Response:
        """``POST /accounts`` for ``user``."""
        return self.create_account(account_payload(user))

    def sign_in(self, email: str, password: str) -> requests.Response:
        """``POST /sessions``; the client does not keep the token (see :meth:`authenticate`)."""
        return self.send(
            "POST", "/sessions", body={"email": email, "password": password}, authenticated=False
        )

    def authenticate(self, user: UserData) -> str:
        """Sign ``user`` in and keep the access token and the account id for the next calls."""
        response = self.sign_in(user.email, user.password)
        if response.status_code != HTTPStatus.CREATED:
            raise SetupError(
                f"Precondition failed: sign-in of {user.email} gave {response.status_code}"
            )
        self.token = response.json()["access_token"]
        self.account_id = response.json()["account_id"]
        return str(self.token)

    def sign_out(self) -> requests.Response:
        """``DELETE /sessions/current``."""
        return self.send("DELETE", "/sessions/current")

    def get_account(self, account_id: str = "me") -> requests.Response:
        """``GET /accounts/{id}``."""
        return self.send("GET", f"/accounts/{account_id}")

    def delete_account(self, account_id: str = "me") -> requests.Response:
        """``DELETE /accounts/{id}``."""
        return self.send("DELETE", f"/accounts/{account_id}")

    def create_company(self, company: CompanyData, account_id: str = "me") -> requests.Response:
        """``POST /accounts/{id}/company``."""
        return self.send("POST", f"/accounts/{account_id}/company", body=company_payload(company))

    def choose_offer(self, offer_id: object, account_id: str = "me") -> requests.Response:
        """``PUT /accounts/{id}/subscription``."""
        return self.send("PUT", f"/accounts/{account_id}/subscription", body={"offer_id": offer_id})

    def request_password_reset(self, email: str) -> requests.Response:
        """``POST /password-resets``."""
        return self.send("POST", "/password-resets", body={"email": email}, authenticated=False)

    def reset_password(self, token: str, password: str, confirmation: str) -> requests.Response:
        """``PUT /password-resets/{token}``."""
        return self.send(
            "PUT",
            f"/password-resets/{token}",
            body={"password": password, "password_confirmation": confirmation},
            authenticated=False,
        )

    def advance_to(self, stage: AccountStage, *, user: UserData | None = None) -> Onboarded:
        """Register an account, sign it in and take it through the onboarding up to ``stage``."""
        account = user or DataFactory.user()
        company = DataFactory.company() if stage >= AccountStage.COMPANY_CREATED else None
        if stage >= AccountStage.REGISTERED:
            self._expect(self.register(account), 201, "registration")
            self.authenticate(account)
        if company is not None:
            self._expect(self.create_company(company), 201, "company registration")
        if stage >= AccountStage.SUBSCRIBED:
            self._expect(self.choose_offer(int(TRIAL_OFFER_ID)), 200, "trial subscription")
        return Onboarded(account, company)

    @staticmethod
    def _expect(response: requests.Response, status: int, step: str) -> None:
        if response.status_code != status:
            raise SetupError(
                f"Precondition failed: {step} answered {response.status_code}, not {status}"
            )


class ServerHooks:
    """The demo application's development helpers (outside ``/api/v1``): see ``/_dev/age``."""

    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def age(self, kind: str, key: str, seconds: float) -> requests.Response:
        """Make an access token, a reset link or a login lock ``seconds`` older."""
        return requests.post(
            f"{self._base_url}/_dev/age",
            json={"kind": kind, "key": key, "seconds": seconds},
            timeout=self._timeout,
        )

    def available(self) -> bool:
        """Whether the application has the helper (it answers 400, not 404, to a bad request)."""
        return self.age("access_token", "", -1).status_code != HTTPStatus.NOT_FOUND
