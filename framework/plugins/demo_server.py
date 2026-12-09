"""Pytest plugin: ``--demo-app`` starts the bundled demo application for the test session.

Only the pytest-xdist controller (or a plain run) starts the server, so parallel workers share
a single instance. The server host and port are taken from ``BASE_URL``.
"""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

import pytest

from framework.config import PROJECT_ROOT, get_settings
from framework.errors import SystemUnderTestUnavailableError

_STARTUP_TIMEOUT = 20.0
_PROCESS_KEY = pytest.StashKey[subprocess.Popen[bytes]]()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the ``--demo-app`` option."""
    parser.addoption(
        "--demo-app",
        action="store_true",
        default=False,
        help="start the bundled demo application on BASE_URL for the duration of the run",
    )


def _wait_until_ready(url: str) -> None:
    deadline = time.monotonic() + _STARTUP_TIMEOUT
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/login", timeout=2):  # noqa: S310  # nosec B310
                return
        except (urllib.error.URLError, OSError):
            time.sleep(0.3)
    raise SystemUnderTestUnavailableError(
        f"Demo app did not answer on {url} within {_STARTUP_TIMEOUT:.0f}s"
    )


def pytest_configure(config: pytest.Config) -> None:
    """Start the demo app in a subprocess when ``--demo-app`` is given (never in xdist workers)."""
    if not config.getoption("--demo-app") or hasattr(config, "workerinput"):
        return
    base_url = get_settings().base_url
    parsed = urlparse(base_url)
    process = subprocess.Popen(  # noqa: S603  # nosec B603
        [
            sys.executable,
            "-m",
            "demo_app",
            "--host",
            parsed.hostname or "127.0.0.1",
            "--port",
            str(parsed.port or 80),
        ],
        cwd=PROJECT_ROOT,
    )
    config.stash[_PROCESS_KEY] = process
    try:
        _wait_until_ready(base_url)
    except SystemUnderTestUnavailableError:
        process.terminate()
        raise


def pytest_unconfigure(config: pytest.Config) -> None:
    """Stop the demo app started by :func:`pytest_configure`."""
    process = config.stash.get(_PROCESS_KEY, None)
    if process is not None:
        process.terminate()
        process.wait(timeout=10)
