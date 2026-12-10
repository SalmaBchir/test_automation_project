"""Base class for all page objects: waiting, navigation and element interaction."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Mapping
from typing import TypeVar

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver import ActionChains
from selenium.webdriver.chromium.webdriver import ChromiumDriver
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait

from framework.config import Settings, get_settings
from framework.locators import Locator
from framework.redaction import MASK

T = TypeVar("T")

# Failures that are about timing (the DOM changed or an animation is in the way), not about the
# application: the action is retried instead of failing the test.
TRANSIENT_ERRORS = (StaleElementReferenceException, ElementClickInterceptedException)
MAX_ATTEMPTS = 3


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
    def retrying(self, action: Callable[[], T], *, attempts: int = MAX_ATTEMPTS) -> T:
        """Run ``action``, retrying it on timing failures (stale or covered element)."""
        for attempt in range(1, attempts + 1):
            try:
                return action()
            except TRANSIENT_ERRORS as error:
                if attempt == attempts:
                    raise
                self.logger.warning(
                    "%s, retrying (attempt %d/%d)", type(error).__name__, attempt + 1, attempts
                )
        raise AssertionError("unreachable")  # pragma: no cover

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
            self.retrying(lambda: self.wait.until(ec.element_to_be_clickable(locator)).click())
        except TimeoutException:
            self.logger.error("Element %s not clickable on %s", locator, self.current_url)
            raise
        self.logger.info("Clicked %s", locator)

    def type_text(self, locator: Locator, text: str) -> None:
        """Replace the content of an input; the value is logged (secrets: ``type_secret``)."""
        self._fill(locator, text, shown=str(locator))
        self.logger.info("Typed %r into %s", text, locator)

    def type_secret(self, locator: Locator, secret: str) -> None:
        """Replace the content of an input with a secret (a password): nothing about it is logged.

        The safe behaviour is a method of its own, not a flag: a secret can reach the log only
        through a call that visibly asks for it. Neither the value nor the locator of a field that
        holds a secret is written, so the log cannot be used to learn which field it was.
        """
        self._fill(locator, secret, shown="a secret field")
        self.logger.info("Typed %s into a secret field", MASK)

    def _fill(self, locator: Locator, value: str, *, shown: str) -> None:
        def fill() -> None:
            field = self.wait.until(ec.element_to_be_clickable(locator))
            field.clear()
            field.send_keys(value)

        try:
            self.retrying(fill)
        except TimeoutException:
            self.logger.error("Input %s not usable on %s", shown, self.current_url)
            raise

    def text_of(self, locator: Locator) -> str:
        """Visible text of an element, falling back to its ``value`` (inputs, buttons)."""
        element = self.find(locator)
        return (element.text or element.get_attribute("value") or "").strip()

    def wait_for_texts_of(self, locator: Locator) -> list[str]:
        """Texts of the elements matching ``locator`` once at least one is displayed.

        Use it right after a submission: the page that is still displayed when the call starts may
        be the old one, so reading immediately would race with the reload. Returns an empty list
        when nothing shows up within the explicit wait.
        """
        try:
            return self.retrying(
                lambda: [
                    element.text.strip()
                    for element in self.wait.until(ec.visibility_of_all_elements_located(locator))
                ]
            )
        except TimeoutException:
            return []

    def attribute_of(self, locator: Locator, name: str) -> str | None:
        """Value of an HTML attribute of the element matching ``locator``."""
        return self.find(locator).get_attribute(name)

    def press(self, key: str) -> None:
        """Send a key press to the element that currently has the focus."""
        ActionChains(self.driver).send_keys(key).perform()

    def focused_field_name(self) -> str:
        """``name`` attribute (or tag name) of the element that currently has the focus."""
        active = self.driver.switch_to.active_element
        return active.get_attribute("name") or active.tag_name

    def has_horizontal_scroll(self) -> bool:
        """Whether the page is wider than the viewport (a sign of a broken responsive layout)."""
        return bool(
            self.driver.execute_script(
                "return document.documentElement.scrollWidth > document.documentElement.clientWidth"
            )
        )

    def resize(self, width: int, height: int) -> None:
        """Resize the browser window, e.g. to emulate a phone."""
        self.driver.set_window_size(width, height)

    def browser_errors(self) -> list[str]:
        """Severe messages written to the browser console since the last call."""
        if not isinstance(self.driver, ChromiumDriver):
            return []
        entries = self.driver.get_log("browser")  # type: ignore[no-untyped-call]
        return [entry["message"] for entry in entries if entry["level"] == "SEVERE"]

    def adopt_session(self, cookies: Iterable[Mapping[str, str]]) -> None:
        """Sign in without the UI by installing the cookies of an API session in the browser."""
        # Cookies can only be set for the domain currently displayed.
        self.navigate(self.settings.base_url)
        for cookie in cookies:
            self.driver.add_cookie(dict(cookie))

    def delete_session(self) -> None:
        """Remove every cookie, which ends the session."""
        self.driver.delete_all_cookies()

    def open_new_tab(self, url: str) -> str:
        """Open ``url`` in a new tab, switch to it and return the handle of the original tab."""
        original = self.driver.current_window_handle
        self.driver.switch_to.new_window("tab")
        self.navigate(url)
        return original

    def switch_to_tab(self, handle: str) -> None:
        """Make the tab ``handle`` the active one."""
        self.driver.switch_to.window(handle)

    def refresh(self) -> None:
        """Reload the current page and wait for it to be ready."""
        self.driver.refresh()
        self._wait_for_document_ready()
