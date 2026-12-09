"""Browser console and uncaught JavaScript errors, captured through WebDriver BiDi.

Selenium documents WebDriver BiDi as the standard, cross-browser way to receive browser events
(the Chrome DevTools Protocol access is temporary). Events are pushed over a WebSocket while the
test runs, so nothing is lost between two polls of the driver log.

The recorder is optional: when the browser or the grid does not offer BiDi, tests that need it
are skipped instead of passing silently.
"""

from __future__ import annotations

import logging
import threading
import weakref
from dataclasses import dataclass
from typing import Any

from selenium.common.exceptions import WebDriverException
from selenium.webdriver.remote.webdriver import WebDriver

logger = logging.getLogger(__name__)

MAX_TEXT_LENGTH = 500
ERROR_LEVELS = frozenset({"error", "fatal"})


@dataclass(frozen=True)
class ConsoleEntry:
    """One console message or uncaught exception."""

    kind: str  # "console" (console.* call) or "exception" (uncaught JavaScript error)
    level: str
    text: str


class ConsoleRecorder:
    """Collects the console messages and JavaScript errors of one browser session."""

    def __init__(self) -> None:
        self._entries: list[ConsoleEntry] = []
        self._lock = threading.Lock()  # BiDi handlers run on the WebSocket thread

    def record(self, kind: str, level: str, text: str) -> None:
        """Store one event (text is truncated: a page can log megabytes)."""
        entry = ConsoleEntry(kind, level.lower(), text[:MAX_TEXT_LENGTH])
        with self._lock:
            self._entries.append(entry)

    @property
    def entries(self) -> list[ConsoleEntry]:
        """Everything recorded so far, oldest first."""
        with self._lock:
            return list(self._entries)

    def errors(self) -> list[ConsoleEntry]:
        """Uncaught exceptions and ``console.error`` calls."""
        return [e for e in self.entries if e.kind == "exception" or e.level in ERROR_LEVELS]

    def clear(self) -> None:
        """Forget what was recorded (e.g. between two pages)."""
        with self._lock:
            self._entries.clear()

    def attach(self, driver: WebDriver) -> bool:
        """Subscribe to the browser events. Returns ``False`` when BiDi is not available."""
        try:
            script: Any = driver.script
            script.add_console_message_handler(
                lambda message: self.record("console", str(message.level), str(message.text))
            )
            script.add_javascript_error_handler(
                lambda error: self.record("exception", "error", str(error.text))
            )
        except (WebDriverException, AttributeError, ValueError, OSError) as error:
            logger.warning("WebDriver BiDi is not available, console capture is off: %s", error)
            return False
        return True


_RECORDERS: weakref.WeakKeyDictionary[WebDriver, ConsoleRecorder] = weakref.WeakKeyDictionary()


def start_recording(driver: WebDriver) -> ConsoleRecorder | None:
    """Start recording ``driver``'s console, or return ``None`` without BiDi."""
    recorder = ConsoleRecorder()
    if not recorder.attach(driver):
        return None
    _RECORDERS[driver] = recorder
    return recorder


def recorder_for(driver: WebDriver) -> ConsoleRecorder | None:
    """The recorder started for ``driver``, if any."""
    return _RECORDERS.get(driver)
