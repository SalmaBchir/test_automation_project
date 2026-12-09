import json

from framework.redaction import (
    MASK,
    mask_text,
    redact_headers,
    redact_network_entry,
    redact_post_data,
)


def test_mask_text_only_masks_sensitive_non_empty_values() -> None:
    assert mask_text("secret", sensitive=True) == MASK
    assert mask_text("", sensitive=True) == ""
    assert mask_text("visible", sensitive=False) == "visible"


def test_sensitive_headers_are_masked_case_insensitively() -> None:
    headers = {"Cookie": "session=abc", "AUTHORIZATION": "Bearer x", "Accept": "text/html"}
    assert redact_headers(headers) == {"Cookie": MASK, "AUTHORIZATION": MASK, "Accept": "text/html"}
    assert redact_headers(None) == {}


def test_form_encoded_body_masks_passwords_and_csrf_tokens() -> None:
    body = "email=a%40b.com&password=Secret1%21&password_confirmation=Secret1%21&_csrf=tok"
    redacted = redact_post_data(body)
    assert "Secret1" not in redacted
    assert "tok" not in redacted
    assert "email=a%40b.com" in redacted


def test_json_body_is_masked_recursively() -> None:
    body = json.dumps({"user": {"email": "a@b.com", "password": "pw"}, "items": [{"token": "t"}]})
    redacted = json.loads(redact_post_data(body))
    assert redacted == {"user": {"email": "a@b.com", "password": MASK}, "items": [{"token": MASK}]}


def test_unparseable_body_is_dropped_rather_than_leaked() -> None:
    assert redact_post_data("opaque-binary-payload") == MASK
    assert redact_post_data("") == ""


def test_network_entry_is_redacted_without_mutating_the_original() -> None:
    entry = {
        "url": "http://x/login",
        "request_headers": {"Cookie": "s=1"},
        "response_headers": {"Set-Cookie": "s=2"},
        "postData": "password=pw",
    }
    safe = redact_network_entry(entry)
    assert safe["request_headers"] == {"Cookie": MASK}
    assert safe["response_headers"] == {"Set-Cookie": MASK}
    assert "pw" not in safe["postData"]
    assert entry["postData"] == "password=pw"
