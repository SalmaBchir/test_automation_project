"""Navigation from the registration page."""

import pytest

from crm.pages.register_page import RegisterPage

pytestmark = pytest.mark.regression


def test_navigate_to_login_page(register_page: RegisterPage) -> None:
    """The login link on the registration page opens the login page."""
    register_page.open()
    register_page.click_login_link()
    assert register_page.is_login_page_opened(), f"Landed on {register_page.current_url}"
