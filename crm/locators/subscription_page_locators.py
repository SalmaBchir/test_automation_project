from selenium.webdriver.common.by import By

from framework.locators import Locator

_OFFER_FORM = "//form[input[@name='abonnement_id']"
_LOWERCASE_TITLE = (
    "normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))"
)


class SubscriptionPageLocators:
    """Subscription offers. ``offer`` is the lower-case offer name, e.g. ``"essai"``."""

    @staticmethod
    def offer_title(offer: str) -> Locator:
        """Locator of the title of the offer called ``offer``."""
        return (By.XPATH, f"{_OFFER_FORM} and .//h4[{_LOWERCASE_TITLE}='{offer}']]//h4")

    @staticmethod
    def offer_button(offer: str) -> Locator:
        """Locator of the select button of the offer called ``offer``."""
        return (By.XPATH, f"{_OFFER_FORM} and .//h4[{_LOWERCASE_TITLE}='{offer}']]//button")
