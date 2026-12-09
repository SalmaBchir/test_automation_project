import pytest

from utils.test_data import MIN_PASSWORD_LENGTH, TOO_SHORT_PASSWORDS, DataFactory


def test_generated_emails_are_unique_and_use_a_reserved_domain() -> None:
    emails = {DataFactory.valid_email() for _ in range(200)}
    assert len(emails) == 200
    assert all(email.endswith("@example.com") for email in emails)


def test_generated_passwords_meet_the_policy() -> None:
    password = DataFactory.password()
    assert len(password) >= MIN_PASSWORD_LENGTH
    assert any(c.isupper() for c in password)
    assert any(c.islower() for c in password)
    assert any(c.isdigit() for c in password)


def test_short_passwords_sit_just_below_the_minimum() -> None:
    assert all(len(p) < MIN_PASSWORD_LENGTH for p in TOO_SHORT_PASSWORDS)
    assert max(map(len, TOO_SHORT_PASSWORDS)) == MIN_PASSWORD_LENGTH - 1  # boundary value


def test_invalid_emails_are_deterministic_so_xdist_workers_agree() -> None:
    assert DataFactory.invalid_emails() == DataFactory.invalid_emails()


@pytest.mark.parametrize("value", ["abc", "x", "Aa1!"])
def test_mismatching_value_always_differs(value: str) -> None:
    assert DataFactory.mismatching(value) != value


def test_user_factory_allows_overrides_and_hides_the_password() -> None:
    user = DataFactory.user(firstname="Zoe")
    assert user.firstname == "Zoe"
    assert user.password_confirmation == user.password
    assert user.password not in repr(user)


def test_company_has_a_14_digit_siret() -> None:
    siret = DataFactory.company().siret
    assert siret.isdigit()
    assert len(siret) == 14
