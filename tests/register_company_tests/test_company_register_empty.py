import pytest

from pages.register_company_page import RegisterCompanyPage
from tests.params import BLANK_VALUES
from utils.assertions import assert_message
from utils.test_data import DataFactory
from utils.urls import Urls
from utils.validation_messages.register_company_page_messages import RegisterCompanyPageMessages

pytestmark = [
    pytest.mark.regression,
    pytest.mark.negative,
    pytest.mark.usefixtures("registered_user"),
]


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        pytest.param("name", RegisterCompanyPageMessages.EMPTY_NAME, id="name"),
        pytest.param("email", RegisterCompanyPageMessages.EMPTY_EMAIL, id="email"),
        pytest.param("siret", RegisterCompanyPageMessages.EMPTY_SIRET, id="siret"),
    ],
)
@pytest.mark.parametrize("blank", BLANK_VALUES)
def test_company_register_blank_required_field(
    field: str, expected: str, blank: str, register_company_page: RegisterCompanyPage
) -> None:
    """Company registration is refused when a required field is empty or whitespace only."""
    register_company_page.register_company_data(DataFactory.company(**{field: blank}))

    assert_message(
        register_company_page.get_message(),
        expected,
        RegisterCompanyPageMessages,
        context=f"{field}={blank!r}",
    )
    assert register_company_page.is_on_page(Urls.REGISTER_COMPANY)
