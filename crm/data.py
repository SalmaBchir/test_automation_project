"""Test data builders.

Data is generated per test so tests stay independent and never collide on unique fields
(e-mail addresses). Values are deterministic where they feed ``parametrize`` so that
test IDs are identical across pytest-xdist workers.
"""

from __future__ import annotations

import secrets
import string
import uuid
from dataclasses import dataclass, replace

from faker import Faker

MIN_PASSWORD_LENGTH = 8
# Fixed, deliberately weak values used by negative tests.
TOO_SHORT_PASSWORDS = ("A", "Abc12?!")  # 1 char and 7 chars: boundary just below the minimum
_FAKER = Faker("fr_FR")  # realistic French names: accents, hyphens and apostrophes included
EMAIL_DOMAIN = "example.com"  # reserved domain (RFC 2606): nothing real is ever contacted


@dataclass(frozen=True)
class UserData:
    """A user account to register. The password never appears in ``repr`` (so not in logs)."""

    lastname: str
    firstname: str
    email: str
    password: str

    @property
    def password_confirmation(self) -> str:
        """Confirmation that matches the password."""
        return self.password

    def __repr__(self) -> str:
        return f"UserData(email={self.email!r}, password='***')"


@dataclass(frozen=True)
class CompanyData:
    """A company to register."""

    name: str
    email: str
    siret: str


class DataFactory:
    """Creates valid and invalid test data."""

    @staticmethod
    def valid_email(local_prefix: str = "qa") -> str:
        """Return a unique, well-formed address on the reserved ``example.com`` domain."""
        return f"{local_prefix}.{uuid.uuid4().hex[:12]}@{EMAIL_DOMAIN}"

    @staticmethod
    def invalid_emails() -> tuple[str, ...]:
        """Malformed addresses: consecutive dots, missing TLD, missing ``@``."""
        return ("qa.user@d..c", "qa.user@com", "qa.user.example.com")

    @staticmethod
    def password() -> str:
        """Return a random password satisfying the policy (>= 8 chars, mixed character classes)."""
        return "Aa1!" + secrets.token_hex(6)

    @staticmethod
    def mismatching(value: str) -> str:
        """Return a value guaranteed to differ from ``value`` (used for confirmation fields)."""
        return value + "x"

    @classmethod
    def user(cls, **overrides: str) -> UserData:
        """Build a valid user; ``overrides`` replace individual fields."""
        user = UserData(
            lastname=_FAKER.last_name(),
            firstname=_FAKER.first_name(),
            email=cls.valid_email(),
            password=cls.password(),
        )
        return replace(user, **overrides)

    @classmethod
    def company(cls, **overrides: str) -> CompanyData:
        """Build a valid company; ``overrides`` replace individual fields."""
        digits = "".join(secrets.choice(string.digits) for _ in range(14))
        company = CompanyData(name=_FAKER.company(), email=cls.valid_email("company"), siret=digits)
        return replace(company, **overrides)
