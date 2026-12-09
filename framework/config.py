"""Typed, environment-driven test configuration.

Every value comes from environment variables (optionally loaded from a local ``.env`` file)
so that nothing environment-specific or secret is ever committed.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

from framework.errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE_URL = "http://127.0.0.1:5000"
_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off"})


@dataclass(frozen=True)
class ImapSettings:
    """Credentials of the mailbox that receives password-reset e-mails."""

    server: str
    folder: str
    address_prefix: str
    address_domain: str
    user: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    """All settings used by the framework."""

    base_url: str
    sut_name: str
    environment: str
    headless: bool
    explicit_wait: float
    page_load_timeout: float
    ignore_certificate_errors: bool
    no_sandbox: bool
    chromedriver_path: str | None
    reports_dir: Path
    mailbox_backend: str
    reset_mail_subject: str
    imap: ImapSettings | None
    remote_url: str | None = None

    @property
    def report_title(self) -> str:
        """Title shown at the top of the HTML report."""
        return f"Automated UI test report | {self.sut_name} | Environment: {self.environment}"

    def require_imap(self) -> ImapSettings:
        """Return the IMAP settings or fail with the exact list of missing variables."""
        if self.imap is None:
            raise ConfigError(
                "MAILBOX_BACKEND=imap needs IMAP_SERVER, TEST_EMAIL_PREFIX, "
                "TEST_EMAIL_DOMAIN and TEST_EMAIL_PASSWORD to be set."
            )
        return self.imap


def _get_bool(env: Mapping[str, str], name: str, *, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    raise ConfigError(f"{name} must be a boolean (true/false), got {raw!r}")


def _get_positive_float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc
    if value <= 0:
        raise ConfigError(f"{name} must be greater than 0, got {raw!r}")
    return value


def _parse_base_url(raw: str) -> str:
    url = raw.strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigError(f"BASE_URL must be an absolute http(s) URL, got {raw!r}")
    return url


def _parse_remote_url(raw: str) -> str | None:
    """Selenium Grid / remote WebDriver endpoint, or ``None`` to start a local browser."""
    url = raw.strip()
    if not url:
        return None
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigError(f"SELENIUM_REMOTE_URL must be an http(s) URL, got {raw!r}")
    return url


def _load_imap(env: Mapping[str, str]) -> ImapSettings | None:
    prefix = env.get("TEST_EMAIL_PREFIX", "")
    domain = env.get("TEST_EMAIL_DOMAIN", "")
    server = env.get("IMAP_SERVER", "")
    password = env.get("TEST_EMAIL_PASSWORD", "")
    if not all((prefix, domain, server, password)):
        return None
    return ImapSettings(
        server=server,
        folder=env.get("IMAP_FOLDER") or "INBOX",
        address_prefix=prefix,
        address_domain=domain,
        user=f"{prefix}@{domain}",
        password=password,
    )


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build :class:`Settings` from ``env`` (defaults to the process environment + ``.env``)."""
    if env is None:
        load_dotenv(PROJECT_ROOT / ".env")
        env = os.environ

    on_ci = _get_bool(env, "CI", default=False)
    backend = env.get("MAILBOX_BACKEND", "http").strip().lower()
    if backend not in {"http", "imap"}:
        raise ConfigError(f"MAILBOX_BACKEND must be 'http' or 'imap', got {backend!r}")

    return Settings(
        base_url=_parse_base_url(env.get("BASE_URL") or DEFAULT_BASE_URL),
        sut_name=env.get("SUT_NAME", "RapidoCRM"),
        environment=env.get("ENVIRONMENT", "LOCAL"),
        headless=_get_bool(env, "HEADLESS", default=on_ci),
        explicit_wait=_get_positive_float(env, "EXPLICIT_WAIT", 10.0),
        page_load_timeout=_get_positive_float(env, "PAGE_LOAD_TIMEOUT", 30.0),
        ignore_certificate_errors=_get_bool(env, "IGNORE_CERTIFICATE_ERRORS", default=False),
        no_sandbox=_get_bool(env, "CHROME_NO_SANDBOX", default=on_ci),
        chromedriver_path=env.get("CHROMEDRIVER_PATH") or None,
        reports_dir=Path(env.get("REPORTS_DIR") or PROJECT_ROOT / "reports"),
        mailbox_backend=backend,
        reset_mail_subject=env.get("RESET_MAIL_SUBJECT", "mot de passe"),
        imap=_load_imap(env),
        remote_url=_parse_remote_url(env.get("SELENIUM_REMOTE_URL", "")),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process-wide settings, loaded once."""
    return load_settings()
