"""Reusable ``parametrize`` data. IDs are explicit and stable so xdist workers agree on them."""

import pytest

from utils.test_data import TOO_SHORT_PASSWORDS, DataFactory

BLANK_VALUES = [pytest.param("", id="empty"), pytest.param("        ", id="whitespace")]
INVALID_EMAILS = [pytest.param(email, id=email) for email in DataFactory.invalid_emails()]
SHORT_PASSWORDS = [pytest.param(p, id=f"{len(p)}-chars") for p in TOO_SHORT_PASSWORDS]
