"""Flask application reproducing the flows of the retired system under test."""

from __future__ import annotations

import secrets
import time

from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.wrappers import Response

from demo_app.api import register_api
from demo_app.domain import (
    ALL_DEFECTS,
    CHECKOUT_URL,
    DEFECTS,
    MIN_PASSWORD_LENGTH,
    MSG_CONFIRMATION_REQUIRED,
    MSG_EMAIL_INVALID,
    MSG_EMAIL_REQUIRED,
    MSG_PASSWORD_MISMATCH,
    MSG_PASSWORD_REQUIRED,
    MSG_PASSWORD_SHORT,
    OFFERS,
    RESET_LINK_LIFETIME,
    Account,
    Store,
    valid_email,
)

__all__ = ["DEFECTS", "create_app"]


def _form(name: str) -> str:
    """Trimmed form value (blank-only input counts as empty, like the original system)."""
    return request.form.get(name, "").strip()


def _secret(name: str) -> str:
    """Password fields are never trimmed, only checked for being blank."""
    return request.form.get(name, "")


def create_app(secret_key: str | None = None, defects: frozenset[str] = frozenset()) -> Flask:
    """Build the demo application.

    ``secret_key`` defaults to a random per-process key. ``defects`` switches on deliberate
    defects (see :data:`DEFECTS`) so the test suite can be checked for detection power.
    """
    unknown = defects - ALL_DEFECTS.keys()
    if unknown:
        raise ValueError(f"Unknown defects: {sorted(unknown)}")
    min_length = 7 if "password-min-7" in defects else MIN_PASSWORD_LENGTH
    app = Flask(__name__)
    app.config["SECRET_KEY"] = secret_key or secrets.token_hex(32)
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    store = Store()

    def csrf_token() -> str:
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return str(session["_csrf"])

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_forms() -> None:
        if "no-csrf-check" in defects:
            return
        # the JSON API is authenticated by a bearer header, never by the cookie: no CSRF token
        if request.method == "POST" and not request.path.startswith(("/_dev/", "/api/")):
            expected = session.get("_csrf")
            if not expected or not secrets.compare_digest(expected, request.form.get("_csrf", "")):
                abort(400, "Invalid CSRF token")

    @app.after_request
    def security_headers(response: Response) -> Response:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'unsafe-inline'"
        )
        response.headers["Referrer-Policy"] = "same-origin"
        if current_account() is not None and "no-cache-control" not in defects:
            response.headers["Cache-Control"] = (
                "no-store"  # nothing private in the back/forward cache
            )
        return response

    def current_account() -> Account | None:
        email = store.sessions.get(session.get("sid", ""))
        return store.accounts.get(email) if email else None

    def sign_in(email: str) -> None:
        """Server-side session: the cookie only holds an id, so logging out can revoke it."""
        sid = secrets.token_urlsafe(24)
        store.sessions[sid] = email
        session["sid"] = sid

    def reset_address(token: str) -> str | None:
        """The address a reset link was sent to, or ``None`` when it is unknown or has expired."""
        address = store.reset_tokens.get(token)
        expired = time.time() - store.reset_issued_at.get(token, 0.0) > RESET_LINK_LIFETIME
        if address is None or (expired and "api-tokens-never-expire" not in defects):
            return None
        return address

    def sign_out() -> None:
        if "session-survives-logout" in defects:
            return
        store.sessions.pop(session.pop("sid", ""), None)

    def landing_for(account: Account) -> str:
        if account.company is None:
            return url_for("register_company")
        if not account.subscribed:
            return url_for("subscription")
        return url_for("dashboard")

    def send_reset_mail(address: str) -> None:
        token = secrets.token_urlsafe(24)
        store.reset_tokens[token] = address
        store.reset_issued_at[token] = time.time()
        link = url_for("reset_password", token=token, _external=True)
        store.outbox.append(
            {
                "to": address,
                "subject": "Réinitialisation de votre mot de passe",
                "body": f"Pour choisir un nouveau mot de passe, ouvrez ce lien : {link}",
            }
        )

    @app.get("/favicon.ico")
    def favicon() -> Response:
        return Response(status=204)

    @app.get("/")
    def index() -> Response:
        return redirect(url_for("login"))

    # -- registration ------------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register() -> str | Response:
        errors: dict[str, str] = {}
        if request.method == "POST":
            lastname, firstname = _form("nom"), _form("prenom")
            email, password = _form("email"), _secret("password")
            confirmation = _secret("password_confirmation")
            if not lastname:
                errors["nom"] = "Le champ Nom est obligatoire."
            if not firstname:
                errors["prenom"] = "Le champ Prénom est obligatoire."
            if not email:
                errors["email"] = MSG_EMAIL_REQUIRED
            elif not valid_email(email):
                errors["email"] = MSG_EMAIL_INVALID
            elif email in store.accounts and "duplicate-email" not in defects:
                errors["email"] = "L'adresse e-mail est déjà utilisée."
            if not password.strip():
                errors["password"] = MSG_PASSWORD_REQUIRED
            elif len(password) < min_length:
                errors["password"] = MSG_PASSWORD_SHORT
            if password.strip() and password != confirmation:
                errors["password_confirmation"] = MSG_PASSWORD_MISMATCH
            if not errors:
                store.accounts[email] = Account(
                    lastname, firstname, generate_password_hash(password), email=email
                )
                sign_in(email)
                return redirect(url_for("register_company"))
        return render_template(
            "register.html",
            errors=errors,
            values=request.form,
            unescaped="xss-reflected-name" in defects,
        )

    @app.route("/register/company", methods=["GET", "POST"])
    def register_company() -> str | Response:
        account = current_account()
        if account is None:
            return redirect(url_for("login"))
        if account.company is not None:
            return redirect(landing_for(account))
        errors: list[str] = []
        if request.method == "POST":
            name, email, siret = _form("nom"), _form("email"), _form("siret")
            if not name:
                errors.append("Le champ nom est obligatoire.")
            if not email:
                errors.append(MSG_EMAIL_REQUIRED)
            elif not valid_email(email):
                errors.append("Le format de l'adresse email est invalide.")
            elif email in store.company_emails:
                errors.append("La valeur du champ E-mail est déjà utilisée.")
            if not siret:
                errors.append("Le champ siret est obligatoire.")
            if not errors:
                store.company_emails.add(email)
                account.company = {"name": name, "email": email, "siret": siret}
                return redirect(url_for("subscription"))
        return render_template("register_company.html", errors=errors)

    # -- authentication ----------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login() -> str | Response:
        message = session.pop("flash", "")
        category = "success" if message else "danger"
        if request.method == "POST":
            email, password = _form("email"), _secret("password")
            account = store.accounts.get(email)
            category = "danger"
            if not email:
                message = MSG_EMAIL_REQUIRED
            elif not valid_email(email):
                message = MSG_EMAIL_INVALID
            elif not password.strip():
                message = MSG_PASSWORD_REQUIRED
            elif account is None or not check_password_hash(account.password_hash, password):
                message = "Votre compte n'a pas été trouvé. Veuillez réessayer svp"
                if account is not None and "login-user-enumeration" in defects:
                    message = "Mot de passe incorrect."
            else:
                sign_in(email)
                return redirect(landing_for(account))
        return render_template("login.html", message=message, category=category)

    @app.get("/logout")
    def logout() -> Response:
        sign_out()
        return redirect(url_for("login"))

    @app.route("/forgot-password", methods=["GET", "POST"])
    def forgot_password() -> str:
        message, category = "", "danger"
        if request.method == "POST":
            email = _form("email")
            if not email:
                message = MSG_EMAIL_REQUIRED
            elif not valid_email(email):
                message = MSG_EMAIL_INVALID
            elif email not in store.accounts:
                message = "Le champ E-mail sélectionné est invalide."
            else:
                send_reset_mail(email)
                message = (
                    "Nous avons envoyé par e-mail le lien de "
                    "réinitialisation de votre mot de passe!"
                )
                category = "success"
        return render_template("forgot_password.html", message=message, category=category)

    @app.route("/reset-password/<token>", methods=["GET", "POST"])
    def reset_password(token: str) -> str | Response:
        address = reset_address(token)
        if address is None:
            abort(404)
        message = ""
        if request.method == "POST":
            password, confirmation = _secret("password"), _secret("password_confirmation")
            if not password.strip():
                message = MSG_PASSWORD_REQUIRED
            elif len(password) < min_length:
                message = MSG_PASSWORD_SHORT
            elif not confirmation.strip():
                message = MSG_CONFIRMATION_REQUIRED
            elif password != confirmation:
                message = MSG_PASSWORD_MISMATCH
            else:
                store.accounts[address].password_hash = generate_password_hash(password)
                if "web-reset-keeps-api-tokens" not in defects:
                    store.revoke_api_tokens(address)  # as the API's own reset does
                if "reset-link-reusable" not in defects:
                    del store.reset_tokens[token]
                session["flash"] = "Votre mot de passe a été modifié !"
                return redirect(url_for("login"))
        return render_template("reset_password.html", message=message)

    # -- authenticated area ------------------------------------------------
    @app.route("/change-forfait", methods=["GET", "POST"])
    def subscription() -> str | Response:
        account = current_account()
        if account is None:
            return redirect(url_for("login"))
        if account.company is None:
            return redirect(url_for("register_company"))
        if request.method == "POST":
            offer_id = request.form.get("abonnement_id", type=int)
            if offer_id not in OFFERS:
                abort(400, "Unknown offer")
            if offer_id == 1:
                account.subscribed = True
                return redirect(url_for("dashboard"))
            return redirect(CHECKOUT_URL)
        return render_template("subscription.html", offers=OFFERS)

    @app.get("/dashboard")
    def dashboard() -> str | Response:
        account = current_account()
        if account is None:
            if "open-dashboard" in defects:
                return render_template(
                    "page.html", heading="Tableau de bord", title="Tableau de bord"
                )
            return redirect(url_for("login"))
        if not account.subscribed:
            return redirect(landing_for(account))
        return render_template("page.html", heading="Tableau de bord", title="Tableau de bord")

    @app.get("/profil")
    def profile() -> str | Response:
        if current_account() is None:
            return redirect(url_for("login"))
        return render_template("page.html", heading="Profil", title="Profil")

    @app.get("/historiques")
    def history() -> str | Response:
        if current_account() is None:
            return redirect(url_for("login"))
        return render_template("page.html", heading="Historiques", title="Historiques")

    # -- development helpers (outbox of sent e-mails) ----------------------
    @app.get("/_dev/mailbox")
    def mailbox() -> Response:
        recipient = request.args.get("to", "")
        return jsonify([m for m in store.outbox if m["to"] == recipient])

    @app.post("/_dev/age")
    def age_state() -> Response:
        """Make a token, a reset link or a login lock older, so a test need not wait for expiry."""
        body = request.get_json(silent=True) or {}
        kind, key, seconds = body.get("kind"), body.get("key"), body.get("seconds")
        if not isinstance(seconds, int | float) or isinstance(seconds, bool) or seconds < 0:
            abort(400, "seconds must be a positive number")
        if kind == "access_token" and key in store.api_tokens:
            email, issued = store.api_tokens[key]
            store.api_tokens[key] = (email, issued - seconds)
        elif kind == "reset_link" and key in store.reset_issued_at:
            store.reset_issued_at[key] -= seconds
        elif kind == "login_lock" and key in store.login_failures:
            failures, since = store.login_failures[key]
            store.login_failures[key] = (failures, since - seconds)
        else:
            abort(404, "Nothing to age")
        return jsonify({"aged": kind, "seconds": seconds})

    register_api(
        app,
        store=store,
        defects=defects,
        min_password_length=min_length,
        now=time.time,
        session_account=current_account,
        send_reset_mail=send_reset_mail,
        reset_address=reset_address,
    )

    return app
