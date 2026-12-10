"""JSON API (``/api/v1``) of the demo application: the business rules of the forms, over HTTP.

This API is an addition of the demo app: the retired system under test only had HTML forms. It is
described by an OpenAPI document (:mod:`demo_app.openapi`, served at ``/api/v1/openapi.json``).

Authentication is a bearer token obtained with ``POST /sessions``. The session cookie of the HTML
application is deliberately **not** accepted, so a forged cross-site request cannot use it.
Errors are RFC 9457 problem documents (``application/problem+json``).
"""

from __future__ import annotations

import json
import math
import secrets
from collections.abc import Callable
from typing import Any, NoReturn

from flask import Blueprint, Flask, Response, jsonify, request
from werkzeug.exceptions import HTTPException, MethodNotAllowed
from werkzeug.security import check_password_hash, generate_password_hash

from demo_app.domain import (
    ACCESS_TOKEN_LIFETIME,
    CHECKOUT_URL,
    MSG_CONFIRMATION_REQUIRED,
    MSG_EMAIL_INVALID,
    MSG_EMAIL_REQUIRED,
    MSG_PASSWORD_MISMATCH,
    MSG_PASSWORD_REQUIRED,
    MSG_PASSWORD_SHORT,
    OFFERS,
    Account,
    Store,
    valid_email,
)
from demo_app.openapi import build_spec

API_PREFIX = "/api/v1"
PROBLEM_JSON = "application/problem+json"
MAX_BODY_BYTES = 16 * 1024
MAX_TEXT_LENGTH = 255
MAX_PASSWORD_LENGTH = 128
INTERNAL_SERVER_ERROR = 500
MAX_LOGIN_FAILURES = 5
LOGIN_LOCK_SECONDS = 60.0
MSG_PASSWORD_LONG = f"Le mot de passe doit contenir au plus {MAX_PASSWORD_LENGTH} caractères."
MSG_ACCEPTED = (
    "Si un compte existe pour cette adresse, un e-mail de réinitialisation vient d'être envoyé."
)
MSG_BAD_LOGIN = "Votre compte n'a pas été trouvé. Veuillez réessayer svp"
# Responses that carry nothing private may be cached; everything else forbids it.
_CACHEABLE_ENDPOINTS = {"api.health", "api.offers", "api.openapi"}


