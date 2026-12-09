# Defect report examples

> **Generated file, do not edit.** Descriptions: `docs/test-management/defects.toml`; evidence: `reports/defect-detection.json` and `reports/results.json` (run of 2026-12-09 20:15 UTC, `e5f26e4`). Regenerate with `python -m tools.test_management --defects`.

These reports show how a defect is written up. DEF-001 to DEF-009 are **injected defects**: the demo application can be started with one deliberate defect at a time (`DEMO_APP_DEFECTS`), and `python -m tools.defect_detection` checks that the suite catches each one. They are not defects of a real product. The last report is a real observation inherited from the original system.

**Severity** is the impact of the defect on the user or the business; **priority** is how soon it should be fixed. They are decided separately.

Detection result: **9 of 9** injected defects caught.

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

## DEF-010: The forgot-password form tells registered and unknown addresses apart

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
