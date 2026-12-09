import pytest

from utils.assertions import assert_message
from utils.validation_messages.login_page_messages import LoginPageMessages


def test_passes_when_the_expected_message_is_contained() -> None:
    assert_message(
        "Alerte : " + LoginPageMessages.EMPTY_EMAIL,
        LoginPageMessages.EMPTY_EMAIL,
        LoginPageMessages,
    )


def test_failure_names_the_message_that_was_actually_displayed() -> None:
    with pytest.raises(AssertionError) as error:
        assert_message(
            LoginPageMessages.EMPTY_PASSWORD,
            LoginPageMessages.EMPTY_EMAIL,
            LoginPageMessages,
            context="e-mail ''",
        )
    text = str(error.value)
    assert "for e-mail ''" in text
    assert "EMPTY_PASSWORD" in text


def test_unknown_message_is_reported_as_such() -> None:
    with pytest.raises(AssertionError, match="UNKNOWN USE CASE"):
        assert_message("something else", LoginPageMessages.EMPTY_EMAIL, LoginPageMessages)