class ApiError(Exception):
    """An error answered as a problem document."""

    def __init__(
        self,
        status: int,
        title: str,
        detail: str = "",
        *,
        errors: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(title)
        self.status = status
        self.title = title
        self.detail = detail
        self.errors = errors
        self.headers = headers or {}


def problem(error: ApiError) -> Response:
    """The ``application/problem+json`` response of an :class:`ApiError`."""
    body: dict[str, Any] = {"type": "about:blank", "title": error.title, "status": error.status}
    if error.detail:
        body["detail"] = error.detail
    if error.errors is not None:
        body["errors"] = error.errors
    response = Response(json.dumps(body, ensure_ascii=False), error.status, mimetype=PROBLEM_JSON)
    response.headers.update(error.headers)
    return response


def _fail(status: int, title: str, detail: str = "", **kwargs: Any) -> NoReturn:  # noqa: ANN401
    raise ApiError(status, title, detail, **kwargs)


def _invalid(errors: dict[str, str]) -> NoReturn:
    _fail(422, "Validation failed", "One or more fields are invalid.", errors=errors)


def _text(body: dict[str, Any], name: str, errors: dict[str, str], *, trim: bool = True) -> str:
    """A string field. A value of another type is reported and read as empty."""
    value = body.get(name, "")
    if value is None:
        return ""
    if not isinstance(value, str):
        errors.setdefault(name, f"Le champ {name} doit être du texte.")
        return ""
    if len(value) > MAX_TEXT_LENGTH and trim:
        errors.setdefault(
            name, f"Le champ {name} doit contenir au plus {MAX_TEXT_LENGTH} caractères."
        )
    return value.strip() if trim else value


def _email(
    body: dict[str, Any], errors: dict[str, str], *, invalid: str = MSG_EMAIL_INVALID
) -> str:
    email = _text(body, "email", errors)
    if not email:
        errors.setdefault("email", MSG_EMAIL_REQUIRED)
    elif not valid_email(email):
        errors.setdefault("email", invalid)
    return email


def _json_body(defects: frozenset[str]) -> dict[str, Any]:
    """The request body as a JSON object, or the problem that explains why it is not one."""
    if request.content_length is not None and request.content_length > MAX_BODY_BYTES:
        _fail(413, "Payload too large", f"The body must not exceed {MAX_BODY_BYTES} bytes.")
    if "api-accepts-any-content-type" not in defects and request.mimetype != "application/json":
        _fail(415, "Unsupported media type", "Send the body as application/json.")
    raw = request.get_data()
    if len(raw) > MAX_BODY_BYTES:
        _fail(413, "Payload too large", f"The body must not exceed {MAX_BODY_BYTES} bytes.")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        _fail(400, "Malformed JSON", "The body is not valid JSON.")
    if not isinstance(data, dict):
        _fail(400, "Malformed JSON", "The body must be a JSON object.")
    return data


def _stage(account: Account) -> str:
    if account.subscribed:
        return "subscribed"
    return "company_registered" if account.company is not None else "registered"


def register_api(  # noqa: PLR0913
    app: Flask,
    *,
    store: Store,
    defects: frozenset[str],
    min_password_length: int,
    now: Callable[[], float],
    session_account: Callable[[], Account | None],
    send_reset_mail: Callable[[str], None],
    reset_address: Callable[[str], str | None],
) -> None:
    """Add the ``/api/v1`` routes and the problem-document error handlers to ``app``."""
    api = Blueprint("api", __name__, url_prefix=API_PREFIX)
    dummy_hash = generate_password_hash("not-a-real-password")  # equalises the cost of a miss

    # -- helpers bound to this application ---------------------------------------------------
    def view(account: Account) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": account.id,
            "email": account.email,
            "lastname": account.lastname,
            "firstname": account.firstname,
            "company": account.company,
            "subscribed": account.subscribed,
            "stage": _stage(account),
        }
        if "api-password-hash-exposed" in defects:
            data["password_hash"] = account.password_hash
        return data

    def unauthorized() -> ApiError:
        return ApiError(
            401,
            "Authentication required",
            "Send a valid access token: Authorization: Bearer <token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    def principal() -> tuple[Account, str]:
        """The signed-in account and the token it signed in with (empty for a cookie session)."""
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        token = token.strip()
        if scheme.lower() == "bearer" and token:
            email, issued = store.api_tokens.get(token, ("", 0.0))
            expired = now() - issued > ACCESS_TOKEN_LIFETIME
            if email and expired and "api-tokens-never-expire" not in defects:
                store.api_tokens.pop(token, None)
                email = ""
            account = store.accounts.get(email)
            if account is not None:
                return account, token
        elif "api-cookie-authentication" in defects and (account := session_account()):
            return account, ""
        raise unauthorized()

    def owned(account_id: str) -> Account:
        """The account of the caller, designated by its id or by ``me``; nobody else's."""
        caller, _ = principal()
        if account_id in {"me", caller.id}:
            return caller
        if "api-bola" in defects:
            target = next((a for a in store.accounts.values() if a.id == account_id), None)
            if target is None:
                raise ApiError(404, "Not found", "No such account.")
            return target
        raise ApiError(403, "Forbidden", "You can only access your own account.")

    def revoke_tokens_of(email: str) -> None:
        for token in [t for t, (owner, _) in store.api_tokens.items() if owner == email]:
            del store.api_tokens[token]

    def check_not_locked(email: str) -> None:
        if "api-no-login-throttle" in defects:
            return
        failures, since = store.login_failures.get(email, (0, 0.0))
        remaining = LOGIN_LOCK_SECONDS - (now() - since)
        if failures >= MAX_LOGIN_FAILURES and remaining > 0:
            _fail(
                429,
                "Too many attempts",
                "Too many failed sign-in attempts for this address. Try again later.",
                headers={"Retry-After": str(math.ceil(remaining))},
            )

    def record_failure(email: str) -> None:
        failures, since = store.login_failures.get(email, (0, 0.0))
        if failures == 0 or now() - since > LOGIN_LOCK_SECONDS:
            store.login_failures[email] = (1, now())
        else:
            store.login_failures[email] = (failures + 1, since)

    # -- public routes ------------------------------------------------------------------------
    @api.get("/health")
    def health() -> Response:
        return jsonify({"status": "ok"})

    @api.get("/offers")
    def offers() -> Response:
        return jsonify(
            {"offers": [{"id": i, "name": n, "free": i == 1} for i, n in OFFERS.items()]}
        )

    @api.get("/openapi.json")
    def openapi() -> Response:
        return jsonify(build_spec())

    # -- accounts -----------------------------------------------------------------------------
    @api.post("/accounts")
    def create_account() -> Response:
        body = _json_body(defects)
        errors: dict[str, str] = {}
        lastname = _text(body, "lastname", errors)
        firstname = _text(body, "firstname", errors)
        email = _email(body, errors)
        password = _text(body, "password", errors, trim=False)
        confirmation = _text(body, "password_confirmation", errors, trim=False)
        if not lastname:
            errors.setdefault("lastname", "Le champ Nom est obligatoire.")
        if not firstname:
            errors.setdefault("firstname", "Le champ Prénom est obligatoire.")
        if not password.strip():
            errors.setdefault("password", MSG_PASSWORD_REQUIRED)
        elif len(password) < min_password_length:
            errors.setdefault("password", MSG_PASSWORD_SHORT)
        elif len(password) > MAX_PASSWORD_LENGTH:
            errors.setdefault("password", MSG_PASSWORD_LONG)
        if password.strip() and password != confirmation:
            errors.setdefault("password_confirmation", MSG_PASSWORD_MISMATCH)
        if errors:
            _invalid(errors)
        if email in store.accounts and "duplicate-email" not in defects:
            _fail(
                409,
                "Conflict",
                "This e-mail address is already registered.",
                errors={"email": "L'adresse e-mail est déjà utilisée."},
            )
        account = Account(lastname, firstname, generate_password_hash(password), email=email)
        if "api-mass-assignment" in defects and body.get("subscribed") is True:
            account.subscribed = True
        store.accounts[email] = account
        response = jsonify(view(account))
        response.status_code = 201
        response.headers["Location"] = f"{API_PREFIX}/accounts/{account.id}"
        return response

    @api.get("/accounts/<account_id>")
    def get_account(account_id: str) -> Response:
        return jsonify(view(owned(account_id)))

    @api.delete("/accounts/<account_id>")
    def delete_account(account_id: str) -> Response:
        account = owned(account_id)
        revoke_tokens_of(account.email)
        for sid in [s for s, owner in store.sessions.items() if owner == account.email]:
            del store.sessions[sid]
        for token in [t for t, owner in store.reset_tokens.items() if owner == account.email]:
            del store.reset_tokens[token]
        if account.company is not None:
            store.company_emails.discard(account.company["email"])
        store.accounts.pop(account.email, None)
        return Response(status=204)

    @api.post("/accounts/<account_id>/company")
    def create_company(account_id: str) -> Response:
        account = owned(account_id)
        body = _json_body(defects)
        errors: dict[str, str] = {}
        name = _text(body, "name", errors)
        email = _email(body, errors, invalid="Le format de l'adresse email est invalide.")
        siret = _text(body, "siret", errors)
        if not name:
            errors.setdefault("name", "Le champ nom est obligatoire.")
        if not siret:
            errors.setdefault("siret", "Le champ siret est obligatoire.")
        if errors:
            _invalid(errors)
        if account.company is not None:
            _fail(409, "Conflict", "This account already has a company.")
        if email in store.company_emails:
            _fail(
                409,
                "Conflict",
                "This e-mail address is already used by a company.",
                errors={"email": "La valeur du champ E-mail est déjà utilisée."},
            )
        store.company_emails.add(email)
        account.company = {"name": name, "email": email, "siret": siret}
        response = jsonify(account.company)
        response.status_code = 201
        response.headers["Location"] = f"{API_PREFIX}/accounts/{account.id}"
        return response

    @api.put("/accounts/<account_id>/subscription")
    def choose_offer(account_id: str) -> Response:
        account = owned(account_id)
        body = _json_body(defects)
        offer_id = body.get("offer_id")
        if offer_id is None:
            _invalid({"offer_id": "Le champ offre est obligatoire."})
        if not isinstance(offer_id, int) or isinstance(offer_id, bool) or offer_id not in OFFERS:
            _invalid({"offer_id": "Cette offre n'existe pas."})
        if account.company is None:
            _fail(409, "Conflict", "Register the company before choosing an offer.")
        offer = {"id": offer_id, "name": OFFERS[offer_id]}
        if offer_id == 1:
            account.subscribed = True
            return jsonify({"offer": offer, "status": "active"})
        return jsonify({"offer": offer, "status": "payment_required", "checkout_url": CHECKOUT_URL})

    # -- sessions (access tokens) -------------------------------------------------------------
    @api.post("/sessions")
    def create_session() -> Response:
        body = _json_body(defects)
        errors: dict[str, str] = {}
        email = _email(body, errors)
        password = _text(body, "password", errors, trim=False)
        if not password.strip():
            errors.setdefault("password", MSG_PASSWORD_REQUIRED)
        if errors:
            _invalid(errors)
        check_not_locked(email)
        account = store.accounts.get(email)
        hash_to_check = account.password_hash if account is not None else dummy_hash
        if not check_password_hash(hash_to_check, password) or account is None:
            if "api-no-login-throttle" not in defects:
                record_failure(email)
            _fail(401, "Invalid credentials", MSG_BAD_LOGIN, headers={"WWW-Authenticate": "Bearer"})
        store.login_failures.pop(email, None)
        token = secrets.token_urlsafe(32)
        store.api_tokens[token] = (email, now())
        response = jsonify(
            {
                "access_token": token,
                "token_type": "Bearer",
                "expires_in": int(ACCESS_TOKEN_LIFETIME),
                "account_id": account.id,
            }
        )
        response.status_code = 201
        return response

    @api.delete("/sessions/current")
    def delete_session() -> Response:
        _, token = principal()
        if "session-survives-logout" not in defects:
            store.api_tokens.pop(token, None)
        return Response(status=204)

    # -- password reset -----------------------------------------------------------------------
    @api.post("/password-resets")
    def request_reset() -> Response:
        body = _json_body(defects)
        errors: dict[str, str] = {}
        email = _email(body, errors)
        if errors:
            _invalid(errors)
        if email in store.accounts:
            send_reset_mail(email)
        elif "api-reset-user-enumeration" in defects:
            _fail(404, "Not found", "No account has this address.")
        response = jsonify({"message": MSG_ACCEPTED})
        response.status_code = 202
        return response

    @api.put("/password-resets/<token>")
    def confirm_reset(token: str) -> Response:
        address = reset_address(token)
        if address is None:
            _fail(404, "Not found", "This reset link is unknown, already used or expired.")
        body = _json_body(defects)
        errors: dict[str, str] = {}
        password = _text(body, "password", errors, trim=False)
        confirmation = _text(body, "password_confirmation", errors, trim=False)
        if not password.strip():
            errors.setdefault("password", MSG_PASSWORD_REQUIRED)
        elif len(password) < min_password_length:
            errors.setdefault("password", MSG_PASSWORD_SHORT)
        elif len(password) > MAX_PASSWORD_LENGTH:
            errors.setdefault("password", MSG_PASSWORD_LONG)
        elif not confirmation.strip():
            errors.setdefault("password_confirmation", MSG_CONFIRMATION_REQUIRED)
        elif password != confirmation:
            errors.setdefault("password_confirmation", MSG_PASSWORD_MISMATCH)
        if errors:
            _invalid(errors)
        store.accounts[address].password_hash = generate_password_hash(password)
        revoke_tokens_of(address)  # whoever held a token before the reset is signed out
        if "reset-link-reusable" not in defects:
            store.reset_tokens.pop(token, None)
        return Response(status=204)

    # -- cross-cutting behaviour --------------------------------------------------------------
    @api.errorhandler(ApiError)
    def handle_api_error(error: ApiError) -> Response:
        return problem(error)

    @api.after_request
    def keep_private_responses_out_of_caches(response: Response) -> Response:
        if request.endpoint not in _CACHEABLE_ENDPOINTS and "no-cache-control" not in defects:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> Response | HTTPException:
        if not request.path.startswith(f"{API_PREFIX}/"):
            return error  # the HTML pages keep their own error pages
        headers = {}
        if isinstance(error, MethodNotAllowed) and error.valid_methods:
            headers["Allow"] = ", ".join(error.valid_methods)
        status = error.code or INTERNAL_SERVER_ERROR
        server_fault = status >= INTERNAL_SERVER_ERROR  # say nothing about the cause
        title = "Internal server error" if server_fault else error.name
        detail = "" if server_fault else error.description or ""
        return problem(ApiError(status, title, detail, headers=headers))

    app.register_blueprint(api)
