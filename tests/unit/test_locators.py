import importlib
import pkgutil
from typing import Any

import pytest

import crm.locators as locators_package
from crm.locators.subscription_page_locators import SubscriptionPageLocators
from framework.locators import Locator


def _all_locators() -> list[Any]:
    found: list[Any] = []
    for module_info in pkgutil.iter_modules(locators_package.__path__):
        module = importlib.import_module(f"crm.locators.{module_info.name}")
        for class_name, cls in vars(module).items():
            if not class_name.endswith("Locators"):
                continue
            for name, value in vars(cls).items():
                if not name.startswith("_") and isinstance(value, tuple):
                    found.append(pytest.param(value, id=f"{class_name}.{name}"))
    return found


@pytest.mark.parametrize("locator", _all_locators())
def test_every_locator_is_a_strategy_and_value_pair(locator: Locator) -> None:
    strategy, value = locator
    assert strategy
    assert value


def test_the_locator_catalog_is_not_empty() -> None:
    assert len(_all_locators()) >= 25


def test_offer_locators_target_the_offer_by_its_test_id() -> None:
    _, selector = SubscriptionPageLocators.offer_button("essai")
    assert selector == "[data-testid='offer-essai'] [data-testid='offer-select']"


def test_offer_names_with_spaces_become_hyphenated_test_ids() -> None:
    _, selector = SubscriptionPageLocators.offer_title("Offre Pro")
    assert "offer-offre-pro" in selector
