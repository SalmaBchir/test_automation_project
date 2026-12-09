from framework.locators import Locator
from framework.locators.strategies import by_testid_within


def _offer_id(offer: str) -> str:
    return f"offer-{offer.lower().replace(' ', '-')}"


class SubscriptionPageLocators:
    """Subscription offers. ``offer`` is the offer name, e.g. ``"essai"``."""

    @staticmethod
    def offer_title(offer: str) -> Locator:
        """Locator of the title of the offer called ``offer``."""
        return by_testid_within(_offer_id(offer), "offer-title")

    @staticmethod
    def offer_button(offer: str) -> Locator:
        """Locator of the select button of the offer called ``offer``."""
        return by_testid_within(_offer_id(offer), "offer-select")
