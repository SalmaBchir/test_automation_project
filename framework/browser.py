"""WebDriver creation. Browser flags come from :class:`framework.config.Settings`, not from code."""

from __future__ import annotations

import logging

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import Settings
from framework.console import start_recording
from framework.errors import SetupError

logger = logging.getLogger(__name__)


def build_chrome_options(settings: Settings) -> Options:
    """Translate :class:`Settings` into Chrome command-line flags and capabilities."""
    options = Options()
    if settings.headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-dev-shm-usage")  # small /dev/shm in containers
    if settings.no_sandbox:
        options.add_argument("--no-sandbox")  # required when Chrome runs as root in CI containers
    if settings.ignore_certificate_errors:
        options.add_argument("--ignore-certificate-errors")
    options.enable_bidi = True  # WebDriver BiDi: console and JavaScript errors (see console.py)
    # Network and console logs are attached to the report of failed tests.
    options.set_capability("goog:loggingPrefs", {"browser": "ALL", "performance": "ALL"})
    return options


def create_driver(settings: Settings) -> WebDriver:
    """Start Chrome locally, or on a Selenium Grid when ``SELENIUM_REMOTE_URL`` is set.

    Locally, Selenium Manager resolves the driver unless ``CHROMEDRIVER_PATH`` is set.
    """
    options = build_chrome_options(settings)
    where = f"remote WebDriver {settings.remote_url}" if settings.remote_url else "local Chrome"
    logger.info("Starting %s (headless=%s)", where, settings.headless)
    driver: WebDriver
    try:
        if settings.remote_url:
            driver = webdriver.Remote(command_executor=settings.remote_url, options=options)
        else:
            service = Service(executable_path=settings.chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
    except WebDriverException as error:
        raise SetupError(
            f"Cannot start the browser ({where}). Check Chrome, CHROMEDRIVER_PATH and "
            f"SELENIUM_REMOTE_URL. Cause: {error.msg}"
        ) from error
    driver.set_page_load_timeout(settings.page_load_timeout)
    start_recording(driver)
    return driver
