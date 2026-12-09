"""Base class for all page objects: waiting, navigation and element interaction."""

from __future__ import annotations

import logging
from collections.abc import Callable

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from crm.urls import Urls
from framework.config import Settings, get_settings
from framework.locators import Locator
from framework.redaction import mask_text


class BasePage:
    """Shared behaviour of every page.

    Only explicit waits are used (no implicit wait) so timing behaviour stays predictable.
    Page objects expose actions and state queries; assertions belong to the tests.
    """

    def __init__(self, driver: WebDriver, settings: Settings | None = None) -> None:
        self.driver = driver
        self.settings = settings or get_settings()
        self.logger = logging.getLogger(type(self).__name__)
        self.wait = WebDriverWait(driver, self.settings.explicit_wait)

    # -- state ---------------------------------------------------------------
    @property
    def title(self) -> str:
        """Title of the current document."""
        return self.driver.title.strip()

    @property
    def current_url(self) -> str:
        """URL of the current document."""
        return self.driver.current_url.strip()

    # -- navigation ----------------------------------------------------------
    def navigate(self, url: str) -> None:
        """Load ``url`` and wait for the document to be ready (the final URL is not checked)."""
        self.driver.get(url)
        self._wait_for_document_ready()
        self.logger.info("Loaded %s (title=%r)", self.current_url, self.title)

    def open_url(self, url: str) -> None:
        """Load ``url`` and fail with a clear error if the browser ends up elsewhere."""
        self.navigate(url)
        if not self.wait_for_url(url):
            raise TimeoutException(f"Expected to land on {url!r} but is on {self.current_url!r}")

    def navigate_back(self) -> None:
        """Go back in the browser history and wait for the page to load."""
        self.driver.back()
        self._wait_for_document_ready()
        self.logger.info("Navigated back to %s", self.current_url)

    def wait_for_url(self, url: str) -> bool:
        """Wait until the browser is exactly on ``url``."""
        return self._wait_until(ec.url_to_be(url), f"URL {url!r}")

    def wait_for_url_containing(self, fragment: str) -> bool:
        """Wait until the URL contains ``fragment``."""
        return self._wait_until(ec.url_contains(fragment), f"URL containing {fragment!r}")

    def is_on_page(self, url: str) -> bool:
        """Check, without waiting, whether the browser is exactly on ``url``."""
        return self.current_url == url

    def is_login_page_opened(self) -> bool:
        """Wait for the login page to be displayed."""
        return self.wait_for_url(Urls.LOGIN)

    def _wait_until(self, condition: Callable[[WebDriver], object], description: str) -> bool:
        try:
            self.wait.until(condition)
            self._wait_for_document_ready()
        except TimeoutException:
            self.logger.info("Did not reach %s; currently on %s", description, self.current_url)
            return False
        return True

    def _wait_for_document_ready(self) -> None:
        self.wait.until(lambda d: d.execute_script("return document.readyState") == "complete")

    # -- elements ------------------------------------------------------------
    def find(self, locator: Locator) -> WebElement:
        """Return the visible element matching ``locator``."""
        try:
            return self.wait.until(ec.visibility_of_element_located(locator))
        except TimeoutException:
            self.logger.error("Element %s not visible on %s", locator, self.current_url)
            raise

    def is_element_present(self, locator: Locator) -> bool:
        """Whether the element becomes visible within the explicit wait."""
        try:
            self.wait.until(ec.visibility_of_element_located(locator))
        except TimeoutException:
            return False
        return True

    def click(self, locator: Locator) -> None:
        """Click the element once it is clickable."""
        try:
            self.wait.until(ec.element_to_be_clickable(locator)).click()
        except TimeoutException:
            self.logger.error("Element %s not clickable on %s", locator, self.current_url)
            raise
        self.logger.info("Clicked %s", locator)

    def type_text(self, locator: Locator, text: str, *, sensitive: bool = False) -> None:
        """Replace the content of an input. ``sensitive`` keeps the value out of the logs."""
        try:
            field = self.wait.until(ec.element_to_be_clickable(locator))
        except TimeoutException:
            self.logger.error("Input %s not usable on %s", locator, self.current_url)
            raise
        field.clear()
        field.send_keys(text)
        self.logger.info("Typed %r into %s", mask_text(text, sensitive=sensitive), locator)

    def text_of(self, locator: Locator) -> str:
        """Visible text of an element, falling back to its ``value`` (inputs, buttons)."""
        element = self.find(locator)
        return (element.text or element.get_attribute("value") or "").strip()
