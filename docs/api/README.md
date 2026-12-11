# The demo JSON API (`/api/v1`)

**This API is an addition.** The original application (RapidoCRM) is retired and had no documented API. So that API testing can be demonstrated against something real, and not against invented routes, the bundled demo app serves a small JSON API next to its screens. The screens and their tests do not depend on it.

The contract is the OpenAPI 3.1 document [`openapi.json`](openapi.json). It is generated from the application (`python -m tools.export_openapi`), served at `/api/v1/openapi.json`, and a unit test fails if the committed copy drifts from the code.

## Operations

| Operation | Purpose | Success | Main errors |
|---|---|:-:|---|
| `GET /health` | liveness | 200 | |
| `GET /offers` | the four subscription offers | 200 | |
| `POST /accounts` | register an account | 201 + `Location` | 409 duplicate address, 422 validation (map of field errors), 415, 413 |
| `GET /accounts/{id}` or `/me` | read the own account | 200 | 401, 403 for another account |
| `DELETE /accounts/{id}` | delete the own account (test clean-up) | 204 | 401, 403 |
| `POST /accounts/{id}/company` | register the company | 201 | 409, 422 |
| `PUT /accounts/{id}/subscription` | choose an offer | 200 | 409 before the company exists, 422 |
| `POST /sessions` | sign in, returns a bearer token (15 minutes) | 201 | 401 (one message for every cause), 429 + `Retry-After` after 5 failures in 60 s |
| `DELETE /sessions/current` | sign out, revokes only this token | 204 | 401 |
| `POST /password-resets` | ask for a reset e-mail | 202, always the same body | |
| `PUT /password-resets/{token}` | choose a new password | 204 | 404 unknown, used or expired link, 422 |

Errors are RFC 9457 `application/problem+json`. Credentials are bearer tokens, never cookies. Every response of an authenticated or personal operation carries `Cache-Control: no-store`.

## Demo-only helpers

Two routes exist only to make the demo app testable and are not part of the contract:

| Route | Used for |
|---|---|
| `GET /_dev/mailbox` | read the reset e-mail the app "sent" (the same outbox as the screens' tests) |
| `POST /_dev/age` | move one access token, reset link or login lockout into the past, so that expiry (15 minutes, one hour) and lockout are tested without waiting; one timestamp is aged, so tests running in parallel never expire each other's tokens |

A real deployment would not have them; the tests that need `/_dev/age` are skipped when the route answers 404, and the contract tests are skipped when the deployment has no `/api/v1`.

## The tests

`pytest --demo-app -m api` runs 82 test functions (176 cases) in about 20 seconds, without a browser. They are in `tests/api/`, grouped by feature:

| File | What it verifies | Requirement |
|---|---|---|
| `test_contract.py` | the document is served and valid; every documented operation is routed and answers as documented | REQ-API-01 |
| `test_accounts.py` | registration: required fields, formats, boundaries (password 8 to 128, names 255), duplicates, mass assignment, no secret in the answer | REQ-API-02 |
| `test_sessions.py` | sign-in, uniform failure, token expiry, sign-out revokes only its token | REQ-API-03 |
| `test_authorization.py` | no credentials, malformed headers, another user's account (BOLA / IDOR), the website's cookie must not open the API | REQ-API-04 |
| `test_onboarding.py` | company, subscription, order of the steps, deletion frees the addresses | REQ-API-05 |
| `test_password_reset.py` | same answer for known and unknown addresses, single-use link, expiry, old tokens revoked | REQ-API-06 |
| `test_rate_limit.py` | throttling per address, `Retry-After`, a correct password does not bypass it | REQ-API-07 |
| `test_robustness.py` | wrong content type (415), malformed, deeply nested or oversized bodies, unknown routes and wrong methods (problem+json, `Allow`), the website keeps its own error pages, Hypothesis fuzzing of bodies, ids and tokens, hostile text kept as data | REQ-API-08 |
| `test_response_hardening.py` | anti-sniffing and anti-framing headers, `Cache-Control: no-store` on private answers, no secret in the account resource, no cross-origin opening (CORS), the token is never echoed back, errors reveal nothing about the server | REQ-API-09 |

**The contract is checked on every response**, not only in `test_contract.py`: the API client validates the status, the documented headers, the content type and the body (JSON Schema 2020-12, with `additionalProperties: false`) of each answer it receives, so a leaked field fails the test that provoked it.

## The API and the website together

The website and the API share one set of accounts, so some rules can only be verified by tests that use both. `pytest --demo-app -m integration` runs 14 tests (15 cases) in `tests/integration/api_selenium/`: the API creates and deletes the accounts and reads back what the screens did to them; Selenium does what only a browser can.

| File | What it verifies | Requirement |
|---|---|---|
| `test_login_flow.py` | an account created through the API signs in on the website and a deleted one does not; a real browser cookie does not open the API; a password reset on the website signs the API out; a new account does not inherit the browser session of a deleted one | REQ-INT-01, REQ-INT-03 |
| `test_registration_flow.py` | what is typed on the website is stored and reported as typed (accents, apostrophes, markup); an address taken through one channel is refused by the other without changing the first account; a freed address can register again | REQ-INT-01, REQ-INT-02 |
| `test_subscription_flow.py` | the trial chosen on the website is recorded for the API; the offer chosen through the API decides where the website sends the account; a paid offer leaves the account unsubscribed | REQ-INT-02 |

Writing these tests found a real inconsistency: a password reset on the website signed nobody out of the API, whereas a reset through the API did. The website now revokes the API tokens too, and the old behaviour is kept as an injectable defect (`web-reset-keeps-api-tokens`) so that the tests prove they would catch it. Paid offers are not driven to the end through Selenium: they would leave the demo app for the payment provider.

Playwright adds three tests of its own (`playwright/tests/system/hybrid/`): a journey that crosses the two channels several times, the offers on the website against the offers the API publishes, and the independence of the two sign-outs. See the [Playwright README](../../playwright/README.md#three-layers-three-questions) for how the three layers divide the work.

### Defects the suite must catch

Ten deliberate defects can be switched on (`DEMO_APP_DEFECTS=<id>`), next to the nine of the screens. Eight are in the API: `api-mass-assignment`, `api-password-hash-exposed`, `api-no-login-throttle`, `api-reset-user-enumeration`, `api-accepts-any-content-type`, `api-cookie-authentication`, `api-bola`, `api-tokens-never-expire`. Two are between the channels: `web-reset-keeps-api-tokens`, `api-delete-keeps-web-session`. `python -m tools.defect_detection` runs the matching tests against each one (19 of 19 detected), and a unit test proves each defect is really present only when enabled. The Playwright suite catches the eight API defects as well (see its README).

## What is not covered

- Functions reserved to an administrator (the demo app has no such role): function-level authorization is not tested.
- Performance and load of the JSON API: the [JMeter campaign](../performance/README.md) loads the website, not `/api/v1`.
- A real mail server: the reset e-mail is read from the demo outbox.
- Anything that the demo API does not do. The tests do not invent behaviour: they check the contract of the document above.
