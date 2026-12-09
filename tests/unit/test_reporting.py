import json

from utils.redaction import MASK
from utils.reporting import artifact_name, describe, parse_network_log


def test_artifact_name_keeps_parametrized_cases_apart() -> None:
    first = artifact_name("tests/a/test_x.py::test_login[qa.user@d..c]")
    second = artifact_name("tests/a/test_x.py::test_login[qa.user@com]")
    assert first != second
    assert "/" not in first
    assert first.startswith("test_login")


def test_artifact_name_is_length_limited() -> None:
    assert len(artifact_name("t.py::" + "x" * 500)) <= 120


def test_describe_uses_first_paragraph_and_escapes_html() -> None:
    doc = "Checks <b>login</b>\n  on two lines.\n\nSecond paragraph ignored."
    assert describe(doc) == "Checks &lt;b&gt;login&lt;/b&gt; on two lines."
    assert describe(None) == "No description"


def _entry(method: str, params: dict[str, object]) -> dict[str, str]:
    return {"message": json.dumps({"message": {"method": method, "params": params}})}


def test_network_log_is_condensed_and_redacted() -> None:
    log = [
        _entry(
            "Network.requestWillBeSent",
            {
                "requestId": "1",
                "request": {
                    "url": "http://x/login",
                    "method": "POST",
                    "headers": {"Cookie": "s=1"},
                    "postData": "password=pw",
                },
            },
        ),
        _entry(
            "Network.responseReceived",
            {"requestId": "1", "response": {"status": 302, "headers": {}, "mimeType": "text/html"}},
        ),
        {"message": "not json"},
    ]
    (record,) = parse_network_log(log)
    assert record["status"] == 302
    assert record["request_headers"]["Cookie"] == MASK
    assert "pw" not in record["postData"]
