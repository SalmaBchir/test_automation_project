"""State-transition table: where each protected page leads, for each stage of an account.

Black-box technique: the rules are listed as data, so a missing or wrong rule is visible at a
glance and a new rule is one more line.
"""

import pytest

from crm.client import AccountStage, AppClient

pytestmark = [pytest.mark.regression, pytest.mark.security]

OK = 200
LOGIN, COMPANY, OFFERS, DASHBOARD = "/login", "/register/company", "/change-forfait", "/dashboard"

# stage -> page -> HTTP 200, or the page the user is redirected to
ACCESS_RULES: dict[AccountStage, dict[str, int | str]] = {
    AccountStage.ANONYMOUS: {
        DASHBOARD: LOGIN,
        "/profil": LOGIN,
        "/historiques": LOGIN,
        OFFERS: LOGIN,
        COMPANY: LOGIN,
    },
    AccountStage.REGISTERED: {
        DASHBOARD: COMPANY,
        "/profil": OK,
        "/historiques": OK,
        OFFERS: COMPANY,
        COMPANY: OK,
    },
    AccountStage.COMPANY_CREATED: {
        DASHBOARD: OFFERS,
        "/profil": OK,
        "/historiques": OK,
        OFFERS: OK,
        COMPANY: OFFERS,
    },
    AccountStage.SUBSCRIBED: {
        DASHBOARD: OK,
        "/profil": OK,
        "/historiques": OK,
        OFFERS: OK,
        COMPANY: DASHBOARD,
    },
}
CASES = [
    pytest.param(
        stage, page, expected, id=f"{stage.name.lower()}-{page.strip('/').replace('/', '-')}"
    )
    for stage, rules in ACCESS_RULES.items()
    for page, expected in rules.items()
]


@pytest.mark.parametrize(("stage", "page", "expected"), CASES)
def test_access_depends_on_how_far_the_account_has_progressed(
    stage: AccountStage, page: str, expected: int | str, app_client: AppClient
) -> None:
    """Each page is shown, or redirects to the step the user must complete first."""
    app_client.advance_to(stage)

    response = app_client.get(page)

    if expected == OK:
        assert response.status_code == OK
    else:
        assert response.status_code == 302, f"{page} answered {response.status_code}"
        assert response.headers["Location"].endswith(str(expected)), response.headers["Location"]


def test_a_session_cannot_be_replayed_after_logout(app_client: AppClient) -> None:
    """A copy of the session cookie taken before logging out is worthless afterwards."""
    app_client.advance_to(AccountStage.SUBSCRIBED)
    stolen_cookies = {c.name: c.value or "" for c in app_client.session.cookies}

    app_client.logout()
    app_client.session.cookies.clear()
    app_client.session.cookies.update(stolen_cookies)
    response = app_client.get(DASHBOARD)

    assert response.status_code == 302
    assert response.headers["Location"].endswith(LOGIN)
