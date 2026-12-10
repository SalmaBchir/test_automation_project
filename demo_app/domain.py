"""Data and constants shared by the HTML application and the JSON API of the demo app."""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field

MIN_PASSWORD_LENGTH = 8
_EMAIL = re.compile(r"^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$")

# Defects that can be switched on to check that the test suite really detects them
# (``DEMO_APP_DEFECTS=password-min-7,no-csrf-check``). The application is correct by default.
DEFECTS = {
    "password-min-7": "a 7-character password is accepted (boundary off by one)",
    "duplicate-email": "an already registered e-mail address can register again",
    "session-survives-logout": "logging out does not end the session",
    "reset-link-reusable": "a password-reset link can be used several times",
    "no-csrf-check": "forms are accepted without a valid CSRF token",
    "xss-reflected-name": "submitted values are echoed back without escaping",
    "login-user-enumeration": "login tells unknown e-mails and wrong passwords apart",
    "no-cache-control": "authenticated pages can be restored from the browser cache",
    "open-dashboard": "the dashboard is reachable without signing in",
}

# Defects of the JSON API (``/api/v1``), checked by the API tests. The first nine above also
# apply to it where the rule is the same (password length, duplicates, logout, reset link, cache).
API_DEFECTS = {
    "api-mass-assignment": "registration applies fields the client must not set (subscribed)",
    "api-password-hash-exposed": "the account resource contains the stored password hash",
    "api-no-login-throttle": "unlimited login attempts are accepted",
    "api-reset-user-enumeration": "a password-reset request answers 404 for an unknown address",
    "api-accepts-any-content-type": "request bodies are parsed whatever their Content-Type",
    "api-cookie-authentication": "a browser session cookie authenticates API requests",
    "api-bola": "an account can be read and changed by any signed-in user (broken object access)",
    "api-tokens-never-expire": "access tokens and reset links ignore their expiry",
}
# Defects between the two channels: the website and the API share one set of accounts, so a
# credential that is changed or removed through one must stop working through the other. Neither
# the screens alone nor the API alone can see these; the tests that use both can.
CROSS_CHANNEL_DEFECTS = {
    "web-reset-keeps-api-tokens": "a password reset on the website leaves earlier API tokens valid",
    "api-delete-keeps-web-session": "an account deleted through the API keeps its browser session",
}
ALL_DEFECTS = {**DEFECTS, **API_DEFECTS, **CROSS_CHANNEL_DEFECTS}

OFFERS = {1: "Essai", 2: "Standard", 3: "Medium", 4: "Premium"}
CHECKOUT_URL = "https://checkout.stripe.com/c/pay/demo"

ACCESS_TOKEN_LIFETIME = 900.0  # seconds
RESET_LINK_LIFETIME = 3600.0  # seconds

MSG_EMAIL_REQUIRED = "Le champ E-mail est obligatoire."
MSG_EMAIL_INVALID = "Le champ E-mail doit contenir une adresse e-mail valide."
MSG_PASSWORD_REQUIRED = "Le champ Mot de passe est obligatoire."
MSG_PASSWORD_SHORT = "Le mot de passe doit contenir au moins 8 caractères."
MSG_PASSWORD_MISMATCH = "Le champ Confirmation du mot de passe ne correspond pas."
MSG_CONFIRMATION_REQUIRED = "Le champ Confirmation du mot de passe est obligatoire."


def valid_email(value: str) -> bool:
    """Whether ``value`` looks like an e-mail address (the rule of the original system)."""
    return bool(_EMAIL.match(value))


@dataclass
class Account:
    """A registered user, plus the company and subscription once onboarding progresses."""

    lastname: str
    firstname: str
    password_hash: str
    id: str = field(default_factory=lambda: secrets.token_hex(12))
    email: str = ""
    company: dict[str, str] | None = None
    subscribed: bool = False


@dataclass
class Store:
    """In-memory state of the demo app: accounts, tokens, sessions and the e-mail outbox."""

    accounts: dict[str, Account] = field(default_factory=dict)
    company_emails: set[str] = field(default_factory=set)
    reset_tokens: dict[str, str] = field(default_factory=dict)
    reset_issued_at: dict[str, float] = field(default_factory=dict)
    sessions: dict[str, str] = field(default_factory=dict)  # session id -> account e-mail
    api_tokens: dict[str, tuple[str, float]] = field(
        default_factory=dict
    )  # token -> (e-mail, time)
    login_failures: dict[str, tuple[int, float]] = field(default_factory=dict)  # e-mail -> (n, t)
    outbox: list[dict[str, str]] = field(default_factory=list)

    def revoke_api_tokens(self, email: str) -> None:
        """Sign an account out of the API everywhere: its access tokens stop working."""
        for token in [t for t, (owner, _) in self.api_tokens.items() if owner == email]:
            del self.api_tokens[token]
