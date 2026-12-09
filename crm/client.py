"""Black-box HTTP access to the application's forms.

Used for fast, reliable test set-up (create accounts without clicking through the UI) and for
request-level checks (status codes, headers, cookies, robustness). The field names below are the
ones of the application's HTML forms: they are part of its observable contract.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import IntEnum

import requests

from crm.data import CompanyData, DataFactory, UserData
from framework.errors import SetupError, SystemUnderTestUnavailableError

logger = logging.getLogger(__name__)

_CSRF_FIELD = re.compile(r'name="_csrf"\s+value="([^"]+)"')
TRIAL_OFFER_ID = "1"


class AccountStage(IntEnum):
    """How far an account has progressed through the onboarding, in order."""

    ANONYMOUS = 0
    REGISTERED = 1
    COMPANY_CREATED = 2
    SUBSCRIBED = 3


@dataclass(frozen=True)
class Onboarded:
    """The account created by :meth:`AppClient.advance_to`."""

    user: UserData
    company: CompanyData | None


class AppClient:
    """A browser-less session on the application. Redirects are never followed automatically."""

    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def url(self, path: str) -> str:
        """Absolute URL of ``path``."""
        return f"{self.base_url}{path}"

    def get(self, path: str) -> requests.Response:
        """GET ``path`` without following redirects."""
        return self._send("GET", path)

    def _send(
        self, method: str, path: str, data: Mapping[str, str] | None = None
    ) -> requests.Response:
        """Send one request. Only the method, path and status are logged, never the body."""
        try:
            response = self.session.request(
                method, self.url(path), data=data, timeout=self.timeout, allow_redirects=False
            )
        except requests.ConnectionError as error:
            raise SystemUnderTestUnavailableError(
                f"Cannot reach {self.base_url} ({method} {path}): is the application running?"
            ) from error
        logger.info(
            "%s %s -> %d (%.0f ms)",
            method,
            path,
            response.status_code,
            response.elapsed.total_seconds() * 1000,
        )
        return response

    def csrf_token(self, form_page: str) -> str:
        """Read the CSRF token embedded in the form displayed on ``form_page``."""
        match = _CSRF_FIELD.search(self.get(form_page).text)
        if match is None:
            raise LookupError(f"No CSRF token found on {form_page}")
        return match.group(1)

    def post(
        self, path: str, data: Mapping[str, str], *, csrf: bool = True, form_page: str | None = None
    ) -> requests.Response:
        """Submit a form like a browser would. ``csrf=False`` omits the token on purpose."""
        payload = dict(data)
        if csrf:
            payload["_csrf"] = self.csrf_token(form_page or path)
        return self._send("POST", path, payload)

    # -- the application's forms ---------------------------------------------------------------
    def register(self, user: UserData) -> requests.Response:
        """Submit the account creation form."""
        return self.post(
            "/register",
            {
                "nom": user.lastname,
                "prenom": user.firstname,
                "email": user.email,
                "password": user.password,
                "password_confirmation": user.password_confirmation,
            },
        )

    def login(self, email: str, password: str) -> requests.Response:
        """Submit the login form."""
        return self.post("/login", {"email": email, "password": password})

    def logout(self) -> requests.Response:
        """Sign out."""
        return self.get("/logout")

    def create_company(self, company: CompanyData) -> requests.Response:
        """Submit the company registration form (needs a signed-in user)."""
        data = {"nom": company.name, "email": company.email, "siret": company.siret}
        return self.post("/register/company", data)

    def choose_trial_offer(self) -> requests.Response:
        """Select the free trial on the subscription page (needs a company)."""
        return self.post("/change-forfait", {"abonnement_id": TRIAL_OFFER_ID})

    def advance_to(self, stage: AccountStage, *, user: UserData | None = None) -> Onboarded:
        """Create an account and take it through the onboarding up to ``stage``."""
        account = user or DataFactory.user()
        company = DataFactory.company() if stage >= AccountStage.COMPANY_CREATED else None
        if stage >= AccountStage.REGISTERED:
            self._expect_redirect(self.register(account), "registration")
        if company is not None:
            self._expect_redirect(self.create_company(company), "company registration")
        if stage >= AccountStage.SUBSCRIBED:
            self._expect_redirect(self.choose_trial_offer(), "trial subscription")
        return Onboarded(account, company)

    @property
    def cookies(self) -> list[dict[str, str]]:
        """Cookies of the session, in the shape Selenium's ``add_cookie`` expects."""
        return [
            {"name": cookie.name, "value": cookie.value or "", "path": cookie.path}
            for cookie in self.session.cookies
        ]

    @staticmethod
    def _expect_redirect(response: requests.Response, step: str) -> None:
        if response.status_code not in {301, 302, 303}:
            raise SetupError(f"Set-up step '{step}' failed: HTTP {response.status_code}")
