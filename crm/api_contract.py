"""The OpenAPI contract of the JSON API, as a checker of real responses.

Every response of :class:`crm.api_client.ApiClient` goes through :meth:`Contract.check`, so each
API test is also a contract test: an undocumented status, a missing documented header, a wrong
content type or a body that does not match its schema fails the test that triggered it.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import requests
from jsonschema import Draft202012Validator, FormatChecker

API_PREFIX = "/api/v1"
_HTTP_METHODS = ("get", "put", "post", "delete", "patch")


@dataclass(frozen=True)
class Operation:
    """One operation of the contract."""

    method: str
    template: str
    spec: Mapping[str, Any]

    @property
    def operation_id(self) -> str:
        """The ``operationId`` of the contract."""
        return str(self.spec["operationId"])

    @property
    def label(self) -> str:
        """``METHOD /path``, as the tests and reports name it."""
        return f"{self.method.upper()} {self.template}"

    @property
    def secured(self) -> bool:
        """Whether the operation needs an access token."""
        return bool(self.spec.get("security"))

    @property
    def requirements(self) -> list[str]:
        """The requirements the operation serves (``x-requirements``)."""
        return list(self.spec.get("x-requirements", []))


class Contract:
    """An OpenAPI 3.1 document and the checks it allows."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        self.document = document
        self._templates = [
            (re.compile("^" + re.sub(r"\{[^/}]+\}", "[^/]+", template) + "$"), template)
            for template in document["paths"]
        ]

    @classmethod
    def from_file(cls, path: Path) -> Contract:
        """Read the committed document."""
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def operations(self) -> Iterator[Operation]:
        """Every operation, in the order of the document."""
        for template, item in self.document["paths"].items():
            for method in _HTTP_METHODS:
                if method in item:
                    yield Operation(method, template, item[method])

    def find(self, method: str, path: str) -> Operation | None:
        """The operation answering ``method`` on ``path`` (relative to the API root), if any."""
        for pattern, template in self._templates:
            if pattern.match(path):
                spec = self.document["paths"][template].get(method.lower())
                return Operation(method.lower(), template, spec) if spec else None
        return None

    def validate(self, instance: object, schema_name: str) -> None:
        """Raise ``AssertionError`` unless ``instance`` matches the named component schema."""
        schema = {
            "$ref": f"#/components/schemas/{schema_name}",
            "components": self.document["components"],
        }
        errors = sorted(
            Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(instance),
            key=lambda error: list(error.path),
        )
        if errors:
            details = "; ".join(
                f"{'/'.join(map(str, e.path)) or '(root)'}: {e.message}" for e in errors
            )
            raise AssertionError(f"The body does not match schema {schema_name}: {details}")

    def check(self, response: requests.Response) -> None:
        """Raise ``AssertionError`` when ``response`` breaks the contract of its operation.

        Requests to paths or methods the contract does not describe (an unknown route, a wrong
        method) are not checked here: their behaviour is tested explicitly.
        """
        path = unquote(urlparse(response.url).path)  # the server routes the decoded path
        method = response.request.method or ""
        if not path.startswith(f"{API_PREFIX}/"):
            return
        operation = self.find(method, path.removeprefix(API_PREFIX))
        if operation is None:
            return
        documented = operation.spec["responses"].get(str(response.status_code))
        if documented is None:
            raise AssertionError(
                f"{operation.label} answered {response.status_code}, which the contract does not "
                f"document (documented: {', '.join(sorted(operation.spec['responses']))})"
            )
        documented = self._resolve(documented)
        for header in documented.get("headers", {}):
            if header not in response.headers:
                raise AssertionError(
                    f"{operation.label} {response.status_code}: no {header} header"
                )
        content = documented.get("content")
        if content is None:
            return
        mimetype = response.headers.get("Content-Type", "").split(";")[0].strip()
        if mimetype not in content:
            raise AssertionError(
                f"{operation.label} {response.status_code}: Content-Type is {mimetype!r}, "
                f"the contract says {sorted(content)}"
            )
        schema = content[mimetype]["schema"]["$ref"].rsplit("/", maxsplit=1)[-1]
        self.validate(response.json(), schema)

    def _resolve(self, response: Mapping[str, Any]) -> Mapping[str, Any]:
        """Follow a ``$ref`` to ``#/components/responses/...``."""
        reference = response.get("$ref")
        if reference is None:
            return response
        resolved: Mapping[str, Any] = self.document["components"]["responses"][
            reference.rsplit("/", maxsplit=1)[-1]
        ]
        return resolved
