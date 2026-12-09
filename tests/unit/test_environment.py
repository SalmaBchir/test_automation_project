"""Hooks of the environment plugin: report header and pre-flight check."""

from __future__ import annotations

import dataclasses

import pytest

from crm.client import AppClient
from framework.config import load_settings
from framework.errors import ConfigError, SystemUnderTestUnavailableError
from framework.plugins.environment import check_reachable, describe_environment


def test_the_header_names_the_application_and_the_browser() -> None:
    lines = describe_environment(load_settings({"BASE_URL": "http://shop.test:8080"}))

    assert "http://shop.test:8080" in lines[0]
    assert "local driver" in lines[1]


def test_the_header_never_shows_credentials_of_the_grid_url() -> None:
    env = {"SELENIUM_REMOTE_URL": "http://ci-user:s3cret@grid.test:4444/wd/hub"}

    header = " ".join(describe_environment(load_settings(env)))

    assert "grid.test:4444" in header
    assert "s3cret" not in header
    assert "ci-user" not in header


def test_headed_runs_are_labelled() -> None:
    settings = dataclasses.replace(load_settings({}), headless=False)

    assert "headed" in describe_environment(settings)[1]


def test_a_running_application_passes_the_preflight_check(client: AppClient) -> None:
    check_reachable(client.base_url)


def test_an_error_status_still_counts_as_reachable(client: AppClient) -> None:
    check_reachable(f"{client.base_url}/this-page-does-not-exist")


def test_a_stopped_application_fails_the_preflight_check_with_advice() -> None:
    with pytest.raises(SystemUnderTestUnavailableError, match="--demo-app"):
        check_reachable("http://127.0.0.1:9", timeout=1)


def test_only_http_urls_are_probed() -> None:
    with pytest.raises(ConfigError):
        check_reachable("file:///etc/passwd")
