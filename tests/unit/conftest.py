"""Fixtures for unit tests that need a real HTTP server (the demo app in a background thread)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator

import pytest
from werkzeug.serving import make_server

from crm.client import AppClient
from demo_app import create_app

StartApp = Callable[..., AppClient]


@pytest.fixture
def start_app() -> Iterator[StartApp]:
    """Start demo apps on free ports; ``start_app(defects=...)`` returns a client for each one."""
    servers = []

    def start(defects: frozenset[str] = frozenset()) -> AppClient:
        server = make_server("127.0.0.1", 0, create_app(defects=defects), threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return AppClient(f"http://127.0.0.1:{server.server_port}")

    yield start
    for server in servers:
        server.shutdown()


@pytest.fixture
def client(start_app: StartApp) -> AppClient:
    """A client on a correct (defect-free) demo app."""
    return start_app()
