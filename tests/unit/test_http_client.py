import pytest

from crm.client import AccountStage, AppClient
from crm.data import DataFactory
from framework.errors import SetupError, SystemUnderTestUnavailableError


@pytest.mark.parametrize(
    ("stage", "page", "status"),
    [
        (AccountStage.REGISTERED, "/register/company", 200),
        (AccountStage.COMPANY_CREATED, "/change-forfait", 200),
        (AccountStage.SUBSCRIBED, "/dashboard", 200),
        (AccountStage.ANONYMOUS, "/dashboard", 302),
    ],
)
def test_advance_to_takes_the_account_to_the_requested_stage(
    client: AppClient, stage: AccountStage, page: str, status: int
) -> None:
    client.advance_to(stage)

    assert client.get(page).status_code == status


def test_advance_to_reports_which_set_up_step_failed(client: AppClient) -> None:
    user = DataFactory.user()
    client.advance_to(AccountStage.REGISTERED, user=user)

    with pytest.raises(SetupError, match="registration"):
        client.advance_to(AccountStage.REGISTERED, user=user)  # same e-mail: refused


def test_post_without_csrf_token_is_refused_by_the_application(client: AppClient) -> None:
    assert (
        client.post("/login", {"email": "a@b.co", "password": "x"}, csrf=False).status_code == 400
    )


def test_csrf_token_is_read_from_the_form(client: AppClient) -> None:
    assert len(client.csrf_token("/login")) == 32


def test_missing_csrf_token_is_reported(client: AppClient) -> None:
    with pytest.raises(LookupError, match="No CSRF token"):
        client.csrf_token("/_dev/mailbox?to=nobody")  # JSON, not a form


def test_cookies_have_the_shape_selenium_expects(client: AppClient) -> None:
    client.advance_to(AccountStage.REGISTERED)

    cookies = client.cookies

    assert cookies
    assert all({"name", "value", "path"} <= cookie.keys() for cookie in cookies)


def test_redirects_are_not_followed(client: AppClient) -> None:
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_an_unreachable_application_is_reported_as_such() -> None:
    nobody_listens = AppClient("http://127.0.0.1:9", timeout=1)

    with pytest.raises(SystemUnderTestUnavailableError, match="is the application running"):
        nobody_listens.get("/login")


def test_requests_are_logged_without_their_body(
    client: AppClient, caplog: pytest.LogCaptureFixture
) -> None:
    user = DataFactory.user()

    with caplog.at_level("INFO", logger="crm.client"):
        client.register(user)

    text = caplog.text
    assert "POST /register -> 302" in text
    assert user.password not in text
    assert user.email not in text
