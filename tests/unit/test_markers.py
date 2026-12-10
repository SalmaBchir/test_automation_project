"""The automatic markers added by ``tests/conftest.py`` follow the folder layout."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.conftest import pytest_collection_modifyitems


def _marks(path: str) -> set[str]:
    item = MagicMock(spec=pytest.Item)
    item.path = Path(path)
    added: list[str] = []
    item.add_marker.side_effect = lambda marker: added.append(marker.name)

    pytest_collection_modifyitems([item])

    return set(added)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/functional/login/test_login_valid.py", {"e2e"}),
        ("tests/non_functional/security/test_injection.py", {"e2e"}),
        ("tests/acceptance/test_connexion.py", {"e2e", "bdd"}),
        ("tests/api/test_accounts.py", {"e2e", "api"}),
        ("tests/integration/api_selenium/test_login_flow.py", {"e2e", "integration"}),
        ("tests/unit/test_config.py", set()),
    ],
)
def test_markers_follow_the_folder_layout(path: str, expected: set[str]) -> None:
    assert _marks(path) == expected
