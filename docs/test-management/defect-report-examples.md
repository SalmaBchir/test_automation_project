# Defect report examples

> **Generated file, do not edit.** Descriptions: `docs/test-management/defects.toml`; evidence: `reports/defect-detection.json` and `reports/results.json` (run of 2026-12-10 13:04 UTC, `376f1bd`). Regenerate with `python -m tools.test_management --defects`.

These reports show how a defect is written up. DEF-001 to DEF-019 are **injected defects**: the demo application can be started with one deliberate defect at a time (`DEMO_APP_DEFECTS`), and `python -m tools.defect_detection` checks that the suite catches each one. They are not defects of a real product. The last report is a real observation inherited from the original system.

**Severity** is the impact of the defect on the user or the business; **priority** is how soon it should be fixed. They are decided separately.

Detection result: **19 of 19** injected defects caught.

## DEF-001: Registration accepts a password of only 7 characters

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-REG-02 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Open /register.
2. Fill every field with valid data; type a 7-character password in both password fields.
3. Submit the form.

**Expected result:** The form is refused with the message "Le mot de passe doit contenir au moins 8 caractères." (boundary: 7 rejected, 8 accepted).

**Actual result:** The account is created and the user continues to the company registration.

**Impact:** Weaker passwords than the policy allows; a boundary error that only boundary value analysis finds.

**Evidence:** Caught by `tests/functional/register_user/test_register_invalid.py::TestRegisterInvalidFields::test_register_password_below_minimum_length[7-chars]` with: `selenium.common.exceptions.TimeoutException: Message:`

## DEF-002: An e-mail address that is already registered can register again

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-REG-03 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Register an account with a new e-mail address.
2. Log out, then open /register again.
3. Submit the form with the same e-mail address and another password.

**Expected result:** The second registration is refused with an error message; the first account is untouched.

**Actual result:** A second account is created with the same e-mail address.

**Impact:** Two accounts for one identity: login and password reset become ambiguous and one user can take over another's account.

**Evidence:** Caught by `tests/functional/register_user/test_already_registered.py::test_already_registered[same-names]` with: `selenium.common.exceptions.TimeoutException: Message:`

## DEF-003: Logging out does not end the session

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SES-01 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Log in and open the dashboard.
2. Log out.
3. Press the browser's Back button, or replay the old session cookie.

**Expected result:** The private page is not shown; the user is sent to the login page.

**Actual result:** The dashboard is still reachable after logout.

**Impact:** On a shared computer the next person sees the previous user's data.

**Evidence:** Caught by `tests/functional/session/test_session.py::test_back_button_after_logout_does_not_show_the_private_page` with: `AssertionError: The browser still showed a private page after logout (on http://127.0.0.1:5103/dashboard)`

## DEF-004: A password-reset link can be used several times

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SEC-06 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Ask for a reset link for a registered account and open it.
2. Choose a new password: the reset succeeds.
3. Submit the same link again with another password.

**Expected result:** The second use is refused (the link is single-use, HTTP 404).

**Actual result:** The second use is accepted and the password is changed again.

**Impact:** Anyone who obtains an old reset e-mail (history, forwarded message) can take over the account.

**Evidence:** Caught by `tests/non_functional/security/test_password_reset_security.py::test_reset_link_can_only_be_used_once` with: `AssertionError: The reset link was accepted a second time`

## DEF-005: Forms are accepted without a valid CSRF token

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SEC-03 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Send a POST request to /login, /register or /forgot-password without the CSRF token field.

**Expected result:** The request is rejected (HTTP 400).

**Actual result:** The request is processed as if the token were valid.

**Impact:** A malicious page can make a logged-in user's browser submit forms on their behalf.

**Evidence:** Caught by `tests/non_functional/security/test_http_hardening.py::test_form_without_csrf_token_is_rejected[/login]` with: `assert 200 == 400`

## DEF-006: Submitted values are written back to the page without escaping

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SEC-04 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Open /register.
2. Type an HTML/script payload in the last-name field and a password of 7 characters (too short), so the server shows the form again with the submitted values.
3. Submit the form.

**Expected result:** The value is shown as plain text (HTML-escaped).

**Actual result:** The value is inserted into the page as markup.

**Impact:** Reflected cross-site scripting: script runs in the victim's session.

**Evidence:** Caught by `tests/non_functional/security/test_injection.py::test_reflected_values_are_escaped[script-tag]` with: `AssertionError: The submitted value was interpreted as HTML`

