"""Guard rail: no brittle selector may enter the locator catalog (see ``strategies.py``)."""

from __future__ import annotations

import importlib
import pkgutil
import re

import pytest
from selenium.webdriver.common.by import By

import crm.locators as locators_package
from crm.locators.subscription_page_locators import SubscriptionPageLocators
from framework.locators import Locator

FORBIDDEN_IN_ANY_PART = {
    "positional index": re.compile(r"\[\d+\]|:nth-|:first|:last|:eq\("),
    "text matching": re.compile(r"text\(\)|contains\(|:contains\(|normalize-space"),
    "generated id": re.compile(r"#[\w-]*\d{3,}"),
    "absolute path": re.compile(r"^/"),
}


def _catalog() -> list[Locator]:
    found: list[Locator] = []
    for module_info in pkgutil.iter_modules(locators_package.__path__):
        module = importlib.import_module(f"crm.locators.{module_info.name}")
        for class_name, cls in vars(module).items():
            if class_name.endswith("Locators"):
                found.extend(
                    v
                    for n, v in vars(cls).items()
                    if not n.startswith("_") and isinstance(v, tuple)
                )
    found.append(SubscriptionPageLocators.offer_title("essai"))
    found.append(SubscriptionPageLocators.offer_button("essai"))
    return found


CATALOG = [pytest.param(locator, id=locator[1][:60]) for locator in _catalog()]


@pytest.mark.parametrize("locator", CATALOG)
def test_locators_are_css_selectors(locator: Locator) -> None:
    """XPath, class name, tag name and link text all break on a redesign or a translation."""
    assert locator[0] == By.CSS_SELECTOR


@pytest.mark.parametrize("locator", CATALOG)
def test_locators_start_with_a_test_id(locator: Locator) -> None:
    """The first alternative is always the ``data-testid`` contract."""
    assert locator[1].startswith("[data-testid='")


@pytest.mark.parametrize("locator", CATALOG)
def test_locators_use_no_brittle_construct(locator: Locator) -> None:
    for reason, pattern in FORBIDDEN_IN_ANY_PART.items():
        assert not pattern.search(locator[1]), f"{reason} in {locator[1]!r}"


def test_policy_detects_what_it_forbids() -> None:
    """The guard itself is tested: each forbidden construct is flagged."""
    samples = [
        "div > a:nth-child(2)",
        "//a[1]",
        "a:first-child",
        "//*[contains(text(),'x')]",
        "#btn-12345",
    ]
    for sample in samples:
        assert any(p.search(sample) for p in FORBIDDEN_IN_ANY_PART.values()), sample
