from pathlib import Path

import pytest

from framework.config import DEFAULT_BASE_URL, load_settings
from framework.errors import ConfigError


def test_defaults_target_the_demo_app() -> None:
    settings = load_settings({})
    assert settings.base_url == DEFAULT_BASE_URL
    assert settings.headless is False
    assert settings.mailbox_backend == "http"
    assert settings.chromedriver_path is None


def test_trailing_slash_is_removed_from_base_url() -> None:
    assert (
        load_settings({"BASE_URL": "https://qa.example.com/"}).base_url == "https://qa.example.com"
    )


@pytest.mark.parametrize("value", ["", "qa.example.com", "ftp://qa.example.com", "http://"])
def test_invalid_base_url_is_rejected(value: str) -> None:
    if value == "":
        assert load_settings({"BASE_URL": value}).base_url == DEFAULT_BASE_URL
    else:
        with pytest.raises(ConfigError, match="BASE_URL"):
            load_settings({"BASE_URL": value})


def test_ci_enables_headless_and_no_sandbox_unless_overridden() -> None:
    assert load_settings({"CI": "true"}).headless is True
    assert load_settings({"CI": "true"}).no_sandbox is True
    assert load_settings({"CI": "true", "HEADLESS": "false"}).headless is False


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HEADLESS", "maybe"),
        ("EXPLICIT_WAIT", "abc"),
        ("PAGE_LOAD_TIMEOUT", "0"),
        ("MAILBOX_BACKEND", "pop3"),
    ],
)
def test_invalid_values_fail_fast(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        load_settings({name: value})


def test_imap_settings_require_every_variable() -> None:
    partial = {"IMAP_SERVER": "imap.example.com", "TEST_EMAIL_PREFIX": "qa"}
    settings = load_settings({**partial, "MAILBOX_BACKEND": "imap"})
    assert settings.imap is None
    with pytest.raises(ConfigError, match="IMAP_SERVER"):
        settings.require_imap()


def test_imap_password_is_never_shown_in_repr() -> None:
    env = {
        "IMAP_SERVER": "imap.example.com",
        "TEST_EMAIL_PREFIX": "qa",
        "TEST_EMAIL_DOMAIN": "example.com",
        "TEST_EMAIL_PASSWORD": "super-secret",
    }
    imap = load_settings(env).require_imap()
    assert imap.user == "qa@example.com"
    assert imap.folder == "INBOX"
    assert "super-secret" not in repr(imap)


def test_reports_dir_can_be_overridden(tmp_path: Path) -> None:
    assert load_settings({"REPORTS_DIR": str(tmp_path)}).reports_dir == tmp_path
