from framework.browser import build_chrome_options
from framework.config import load_settings


def _arguments(**env: str) -> list[str]:
    return list(build_chrome_options(load_settings(env)).arguments)


def test_headless_is_opt_in() -> None:
    assert "--headless=new" not in _arguments()
    assert "--headless=new" in _arguments(HEADLESS="true")


def test_unsafe_flags_are_off_by_default() -> None:
    arguments = _arguments()
    assert "--no-sandbox" not in arguments
    assert "--ignore-certificate-errors" not in arguments


def test_unsafe_flags_must_be_enabled_explicitly() -> None:
    arguments = _arguments(CHROME_NO_SANDBOX="true", IGNORE_CERTIFICATE_ERRORS="true")
    assert "--no-sandbox" in arguments
    assert "--ignore-certificate-errors" in arguments


def test_network_logging_is_enabled_for_failure_diagnostics() -> None:
    options = build_chrome_options(load_settings({}))
    assert options.capabilities["goog:loggingPrefs"]["performance"] == "ALL"
