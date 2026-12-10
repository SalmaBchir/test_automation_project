"""Creating an account through the API: valid data, every kind of invalid data, duplicates."""

import pytest

from crm.api_client import ApiClient, account_payload
from crm.data import TOO_SHORT_PASSWORDS, DataFactory

pytestmark = [pytest.mark.regression]

REQUIRED_FIELDS = ["lastname", "firstname", "email", "password", "password_confirmation"]
PASSWORD_PREFIX = "Aa1!"


def _password(length: int) -> str:
    return PASSWORD_PREFIX + "x" * (length - len(PASSWORD_PREFIX))


@pytest.mark.smoke
def test_a_valid_registration_creates_the_account(api: ApiClient) -> None:
    """A valid registration answers 201 with the new account and its location."""
    user = DataFactory.user()

    response = api.register(user)

    assert response.status_code == 201
    account = response.json()
    assert (account["email"], account["lastname"], account["firstname"]) == (
        user.email,
        user.lastname,
        user.firstname,
    )
    assert (account["stage"], account["company"], account["subscribed"]) == (
        "registered",
        None,
        False,
    )
    assert response.headers["Location"] == f"/api/v1/accounts/{account['id']}"


def test_the_response_never_contains_the_password(api: ApiClient) -> None:
    """Neither the password nor anything derived from it is sent back."""
    user = DataFactory.user()

    response = api.register(user)

    assert user.password not in response.text
    assert not {"password", "password_confirmation", "password_hash"} & set(response.json())


def test_every_account_gets_its_own_id(api: ApiClient) -> None:
    """Two registrations give two different, hard-to-guess ids."""
    first = api.register(DataFactory.user()).json()["id"]
    second = api.register(DataFactory.user()).json()["id"]

    assert first != second
    assert len(first) >= 16


@pytest.mark.smoke
def test_a_registered_user_can_sign_in(api: ApiClient) -> None:
    """The credentials given at registration open a session."""
    user = DataFactory.user()
    api.register(user)

    assert api.sign_in(user.email, user.password).status_code == 201


@pytest.mark.negative
@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_a_missing_field_is_reported_by_name(api: ApiClient, field: str) -> None:
    """Leaving out a required field gives 422 and names the field."""
    payload = account_payload(DataFactory.user())
    del payload[field]

    response = api.create_account(payload)

    assert response.status_code == 422
    assert field in response.json()["errors"]


@pytest.mark.negative
@pytest.mark.parametrize("email", DataFactory.invalid_emails())
def test_a_malformed_email_is_refused(api: ApiClient, email: str) -> None:
    """An address that is not an address gives 422 on the e-mail field."""
    response = api.create_account({**account_payload(DataFactory.user()), "email": email})

    assert response.status_code == 422
    assert list(response.json()["errors"]) == ["email"]


@pytest.mark.negative
@pytest.mark.parametrize("password", TOO_SHORT_PASSWORDS)
def test_a_password_below_the_minimum_is_refused(api: ApiClient, password: str) -> None:
    """Passwords of 1 and 7 characters are refused: the minimum is 8."""
    payload = account_payload(DataFactory.user(password=password))

    response = api.create_account(payload)

    assert response.status_code == 422
    assert "password" in response.json()["errors"]


@pytest.mark.parametrize(
    ("length", "status"),
    [(8, 201), (128, 201), (129, 422)],
    ids=["minimum-8", "maximum-128", "above-maximum-129"],
)
def test_password_length_boundaries(api: ApiClient, length: int, status: int) -> None:
    """Passwords from 8 to 128 characters are accepted; 129 is refused."""
    payload = account_payload(DataFactory.user(password=_password(length)))

    assert api.create_account(payload).status_code == status


@pytest.mark.negative
def test_a_confirmation_that_differs_is_refused(api: ApiClient) -> None:
    """A confirmation different from the password gives 422 on the confirmation field."""
    payload = account_payload(DataFactory.user())
    payload["password_confirmation"] = DataFactory.mismatching(payload["password"])

    response = api.create_account(payload)

    assert response.status_code == 422
    assert "password_confirmation" in response.json()["errors"]


@pytest.mark.negative
def test_an_address_that_is_already_registered_gives_409(api: ApiClient) -> None:
    """Registering the same address twice is a conflict, and the first account is untouched."""
    user = DataFactory.user()
    api.register(user)

    second = api.register(DataFactory.user(email=user.email))

    assert second.status_code == 409
    assert "email" in second.json()["errors"]
    assert api.sign_in(user.email, user.password).status_code == 201


@pytest.mark.parametrize(
    ("length", "status"), [(255, 201), (256, 422)], ids=["name-255", "name-256"]
)
def test_name_length_boundary(api: ApiClient, length: int, status: int) -> None:
    """A name of 255 characters is accepted, one of 256 is refused."""
    payload = account_payload(DataFactory.user(lastname="N" * length))

    assert api.create_account(payload).status_code == status


@pytest.mark.negative
@pytest.mark.parametrize(
    ("field", "value"),
    [("email", 42), ("lastname", ["a"]), ("password", {"x": 1}), ("firstname", True)],
    ids=["number", "list", "object", "boolean"],
)
def test_a_value_of_the_wrong_type_is_refused_not_a_crash(
    api: ApiClient, field: str, value: object
) -> None:
    """A field that is not text gives 422 on that field, never a server error."""
    response = api.create_account({**account_payload(DataFactory.user()), field: value})

    assert response.status_code == 422
    assert field in response.json()["errors"]


@pytest.mark.security
def test_fields_the_client_must_not_set_are_ignored(api: ApiClient) -> None:
    """Extra fields (id, stage, subscription, company) are not applied: no mass assignment."""
    user = DataFactory.user()
    extra = {
        "id": "chosen-by-the-client",
        "stage": "subscribed",
        "subscribed": True,
        "company": {"name": "x", "email": "x@example.com", "siret": "1"},
    }

    created = api.create_account({**account_payload(user), **extra}).json()
    api.authenticate(user)
    stored = api.get_account().json()

    assert created["id"] != "chosen-by-the-client"
    assert (stored["stage"], stored["subscribed"], stored["company"]) == ("registered", False, None)
