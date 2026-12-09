from crm.pages.authenticated_page import AuthenticatedPage
from crm.urls import Urls


class DashboardPage(AuthenticatedPage):
    """Landing page of a subscribed user."""

    def open(self) -> None:
        """Open the dashboard."""
        self.open_url(Urls.DASHBOARD)
