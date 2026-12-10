"""Create the test accounts of the campaign through the website, like a visitor would.

The demo application keeps its data in memory, so the accounts must exist again every time the
application starts. Each account is registered, given a company and subscribed to the free offer,
so that signing in leads straight to the dashboard.
"""

from __future__ import annotations

import csv
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import requests

DATA_FILE = Path(__file__).resolve().parents[2] / "performance" / "data" / "test-users.csv"
USER_COUNT = 100
# A throw-away password for accounts that only exist in the memory of a local demo application.
TEST_PASSWORD = "Perf-Test-2026"  # noqa: S105  # nosec B105
FREE_OFFER_ID = "1"
_CSRF = re.compile(r'name="_csrf" value="([^"]+)"')


@dataclass(frozen=True)
class PerfUser:
    """An account of the campaign."""

    email: str
    password: str

    @property
    def local_part(self) -> str:
        """The part of the address before the ``@``."""
        return self.email.split("@", 1)[0]


def generate_users(count: int = USER_COUNT) -> list[PerfUser]:
    """The accounts of the campaign: ``perf.user001@example.com``, ``perf.user002@...``."""
    return [PerfUser(f"perf.user{n:03d}@example.com", TEST_PASSWORD) for n in range(1, count + 1)]


def render_csv(users: list[PerfUser]) -> str:
    """The content of ``performance/data/test-users.csv`` (the data file of the JMeter plan)."""
    return "email,password\n" + "".join(f"{u.email},{u.password}\n" for u in users)


def read_users(path: Path = DATA_FILE) -> list[PerfUser]:
    """The accounts listed in the data file."""
    with path.open(newline="", encoding="utf-8") as handle:
        return [PerfUser(row["email"], row["password"]) for row in csv.DictReader(handle)]


def _token(page: requests.Response) -> str:
    match = _CSRF.search(page.text)
    if match is None:
        raise RuntimeError(f"no CSRF token on {page.url}")
    return match.group(1)


def _post(session: requests.Session, base_url: str, path: str, data: dict[str, str]) -> None:
    """Submit a form with its CSRF token and expect the redirect that follows a success."""
    token = _token(session.get(f"{base_url}{path}", timeout=30))
    response = session.post(
        f"{base_url}{path}", data={**data, "_csrf": token}, allow_redirects=False, timeout=30
    )
    if response.status_code != requests.codes.found:
        raise RuntimeError(f"POST {path} answered {response.status_code}, expected a redirect")


def register(base_url: str, user: PerfUser) -> None:
    """Register one account, its company and its subscription."""
    with requests.Session() as session:
        _post(
            session,
            base_url,
            "/register",
            {
                "nom": "Perf",
                "prenom": user.local_part,
                "email": user.email,
                "password": user.password,
                "password_confirmation": user.password,
            },
        )
        _post(
            session,
            base_url,
            "/register/company",
            {"nom": "Perf Company", "email": f"company.{user.email}", "siret": "12345678901234"},
        )
        _post(session, base_url, "/change-forfait", {"abonnement_id": FREE_OFFER_ID})


def seed_users(base_url: str, users: list[PerfUser], workers: int = 4) -> None:
    """Register every account (a few at a time: the password hashing takes some CPU)."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in pool.map(lambda user: register(base_url, user), users):
            pass
