# Test execution report

> **Generated file, do not edit.** Source: `reports/results.json` and `playwright/test-results/results.json` (chromium) of the run of 2026-12-09 21:37 UTC on `3cc2796`. Regenerate with `python -m tools.test_management --playwright`.

## 1. Run

| Item | Value |
|---|---|
| System under test | RapidoCRM (http://127.0.0.1:5000) |
| Environment | LOCAL |
| Commit | `3cc27962fae457da7d22b968659afafca2d607f0` |
| Started | 2026-12-09 21:37 UTC |
| Duration | 3 min 8 s |
| Command | `pytest --demo-app -n 4 -q -p no:cacheprovider` |
| Deselected tests | 0 |
| Tools | Python 3.13.18, Selenium 4.54.0, pytest 9.2.0 |
| Platform | Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39 |
| Playwright run | 2026-12-09T21:36:49.438Z, 43.9 s, browsers: chromium |

## 2. Results

286 test cases linked to 29 requirements, 285 executed, pass rate **99.6 %** of the executed tests.

| Result | Tests | Share |
|---|--:|--:|
| Pass | 284 | 99.3 % |
| Fail | 0 | 0.0 % |
| Blocked | 0 | 0.0 % |
| Known defect | 1 | 0.3 % |
| Not run | 1 | 0.3 % |

By framework (a Playwright test counts once per browser):

| Framework | Tests | Pass | Fail | Blocked | Known defect | Not run |
|---|--:|--:|--:|--:|--:|--:|
| Playwright (chromium) | 87 | 87 | 0 | 0 | 0 | 0 |
| Selenium + pytest | 199 | 197 | 0 | 0 | 1 | 1 |

## 3. Results by requirement

| Requirement | Title | Priority | Tests | Pass | Fail | Blocked | Known defect | Not run | Status |
|---|---|---|--:|--:|--:|--:|--:|--:|---|
| REQ-AUTH-01 | A registered user can log in and resumes where the onboarding stopped | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-AUTH-02 | A login attempt that cannot succeed is refused with a clear message | High | 18 | 18 | 0 | 0 | 0 | 0 | Passed |
| REQ-SES-01 | A session lasts until the user logs out, then cannot be used any more | High | 10 | 10 | 0 | 0 | 0 | 0 | Passed |
| REQ-ACC-01 | Each page opens only for the account stage that may see it | High | 34 | 34 | 0 | 0 | 0 | 0 | Passed |
| REQ-UI-01 | Each public page shows its title, labels and links | Low | 10 | 10 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-01 | A visitor can create an account and continues with the company | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-02 | The registration form validates every field | High | 52 | 52 | 0 | 0 | 0 | 0 | Passed |
| REQ-REG-03 | An e-mail address that is already registered cannot register again | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-01 | A registered user can register their company and continues with the offer | Medium | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-02 | The company form validates its fields | Medium | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-COM-03 | A company that is already registered cannot be registered again | Medium | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-SUB-01 | A customer can choose the trial offer and reach the dashboard | High | 6 | 6 | 0 | 0 | 0 | 0 | Passed |
| REQ-ONB-01 | A customer can finish the whole onboarding, leave, and come back where they stopped | High | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-01 | A user can ask for a password reset link by e-mail | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-PWD-02 | With the link, the user can choose a new password and log in with it | High | 13 | 13 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-01 | Responses carry the protective HTTP headers and reveal nothing about the server | High | 12 | 12 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-02 | The session cookie is protected against scripts, cross-site requests and plain HTTP | High | 3 | 2 | 0 | 0 | 0 | 1 | Passed |
| REQ-SEC-03 | A form posted without a valid CSRF token is rejected | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-04 | Submitted values cannot inject script or SQL | High | 11 | 11 | 0 | 0 | 0 | 0 | Passed |
| REQ-SEC-05 | The application does not reveal which e-mail addresses have an account | High | 3 | 2 | 0 | 0 | 1 | 0 | **Known defect** |
| REQ-SEC-06 | A password reset link works only once | High | 2 | 2 | 0 | 0 | 0 | 0 | Passed |
| REQ-A11Y-01 | Pages have no serious automatically detectable accessibility violation | Medium | 17 | 17 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-01 | The forms can be used with the keyboard | Low | 4 | 4 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-02 | Form fields use the right input type and the password is masked | Low | 3 | 3 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-03 | Pages fit a phone screen | Low | 7 | 7 | 0 | 0 | 0 | 0 | Passed |
| REQ-USA-04 | Pages run without JavaScript errors or console errors | Low | 9 | 9 | 0 | 0 | 0 | 0 | Passed |
| REQ-ROB-01 | Boundary, random and very long inputs never break the application | High | 8 | 8 | 0 | 0 | 0 | 0 | Passed |
| REQ-TST-01 | The test tools themselves are trustworthy | Medium | 5 | 5 | 0 | 0 | 0 | 0 | Passed |
| REQ-CMP-01 | The public pages and the login form behave the same in the three browser engines | Medium | 5 | 5 | 0 | 0 | 0 | 0 | Passed |

## 4. Results by priority

Number of requirements per status (priority comes from the risk rating, see the [test plan](test-plan.md)).

| Priority | Passed | Known defect | Failed | Blocked | Not run |
|---|--:|--:|--:|--:|--:|
| High | 17 | 1 | 0 | 0 | 0 |
| Medium | 6 | 0 | 0 | 0 | 0 |
| Low | 5 | 0 | 0 | 0 | 0 |

## 5. Anomalies

### Failed tests

None.

### Blocked tests (precondition or tear-down error)

None.

### Known defects (strict expected failures)

| Test | Requirement | Actual result |
|---|---|---|
| `TC-SEC-05-02` `tests/non_functional/security/test_password_reset_security.py::test_forgot_password_does_not_reveal_whether_an_email_is_registered` | REQ-SEC-05 | Fails as documented: Known issue, same behaviour as the original system: the forgot-password form tells registered and unknown addresses apart, which lets an attacker list accounts. |

### Tests not run

| Test | Requirement | Actual result |
|---|---|---|
| `TC-SEC-02-03` `tests/non_functional/security/test_http_hardening.py::test_session_cookie_is_secure_over_https` | REQ-SEC-02 | Not run: The system under test is served over plain HTTP |

## 6. Stability and speed

Tests re-run after a driver-level error: **0**. Framework unit tests: 385 passed, 0 not passing.

Slowest test cases:

| Test | Duration |
|---|--:|
| `TC-PWD-01-07` `tests/functional/reset_password/test_forgot_password_empty.py::test_forgot_password_empty[whitespace]` | 11.3 s |
| `TC-ONB-01-03` `tests/functional/journeys/test_customer_journeys.py::test_a_customer_who_stops_midway_resumes_where_they_left` | 11.3 s |
| `TC-TST-01-02` `tests/non_functional/maintainability/test_selector_fallbacks.py::test_elements_are_found_without_any_test_id[forgot-password]` | 11.3 s |
| `TC-UI-01-04` `tests/functional/login/test_login_page_ui.py::TestLoginPageUI::test_login_page_title` | 11.2 s |
| `TC-PWD-02-10` `tests/functional/reset_password/test_reset_password_invalid.py::test_reset_password_below_minimum_length[1-chars]` | 11.2 s |
