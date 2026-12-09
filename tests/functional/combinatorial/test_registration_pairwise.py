"""Pairwise (all-pairs) testing of the registration form, with a decision-table oracle.

The form has 5 fields with 2 to 4 classes of values each: 96 combinations. Pairwise testing keeps
a small set in which every pair of values appears together at least once, which finds most
interaction defects at a fraction of the cost. The expected messages are derived from the rules
of the form (the oracle), not copied per case.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from allpairspy import AllPairs

from crm.client import AppClient
from crm.data import TOO_SHORT_PASSWORDS, DataFactory
from crm.messages.register_page_messages import RegisterPageMessages as Msg
from crm.pages.register_page import RegisterPage
from crm.urls import Urls

pytestmark = [pytest.mark.regression, pytest.mark.negative]

# Equivalence classes of each field.
PARAMETERS = [
    ["valid", "empty"],  # last name
    ["valid", "empty"],  # first name
    ["valid", "malformed", "empty", "already-registered"],  # e-mail
    ["valid", "too-short", "blank"],  # password
    ["same", "different"],  # confirmation
]


@dataclass(frozen=True)
class Case:
    """One combination of field classes."""

    lastname: str
    firstname: str
    email: str
    password: str
    confirmation: str

    def expected_messages(self) -> list[str]:
        """Decision table: messages shown, in the order of the fields on the page."""
        messages = []
        if self.lastname == "empty":
            messages.append(Msg.EMPTY_LASTNAME)
        if self.firstname == "empty":
            messages.append(Msg.EMPTY_FIRSTNAME)
        messages += {
            "valid": [],
            "malformed": [Msg.INVALID_EMAIL],
            "empty": [Msg.EMPTY_EMAIL],
            "already-registered": [Msg.ALREADY_REGISTERED],
        }[self.email]
        messages += {
            "valid": [],
            "too-short": [Msg.INVALID_PASSWORD],
            "blank": [Msg.EMPTY_PASSWORD],
        }[self.password]
        # The confirmation is only compared when a password was typed.
        if self.password != "blank" and self.confirmation == "different":
            messages.append(Msg.INVALID_PASSWORD_CONFIRMATION)
        return messages


def _combinations() -> list[Any]:
    cases = [Case(*values) for values in AllPairs(PARAMETERS)]
    all_valid = Case("valid", "valid", "valid", "valid", "same")
    if all_valid not in cases:
        cases.append(all_valid)  # the happy path is always part of the set
    return [pytest.param(case, id="-".join(map(str, vars(case).values()))) for case in cases]


def test_pairwise_set_is_much_smaller_than_the_full_product() -> None:
    """Sanity check of the technique itself: every pair is covered with far fewer cases."""
    assert len(_combinations()) < 20 < 2 * 2 * 4 * 3 * 2


@pytest.mark.parametrize("case", _combinations())
def test_registration_form_shows_exactly_the_expected_messages(
    case: Case, register_page: RegisterPage, app_client: AppClient
) -> None:
    """For every combination of field classes the form reports exactly the faulty fields."""
    user = DataFactory.user()
    if case.email == "already-registered":
        app_client.register(user)
        app_client.logout()
    email = {
        "valid": DataFactory.valid_email(),
        "malformed": DataFactory.invalid_emails()[0],
        "empty": "",
        "already-registered": user.email,
    }[case.email]
    password = {
        "valid": DataFactory.password(),
        "too-short": TOO_SHORT_PASSWORDS[-1],
        "blank": "",
    }[case.password]
    register_page.open()

    register_page.register(
        lastname="" if case.lastname == "empty" else user.lastname,
        firstname="" if case.firstname == "empty" else user.firstname,
        email=email,
        password=password,
        password_confirmation=DataFactory.mismatching(password)
        if case.confirmation == "different"
        else password,
    )

    expected = case.expected_messages()
    if expected:
        assert register_page.get_all_messages() == expected
        assert register_page.is_on_page(Urls.CREATE_ACCOUNT)
    else:
        assert register_page.is_registration_successful()
