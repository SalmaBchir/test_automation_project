"""The OpenAPI 3.1 contract of the JSON API (``/api/v1``).

Served at ``/api/v1/openapi.json`` and committed as ``docs/api/openapi.json``
(``python -m tools.export_openapi`` regenerates it). Every operation lists the requirements of
``docs/test-management/requirements.toml`` it serves in ``x-requirements``.
"""

from __future__ import annotations

from typing import Any

JSON = "application/json"
PROBLEM = "application/problem+json"


def _ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/schemas/{name}"}


def _response(description: str, schema: str | None = None, *, media: str = JSON) -> dict[str, Any]:
    result: dict[str, Any] = {"description": description}
    if schema is not None:
        result["content"] = {media: {"schema": _ref(schema)}}
    return result


def _problem(code: str) -> dict[str, str]:
    return {"$ref": f"#/components/responses/{code}"}


def _body(schema: str) -> dict[str, Any]:
    return {"required": True, "content": {JSON: {"schema": _ref(schema)}}}


def _string(**extra: Any) -> dict[str, Any]:  # noqa: ANN401
    return {"type": "string", **extra}


def _object(required: list[str], **properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "required": required,
        "properties": properties,
        "additionalProperties": False,
    }


def _schemas() -> dict[str, Any]:
    text = _string(maxLength=255)
    password = _string(maxLength=128)
    return {
        "Problem": {
            "type": "object",
            "required": ["type", "title", "status"],
            "properties": {
                "type": _string(),
                "title": _string(),
                "status": {"type": "integer"},
                "detail": _string(),
                "errors": {"type": "object", "additionalProperties": _string()},
            },
        },
        "Health": _object(["status"], status=_string(enum=["ok"])),
        "Offer": _object(
            ["id", "name", "free"], id={"type": "integer"}, name=_string(), free={"type": "boolean"}
        ),
        "OfferList": _object(["offers"], offers={"type": "array", "items": _ref("Offer")}),
        "Company": _object(["name", "email", "siret"], name=text, email=text, siret=text),
        "Account": _object(
            ["id", "email", "lastname", "firstname", "company", "subscribed", "stage"],
            id=_string(),
            email=_string(format="email"),
            lastname=text,
            firstname=text,
            company={"oneOf": [_ref("Company"), {"type": "null"}]},
            subscribed={"type": "boolean"},
            stage=_string(enum=["registered", "company_registered", "subscribed"]),
        ),
        "NewAccount": _object(
            ["lastname", "firstname", "email", "password", "password_confirmation"],
            lastname=text,
            firstname=text,
            email=_string(maxLength=255, format="email"),
            password=_string(minLength=8, maxLength=128),
            password_confirmation=password,
        ),
        "Credentials": _object(["email", "password"], email=text, password=password),
        "Token": _object(
            ["access_token", "token_type", "expires_in", "account_id"],
            access_token=_string(),
            token_type=_string(enum=["Bearer"]),
            expires_in={"type": "integer"},
            account_id=_string(),
        ),
        "NewCompany": _object(["name", "email", "siret"], name=text, email=text, siret=text),
        "SubscriptionRequest": _object(["offer_id"], offer_id={"type": "integer"}),
        "Subscription": _object(
            ["offer", "status"],
            offer=_object(["id", "name"], id={"type": "integer"}, name=_string()),
            status=_string(enum=["active", "payment_required"]),
            checkout_url=_string(format="uri"),
        ),
        "ResetRequest": _object(["email"], email=text),
        "ResetConfirmation": _object(
            ["password", "password_confirmation"], password=password, password_confirmation=password
        ),
        "Accepted": _object(["message"], message=_string()),
    }


def _problem_responses() -> dict[str, Any]:
    def entry(description: str, **headers: str) -> dict[str, Any]:
        result = _response(description, "Problem", media=PROBLEM)
        if headers:
            result["headers"] = {
                name: {"description": text, "schema": _string()} for name, text in headers.items()
            }
        return result

    return {
        "BadRequest": entry("The body is not valid JSON, or not a JSON object."),
        "Unauthorized": entry(
            "No valid access token.", **{"WWW-Authenticate": "The authentication scheme."}
        ),
        "Forbidden": entry("The account belongs to someone else."),
        "NotFound": entry("Unknown resource."),
        "Conflict": entry("The request conflicts with the current state."),
        "PayloadTooLarge": entry("The body is larger than 16 KiB."),
        "UnsupportedMediaType": entry("The body is not application/json."),
        "ValidationFailed": entry("A field is missing or invalid; `errors` names each field."),
        "TooManyRequests": entry(
            "Too many failed sign-in attempts.", **{"Retry-After": "Seconds to wait."}
        ),
    }


