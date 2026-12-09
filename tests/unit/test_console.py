"""The console recorder: storage, error selection and graceful absence of WebDriver BiDi."""

from __future__ import annotations

from unittest.mock import MagicMock

from selenium.common.exceptions import WebDriverException

from framework.console import MAX_TEXT_LENGTH, ConsoleRecorder, recorder_for, start_recording


def test_errors_are_uncaught_exceptions_and_console_errors_only() -> None:
    recorder = ConsoleRecorder()
    recorder.record("console", "INFO", "hello")
    recorder.record("console", "warn", "careful")
    recorder.record("console", "ERROR", "failed")
    recorder.record("exception", "error", "Error: boom")

    assert [e.text for e in recorder.errors()] == ["failed", "Error: boom"]
    assert len(recorder.entries) == 4


def test_long_messages_are_truncated() -> None:
    recorder = ConsoleRecorder()

    recorder.record("console", "error", "x" * 10_000)

    assert len(recorder.entries[0].text) == MAX_TEXT_LENGTH


def test_clear_forgets_everything() -> None:
    recorder = ConsoleRecorder()
    recorder.record("console", "error", "old")

    recorder.clear()

    assert recorder.entries == []


def test_handlers_feed_the_recorder() -> None:
    driver = MagicMock()
    recorder = start_recording(driver)
    assert recorder is not None
    assert recorder_for(driver) is recorder

    on_console = driver.script.add_console_message_handler.call_args.args[0]
    on_exception = driver.script.add_javascript_error_handler.call_args.args[0]
    on_console(MagicMock(level="error", text="bad"))
    on_exception(MagicMock(text="Error: kaput"))

    assert [e.text for e in recorder.errors()] == ["bad", "Error: kaput"]


def test_a_browser_without_bidi_is_tolerated() -> None:
    driver = MagicMock()
    driver.script.add_console_message_handler.side_effect = WebDriverException("no bidi")

    assert start_recording(driver) is None
    assert recorder_for(driver) is None
