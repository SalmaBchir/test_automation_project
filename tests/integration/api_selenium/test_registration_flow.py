"""Registration seen from both channels: what a visitor types is what the API later reports.

The screens are checked by the functional tests and the API by its own; what neither can see is
whether they agree about the stored data: encoding, uniqueness, deletion.
"""

from __future__ import annotations

from collections.abc import Callable
from http import HTTPStatus

import pytest

from crm.assertions import assert_message
from crm.client import AccountStage
from crm.data import DataFactory
from crm.messages.register_page_messages import RegisterPageMessages
from crm.pages.login_page import LoginPage
from crm.pages.register_company_page import RegisterCompanyPage
from crm.pages.register_page import RegisterPage
from crm.urls import Urls
from tests.integration.api_selenium.conftest import Accounts, ManagedAccount

pytestmark = [pytest.mark.regression]

NewAccount = Callable[..., ManagedAccount]


def test_an_account_registered_on_the_website_signs_in_to_the_api(
    accounts: Accounts, register_page: RegisterPage
) -> None:
    """The API knows the account the website has just created, with the data that was typed."""
    user = DataFactory.user()
    accounts.adopt(user)

    register_page.open()
    register_page.register_user(user)
    assert register_page.is_registration_successful(), "Precondition failed: sign-up on the website"

    api = accounts.client()
    response = api.sign_in(user.email, user.password)
    assert response.status_code == HTTPStatus.CREATED, "The API refused the website's new account"
    api.token = response.json()["access_token"]
    account = api.get_account().json()
    assert {key: account[key] for key in ("email", "lastname", "firstname")} == {
        "email": user.email,
        "lastname": user.lastname,
        "firstname": user.firstname,
    }
    assert (account["stage"], account["company"], account["subscribed"]) == (
        "registered",
        None,
        False,
    )


@pytest.mark.parametrize(
    ("lastname", "firstname"),
    [
        pytest.param("D'Élia-Müller", "Zoë", id="accents-and-apostrophe"),
        pytest.param("Martin & Fils", "<b>Léa</b>", id="ampersand-and-markup"),
    ],
)
def test_names_typed_on_the_website_are_stored_exactly_as_typed(
    accounts: Accounts, register_page: RegisterPage, lastname: str, firstname: str
) -> None:
    """Displaying a name escapes it; storing it must not (no ``&amp;``, no mangled accents)."""
    user = DataFactory.user(lastname=lastname, firstname=firstname)
    accounts.adopt(user)
    register_page.open()
    register_page.register_user(user)
    assert register_page.is_registration_successful(), "Precondition failed: sign-up on the website"

    api = accounts.client()
    api.authenticate(user)
    account = api.get_account().json()

    assert (account["lastname"], account["firstname"]) == (lastname, firstname)


def test_an_address_registered_through_the_api_is_refused_on_the_website(
    new_account: NewAccount, register_page: RegisterPage
) -> None:
    """The website knows the addresses the API registered, and the refusal changes nothing."""
    account = new_account(AccountStage.REGISTERED)
    intruder = DataFactory.user(email=account.user.email)

    register_page.open()
    register_page.register_user(intruder)

    assert_message(
        register_page.get_message(), RegisterPageMessages.ALREADY_REGISTERED, RegisterPageMessages
    )
    assert register_page.is_on_page(Urls.CREATE_ACCOUNT)
    assert account.api.sign_in(account.user.email, account.user.password).status_code == 201
    assert account.api.sign_in(account.user.email, intruder.password).status_code == 401, (
        "The refused sign-up replaced the password of the existing account"
    )
    assert account.api.get_account().json()["firstname"] == account.user.firstname


def test_an_address_freed_by_the_api_can_register_again_on_the_website(
    new_account: NewAccount, accounts: Accounts, register_page: RegisterPage
) -> None:
    """Deleting an account releases its address, and the new account owns none of its data."""
    account = new_account(AccountStage.COMPANY_CREATED)
    assert account.api.delete_account().status_code == HTTPStatus.NO_CONTENT
    returning = DataFactory.user(email=account.user.email)
    accounts.adopt(returning)

    register_page.open()
    register_page.register_user(returning)
    assert register_page.is_registration_successful(), (
        f"The address of a deleted account was refused (on {register_page.current_url})"
    )

    api = accounts.client()
    api.authenticate(returning)
    renewed = api.get_account().json()
    assert (renewed["lastname"], renewed["stage"], renewed["company"]) == (
        returning.lastname,
        "registered",
        None,
    ), "The new account kept data of the deleted one"


def test_a_company_registered_on_the_website_is_reported_by_the_api(
    new_account: NewAccount, login_page: LoginPage, register_company_page: RegisterCompanyPage
) -> None:
    """The company typed on the website is the one the API returns, and it can only be set once."""
    account = new_account(AccountStage.REGISTERED)
    login_page.open()
    login_page.login(account.user.email, account.user.password)
    assert login_page.is_redirected_to_company_registration(), "Precondition failed: sign-in"
    company = DataFactory.company()

    register_company_page.register_company_data(company)
    assert register_company_page.is_company_registration_successful(), (
        f"Company registration failed (on {register_company_page.current_url})"
    )

    stored = account.api.get_account().json()
    assert stored["stage"] == "company_registered"
    assert stored["company"] == {
        "name": company.name,
        "email": company.email,
        "siret": company.siret,
    }
    assert account.api.create_company(DataFactory.company()).status_code == HTTPStatus.CONFLICT


def test_a_company_address_taken_on_the_website_is_refused_to_the_api(
    new_account: NewAccount, login_page: LoginPage, register_company_page: RegisterCompanyPage
) -> None:
    """Company addresses are unique across both channels."""
    on_the_website, on_the_api = (new_account(AccountStage.REGISTERED) for _ in range(2))
    login_page.open()
    login_page.login(on_the_website.user.email, on_the_website.user.password)
    assert login_page.is_redirected_to_company_registration(), "Precondition failed: sign-in"
    company = DataFactory.company()
    register_company_page.register_company_data(company)
    assert register_company_page.is_company_registration_successful(), "Precondition: company"

    response = on_the_api.api.create_company(DataFactory.company(email=company.email))

    assert response.status_code == HTTPStatus.CONFLICT
    assert on_the_api.api.get_account().json()["stage"] == "registered"
