"""Base class of every page of the CRM: generic browser actions plus what is specific to it."""

from __future__ import annotations

from crm.urls import Urls
from framework.base_page import BasePage


class CrmPage(BasePage):
    """A page of the CRM web application."""

    def is_login_page_opened(self) -> bool:
        """Wait for the login page to be displayed."""
        return self.wait_for_url(Urls.LOGIN)
