from enum import StrEnum

from crm.locators.subscription_page_locators import SubscriptionPageLocators
from crm.pages.authenticated_page import AuthenticatedPage
from crm.urls import Urls

PAYMENT_PROVIDER_HOST = "checkout.stripe.com"


class Offer(StrEnum):
    """Subscription offers, identified by their (lower-case) displayed name."""

    ESSAI = "essai"
    STANDARD = "standard"
    MEDIUM = "medium"
    PREMIUM = "premium"


class SubscriptionPage(AuthenticatedPage):
    """Offer selection page shown after company registration."""

    def open(self) -> None:
        """Open the subscription page."""
        self.open_url(Urls.SUBSCRIPTION)

    def is_offer_present(self, offer: Offer) -> bool:
        """Whether ``offer`` is displayed on the page."""
        return self.is_element_present(SubscriptionPageLocators.offer_title(offer.value))

    def select_offer(self, offer: Offer) -> None:
        """Click the button of ``offer``; fail clearly if it is not displayed."""
        if not self.is_offer_present(offer):
            raise ValueError(f"Offer {offer.value!r} is not displayed on {self.current_url}")
        self.click(SubscriptionPageLocators.offer_button(offer.value))

    def is_offer_selection_successful(self, offer: Offer) -> bool:
        """Whether selecting ``offer`` led to the expected page.

        The free trial goes straight to the dashboard; paid offers go to the payment provider.
        """
        if offer is Offer.ESSAI:
            return self.wait_for_url(Urls.DASHBOARD)
        return self.wait_for_url_containing(PAYMENT_PROVIDER_HOST)