def _operation(
    summary: str,
    operation_id: str,
    tag: str,
    requirements: list[str],
    responses: dict[str, Any],
    *,
    secured: bool = False,
    body: str | None = None,
    parameters: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    operation: dict[str, Any] = {
        "summary": summary,
        "operationId": operation_id,
        "tags": [tag],
        "x-requirements": requirements,
        "security": [{"bearerAuth": []}] if secured else [],
        "responses": responses,
    }
    if body is not None:
        operation["requestBody"] = _body(body)
        responses.update({"400": _problem("BadRequest"), "415": _problem("UnsupportedMediaType")})
        responses["413"] = _problem("PayloadTooLarge")
    if parameters:
        operation["parameters"] = parameters
    if secured:
        responses["401"] = _problem("Unauthorized")
    return operation


def _path_parameter(name: str, description: str) -> dict[str, Any]:
    return {
        "name": name,
        "in": "path",
        "required": True,
        "description": description,
        "schema": _string(),
    }


def _paths() -> dict[str, Any]:
    account_id = _path_parameter(
        "account_id", "The id of the signed-in account, or `me`. Any other id is refused."
    )
    owner_errors = {"403": _problem("Forbidden")}
    return {
        "/health": {
            "get": _operation(
                "Is the API up?", "getHealth", "Service", ["REQ-API-01"],
                {"200": _response("The API answers.", "Health")},
            )
        },
        "/offers": {
            "get": _operation(
                "List the subscription offers", "listOffers", "Service", ["REQ-API-01"],
                {"200": _response("The offers; the free trial has `free: true`.", "OfferList")},
            )
        },
        "/openapi.json": {
            "get": _operation(
                "This document", "getOpenApi", "Service", ["REQ-API-01"],
                {"200": {"description": "The OpenAPI document."}},
            )
        },
        "/accounts": {
            "post": _operation(
                "Create an account", "createAccount", "Accounts", ["REQ-API-02"],
                {
                    "201": _response("The account was created.", "Account"),
                    "409": _problem("Conflict"),
                    "422": _problem("ValidationFailed"),
                },
                body="NewAccount",
            )
        },
        "/accounts/{account_id}": {
            "get": _operation(
                "Read an account", "getAccount", "Accounts", ["REQ-API-04", "REQ-API-09"],
                {"200": _response("The account.", "Account"), **owner_errors},
                secured=True, parameters=[account_id],
            ),
            "delete": _operation(
                "Delete an account and everything attached to it", "deleteAccount", "Accounts",
                ["REQ-API-04", "REQ-API-05"],
                {"204": _response("The account no longer exists."), **owner_errors},
                secured=True, parameters=[account_id],
            ),
        },
        "/accounts/{account_id}/company": {
            "post": _operation(
                "Register the company of an account", "createCompany", "Onboarding",
                ["REQ-API-05"],
                {
                    "201": _response("The company was registered.", "Company"),
                    "409": _problem("Conflict"),
                    "422": _problem("ValidationFailed"),
                    **owner_errors,
                },
                secured=True, body="NewCompany", parameters=[account_id],
            )
        },
        "/accounts/{account_id}/subscription": {
            "put": _operation(
                "Choose an offer", "chooseOffer", "Onboarding", ["REQ-API-05"],
                {
                    "200": _response(
                        "The free trial is active, or payment is needed (`checkout_url`).",
                        "Subscription",
                    ),
                    "409": _problem("Conflict"),
                    "422": _problem("ValidationFailed"),
                    **owner_errors,
                },
                secured=True, body="SubscriptionRequest", parameters=[account_id],
            )
        },
        "/sessions": {
            "post": _operation(
                "Sign in: obtain an access token", "createSession", "Sessions",
                ["REQ-API-03", "REQ-API-07"],
                {
                    "201": _response("The access token.", "Token"),
                    "401": _problem("Unauthorized"),
                    "422": _problem("ValidationFailed"),
                    "429": _problem("TooManyRequests"),
                },
                body="Credentials",
            )
        },
        "/sessions/current": {
            "delete": _operation(
                "Sign out: revoke the access token in use", "deleteSession", "Sessions",
                ["REQ-API-03"], {"204": _response("The token is revoked.")}, secured=True,
            )
        },
        "/password-resets": {
            "post": _operation(
                "Ask for a reset link by e-mail", "requestPasswordReset", "Password reset",
                ["REQ-API-06"],
                {
                    "202": _response("Always the same answer, whether the address is known or not.",
                                     "Accepted"),
                    "422": _problem("ValidationFailed"),
                },
                body="ResetRequest",
            )
        },
        "/password-resets/{token}": {
            "put": _operation(
                "Choose a new password with the link's token", "confirmPasswordReset",
                "Password reset", ["REQ-API-06"],
                {
                    "204": _response("The password changed; the token is spent."),
                    "404": _problem("NotFound"),
                    "422": _problem("ValidationFailed"),
                },
                body="ResetConfirmation",
                parameters=[_path_parameter("token", "The token of the reset link.")],
            )
        },
    }  # fmt: skip


def build_spec() -> dict[str, Any]:
    """The whole OpenAPI document."""
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "RapidoCRM demo API",
            "version": "1.0.0",
            "description": (
                "JSON API of the bundled demo application, added for the API tests: the retired "
                "RapidoCRM only had HTML forms. Errors are RFC 9457 problem documents. Access "
                "tokens last 15 minutes; reset links last one hour."
            ),
        },
        "servers": [{"url": "/api/v1"}],
        "tags": [
            {"name": "Service"},
            {"name": "Accounts"},
            {"name": "Onboarding"},
            {"name": "Sessions"},
            {"name": "Password reset"},
        ],
        "paths": _paths(),
        "components": {
            "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer"}},
            "schemas": _schemas(),
            "responses": _problem_responses(),
        },
    }