## DEF-007: Login tells an unknown e-mail address from a wrong password

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SEC-05 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Log in with a registered e-mail address and a wrong password.
2. Log in with an unregistered e-mail address.
3. Compare the two messages.

**Expected result:** Both attempts get the same message.

**Actual result:** The first attempt answers "Mot de passe incorrect.", the second a different message.

**Impact:** An attacker can list which addresses have an account and focus password guessing on them.

**Evidence:** Caught by `tests/non_functional/security/test_injection.py::test_login_does_not_reveal_whether_an_email_is_registered` with: `assert "Votre compte n'a pas été trouvé. Veuillez réessayer svp" in '<!doctype html>\n<html lang="fr">\n<head>\n <meta ...`

## DEF-008: Authenticated pages can be restored from the browser cache

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-SEC-01 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Log in and open the dashboard.
2. Read the response headers of the dashboard (and of other private pages).

**Expected result:** The response forbids caching (Cache-Control: no-store).

**Actual result:** The Cache-Control header is missing on the private page.

**Impact:** After logout the Back button can show private content from the cache.

**Evidence:** Caught by `tests/non_functional/security/test_http_hardening.py::test_private_pages_are_never_cached` with: `AssertionError: assert 'no-store' in ''`

## DEF-009: The dashboard opens without signing in

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-ACC-01 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Without logging in, open /dashboard directly.

**Expected result:** The visitor is redirected to the login page.

**Actual result:** The dashboard is displayed.

**Impact:** Broken access control: private pages are public.

**Evidence:** Caught by `tests/non_functional/security/test_access_control.py::test_access_depends_on_how_far_the_account_has_progressed[anonymous-dashboard]` with: `AssertionError: /dashboard answered 200`

## DEF-010: Account creation applies fields the client must not set

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-02 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. POST /api/v1/accounts with a valid body that also contains "subscribed": true.
2. Sign in and GET /api/v1/accounts/me.

**Expected result:** The extra field is ignored: stage "registered", subscribed false.

**Actual result:** The account is already subscribed and skips the company and the offer.

**Impact:** A client can grant itself a subscription (OWASP API3, mass assignment).

**Evidence:** Caught by `tests/api/test_accounts.py::test_fields_the_client_must_not_set_are_ignored` with: `AssertionError: assert ('subscribed', True, None) == ('registered', False, None)`

## DEF-011: The account resource contains the stored password hash

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-09 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Sign in through POST /api/v1/sessions.
2. GET /api/v1/accounts/me with the token.

**Expected result:** Only the fields of the Account schema are returned; no password, hash or secret.

**Actual result:** The response contains a password_hash field.

**Impact:** Excessive data exposure (OWASP API3): a leaked response or log allows offline guessing of the password.

**Evidence:** Caught by `tests/api/test_response_hardening.py::test_the_account_resource_exposes_no_secret` with: `AssertionError: The body does not match schema Account: (root): Additional properties are not allowed ('password_hash' was unexpected)`

## DEF-012: Unlimited sign-in attempts are accepted

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-07 |
| Severity / priority | Major / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Register an account.
2. POST /api/v1/sessions six times with the right address and a wrong password.
3. POST /api/v1/sessions with the right password.

**Expected result:** From the sixth attempt the answer is 429 with a Retry-After header, even with the right password.

**Actual result:** Every attempt is judged on its password; there is no limit.

**Impact:** Brute force and credential stuffing are free (OWASP API4).

**Evidence:** Caught by `tests/api/test_rate_limit.py::test_the_sixth_attempt_is_throttled_even_with_the_right_password` with: `assert 201 == 429`

## DEF-013: The reset request answers 404 for an unknown address

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-06 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. POST /api/v1/password-resets with the address of a registered account.
2. POST /api/v1/password-resets with an address that has no account.
3. Compare the two answers.

**Expected result:** Both answers are 202 with the same body.

**Actual result:** The unknown address gets 404.

**Impact:** Anyone can list which addresses have an account.

**Evidence:** Caught by `tests/api/test_password_reset.py::test_a_known_and_an_unknown_address_get_the_same_answer` with: `AssertionError: POST /password-resets answered 404, which the contract does not document (documented: 202, 400, 413, 415, 422)`

## DEF-014: Request bodies are parsed whatever their Content-Type

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-08 |
| Severity / priority | Minor / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. POST /api/v1/accounts with a valid JSON body and Content-Type text/plain.

**Expected result:** 415 Unsupported Media Type.

**Actual result:** The body is read as JSON and the account is created.

