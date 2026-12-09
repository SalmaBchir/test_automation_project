"""Login at each stage of the sign-up journey (state transition: where does the user land?)."""

import pytest

from crm.data import CompanyData, UserData
from crm.pages.dashboard_page import DashboardPage
from crm.pages.login_page import LoginPage
from crm.pages.register_company_page import RegisterCompanyPage
from crm.pages.subscription_page import Offer, SubscriptionPage

pytestmark = [pytest.mark.smoke, pytest.mark.regression]


class TestLoginValid:
    """One login per account stage: no company, no subscription, subscribed."""

    def test_login_valid_before_company(
        self,
        registered_user: UserData,
        register_company_page: RegisterCompanyPage,
        login_page: LoginPage,
    ) -> None:
        """A registered user without a company logs in and is sent to the company registration."""
        register_company_page.click_login_link()
        assert login_page.is_login_page_opened(), f"Login page not opened: {login_page.current_url}"

        login_page.login(registered_user.email, registered_user.password)

        assert login_page.is_redirected_to_company_registration(), (
            f"Login of {registered_user.email} did not reach the company registration page "
            f"(on {login_page.current_url})"
        )

    def test_login_valid_unsubscribed_user(
        self,
        registered_user_with_company: tuple[UserData, CompanyData],
        subscription_page: SubscriptionPage,
        login_page: LoginPage,
    ) -> None:
        """A user with a company but no subscription logs in and lands on the subscription page."""
        user, _ = registered_user_with_company
        subscription_page.logout()
        assert subscription_page.is_logout_successful(), "Precondition failed: logout"

        login_page.login(user.email, user.password)

        assert login_page.is_redirected_to_subscription(), (
            f"Login of {user.email} did not reach the subscription page "
            f"(on {login_page.current_url})"
        )

    def test_login_valid_subscribed_user(
        self,
        registered_user_with_company: tuple[UserData, CompanyData],
        subscription_page: SubscriptionPage,
        dashboard_page: DashboardPage,
        login_page: LoginPage,
    ) -> None:
        """A subscribed user logs in and lands on the dashboard."""
        user, _ = registered_user_with_company
        subscription_page.select_offer(Offer.ESSAI)
        assert subscription_page.is_offer_selection_successful(Offer.ESSAI), (
            "Selecting the trial offer did not reach the dashboard "
            f"(on {subscription_page.current_url})"
        )
        dashboard_page.logout()
        assert dashboard_page.is_logout_successful(), "Precondition failed: logout"

        login_page.login(user.email, user.password)

        assert login_page.is_redirected_to_dashboard(), (
            f"Login of {user.email} did not reach the dashboard (on {login_page.current_url})"
        )
