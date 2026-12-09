"""Session handling seen from the browser: logout, cookies and several tabs."""

from collections.abc import Callable

import pytest

from crm.client import AccountStage, Onboarded
from crm.pages.dashboard_page import DashboardPage
from crm.pages.login_page import LoginPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.security]


@pytest.fixture
def signed_in_dashboard(
    browser_session: Callable[..., Onboarded], dashboard_page: DashboardPage
) -> DashboardPage:
    """A subscribed user with the dashboard open."""
    browser_session(AccountStage.SUBSCRIBED)
    dashboard_page.open()
    return dashboard_page


def test_back_button_after_logout_does_not_show_the_private_page(
    signed_in_dashboard: DashboardPage, login_page: LoginPage
) -> None:
    """After logging out, going back in the history does not reveal the dashboard."""
    signed_in_dashboard.logout()
    assert signed_in_dashboard.is_logout_successful(), "Precondition failed: logout"

    signed_in_dashboard.navigate_back()

    assert login_page.is_login_page_opened(), (
        f"The browser still showed a private page after logout (on {login_page.current_url})"
    )


def test_deleting_the_session_cookie_ends_the_session(
    signed_in_dashboard: DashboardPage, login_page: LoginPage
) -> None:
    """A browser without its session cookie is an anonymous visitor."""
    signed_in_dashboard.delete_session()

    signed_in_dashboard.refresh()

    assert login_page.is_login_page_opened()


def test_logging_out_in_one_tab_ends_the_session_in_the_other_tabs(
    signed_in_dashboard: DashboardPage, login_page: LoginPage
) -> None:
    """The session is shared by all tabs: logging out in one signs out the others."""
    first_tab = signed_in_dashboard.open_new_tab(Urls.DASHBOARD)
    signed_in_dashboard.logout()
    assert signed_in_dashboard.is_logout_successful(), "Precondition failed: logout"

    signed_in_dashboard.switch_to_tab(first_tab)
    signed_in_dashboard.refresh()

    assert login_page.is_login_page_opened(), "The first tab is still signed in"


def test_the_session_survives_a_page_reload(signed_in_dashboard: DashboardPage) -> None:
    """Reloading does not sign the user out."""
    signed_in_dashboard.refresh()

    assert signed_in_dashboard.is_on_page(Urls.DASHBOARD)