**Impact:** A cross-site HTML form can send text/plain JSON without a CORS preflight, which weakens the protections that rely on the content type.

**Evidence:** Caught by `tests/api/test_robustness.py::test_a_body_that_is_not_json_is_refused_with_415[text-POST /accounts]` with: `assert 422 == 415`

## DEF-015: The session cookie of the website authenticates API requests

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-04 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Sign in on the website so the browser holds a session cookie.
2. GET /api/v1/accounts/me with that cookie and no Authorization header.

**Expected result:** 401: only a bearer token is a credential for the API.

**Actual result:** The account is returned.

**Impact:** A page on another site can make the browser send authenticated API calls (cross-site request forgery): the API has no CSRF token.

**Evidence:** Caught by `tests/api/test_authorization.py::test_the_session_cookie_of_the_website_does_not_open_the_api` with: `assert 200 == 401`

## DEF-016: A signed-in user can read and change another user's account

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-04 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Register and sign in two users, A and B; note B's account id.
2. As A, GET /api/v1/accounts/{B's id}.

**Expected result:** 403, and nothing about B in the answer.

**Actual result:** B's account is returned (and can be changed or deleted).

**Impact:** Broken object level authorization, number 1 of the OWASP API Security Top 10: every user can reach every account.

**Evidence:** Caught by `tests/api/test_authorization.py::test_a_user_cannot_read_another_users_account` with: `assert 200 == 403`

## DEF-017: Access tokens and reset links ignore their expiry

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-API-03 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Sign in and wait more than 15 minutes (the test ages the token instead).
2. GET /api/v1/accounts/me with the old token.

**Expected result:** 401 after 15 minutes; a reset link is refused after one hour.

**Actual result:** The old token and the old link still work.

**Impact:** A stolen token or an old reset e-mail stays valid forever.

**Evidence:** Caught by `tests/api/test_sessions.py::test_a_token_expires_after_fifteen_minutes[901-401]` with: `assert 200 == 401`

## DEF-018: A password reset on the website leaves earlier API tokens valid

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-INT-03 |
| Severity / priority | Critical / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Register an account through the API and sign in: keep the access token.
2. On the website, request a password reset, open the e-mailed link and choose a new password.
3. GET /api/v1/accounts/me with the token kept at step 1.

**Expected result:** 401: the token was issued with the old password and is revoked by the reset.

**Actual result:** 200: the account is still readable and changeable with the old token.

**Impact:** Someone who stole a token keeps access after the owner reacted by resetting the password.

**Evidence:** Caught by `tests/integration/api_selenium/test_login_flow.py::test_a_password_reset_on_the_website_signs_the_api_out` with: `AssertionError: The access token issued before the reset still works`

## DEF-019: An account deleted through the API keeps its browser session

| Field | Value |
|---|---|
| Type | Injected defect |
| Requirement | REQ-INT-03 |
| Severity / priority | Major / High |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Sign in on the website, then delete the account through the API.
2. Register the same address again through the API.
3. In the browser that was signed in, open /dashboard.

**Expected result:** The browser is sent to the login page: its session ended with the old account.

**Actual result:** The browser is taken into the new account that has the same address.

**Impact:** A new owner of an address is exposed to whoever still holds the old browser session.

**Evidence:** Caught by `tests/integration/api_selenium/test_login_flow.py::test_a_new_account_does_not_inherit_the_browser_session_of_a_deleted_one` with: `AssertionError: The browser session of the deleted account opened the new account (on http://127.0.0.1:5119/register/company)`

## DEF-020: The forgot-password form tells registered and unknown addresses apart

| Field | Value |
|---|---|
| Type | Observation |
| Requirement | REQ-SEC-05 |
| Severity / priority | Major / Medium |
| Environment | RapidoCRM demo app, LOCAL |
| Found by | Automated suite |

**Steps to reproduce**

1. Open /forgot-password and submit a registered e-mail address.
2. Submit an unregistered e-mail address.
3. Compare the two answers.

**Expected result:** Both addresses get the same answer.

**Actual result:** The answers differ.

**Impact:** Account enumeration, as on the original system. The test that documents it is a strict expected failure (xfail) until the behaviour is changed.

**Evidence:** Documented by `tests/non_functional/security/test_password_reset_security.py::test_forgot_password_does_not_reveal_whether_an_email_is_registered` (strict expected failure): Known issue, same behaviour as the original system: the forgot-password form tells registered and unknown addresses apart, which lets an attacker list accounts.
