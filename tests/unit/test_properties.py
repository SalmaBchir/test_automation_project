"""Property-based tests: invariants that must hold for *any* input, not just hand-picked ones."""

from __future__ import annotations

import json
import re
import string
from urllib.parse import urlencode

from hypothesis import given
from hypothesis import strategies as st

from crm.data import MIN_PASSWORD_LENGTH, DataFactory
from framework.plugins.reporting import artifact_name
from framework.redaction import MASK, redact_headers, redact_post_data

# Long enough that it cannot appear by chance in the fixed, non-secret parts of a body.
secrets_ = st.text(alphabet=string.ascii_letters + string.digits, min_size=12, max_size=40)


@given(secret=secrets_)
def test_form_encoded_password_never_survives_redaction(secret: str) -> None:
    body = urlencode({"email": "qa@example.com", "password": secret})
    assert secret not in redact_post_data(body)


@given(secret=secrets_)
def test_nested_json_secrets_never_survive_redaction(secret: str) -> None:
    body = json.dumps({"user": {"password": secret}, "items": [{"token": secret}]})
    assert secret not in redact_post_data(body)


@given(secret=secrets_, header=st.sampled_from(["authorization", "cookie", "set-cookie"]))
def test_sensitive_headers_are_masked_whatever_their_case(secret: str, header: str) -> None:
    for name in (header, header.upper(), header.title()):
        assert redact_headers({name: secret}) == {name: MASK}


@given(st.text())
def test_artifact_names_are_always_filesystem_safe(nodeid: str) -> None:
    name = artifact_name(nodeid)
    assert re.fullmatch(r"[A-Za-z0-9_.-]*", name)
    assert len(name) <= 120


def test_generated_passwords_always_satisfy_the_policy() -> None:
    for _ in range(200):
        password = DataFactory.password()
        assert len(password) >= MIN_PASSWORD_LENGTH
        assert any(c.isupper() for c in password)
        assert any(c.islower() for c in password)
        assert any(c.isdigit() for c in password)
        assert any(c in string.punctuation for c in password)


def test_generated_emails_are_unique() -> None:
    assert len({DataFactory.valid_email() for _ in range(500)}) == 500


@given(st.text())
def test_a_mismatching_value_always_differs(value: str) -> None:
    assert DataFactory.mismatching(value) != value
