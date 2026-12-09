"""Pytest plugin: show the test environment and fail fast when the application is down.

Two hooks:

* ``pytest_report_header`` prints what the run is about to test and with which browser, so a
  report or a CI log is self-explanatory.
* ``pytest_sessionstart`` checks once that the application answers before any browser test
  starts. Without it, an application that is down produces one long timeout per test.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import pytest

from framework.config import Settings, get_settings
from framework.errors import ConfigError, SystemUnderTestUnavailableError

PREFLIGHT_TIMEOUT = 5.0
EXIT_CODE_SUT_UNAVAILABLE = 3


def describe_environment(settings: Settings) -> list[str]:
    """Lines for the report header. Credentials embedded in URLs are never shown."""
    if settings.remote_url:
        remote = urlparse(settings.remote_url)
        browser = f"Chrome on remote WebDriver {remote.hostname}:{remote.port or 80}"
    else:
        browser = "Chrome, local driver"
    mode = "headless" if settings.headless else "headed"
    return [
        f"system under test: {settings.sut_name} at {settings.base_url} ({settings.environment})",
        f"browser: {browser} ({mode}); explicit wait {settings.explicit_wait:g}s",
    ]


def check_reachable(url: str, *, timeout: float = PREFLIGHT_TIMEOUT) -> None:
    """Raise :class:`SystemUnderTestUnavailableError` unless ``url`` answers (any HTTP status)."""
    if urlparse(url).scheme not in {"http", "https"}:
        raise ConfigError(f"Refusing to probe non-HTTP URL {url!r}")
    try:
        with urllib.request.urlopen(url, timeout=timeout):  # noqa: S310  # nosec B310
            return
    except urllib.error.HTTPError:
        return  # the server answered (404, 500...): it is up, the tests will judge the content
    except (urllib.error.URLError, OSError) as error:
        raise SystemUnderTestUnavailableError(
            f"{url} does not answer ({error}). Start the application, fix BASE_URL, "
            "or run with --demo-app."
        ) from error


def _drives_a_browser(config: pytest.Config) -> bool:
    """Whether the selected tests include anything outside ``tests/unit``."""
    selected = config.args or ["tests"]
    return not config.getoption("collectonly") and any(
        "unit" not in Path(arg.split("::", 1)[0]).parts for arg in selected
    )


def pytest_report_header(config: pytest.Config) -> list[str]:  # noqa: ARG001
    """Print the environment at the top of every run."""
    try:
        return describe_environment(get_settings())
    except ConfigError as error:
        return [f"configuration: INVALID ({error})"]


def pytest_sessionstart(session: pytest.Session) -> None:
    """Stop the run immediately when browser tests are selected but the application is down."""
    config = session.config
    if hasattr(config, "workerinput") or not _drives_a_browser(config):
        return  # xdist workers rely on the controller's check; unit runs need no application
    try:
        check_reachable(get_settings().base_url)
    except (SystemUnderTestUnavailableError, ConfigError) as error:
        pytest.exit(f"Pre-flight check failed: {error}", returncode=EXIT_CODE_SUT_UNAVAILABLE)
