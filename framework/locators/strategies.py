"""Building blocks for stable selectors.

Policy (checked by ``tests/unit/test_locator_policy.py``):

1. Every locator targets a ``data-testid`` hook first: it is a contract between developers and
   testers that survives redesigns, copy changes and translations.
2. A *fallback* may follow, for environments that do not expose test ids yet. It relies on a
   semantic attribute (``name``, ``type``, ``href``, ARIA ``role``) or, at worst, on a framework
   class.
3. Never: absolute or positional XPath, ``nth-child``, text matching, generated ids.

Both parts live in one CSS selector list, so Selenium needs no extra retry logic.
"""

from __future__ import annotations

from selenium.webdriver.common.by import By

from framework.locators import Locator


def by_testid(test_id: str, *, fallback: str | None = None) -> Locator:
    """Locator of the element tagged ``data-testid="<test_id>"``, with an optional fallback."""
    primary = f"[data-testid='{test_id}']"
    return (By.CSS_SELECTOR, f"{primary}, {fallback}" if fallback else primary)


def by_testid_within(parent_id: str, child_id: str) -> Locator:
    """Locator of the ``child_id`` element inside the ``parent_id`` element."""
    return (By.CSS_SELECTOR, f"[data-testid='{parent_id}'] [data-testid='{child_id}']")
