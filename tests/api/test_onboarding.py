"""Company, subscription and account deletion through the API, in the order of the onboarding."""

import pytest

from crm.api_client import ApiClient, company_payload
from crm.client import AccountStage
from crm.data import DataFactory, UserData

pytestmark = [pytest.mark.regression]

PAID_OFFERS = [2, 3, 4]


@pytest.mark.smoke
def test_the_whole_onboarding_through_the_api(api: ApiClient) -> None:
    """Register, sign in, register the company, choose the trial: the account ends subscribed."""
    api.advance_to(AccountStage.SUBSCRIBED)

    account = api.get_account().json()

    assert account["stage"] == "subscribed"
    assert account["subscribed"] is True
    assert account["company"] is not None


def test_registering_a_company_moves_the_account_to_the_next_stage(
    signed_in_api: ApiClient,
) -> None:
    """A valid company answers 201 and is part of the account afterwards."""
    company = DataFactory.company()

    response = signed_in_api.create_company(company)

    assert response.status_code == 201
    assert response.json() == company_payload(company)
    assert signed_in_api.get_account().json()["stage"] == "company_registered"


@pytest.mark.negative
@pytest.mark.parametrize("field", ["name", "email", "siret"])
def test_a_company_without_a_required_field_is_refused(
    signed_in_api: ApiClient, field: str
) -> None:
    """Leaving out the name, the e-mail or the SIRET gives 422 and names the field."""
    payload = company_payload(DataFactory.company())
    del payload[field]

    response = signed_in_api.send("POST", "/accounts/me/company", body=payload)

    assert response.status_code == 422
    assert field in response.json()["errors"]


@pytest.mark.negative
def test_a_company_with_a_malformed_email_is_refused(signed_in_api: ApiClient) -> None:
    """An invalid company address gives 422."""
    company = DataFactory.company(email=DataFactory.invalid_emails()[0])

    response = signed_in_api.create_company(company)

    assert response.status_code == 422
    assert "email" in response.json()["errors"]


@pytest.mark.negative
def test_an_account_has_only_one_company(signed_in_api: ApiClient) -> None:
    """Registering a second company on the same account gives 409."""
    signed_in_api.create_company(DataFactory.company())

    assert signed_in_api.create_company(DataFactory.company()).status_code == 409


@pytest.mark.negative
def test_a_company_address_can_belong_to_one_company_only(
    signed_in_api: ApiClient, second_signed_in_api: ApiClient
) -> None:
    """A company e-mail already used by another account gives 409."""
    company = DataFactory.company()
    second_signed_in_api.create_company(company)

    response = signed_in_api.create_company(DataFactory.company(email=company.email))

    assert response.status_code == 409
    assert "email" in response.json()["errors"]


def test_the_trial_is_active_at_once(signed_in_api: ApiClient) -> None:
    """Choosing the free trial answers 200 'active' and subscribes the account."""
    signed_in_api.create_company(DataFactory.company())

    response = signed_in_api.choose_offer(1)

    assert response.status_code == 200
    assert response.json() == {"offer": {"id": 1, "name": "Essai"}, "status": "active"}
    assert signed_in_api.get_account().json()["subscribed"] is True


@pytest.mark.parametrize("offer_id", PAID_OFFERS)
def test_a_paid_offer_sends_the_customer_to_the_payment_page(
    signed_in_api: ApiClient, offer_id: int
) -> None:
    """A paid offer answers 'payment_required' with the checkout URL and does not subscribe."""
    signed_in_api.create_company(DataFactory.company())

    response = signed_in_api.choose_offer(offer_id)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "payment_required"
    assert body["checkout_url"].startswith("https://checkout.stripe.com/")
    assert signed_in_api.get_account().json()["subscribed"] is False


@pytest.mark.negative
def test_an_offer_cannot_be_chosen_before_the_company_exists(signed_in_api: ApiClient) -> None:
    """The onboarding order is enforced: no company, no subscription (409)."""
    assert signed_in_api.choose_offer(1).status_code == 409


@pytest.mark.negative
@pytest.mark.parametrize("offer_id", [0, 5, -1, 99, "1", 1.5, True, None, [1]], ids=repr)
def test_an_unknown_or_malformed_offer_is_refused(
    signed_in_api: ApiClient, offer_id: object
) -> None:
    """Only the offers 1 to 4, as integers, are accepted; anything else gives 422."""
    signed_in_api.create_company(DataFactory.company())

    response = signed_in_api.choose_offer(offer_id)

    assert response.status_code == 422
    assert "offer_id" in response.json()["errors"]


def test_deleting_an_account_removes_it_and_ends_its_sessions(
    api: ApiClient, signed_in_api: ApiClient, api_user: UserData
) -> None:
    """After deletion (204) the token, the credentials and the account are all gone."""
    assert signed_in_api.delete_account().status_code == 204

    assert signed_in_api.get_account().status_code == 401
    assert api.sign_in(api_user.email, api_user.password).status_code == 401


def test_deleting_an_account_frees_its_addresses(
    api: ApiClient, second_signed_in_api: ApiClient, signed_in_api: ApiClient, api_user: UserData
) -> None:
    """The e-mail address and the company address can be used again once the account is deleted."""
    company = DataFactory.company()
    signed_in_api.create_company(company)

    signed_in_api.delete_account()

    assert api.register(api_user).status_code == 201
    assert second_signed_in_api.create_company(company).status_code == 201
