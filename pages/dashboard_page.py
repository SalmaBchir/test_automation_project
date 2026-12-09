from pages.authenticated_page import AuthenticatedPage
from utils.urls import Urls


class DashboardPage(AuthenticatedPage):
    """Landing page of a subscribed user."""

    def open(self) -> None:
        self.open_url(Urls.DASHBOARD)
