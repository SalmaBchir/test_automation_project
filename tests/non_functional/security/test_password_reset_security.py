"""Black-box checks of the password-reset flow."""

import pytest

from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from crm.mailbox import Mailbox
from framework.config import Settings

pytestmark = [pytest.mark.regression, pytest.mark.security, pytest.mark.mailbox]


def test_reset_link_can_only_be_used_once(
    app_client: AppClient, mailbox: Mailbox, settings: Settings
) -> None:
    """After a successful reset, the same link no longer works."""
    address = mailbox.new_address()
    app_client.register(DataFactory.user(email=address))
    app_client.logout()
    app_client.post("/forgot-password", {"email": address})
    link = mailbox.wait_for_reset_link(address, settings.reset_mail_subject, timeout=15)
    path = link.removeprefix(app_client.base_url)
    new_password = DataFactory.password()
    form = {
        "password": new_password,
        "password_confirmation": new_password,
        "_csrf": app_client.csrf_token(path),
    }

    first_use = app_client.post(path, form, csrf=False)
    second_use = app_client.post(path, form, csrf=False)

    assert first_use.status_code == 302, "The reset itself failed"
    assert second_use.status_code == 404, "The reset link was accepted a second time"


@pytest.mark.xfail(
    strict=True,
    reason="Known issue, same behaviour as the original system: the forgot-password form tells "
    "registered and unknown addresses apart, which lets an attacker list accounts.",
)
def test_forgot_password_does_not_reveal_whether_an_email_is_registered(
    app_client: AppClient,
) -> None:
    """Registered and unknown addresses should get the same answer."""
    account = app_client.advance_to(AccountStage.REGISTERED)
    app_client.logout()

    known = app_client.post("/forgot-password", {"email": account.user.email})
    unknown = app_client.post("/forgot-password", {"email": DataFactory.valid_email()})

    assert known.text == unknown.text
