"""Masking of secrets before anything is written to logs or report artifacts."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qsl, urlencode

MASK = "***"

SENSITIVE_HEADERS = frozenset(
    {"authorization", "proxy-authorization", "cookie", "set-cookie", "x-csrf-token", "x-xsrf-token"}
)
SENSITIVE_FIELDS = frozenset(
    {"password", "password_confirmation", "token", "_token", "_csrf", "csrf_token", "secret"}
)


def mask_text(value: str, *, sensitive: bool) -> str:
    """Return ``value`` unchanged, or a mask when it is sensitive."""
    return MASK if sensitive and value else value


def redact_headers(headers: Mapping[str, Any] | None) -> dict[str, Any]:
    """Mask the value of every sensitive HTTP header (case-insensitive)."""
    return {
        name: MASK if name.lower() in SENSITIVE_HEADERS else value
        for name, value in (headers or {}).items()
    }


def _redact_json(node: object) -> object:
    if isinstance(node, dict):
        return {
            key: MASK if str(key).lower() in SENSITIVE_FIELDS else _redact_json(value)
            for key, value in node.items()
        }
    if isinstance(node, list):
        return [_redact_json(item) for item in node]
    return node


def redact_post_data(body: str) -> str:
    """Mask sensitive fields of a form-encoded or JSON request body.

    A non-empty body that is neither is replaced entirely: failing closed is safer than leaking.
    """
    if not body:
        return body
    try:
        return json.dumps(_redact_json(json.loads(body)))
    except ValueError:
        pass
    pairs = parse_qsl(body, keep_blank_values=True)
    if not pairs or "=" not in body:
        return MASK
    return urlencode(
        [(key, MASK if key.lower() in SENSITIVE_FIELDS else value) for key, value in pairs]
    )


def redact_network_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of a captured request/response entry that is safe to store."""
    safe = dict(entry)
    for key in ("request_headers", "response_headers"):
        if key in safe:
            safe[key] = redact_headers(safe[key])
    if "postData" in safe:
        safe["postData"] = redact_post_data(str(safe["postData"] or ""))
    return safe
