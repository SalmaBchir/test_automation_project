"""WebDriver creation. Browser flags come from :class:`framework.config.Settings`, not from code."""

from __future__ import annotations

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import Settings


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
    # Network and console logs are attached to the report of failed tests.
    options.set_capability("goog:loggingPrefs", {"browser": "ALL", "performance": "ALL"})
    return options


def create_driver(settings: Settings) -> WebDriver:
    """Start Chrome. Selenium Manager resolves the driver unless ``CHROMEDRIVER_PATH`` is set."""
    service = Service(executable_path=settings.chromedriver_path)
    driver = webdriver.Chrome(service=service, options=build_chrome_options(settings))
    driver.set_page_load_timeout(settings.page_load_timeout)
    return driver
