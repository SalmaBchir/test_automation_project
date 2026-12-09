"""Assertion helpers that produce actionable failure messages."""

from __future__ import annotations

from utils.validation_messages.base_messages import BaseMessages


def assert_message(
    actual: str, expected: str, catalog: type[BaseMessages], context: str = ""
) -> None:
    """Assert that ``actual`` contains ``expected``.

    On failure the message names the catalog entry the actual text corresponds to, which makes
    "wrong message shown" failures obvious at a glance.
    """
    if expected in actual:
        return
    detail = f" for {context}" if context else ""
    raise AssertionError(
        f"Validation message mismatch{detail}.\n"
        f"Expected: {expected!r}\n"
        f"Actual:   {actual!r} (normally used for: {catalog.get_message_type(actual)})"
    )
