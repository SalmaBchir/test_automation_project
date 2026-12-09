import pytest

from pages.register_page import RegisterPage
from utils.test_data import DataFactory

pytestmark = [pytest.mark.smoke, pytest.mark.regression]


def test_register_valid(register_page: RegisterPage) -> None:
    """A new user with valid data registers and moves on to the company registration."""
    user = DataFactory.user()
    register_page.open()

    register_page.register_user(user)

    assert register_page.is_registration_successful(), (
        f"Registration of {user.email} did not reach the company page "
        f"(on {register_page.current_url})"
    )
