"""Subscription seen from both channels: the offer chosen on one shapes the other."""

from __future__ import annotations

from collections.abc import Callable
from http import HTTPStatus

import pytest

from crm.client import AccountStage
from crm.pages.login_page import LoginPage
from crm.pages.subscription_page import Offer, SubscriptionPage
from tests.integration.api_selenium.conftest import ManagedAccount

pytestmark = [pytest.mark.regression]

NewAccount = Callable[..., ManagedAccount]
TRIAL, STANDARD = 1, 2


def test_the_trial_chosen_on_the_website_is_recorded_for_the_api(
    new_account: NewAccount, login_page: LoginPage, subscription_page: SubscriptionPage
) -> None:
    """After the trial is taken on the screen, the API reports a subscribed account."""
    account = new_account(AccountStage.COMPANY_CREATED)
    assert account.api.get_account().json()["subscribed"] is False, "Precondition failed"
    login_page.open()
    login_page.login(account.user.email, account.user.password)
    assert login_page.is_redirected_to_subscription(), "Precondition failed: offer page not shown"

    subscription_page.select_offer(Offer.ESSAI)
    assert subscription_page.is_offer_selection_successful(Offer.ESSAI), (
        f"The trial did not lead to the dashboard (on {subscription_page.current_url})"
    )

    stored = account.api.get_account().json()
    assert (stored["subscribed"], stored["stage"]) == (True, "subscribed")


def test_an_offer_chosen_through_the_api_opens_the_dashboard_on_the_website(
    new_account: NewAccount, login_page: LoginPage
) -> None:
    """A subscription made through the API is honoured at the next sign-in on the website."""
    account = new_account(AccountStage.COMPANY_CREATED)
    assert account.api.choose_offer(TRIAL).status_code == HTTPStatus.OK

    login_page.open()
    login_page.login(account.user.email, account.user.password)

    assert login_page.is_redirected_to_dashboard(), (
        f"The subscribed account was not taken to the dashboard (on {login_page.current_url})"
    )


def test_a_paid_offer_chosen_through_the_api_leaves_the_website_on_the_offers(
    new_account: NewAccount, login_page: LoginPage
) -> None:
    """A paid offer waits for its payment: the API does not subscribe and the website agrees."""
    account = new_account(AccountStage.COMPANY_CREATED)
    answer = account.api.choose_offer(STANDARD)
    assert answer.status_code == HTTPStatus.OK
    assert answer.json()["status"] == "payment_required"

    login_page.open()
    login_page.login(account.user.email, account.user.password)

    assert login_page.is_redirected_to_subscription(), (
        f"An unpaid account left the offers page (on {login_page.current_url})"
    )
    assert account.api.get_account().json()["subscribed"] is False
