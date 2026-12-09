"""End-to-end journeys of a customer, clicking through the real screens from start to finish.

Most tests prepare their data through HTTP to stay fast and focused. These few journeys do the
opposite on purpose: they prove that the screens work *together*, which no isolated test can.
"""

import pytest

from crm.data import DataFactory
from crm.pages.dashboard_page import DashboardPage
from crm.pages.login_page import LoginPage
from crm.pages.register_company_page import RegisterCompanyPage
from crm.pages.register_page import RegisterPage
from crm.pages.subscription_page import Offer, SubscriptionPage

pytestmark = [pytest.mark.regression]


def test_a_new_customer_signs_up_subscribes_leaves_and_comes_back(
    register_page: RegisterPage,
    register_company_page: RegisterCompanyPage,
    subscription_page: SubscriptionPage,
    dashboard_page: DashboardPage,
    login_page: LoginPage,
) -> None:
    """Sign up, register a company, take the trial, log out, then log in again."""
    user, company = DataFactory.user(), DataFactory.company()

    register_page.open()
    register_page.register_user(user)
    assert register_page.is_registration_successful(), "Sign-up did not lead to the company step"

    register_company_page.register_company_data(company)
    assert register_company_page.is_company_registration_successful(), (
        "Company registration did not lead to the offers"
    )

    subscription_page.select_offer(Offer.ESSAI)
    assert subscription_page.is_offer_selection_successful(Offer.ESSAI), (
        "The trial offer did not lead to the dashboard"
    )

    dashboard_page.logout()
    assert dashboard_page.is_logout_successful(), "Logout did not end the session"

    login_page.login(user.email, user.password)
    assert login_page.is_redirected_to_dashboard(), (
        f"The returning customer did not reach the dashboard (on {login_page.current_url})"
    )


def test_a_customer_who_stops_midway_resumes_where_they_left(
    register_page: RegisterPage,
    register_company_page: RegisterCompanyPage,
    login_page: LoginPage,
) -> None:
    """Leave right after sign-up: the next login goes back to the company step, not the start."""
    user = DataFactory.user()
    register_page.open()
    register_page.register_user(user)
    assert register_page.is_registration_successful(), "Precondition failed: sign-up"
    register_company_page.click_login_link()
    assert login_page.is_login_page_opened(), "Precondition failed: open the login page"

    login_page.login(user.email, user.password)

    assert login_page.is_redirected_to_company_registration(), (
        f"Login did not resume at the company step (on {login_page.current_url})"
    )
